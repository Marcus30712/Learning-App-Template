# 공장의 틀 Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Learning-App-Template에 교육 주문을 받는 입구, 일하는 순서, 공개 전 자동 시험, 내용 검수표, 생산 기록을 더한다.

**Architecture:** 문서 4종(`AGENTS.md`, `docs/factory/` 2종, `LOG.md`)과 GitHub Actions 설정 2건. 앱 엔진(`src/`), 팩 형식, 본보기 팩은 건드리지 않는다.

**Tech Stack:** Markdown, GitHub Actions, 기존 `npm test` · `tools/check_pack.py` · `pytest`.

**Spec:** `docs/superpowers/specs/2027-01-01-factory-frame-design.md`

## Global Constraints

- 공장 문서는 쉬운 한국어, 짧은 문장. `AGENTS.md`는 한 화면 남짓(60줄 안팎).
- `src/`, `data/packs/`, `tests/fixtures/`, 팩 형식은 바꾸지 않는다.
- `CLAUDE.md`는 맨 위 안내 한 단락만 더하고 나머지는 그대로 둔다.
- 승인 지점은 두 곳: 승인 ①(과정 설계안), 승인 ②(체험 후 푸시).
- 버전 0.2.0 (`package.json`, `package-lock.json`).
- 실행 방식: 이 세션에서 직접(Native), 끝에 새 검토자 1회.

## Review Focus

- 자동 시험 설정의 YAML 오타 → GitHub에서 아예 돌지 않는다. 로컬에서 YAML로 읽히는지 확인하고, 첫 PR에서 실제로 도는지 본다.
- `pages.yml`에 넣은 시험이 깨질 때 공개가 막히는가 → 시험 단계가 빌드·업로드 단계보다 앞에 있는지 확인.
- 팩이 여러 개일 때 자료 점검이 모두 도는가 → 폴더를 돌며 점검하는 한 줄이 팩 0개·2개에서도 맞게 동작.
- 기존 면접 준비 흐름이 그대로인가 → `CLAUDE.md` 본문 diff가 맨 위 추가분뿐인지 확인.
- 문서끼리 서로 가리키는 경로가 실제로 있는가 → 링크 경로 점검.

---

### Task 1: 공장 문서 4종

**Files:**
- Create: `AGENTS.md`, `docs/factory/work-order-template.md`, `docs/factory/review-checklist.md`, `docs/factory/orders/README.md`, `LOG.md`
- Modify: `CLAUDE.md`(맨 위 안내), `README.md`·`README.en.md`(공장 안내 한 단락), `package.json`·`package-lock.json`(0.2.0)

- [ ] 설계서 4.1, 4.2, 4.4, 4.5의 항목을 빠짐없이 옮겨 쓴다.
- [ ] 문서 속 상대 경로가 모두 실제 파일을 가리키는지 스크립트로 확인한다.
- [ ] `git diff CLAUDE.md`가 맨 위 추가분뿐인지 확인한다.

### Task 2: 공개 전 자동 시험

**Files:**
- Create: `.github/workflows/tests.yml`
- Modify: `.github/workflows/pages.yml`

- [ ] `tests.yml`: `pull_request`와 `workflow_dispatch`에서 `npm ci` → `npm test` → 모든 팩 `check_pack.py` → `pip install -r requirements-dev.txt` → `playwright install --with-deps chromium` → `python3 -m pytest tests -q`.
- [ ] `pages.yml`: 빌드 단계 앞에 `npm test`와 모든 팩 자료 점검 단계를 넣는다.
- [ ] 두 파일이 YAML로 읽히는지, 시험 단계가 빌드보다 앞인지 확인한다.
- [ ] 팩 점검 한 줄을 로컬에서 그대로 돌려 본다.

### Task 3: 전체 확인과 검토

- [ ] `npm test`, 모든 팩 점검, `python3 -m pytest tests -q`, `python3 build.py`를 한 번 돌린다.
- [ ] 새 검토자가 설계서 대비 → 오류 순으로 검토한다.
- [ ] 커밋, 푸시(사용자 승인 완료), GitHub에서 새 시험이 도는지 확인한다.
