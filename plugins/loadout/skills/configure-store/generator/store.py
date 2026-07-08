#!/usr/bin/env python3
"""CLAUDE.md 구성 백화점 — 결정적 조각 설치기.

카탈로그의 구성 조각(fragment)을 골라 대상 폴더 CLAUDE.md에 마커 기반으로
멱등 append 한다. 멀티에이전트 품목만 configure-multiagent init.py에 스캐폴드 위임.
- 결정적: 번들 조각을 그대로 삽입. LLM 자유작문 없음.
- 배타: 같은 corner 품목 동시/중복 설치를 설치 시점에 거부(exit 2).
- 1차 지원 하네스 = claude (CLAUDE.md). 조각은 순수 마크다운(벤더 중립).

사용:
    python3 store.py --list
    python3 store.py --target ~/work/my-folder --pick karpathy,fable5-solo --yes
"""
from __future__ import annotations

import argparse
import json
import os
import re
import subprocess
import sys
from pathlib import Path

SCRIPT_DIR = Path(__file__).resolve().parent
FRAGMENTS_DIR = SCRIPT_DIR / "fragments"
INSTRUCTION_FILE = "CLAUDE.md"   # 1차 = claude flavor만. 2차서 flavor 매핑 확장.


def marker(name: str) -> tuple[str, str]:
    return f"<!-- store:{name}:start -->", f"<!-- store:{name}:end -->"


def load_catalog() -> dict[str, dict]:
    catalog: dict[str, dict] = {}
    for meta_path in sorted(FRAGMENTS_DIR.glob("*/meta.json")):
        name = meta_path.parent.name
        if name.startswith("_"):
            continue
        catalog[name] = json.loads(meta_path.read_text(encoding="utf-8"))
    return catalog


LINT_REQUIRED_KEYS = ("label", "corner", "desc", "available")


def lint_catalog() -> list[str]:
    """카탈로그 조각의 입점 규격을 정적 검사한다(읽기 전용, 파일 무변경).
    load_catalog()를 우회해 조각별로 격리 진단 — 깨진 meta.json이 있어도 크래시하지
    않고 문제를 조각명으로 특정 보고한다. 반환값이 비면 통과(exit 0), 있으면 위반(exit 1)."""
    problems: list[str] = []
    for meta_path in sorted(FRAGMENTS_DIR.glob("*/meta.json")):
        frag_dir = meta_path.parent
        name = frag_dir.name
        if name.startswith("_"):
            continue
        # 폴더명: installed_names()의 마커 정규식(:start -->)과 같은 문자집합 — 어긋나면
        # 설치는 되나 재탐지에서 누락돼 배타·멱등 보장이 깨진다.
        if not re.fullmatch(r"[a-z0-9-]+", name):
            problems.append(f"{name}: 폴더명이 [a-z0-9-]+ 형식이 아님 — 설치돼도 마커 재탐지에서 누락됨")
        try:
            meta = json.loads(meta_path.read_text(encoding="utf-8"))
        except json.JSONDecodeError as e:
            problems.append(f"{name}: meta.json 파싱 실패 — {e}")
            continue
        if not isinstance(meta, dict):
            problems.append(f"{name}: meta.json이 객체(dict)가 아님")
            continue
        for key in LINT_REQUIRED_KEYS:
            if key not in meta:
                problems.append(f"{name}: meta.json 필수 키 누락 — {key}")
        corner = meta.get("corner")
        if not (isinstance(corner, str) and corner.strip()):
            problems.append(f"{name}: corner가 비어 있음 — 빈 corner끼리 우연히 배타 처리될 수 있음")
        # scaffold=false(또는 미지정)면 본문 필수. scaffold=true(위임형)는 fragment.md 없어도 됨.
        if not meta.get("scaffold") and not (frag_dir / "fragment.md").is_file():
            problems.append(f"{name}: scaffold가 아닌데 fragment.md 없음")
        hook_rel = meta.get("claude_settings_hook")
        if hook_rel:
            hook_file = frag_dir / hook_rel
            if not hook_file.is_file():
                problems.append(f"{name}: claude_settings_hook 파일 없음 — {hook_rel}")
            else:
                try:
                    json.loads(hook_file.read_text(encoding="utf-8"))
                except json.JSONDecodeError as e:
                    problems.append(f"{name}: {hook_rel} 파싱 실패 — {e}")
    return problems


def print_catalog(catalog: dict[str, dict]) -> None:
    print("CLAUDE.md 구성 백화점 — 카탈로그")
    for i, (name, m) in enumerate(catalog.items(), 1):
        status = "" if m["available"] else "  [입점 예정]"
        print(f"  {i}. {m['label']} ({name}) — 코너: {m['corner']}{status}")
        print(f"     {m['desc']}")
        if m.get("note"):
            print(f"     ※ {m['note']}")
    print("\n규칙: 같은 코너 품목끼리는 함께 설치할 수 없습니다(상호배타). 코너가 다르면 조합 자유.")


def installed_names(target: Path) -> set[str]:
    instr = target / INSTRUCTION_FILE
    if not instr.is_file():
        return set()
    return set(re.findall(r"<!-- store:([a-z0-9-]+):start -->", instr.read_text(encoding="utf-8")))


def check_exclusions(picks: list[str], installed: set[str], catalog: dict) -> list[str]:
    """같은 corner = 상호배타. picks 내부 쌍 + picks↔기설치(동일 품목 제외)."""
    problems: list[str] = []
    for i, a in enumerate(picks):
        for b in picks[i + 1:]:
            if catalog[a]["corner"] == catalog[b]["corner"]:
                problems.append(f"{catalog[a]['label']} ↔ {catalog[b]['label']}: 같은 코너({catalog[a]['corner']}) — 동시 설치 불가")
    for p in picks:
        for ins in installed:
            if ins != p and ins in catalog and catalog[ins]["corner"] == catalog[p]["corner"]:
                problems.append(f"{catalog[p]['label']}: 이미 설치된 {catalog[ins]['label']}와 같은 코너({catalog[p]['corner']}) — 설치 불가")
    return problems


GUARD_HOOK_MARKER = "coach --hook"


def merge_claude_settings_hook(target: Path, hook_file: Path, dry: bool) -> str:
    """대상 .claude/settings.json의 hooks.Stop에 항목을 멱등 병합.
    사용자 훅 보존, 마커(coach --hook) 항목만 dedup 후 정본으로 교체."""
    entry = json.loads(hook_file.read_text(encoding="utf-8"))
    dest = target / ".claude" / "settings.json"
    try:
        data = json.loads(dest.read_text(encoding="utf-8")) if dest.is_file() else {}
    except json.JSONDecodeError:
        data = {}
    if not isinstance(data, dict):
        data = {}
    hooks = data.get("hooks")
    if not isinstance(hooks, dict):
        hooks = data["hooks"] = {}
    stop = hooks.get("Stop")
    if not isinstance(stop, list):
        stop = hooks["Stop"] = []
    stop[:] = [e for e in stop if GUARD_HOOK_MARKER not in json.dumps(e, ensure_ascii=False)]
    stop.append(entry)
    if not dry:
        dest.parent.mkdir(parents=True, exist_ok=True)
        dest.write_text(json.dumps(data, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    return "Stop 훅 병합 → .claude/settings.json (coach --hook)"


def install_fragment(target: Path, name: str, dry: bool) -> str:
    """조각을 대상 CLAUDE.md에 멱등 삽입(마커 교체-또는-append) + files/ 트리 복사."""
    frag_dir = FRAGMENTS_DIR / name
    start, end = marker(name)
    block = f"{start}\n{(frag_dir / 'fragment.md').read_text(encoding='utf-8').strip(chr(10))}\n{end}"
    instr = target / INSTRUCTION_FILE
    text = instr.read_text(encoding="utf-8") if instr.is_file() else ""
    if start in text and end in text:
        new = re.sub(re.escape(start) + r".*?" + re.escape(end), lambda m: block, text, count=1, flags=re.S)  # 치환문자열 backslash escape 해석 방지 — 조각 본문에 \g·\\ 있어도 byte-exact
        action = "교체"
    else:
        new = (text.rstrip("\n") + "\n\n" if text else "") + block + "\n"
        action = "설치"
    if not dry:
        target.mkdir(parents=True, exist_ok=True)
        instr.write_text(new, encoding="utf-8")
    files_dir = frag_dir / "files"
    copied = 0
    if files_dir.is_dir():
        import shutil
        for src in sorted(files_dir.rglob("*")):
            if src.is_dir():
                continue
            dest = target / src.relative_to(files_dir)
            if not dry:
                dest.parent.mkdir(parents=True, exist_ok=True)
                shutil.copy2(src, dest)
            copied += 1
    extra = f" (+딸린 파일 {copied}개)" if copied else ""
    meta = json.loads((frag_dir / "meta.json").read_text(encoding="utf-8"))
    hook_rel = meta.get("claude_settings_hook")
    if hook_rel:
        msg = merge_claude_settings_hook(target, frag_dir / hook_rel, dry)
        extra += f" (+{msg})"
    return f"{name} {action} → {INSTRUCTION_FILE}{extra}"


def find_multiagent_init() -> Path | None:
    """multi-agent-starter init.py 탐색. env 지정 시 그 경로만 신뢰(없으면 None — 폴백 안 함)."""
    env = os.environ.get("LOADOUT_MULTIAGENT_INIT")
    if env:
        p = Path(env).expanduser()
        return p if p.is_file() else None
    hits = sorted(Path.home().glob(".claude/plugins/**/skills/configure-multiagent/generator/init.py"))
    return hits[-1] if hits else None


def multiagent_installed(target: Path) -> bool:
    return "multiagent" in installed_names(target) or (target / "_shared" / "orchestrator-rules.md").is_file()


def install_multiagent(target: Path, dry: bool) -> str:
    """멀티에이전트 스캐폴드를 설치된 multi-agent-starter의 init.py에 위임.
    init.py가 CLAUDE.md를 통째로 쓰므로 기존 조각 블록을 회수했다가 재-append(보존).
    karpathy 조각은 템플릿에 4원칙이 내장돼 있어 재부착하지 않는다."""
    init_py = find_multiagent_init()
    if init_py is None:
        sys.exit("[error] multi-agent-starter 플러그인을 찾지 못했습니다. "
                 "먼저 설치하거나 LOADOUT_MULTIAGENT_INIT로 init.py 경로를 지정하세요.")
    instr = target / INSTRUCTION_FILE
    saved: list[str] = []
    text = instr.read_text(encoding="utf-8") if instr.is_file() else ""
    if text:
        names = installed_names(target)
        if "karpathy" in names:
            print("  [안내] 멀티에이전트 템플릿에는 카파시 4원칙이 이미 내장 — 기존 karpathy 조각은 재부착하지 않습니다.")
        for name in sorted(names - {"multiagent", "karpathy"}):
            start, end = marker(name)
            m = re.search(re.escape(start) + r".*?" + re.escape(end), text, flags=re.S)
            if m:
                saved.append(m.group(0))
    if dry:
        return f"multiagent 스캐폴드 위임 예정 ({init_py}, 보존 조각 {len(saved)}개)"
    bak = target / f"{INSTRUCTION_FILE}.loadout-bak"
    if instr.is_file():
        import shutil
        shutil.copy2(instr, bak)
        residue = re.sub(r"<!-- store:([a-z0-9-]+):start -->.*?<!-- store:\1:end -->", "", text, flags=re.S)
        if residue.strip():
            print(f"  [주의] 기존 {INSTRUCTION_FILE}의 비-store 본문은 init.py가 덮어씁니다 — 백업: {bak}")
    rc = subprocess.run([sys.executable, str(init_py), "--flavor", "claude",
                         "--target", str(target), "--yes", "--no-validate"]).returncode
    if rc != 0:
        note = f" — 이전 {INSTRUCTION_FILE} 백업: {bak}" if bak.is_file() else ""
        sys.exit(f"[error] init.py 실패 (exit {rc}){note}")
    if saved:
        text = instr.read_text(encoding="utf-8").rstrip("\n")
        instr.write_text(text + "\n\n" + "\n\n".join(saved) + "\n", encoding="utf-8")
    return f"multiagent 스캐폴드 설치 (init.py 위임, 보존 조각 {len(saved)}개 재부착)"


def main() -> None:
    # Windows cp949 등 UTF-8이 아닌 콘솔에서 조각 설명·안내문의 EM DASH(—) 출력이
    # UnicodeEncodeError로 죽는 것을 막는다. argparse의 --help/오류 출력도 같은 스트림을
    # 쓰므로 파서 생성 전에 재설정. backslashreplace = 무엇이 깨졌는지 숨기지 않고 노출.
    for stream in (sys.stdout, sys.stderr):
        if hasattr(stream, "reconfigure"):
            stream.reconfigure(encoding="utf-8", errors="backslashreplace")

    ap = argparse.ArgumentParser(description="CLAUDE.md 구성 백화점 (결정적 조각 설치기)")
    ap.add_argument("--list", action="store_true", help="카탈로그 출력")
    ap.add_argument("--target", help="설치 대상 폴더")
    ap.add_argument("--pick", help="설치할 품목(쉼표 구분, 예: karpathy,agent-loop)")
    ap.add_argument("--yes", action="store_true", help="확인 프롬프트 생략")
    ap.add_argument("--dry-run", action="store_true", help="실제 쓰지 않고 미리보기")
    ap.add_argument("--lint", action="store_true", help="카탈로그 조각 입점 규격 검사(exit 0=통과 1=위반)")
    args = ap.parse_args()

    # --lint는 load_catalog()보다 먼저 — load_catalog는 깨진 meta.json에서 그대로 죽으므로
    # 진단 도구가 그 앞에서 조각별로 격리 검사해야 트레이스백 없이 문제를 보고할 수 있다.
    if args.lint:
        problems = lint_catalog()
        if problems:
            print("[lint 실패] 다음 조각이 입점 규격을 벗어났습니다:")
            for msg in problems:
                print(f"  · {msg}")
            sys.exit(1)
        n = sum(1 for p in FRAGMENTS_DIR.glob("*/meta.json") if not p.parent.name.startswith("_"))
        print(f"[lint] 전 품목({n}개) 규격 통과")
        return

    catalog = load_catalog()
    if not catalog:
        sys.exit(f"[error] fragments가 없습니다: {FRAGMENTS_DIR}")

    if args.list or not (args.target and args.pick):
        print_catalog(catalog)
        return

    picks = [p.strip() for p in args.pick.split(",") if p.strip()]
    picks = list(dict.fromkeys(picks))  # 중복 pick 제거(순서 보존) — 같은 품목 2회가 배타 거부되지 않게
    unknown = [p for p in picks if p not in catalog]
    if unknown:
        print(f"[error] 없는 품목: {', '.join(unknown)}")
        sys.exit(2)
    unavailable = [p for p in picks if not catalog[p]["available"]]
    if unavailable:
        for p in unavailable:
            print(f"[안내] {catalog[p]['label']}: {catalog[p]['note']}")
        sys.exit(2)

    target = Path(args.target).expanduser().resolve()
    if target == SCRIPT_DIR or SCRIPT_DIR in target.parents or target in SCRIPT_DIR.parents:
        sys.exit(f"[error] installer 트리 안에는 설치할 수 없습니다: {target}")

    installed = installed_names(target)
    if multiagent_installed(target):
        installed |= {"multiagent"}
    problems = check_exclusions(picks, installed, catalog)
    if problems:
        print("[배타 위반] 설치를 거부합니다 — 대상 파일은 변경되지 않았습니다:")
        for msg in problems:
            print(f"  · {msg}")
        sys.exit(2)

    if "karpathy" in picks and ("multiagent" in picks or "multiagent" in installed):
        print("  [안내] 멀티에이전트 템플릿에는 카파시 4원칙이 이미 내장 — karpathy 설치를 생략합니다.")
        picks = [p for p in picks if p != "karpathy"]

    print(f"  target : {target}")
    print(f"  담은 품목: {', '.join(catalog[p]['label'] for p in picks)}")
    if not args.yes and not args.dry_run:
        if input("\n진행할까요? [y/N]: ").strip().lower() not in ("y", "yes"):
            sys.exit("취소됨")

    prefix = "(dry) " if args.dry_run else ""
    ordered = sorted(picks, key=lambda p: 0 if catalog[p].get("scaffold") else 1)
    for p in ordered:
        if catalog[p].get("scaffold"):
            print(f"  {prefix}{install_multiagent(target, dry=args.dry_run)}")
            continue
        skip_marker = catalog[p].get("skip_if_contains")
        if skip_marker:
            instr = target / INSTRUCTION_FILE
            if instr.is_file() and skip_marker in instr.read_text(encoding="utf-8"):
                print(f"  [안내] {catalog[p].get('skip_note', catalog[p]['label'] + ' 생략')}")
                continue
        print(f"  {prefix}{install_fragment(target, p, dry=args.dry_run)}")
    print("\n  완료.")


if __name__ == "__main__":
    main()
