#!/usr/bin/env python3
"""configure-store 결정적 테스트 — 외부 호출 없음."""
from __future__ import annotations

import json
import subprocess
import sys
import tempfile
from pathlib import Path

REPO = Path(__file__).resolve().parents[1]
STORE_GEN = REPO / "plugins" / "loadout" / "skills" / "configure-store" / "generator"
STORE = STORE_GEN / "store.py"
FRAGMENTS = STORE_GEN / "fragments"
KARPATHY_START, KARPATHY_END = "<!-- store:karpathy:start -->", "<!-- store:karpathy:end -->"


def run(args: list[str]) -> subprocess.CompletedProcess:
    return subprocess.run(args, capture_output=True, text=True, encoding="utf-8")


FAKE_INIT = '''#!/usr/bin/env python3
import argparse, pathlib
ap = argparse.ArgumentParser()
ap.add_argument("--flavor"); ap.add_argument("--target")
ap.add_argument("--yes", action="store_true"); ap.add_argument("--no-validate", action="store_true")
a = ap.parse_args()
t = pathlib.Path(a.target); (t / "_shared").mkdir(parents=True, exist_ok=True)
(t / "_shared" / "orchestrator-rules.md").write_text("stub", encoding="utf-8")
(t / "CLAUDE.md").write_text("# MultiAgent stub CLAUDE.md\\n", encoding="utf-8")
'''


FAKE_INIT_FAIL = '''#!/usr/bin/env python3
import argparse, pathlib, sys
ap = argparse.ArgumentParser()
ap.add_argument("--flavor"); ap.add_argument("--target")
ap.add_argument("--yes", action="store_true"); ap.add_argument("--no-validate", action="store_true")
a = ap.parse_args()
t = pathlib.Path(a.target); t.mkdir(parents=True, exist_ok=True)
(t / "CLAUDE.md").write_text("# half-written\\n", encoding="utf-8")
sys.exit(3)
'''


def run_env(args: list[str], env_extra: dict) -> subprocess.CompletedProcess:
    import os
    env = dict(os.environ); env.update(env_extra)
    return subprocess.run(args, capture_output=True, text=True, encoding="utf-8", env=env)


def catalog_checks() -> int:
    fails = 0
    metas = {p.parent.name: json.loads(p.read_text(encoding="utf-8"))
             for p in FRAGMENTS.glob("*/meta.json") if not p.parent.name.startswith("_")}
    expected = {"karpathy", "fable5-solo", "multiagent", "agent-loop", "knot", "guard",
                "advisor-worker", "nordic-monolith", "krgrant-doc", "aicube-stack"}
    ok = set(metas) == expected
    print(f"  {'PASS' if ok else 'FAIL'} 카탈로그 10품목"); fails += 0 if ok else 1
    avail = {n for n, m in metas.items() if m.get("available")}
    ok = avail == expected
    print(f"  {'PASS' if ok else 'FAIL'} available 10품목(전 품목 구매 가능)"); fails += 0 if ok else 1
    corners = {m["corner"] for m in metas.values()}
    ok = {"행동 규율", "실행 구조", "자율성", "디자인 규율", "문서 규율", "스택 규약"} <= corners
    print(f"  {'PASS' if ok else 'FAIL'} 코너 6종 존재"); fails += 0 if ok else 1
    r = run([sys.executable, str(STORE), "--list"])
    ok = r.returncode == 0 and "카파시" in r.stdout and "코너" in r.stdout
    print(f"  {'PASS' if ok else 'FAIL'} --list 출력"); fails += 0 if ok else 1
    return fails


def karpathy_fragment_checks() -> int:
    fails = 0
    p = FRAGMENTS / "karpathy" / "fragment.md"
    if not p.is_file():
        print("  FAIL karpathy fragment 존재"); return 1
    frag = p.read_text(encoding="utf-8")
    ok = all(h in frag for h in ("### 1. Think Before Coding", "### 2. Simplicity First",
                                 "### 3. Surgical Changes", "### 4. Goal-Driven Execution"))
    print(f"  {'PASS' if ok else 'FAIL'} 4원칙 헤더 4종"); fails += 0 if ok else 1
    ok = "[멀티에이전트도 설치된 경우]" in frag and "[Fable5 단독도 설치된 경우]" in frag
    print(f"  {'PASS' if ok else 'FAIL'} 조건부 문단 2종"); fails += 0 if ok else 1
    ok = "andrej-karpathy-skills" in frag
    print(f"  {'PASS' if ok else 'FAIL'} 출처 표기"); fails += 0 if ok else 1
    return fails


def fragment_content_checks() -> int:
    fails = 0
    f5 = (FRAGMENTS / "fable5-solo" / "fragment.md").read_text(encoding="utf-8")
    ok = "다른 모델" in f5 and "호출하지 않는다" in f5
    print(f"  {'PASS' if ok else 'FAIL'} fable5-solo 단독 실행 명시"); fails += 0 if ok else 1
    loop = (FRAGMENTS / "agent-loop" / "fragment.md").read_text(encoding="utf-8")
    ok = all(k in loop for k in ("완료조건", "이터레이션 캡", "[멀티에이전트도 설치된 경우]", "[요금가드도 설치된 경우]"))
    print(f"  {'PASS' if ok else 'FAIL'} agent-loop 핵심 규율+조건부 2종"); fails += 0 if ok else 1
    ok = all((FRAGMENTS / "agent-loop" / "files" / "prep" / n).is_file()
             for n in ("goal-prompt.template.md", "채점표.template.md"))
    print(f"  {'PASS' if ok else 'FAIL'} agent-loop 딸린 파일 2장"); fails += 0 if ok else 1
    ok = all((FRAGMENTS / "_TEMPLATE" / n).is_file() for n in ("meta.json", "fragment.md", "README.md"))
    print(f"  {'PASS' if ok else 'FAIL'} 입점 양식 _TEMPLATE"); fails += 0 if ok else 1
    return fails


def install_checks() -> int:
    fails = 0
    with tempfile.TemporaryDirectory() as d:
        tgt = Path(d) / "t1"
        r = run([sys.executable, str(STORE), "--target", str(tgt), "--pick", "karpathy", "--yes"])
        text = (tgt / "CLAUDE.md").read_text(encoding="utf-8") if (tgt / "CLAUDE.md").is_file() else ""
        ok = r.returncode == 0 and KARPATHY_START in text and KARPATHY_END in text
        print(f"  {'PASS' if ok else 'FAIL'} 단일 조각 설치(마커)"); fails += 0 if ok else 1
        run([sys.executable, str(STORE), "--target", str(tgt), "--pick", "karpathy", "--yes"])
        text2 = (tgt / "CLAUDE.md").read_text(encoding="utf-8")
        ok = text2.count(KARPATHY_START) == 1
        print(f"  {'PASS' if ok else 'FAIL'} 멱등(재설치=교체 1회)"); fails += 0 if ok else 1
        run([sys.executable, str(STORE), "--target", str(tgt), "--pick", "agent-loop", "--yes"])
        ok = (tgt / "prep" / "goal-prompt.template.md").is_file() and (tgt / "prep" / "채점표.template.md").is_file()
        print(f"  {'PASS' if ok else 'FAIL'} 딸린 파일 prep/ 복사"); fails += 0 if ok else 1
        before = (tgt / "CLAUDE.md").read_text(encoding="utf-8")
        r = run([sys.executable, str(STORE), "--target", str(tgt), "--pick", "no-such-item", "--yes"])
        ok = r.returncode == 2 and (tgt / "CLAUDE.md").read_text(encoding="utf-8") == before
        print(f"  {'PASS' if ok else 'FAIL'} 없는 품목 거부(exit 2)+무변경"); fails += 0 if ok else 1
    return fails


def exclusion_checks() -> int:
    fails = 0
    with tempfile.TemporaryDirectory() as d:
        tgt = Path(d) / "t2"
        r = run([sys.executable, str(STORE), "--target", str(tgt),
                 "--pick", "fable5-solo,multiagent", "--yes"])
        ok = r.returncode == 2 and not (tgt / "CLAUDE.md").is_file()
        print(f"  {'PASS' if ok else 'FAIL'} 픽 내 배타(동시) 거부+무변경"); fails += 0 if ok else 1
        run([sys.executable, str(STORE), "--target", str(tgt), "--pick", "fable5-solo", "--yes"])
        before = (tgt / "CLAUDE.md").read_text(encoding="utf-8")
        r = run([sys.executable, str(STORE), "--target", str(tgt), "--pick", "multiagent", "--yes"])
        after = (tgt / "CLAUDE.md").read_text(encoding="utf-8")
        ok = r.returncode == 2 and before == after
        print(f"  {'PASS' if ok else 'FAIL'} 기설치 배타(추가) 거부+무변경"); fails += 0 if ok else 1
        r = run([sys.executable, str(STORE), "--target", str(tgt), "--pick", "fable5-solo", "--yes"])
        ok = r.returncode == 0
        print(f"  {'PASS' if ok else 'FAIL'} 동일 품목 재설치는 허용(멱등)"); fails += 0 if ok else 1
    return fails


def resub_escape_checks() -> int:
    """재설치(교체 경로)에서 조각 본문의 backslash escape(\\g, \\\\)가 byte-exact로 보존되는지."""
    fails = 0
    import importlib.util
    spec = importlib.util.spec_from_file_location("store", STORE)
    store = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(store)
    with tempfile.TemporaryDirectory() as d:
        frag_root = Path(d) / "fragments"
        (frag_root / "esc").mkdir(parents=True)
        body = "## esc\n\n정규식 예시: `\\g<0>` 와 백슬래시 \\\\ 두 개.\n"
        (frag_root / "esc" / "fragment.md").write_text(body, encoding="utf-8")
        (frag_root / "esc" / "meta.json").write_text('{"label": "esc", "corner": "t", "available": true}', encoding="utf-8")
        store.FRAGMENTS_DIR = frag_root
        tgt = Path(d) / "t"
        store.install_fragment(tgt, "esc", dry=False)   # append 경로
        store.install_fragment(tgt, "esc", dry=False)   # 교체 경로(위험 지점)
        text = (tgt / "CLAUDE.md").read_text(encoding="utf-8")
        ok = body.strip("\n") in text and text.count("<!-- store:esc:start -->") == 1
        print(f"  {'PASS' if ok else 'FAIL'} 교체 경로 backslash byte-exact"); fails += 0 if ok else 1
    return fails


def knot_checks() -> int:
    fails = 0
    with tempfile.TemporaryDirectory() as d:
        tgt = Path(d) / "k1"
        r = run([sys.executable, str(STORE), "--target", str(tgt), "--pick", "knot", "--yes"])
        text = (tgt / "CLAUDE.md").read_text(encoding="utf-8")
        ok = r.returncode == 0 and "<!-- store:knot:start -->" in text and "KNOT_VAULT" in text
        print(f"  {'PASS' if ok else 'FAIL'} knot 조각 설치"); fails += 0 if ok else 1
        tgt2 = Path(d) / "k2"; tgt2.mkdir(parents=True)
        (tgt2 / "CLAUDE.md").write_text("# x\n<!-- knot:start -->\nold\n<!-- knot:end -->\n", encoding="utf-8")
        r = run([sys.executable, str(STORE), "--target", str(tgt2), "--pick", "knot", "--yes"])
        text = (tgt2 / "CLAUDE.md").read_text(encoding="utf-8")
        ok = r.returncode == 0 and "<!-- store:knot:start -->" not in text and "생략" in r.stdout
        print(f"  {'PASS' if ok else 'FAIL'} 기존 --with-knot 블록 감지 시 생략"); fails += 0 if ok else 1
    return fails


def guard_checks() -> int:
    fails = 0
    with tempfile.TemporaryDirectory() as d:
        tgt = Path(d) / "g1"
        run([sys.executable, str(STORE), "--target", str(tgt), "--pick", "guard", "--yes"])
        s = tgt / ".claude" / "settings.json"
        data = json.loads(s.read_text(encoding="utf-8"))
        stops = data.get("hooks", {}).get("Stop", [])
        ok = sum("coach --hook" in json.dumps(e) for e in stops) == 1
        print(f"  {'PASS' if ok else 'FAIL'} guard Stop 훅 주입"); fails += 0 if ok else 1
        text = (tgt / "CLAUDE.md").read_text(encoding="utf-8")
        ok = "<!-- store:guard:start -->" in text
        print(f"  {'PASS' if ok else 'FAIL'} guard CLAUDE.md 조각"); fails += 0 if ok else 1
        run([sys.executable, str(STORE), "--target", str(tgt), "--pick", "guard", "--yes"])
        data = json.loads(s.read_text(encoding="utf-8"))
        ok = sum("coach --hook" in json.dumps(e) for e in data["hooks"]["Stop"]) == 1
        print(f"  {'PASS' if ok else 'FAIL'} 훅 멱등(재설치=1개)"); fails += 0 if ok else 1
        tgt2 = Path(d) / "g2"; (tgt2 / ".claude").mkdir(parents=True)
        (tgt2 / ".claude" / "settings.json").write_text(
            '{"hooks": {"Stop": [{"type": "command", "command": "echo user-own"}]}}', encoding="utf-8")
        run([sys.executable, str(STORE), "--target", str(tgt2), "--pick", "guard", "--yes"])
        data = json.loads((tgt2 / ".claude" / "settings.json").read_text(encoding="utf-8"))
        cmds = json.dumps(data["hooks"]["Stop"])
        ok = "user-own" in cmds and "coach --hook" in cmds
        print(f"  {'PASS' if ok else 'FAIL'} 사용자 기존 훅 보존"); fails += 0 if ok else 1
        tgt3 = Path(d) / "g3"
        run([sys.executable, str(STORE), "--target", str(tgt3), "--pick", "guard", "--yes", "--dry-run"])
        ok = not (tgt3 / ".claude" / "settings.json").is_file() and not (tgt3 / "CLAUDE.md").is_file()
        print(f"  {'PASS' if ok else 'FAIL'} dry-run 무변경"); fails += 0 if ok else 1
    return fails


def multiagent_checks() -> int:
    fails = 0
    with tempfile.TemporaryDirectory() as d:
        fake = Path(d) / "fake_init.py"; fake.write_text(FAKE_INIT, encoding="utf-8")
        env = {"LOADOUT_MULTIAGENT_INIT": str(fake)}
        tgt = Path(d) / "t3"
        r = run_env([sys.executable, str(STORE), "--target", str(tgt),
                     "--pick", "multiagent,agent-loop", "--yes"], env)
        text = (tgt / "CLAUDE.md").read_text(encoding="utf-8")
        ok = (r.returncode == 0 and "MultiAgent stub" in text
              and "<!-- store:agent-loop:start -->" in text
              and (tgt / "_shared" / "orchestrator-rules.md").is_file())
        print(f"  {'PASS' if ok else 'FAIL'} 멀티 위임 + 조각 공존"); fails += 0 if ok else 1
        # 나중 멀티 추가 시 기존 조각 보존
        tgt2 = Path(d) / "t4"
        run_env([sys.executable, str(STORE), "--target", str(tgt2), "--pick", "agent-loop", "--yes"], env)
        run_env([sys.executable, str(STORE), "--target", str(tgt2), "--pick", "multiagent", "--yes"], env)
        text = (tgt2 / "CLAUDE.md").read_text(encoding="utf-8")
        ok = "MultiAgent stub" in text and text.count("<!-- store:agent-loop:start -->") == 1
        print(f"  {'PASS' if ok else 'FAIL'} 나중 멀티 추가 시 기존 조각 보존"); fails += 0 if ok else 1
        # karpathy×멀티 = 생략 안내
        r = run_env([sys.executable, str(STORE), "--target", str(tgt2), "--pick", "karpathy", "--yes"], env)
        text = (tgt2 / "CLAUDE.md").read_text(encoding="utf-8")
        ok = r.returncode == 0 and "<!-- store:karpathy:start -->" not in text and "내장" in r.stdout
        print(f"  {'PASS' if ok else 'FAIL'} karpathy×멀티=생략 안내"); fails += 0 if ok else 1
        # 멀티 스캐폴드 위에 fable5-solo 추가 → 배타 거부(휴리스틱 감지)
        r = run_env([sys.executable, str(STORE), "--target", str(tgt2), "--pick", "fable5-solo", "--yes"], env)
        ok = r.returncode == 2
        print(f"  {'PASS' if ok else 'FAIL'} 멀티(휴리스틱)↔fable5 배타 거부"); fails += 0 if ok else 1
        # init.py 미발견 → 명확한 에러
        r = run_env([sys.executable, str(STORE), "--target", str(Path(d) / "t5"),
                     "--pick", "multiagent", "--yes"], {"LOADOUT_MULTIAGENT_INIT": str(Path(d) / "none.py")})
        ok = r.returncode != 0 and "multi-agent-starter" in (r.stdout + r.stderr)
        print(f"  {'PASS' if ok else 'FAIL'} init.py 미발견 시 안내 에러"); fails += 0 if ok else 1
    return fails


def multiagent_safety_checks() -> int:
    fails = 0
    with tempfile.TemporaryDirectory() as d:
        fake = Path(d) / "fake_init.py"; fake.write_text(FAKE_INIT, encoding="utf-8")
        fake_fail = Path(d) / "fake_init_fail.py"; fake_fail.write_text(FAKE_INIT_FAIL, encoding="utf-8")
        env = {"LOADOUT_MULTIAGENT_INIT": str(fake)}
        env_fail = {"LOADOUT_MULTIAGENT_INIT": str(fake_fail)}
        # 1. karpathy 선설치 → 나중 멀티 추가 시 karpathy 재부착 차단 + 안내
        t1 = Path(d) / "s1"
        run([sys.executable, str(STORE), "--target", str(t1), "--pick", "karpathy", "--yes"])
        r = run_env([sys.executable, str(STORE), "--target", str(t1), "--pick", "multiagent", "--yes"], env)
        text = (t1 / "CLAUDE.md").read_text(encoding="utf-8")
        ok = (r.returncode == 0 and text.count(KARPATHY_START) == 0
              and "재부착하지 않습니다" in r.stdout and "MultiAgent stub" in text)
        print(f"  {'PASS' if ok else 'FAIL'} karpathy 선설치→멀티 추가 시 재부착 차단+안내"); fails += 0 if ok else 1
        # 2. 손글씨 CLAUDE.md → [주의] 경고 + 백업에 원문 보존
        t2 = Path(d) / "s2"; t2.mkdir(parents=True)
        (t2 / "CLAUDE.md").write_text("# my rules\n", encoding="utf-8")
        r = run_env([sys.executable, str(STORE), "--target", str(t2), "--pick", "multiagent", "--yes"], env)
        bak = t2 / "CLAUDE.md.loadout-bak"
        ok = (r.returncode == 0 and "[주의]" in r.stdout
              and bak.is_file() and bak.read_text(encoding="utf-8") == "# my rules\n")
        print(f"  {'PASS' if ok else 'FAIL'} 비-store 본문 경고+백업 원문 보존"); fails += 0 if ok else 1
        # 3. init.py 실패(rc≠0) → 백업 경로 안내 + 회수 조각이 백업에 살아있음
        t3 = Path(d) / "s3"
        run([sys.executable, str(STORE), "--target", str(t3), "--pick", "agent-loop", "--yes"])
        r = run_env([sys.executable, str(STORE), "--target", str(t3), "--pick", "multiagent", "--yes"], env_fail)
        bak = t3 / "CLAUDE.md.loadout-bak"
        ok = (r.returncode != 0 and "loadout-bak" in (r.stdout + r.stderr)
              and bak.is_file() and "<!-- store:agent-loop:start -->" in bak.read_text(encoding="utf-8"))
        print(f"  {'PASS' if ok else 'FAIL'} init.py 실패 시 백업 안내+조각 보존"); fails += 0 if ok else 1
        # 4. dry-run은 백업 파일을 만들지 않음
        t4 = Path(d) / "s4"
        run([sys.executable, str(STORE), "--target", str(t4), "--pick", "agent-loop", "--yes"])
        r = run_env([sys.executable, str(STORE), "--target", str(t4),
                     "--pick", "multiagent", "--yes", "--dry-run"], env)
        ok = r.returncode == 0 and not (t4 / "CLAUDE.md.loadout-bak").is_file()
        print(f"  {'PASS' if ok else 'FAIL'} dry-run은 백업 미생성"); fails += 0 if ok else 1
    return fails


def encoding_checks() -> int:
    """cp949 등 비-UTF-8 콘솔에서 EM DASH(—) 출력 크래시 회귀 방지.
    PYTHONIOENCODING로 자식 stdio 인코딩을 강제해 플랫폼 무관하게 버그 조건을 재현한다."""
    fails = 0
    cp949 = {"PYTHONIOENCODING": "cp949"}
    with tempfile.TemporaryDirectory() as d:
        # 1. --list: EM DASH 포함 카탈로그를 cp949 stdio로 출력해도 크래시 없이 exit 0
        r = run_env([sys.executable, str(STORE), "--list"], cp949)
        ok = r.returncode == 0 and "Traceback" not in (r.stdout + r.stderr)
        print(f"  {'PASS' if ok else 'FAIL'} cp949 --list 크래시 없음(exit 0)"); fails += 0 if ok else 1
        # 2. 배타 위반: cp949에서도 계약된 exit 2 유지(트레이스백 exit 1 아님)
        tgt = Path(d) / "e1"
        r = run_env([sys.executable, str(STORE), "--target", str(tgt),
                     "--pick", "fable5-solo,multiagent", "--yes"], cp949)
        ok = r.returncode == 2 and "Traceback" not in (r.stdout + r.stderr)
        print(f"  {'PASS' if ok else 'FAIL'} cp949 배타 위반 exit 2 유지"); fails += 0 if ok else 1
        # 3. knot skip_note(— 포함) 경로도 cp949에서 크래시 없이 exit 0
        tgt2 = Path(d) / "e2"; tgt2.mkdir(parents=True)
        (tgt2 / "CLAUDE.md").write_text("# x\n<!-- knot:start -->\nold\n<!-- knot:end -->\n", encoding="utf-8")
        r = run_env([sys.executable, str(STORE), "--target", str(tgt2), "--pick", "knot", "--yes"], cp949)
        ok = r.returncode == 0 and "Traceback" not in (r.stdout + r.stderr) and "생략" in r.stdout
        print(f"  {'PASS' if ok else 'FAIL'} cp949 knot skip_note 크래시 없음"); fails += 0 if ok else 1
    return fails


def aicube_fragments_checks() -> int:
    """AICube 포크 조각 4종(advisor-worker·nordic-monolith·krgrant-doc·aicube-stack) 검증."""
    fails = 0
    # 조각별: meta corner + fragment.md 핵심 키워드 + 조건부 문단
    specs = {
        "advisor-worker": ("실행 구조", ["Advisor", "Worker", "Opus 4.8", "Sonnet 5", "핸드오프", "에스컬레이션"],
                           ["[에이전트 루프도 설치된 경우]", "[요금가드도 설치된 경우]"]),
        "nordic-monolith": ("디자인 규율", ["4px", "Pretendard", "4.5:1", "그라디언트", "3열"],
                            ["[AICube 표준 스택도 설치된 경우]", "[에이전트 루프도 설치된 경우]"]),
        "krgrant-doc": ("문서 규율", ["개조식", "~합니다체", "기관명", "발행일", "URL", "미확인"],
                       ["[knot 지식 vault도 설치된 경우]", "[에이전트 루프도 설치된 경우]"]),
        "aicube-stack": ("스택 규약", ["React 19", "TypeScript", "Vite 6", "Tailwind", "Capacitor"],
                        ["[Nordic Monolith 디자인도 설치된 경우]", "[어드바이저-워커 분업도 설치된 경우]"]),
    }
    for name, (corner, kws, conds) in specs.items():
        meta = json.loads((FRAGMENTS / name / "meta.json").read_text(encoding="utf-8"))
        frag = (FRAGMENTS / name / "fragment.md").read_text(encoding="utf-8")
        ok = (meta["corner"] == corner and frag.startswith("## ")
              and all(k in frag for k in kws) and all(c in frag for c in conds))
        print(f"  {'PASS' if ok else 'FAIL'} {name} 내용·코너·조건부"); fails += 0 if ok else 1
    with tempfile.TemporaryDirectory() as d:
        # 설치 스모크
        tgt = Path(d) / "a1"
        r = run([sys.executable, str(STORE), "--target", str(tgt), "--pick", "advisor-worker", "--yes"])
        ok = r.returncode == 0 and "<!-- store:advisor-worker:start -->" in (tgt / "CLAUDE.md").read_text(encoding="utf-8")
        print(f"  {'PASS' if ok else 'FAIL'} advisor-worker 설치"); fails += 0 if ok else 1
        # 신설 코너 3종 + 기존 코너 자유 조합
        tgt2 = Path(d) / "a2"
        r = run([sys.executable, str(STORE), "--target", str(tgt2),
                 "--pick", "nordic-monolith,krgrant-doc,aicube-stack,karpathy", "--yes"])
        text = (tgt2 / "CLAUDE.md").read_text(encoding="utf-8")
        ok = (r.returncode == 0 and all(f"<!-- store:{n}:start -->" in text
              for n in ("nordic-monolith", "krgrant-doc", "aicube-stack", "karpathy")))
        print(f"  {'PASS' if ok else 'FAIL'} 신설 코너 3종 자유 조합"); fails += 0 if ok else 1
        # advisor-worker ↔ fable5-solo 배타(실행 구조 코너 공유)
        r = run([sys.executable, str(STORE), "--target", str(Path(d) / "a3"),
                 "--pick", "advisor-worker,fable5-solo", "--yes"])
        ok = r.returncode == 2
        print(f"  {'PASS' if ok else 'FAIL'} advisor-worker↔fable5-solo 배타"); fails += 0 if ok else 1
        # advisor-worker ↔ multiagent 배타(실행 구조)
        r = run([sys.executable, str(STORE), "--target", str(Path(d) / "a4"),
                 "--pick", "advisor-worker,multiagent", "--yes"])
        ok = r.returncode == 2
        print(f"  {'PASS' if ok else 'FAIL'} advisor-worker↔멀티에이전트 배타"); fails += 0 if ok else 1
    return fails


def main() -> None:
    fails = catalog_checks()
    fails += karpathy_fragment_checks()
    fails += fragment_content_checks()
    fails += install_checks()
    fails += exclusion_checks()
    fails += resub_escape_checks()
    fails += knot_checks()
    fails += guard_checks()
    fails += multiagent_checks()
    fails += multiagent_safety_checks()
    fails += encoding_checks()
    fails += aicube_fragments_checks()
    print("전부 PASS" if fails == 0 else f"{fails}개 FAIL")
    sys.exit(1 if fails else 0)


if __name__ == "__main__":
    main()
