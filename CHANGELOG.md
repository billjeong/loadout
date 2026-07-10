# Changelog

## [Unreleased]
### Added
- AICube 포크 전용 조각 4종 입점(6→10품목): **advisor-worker**(실행 구조 — Opus 4.8 Advisor + Sonnet 5 Worker 분업, Fable5 단독·멀티에이전트와 배타), **nordic-monolith**(디자인 규율 신설 — B&W Nordic Monolith 엔터프라이즈 디자인 준수), **krgrant-doc**(문서 규율 신설 — 한국 지원사업 개조식 문체·출처 표기), **aicube-stack**(스택 규약 신설 — React 19+TS+Vite 6+Tailwind 4+Capacitor 고정). 신설 코너 3종은 기존 코너와 직교라 자유 조합.

## [0.2.0] - 2026-07-05
### Added
- knot 조각 입점: 자동층 블록($KNOT_VAULT 게이트). 기존 `--with-knot` 관리블록 감지 시 생략(meta `skip_if_contains`).
- 요금가드(guard) 조각 입점: fragment + `.claude/settings.json` `hooks.Stop` 훅 멱등 병합(meta `claude_settings_hook` — 마커 "coach --hook" dedup, 사용자 훅 보존, dry-run 미기록). 전 품목 구매 가능(6품목).

## [0.1.0] - 2026-07-05
### Added
- configure-store 스킬: CLAUDE.md 구성 백화점 — 조합형 구성 카탈로그(카파시 4원칙 / Fable5 단독 / 멀티에이전트(위임) / 에이전트 루프 + 입점 예정: knot·요금가드).
- 결정적 설치기 store.py: 마커 멱등 append, 코너 기반 배타(설치 시점 거부), 딸린 파일 복사, multi-agent-starter init.py 위임.
- 입점 양식(fragments/_TEMPLATE) — 새 구성 추가 = 조각 폴더 하나.
