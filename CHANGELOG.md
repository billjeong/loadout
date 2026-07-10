# Changelog

## [Unreleased]
### Added
- `--flavor claude|codex|agents` 플래그: 설치 대상 지침 파일을 매핑(claude=CLAUDE.md, codex·agents=AGENTS.md). 조각은 벤더중립 순수 마크다운이라 본문 변경 없이 다른 하네스에 설치 가능. 교차-flavor 배타 판정(`installed_names_all_flavors` 합집합 스캔)으로 서로 다른 flavor 파일에 이중 설치된 같은 코너도 거부. `install_multiagent`의 하드코딩 `--flavor claude`도 선택값으로 전달. guard 훅(`.claude/settings.json`)은 flavor 무관 요소라 불변.
- meta.json 선택적 `flavors` 필드: 특정 하네스 전용 조각의 설치 flavor 제한(예: fable5-solo는 Claude 특정 문구라 `["claude"]`). 미지정 시 전 flavor 허용.

## [0.2.0] - 2026-07-05
### Added
- knot 조각 입점: 자동층 블록($KNOT_VAULT 게이트). 기존 `--with-knot` 관리블록 감지 시 생략(meta `skip_if_contains`).
- 요금가드(guard) 조각 입점: fragment + `.claude/settings.json` `hooks.Stop` 훅 멱등 병합(meta `claude_settings_hook` — 마커 "coach --hook" dedup, 사용자 훅 보존, dry-run 미기록). 전 품목 구매 가능(6품목).

## [0.1.0] - 2026-07-05
### Added
- configure-store 스킬: CLAUDE.md 구성 백화점 — 조합형 구성 카탈로그(카파시 4원칙 / Fable5 단독 / 멀티에이전트(위임) / 에이전트 루프 + 입점 예정: knot·요금가드).
- 결정적 설치기 store.py: 마커 멱등 append, 코너 기반 배타(설치 시점 거부), 딸린 파일 복사, multi-agent-starter init.py 위임.
- 입점 양식(fragments/_TEMPLATE) — 새 구성 추가 = 조각 폴더 하나.
