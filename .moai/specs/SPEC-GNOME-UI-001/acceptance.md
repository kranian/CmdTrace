---
spec_id: SPEC-GNOME-UI-001
title: CmdTrace GTK 4 네이티브 버전 구현
status: Implemented
priority: High
assigned: workflow-spec
created: 2025-01-17
updated: 2026-01-17
lifecycle: spec-first
version: 1.1.0
---

# SPEC-GNOME-UI-001: 인수 기준

## 개요

본 문서는 CmdTrace GTK 4 네이티브 버전의 인수 기준(Acceptance Criteria)을 정의한다. 모든 기능은 Given-When-Then 형식의 시나리오로 검증된다.

---

## 1단계: Swift Core 포팅 인수 기준

### AC-1.1: Session 데이터 모델

**Given** Python 모델 모듈이 로드되었을 때
**When** Session 객체가 생성되면
**Then** 다음 필드가 올바르게 매핑되어야 한다:

| Swift 필드 | Python 필드 | 타입 |
|-----------|-------------|------|
| `id: String` | `id: str` | `str` |
| `title: String` | `title: str` | `str` |
| `project: String` | `project: str` | `str` |
| `messageCount: Int` | `message_count: int` | `int` |
| `lastActivity: Date` | `last_activity: datetime` | `datetime` |
| `tags: [String]` | `tags: List[str]` | `List[str]` |

**Given** Session 객체가 custom_name이 없을 때
**When** display_title 프로퍼티에 접근하면
**Then** preview의 첫 50자를 반환해야 한다

**Given** Session 객체가 custom_name이 있을 때
**When** display_title 프로퍼티에 접근하면
**Then** custom_name을 반환해야 한다

### AC-1.2: Message 데이터 모델

**Given** Message 객체가 생성될 때
**When** role이 "user"로 지정되면
**Then** MessageRole.USER 상수와 일치해야 한다

**Given** Message 객체가 생성될 때
**When** role이 "assistant"로 지정되면
**Then** MessageRole.ASSISTANT 상수와 일치해야 한다

**Given** Message 객체에 model_id가 "claude-opus-4-20250514"일 때
**When** model_display_name 프로퍼티에 접근하면
**Then** "Opus"를 반환해야 한다

**Given** Message 객체에 agent_id가 "sisyphus-build"일 때
**When** agent_display_name 프로퍼티에 접근하면
**Then** "Sisyphus"를 반환해야 한다

### AC-1.3: JSONL 파싱

**Given** 유효한 JSONL 세션 파일이 있을 때
**When** parse_session_file 함수가 호출되면
**Then** Session 객체를 반환해야 하며:
- sessionId 필드가 id에 매핑되어야 한다
- 첫 번째 user 메시지의 content가 preview에 포함되어야 한다
- 모든 타임스탬프가 datetime 객체로 변환되어야 한다
- message_count가 정확히 집계되어야 한다

**Given** 손상된 JSONL 파일이 있을 때 (잘못된 JSON)
**When** parse_session_file 함수가 호출되면
**Then** None을 반환하고 경고를 로깅해야 한다

**Given** 빈 JSONL 파일이 있을 때
**When** parse_session_file 함수가 호출되면
**Then** message_count가 0인 Session 객체를 반환해야 한다

### AC-1.4: SessionService

**Given** ~/.claude/projects 디렉토리가 존재할 때
**When** load_sessions(AgentType.CLAUDE)가 호출되면
**Then** 다음을 수행해야 한다:
- 모든 프로젝트 하위 디렉토리를 스캔한다
- 각 프로젝트에서 *.jsonl 파일을 찾는다
- agent-*.jsonl 파일을 제외한다
- lastActivity 기준 내림차순 정렬한다
- message_count가 0인 세션을 필터링한다

**Given** SessionService가 초기화될 때
**When** claude_base_path가 설정되지 않으면
**Then** 기본 경로 ~/.claude/projects를 사용해야 한다

### AC-1.5: 메시지 로딩

**Given** 유효한 Session 객체가 있을 때
**When** load_messages(session, AgentType.CLAUDE)가 호출되면
**Then** 다음을 반환해야 한다:
- Message 객체 리스트
- 각 메시지는 user 또는 assistant role을 가져야 한다
- tool_use 타입의 메시지는 is_tool_use가 True여야 한다
- 타임스탬프순으로 정렬되어야 한다

---

## 2단계: GTK UI 기본 구현 인수 기준

### AC-2.1: 메인 윈도우

**Given** 애플리케이션이 시작될 때
**When** Gtk.Application이 활성화되면
**Then** 다음을 표시해야 한다:
- 1200x800 크기의 윈도우
- "CmdTrace" 제목
- 좌측 사이드바 (최소 너비 300px)
- 우측 상세 뷰 (나머지 공간)

**Given** 윈도우가 표시되었을 때
**When** 사용자가 닫기 버튼을 누르면
**Then** 애플리케이션이 정상 종료되어야 한다

### AC-2.2: 세션 리스트

**Given** 세션 리스트 위젯이 로드되었을 때
**When** 세션이 100개 로드되면
**Then** 다음을 표시해야 한다:
- 세션별 행 (SessionRow)
- 각 행에 제목, 미리보기, 프로젝트, 시간 정보
- 메시지 수 뱃지
- 스크롤 가능한 리스트 (Gtk.ListView)

**Given** 세션 리스트가 표시되었을 때
**When** 사용자가 세션을 클릭하면
**Then** "session-selected" 시그널을 발생시켜야 한다

**Given** 세션 리스트가 로딩 중일 때
**When** 세션 데이터가 아직 준비되지 않았으면
**Then** 로딩 스피너를 표시해야 한다

**Given** 세션 리스트가 비어있을 때
**When** 표시할 세션이 없으면
**Then** "No sessions found" 메시지를 표시해야 한다

### AC-2.3: 검색 바

**Given** 검색 바 위젯이 표시되었을 때
**When** 사용자가 검색어를 입력하면
**Then** "search-changed" 시그널을 발생시켜야 한다

**Given** 검색어가 "tag:backend"일 때
**When** 검색이 실행되면
**Then** "backend" 태그가 있는 세션만 필터링해야 한다

**Given** 검색어가 "content:JWT"일 때
**When** 검색이 실행되면
**Then** preview에 "JWT"가 포함된 세션만 필터링해야 한다

**Given** 검색어가 "project:api-server"일 때
**When** 검색이 실행되면
**Then** 프로젝트가 "api-server"인 세션만 필터링해야 한다

**Given** 검색어가 지워질 때
**When** 지우기 버튼이 클릭되면
**Then** 모든 세션을 다시 표시해야 한다

### AC-2.4: Core-UI 연동

**Given** 애플리케이션이 시작될 때
**When** load_sessions()가 완료되면
**Then** 세션 리스트를 업데이트해야 한다

**Given** 세션이 선택되었을 때
**When** "session-selected" 시그널이 발생하면
**Then** 상세 뷰에 해당 세션을 로드해야 한다

**Given** 세션 로딩 중 에러가 발생할 때
**When** IOError 또는 JSONDecodeError가 발생하면
**Then** 에러 메시지를 표시하고 다른 세션을 계속 로드해야 한다

---

## 3단계: 고급 기능 인수 기준

### AC-3.1: 세션 상세 뷰

**Given** 세션이 선택되었을 때
**When** 상세 뷰가 로드되면
**Then** 다음을 표시해야 한다:
- 세션 헤더 (제목, 프로젝트, 태그)
- 메시지 리스트 (시간순)
- 사용자 메시지 (왼쪽 정렬)
- 어시스턴트 메시지 (오른쪽 정렬)
- 툴 사용 표시

**Given** 메시지에 코드가 포함되어 있을 때
**When** 메시지가 표시되면
**Then** 코드 블록을 구문 강조하여 표시해야 한다

**Given** 대용량 세션 (메시지 100개 이상)이 로드될 때
**When** 상세 뷰가 스크롤되면
**Then** 부드러운 스크롤 성능을 유지해야 한다

### AC-3.2: 통계 대시보드

**Given** 통계 탭이 선택되었을 때
**When** 대시보드가 로드되면
**Then** 다음을 표시해야 한다:
- 전체 세션 수 카드
- 전체 메시지 수 카드
- 프로젝트 수 카드
- 태그 수 카드

**Given** 활동 차트가 표시될 때
**When** 30일 데이터가 있으면
**Then** matplotlib 바 차트를 그려야 한다:
- X축: 날짜 (7일 간격)
- Y축: 세션 수
- 그라데이션 색상

**Given** 프로젝트 분포 데이터가 있을 때
**When** 차트가 렌더링되면
**Then** 가로 바 차트를 그려야 한다:
- 상위 10개 프로젝트
- 세션 수 레이블

**Given** 태그 사용 데이터가 있을 때
**When** 차트가 렌더링되면
**Then** 태그별 사용 빈도를 표시해야 한다:
- 색상-coded 태그
- 사용 수 레이블

### AC-3.3: 태그 브라우저

**Given** 태그 브라우저가 표시될 때
**When** 태그가 존재하면
**Then** 다음을 표시해야 한다:
- 중첩 태그 트리 (folder/tag 형식)
- 각 태그별 세션 수
- 태그 색상 표시

**Given** 태그가 클릭될 때
**When** "backend/api" 태그가 선택되면
**Then** 해당 태그가 있는 세션만 필터링해야 한다

**Given** 태그에 컨텍스트 메뉴가 열릴 때
**When** "Change Color"가 선택되면
**Then** 색상 선택 다이얼로그를 표시해야 한다

### AC-3.4: GNOME 통합

**Given** .desktop 파일이 설치되었을 때
**When** 애플리케이션 메뉴에서 CmdTrace가 실행되면
**Then** 애플리케이션이 시작되어야 한다

**Given** D-Bus 서비스가 활성화되었을 때
**When** 세션 재개 요청이 오면
**Then** 터미널에서 해당 세션을 재개해야 한다

---

## 경계 케이스 (Edge Cases)

### EC-1: 대용량 데이터셋

**Given** 세션이 1000개 이상 있을 때
**When** 애플리케이션이 시작되면
**Then** 다음을 보장해야 한다:
- 초기 로딩 시간이 5초 이내여야 한다
- 메모리 사용량이 500MB 이하여야 한다
- UI 응답성이 유지되어야 한다

**Given** 세션이 10000개 이상 있을 때
**When** 검색이 실행되면
**Then** 검색 결과가 2초 이내에 표시되어야 한다

### EC-2: 손상된 데이터

**Given** JSONL 파일에 유효하지 않은 JSON이 포함되어 있을 때
**When** 파싱이 실행되면
**Then** 다음을 수행해야 한다:
- 해당 라인을 건너뛴다
- 로그에 경고를 기록한다
- 유효한 세션은 계속 처리한다

**Given** 세션 메타데이터 파일이 누락되었을 때
**When** 세션이 로드되면
**Then** 기본값을 사용해야 한다:
- 빈 문자열 제목
- 빈 리스트 태그
- 현재 시간 타임스탬프

### EC-3: 특수 문자

**Given** 세션 제목에 이모지가 포함되어 있을 때
**When** 제목이 표시되면
**Then** 이모지가 올바르게 렌더링되어야 한다

**Given** 메시지 내용에 유니코드 문자가 포함되어 있을 때
**When** 메시지가 표시되면
**Then** UTF-8 인코딩으로 올바르게 표시되어야 한다

**Given** 태그 이름에 슬래시(/)가 포함되어 있을 때
**When** 태그가 파싱되면
**Then** 중첩 태그로 처리되어야 한다

---

## 성능 기준 (Quality Gates)

### PG-1: 로딩 성능
- **기준**: 애플리케이션 시작 시간 < 3초
- **측정**: `time cmdtrace-gtk` 실행
- **검증**: 3회 실행 평균

### PG-2: 메모리 사용량
- **기준**: 유휴 상태 메모리 < 100MB
- **측정**: `/proc/[pid]/status`의 VmRSS
- **검증**: 세션 100개 로드 후

### PG-3: 검색 성능
- **기준**: 1000개 세션 검색 < 1초
- **측정**: 검색 입력 후 결과 표시 시간
- **검증**: 10회 검색 평균

### PG-4: UI 응답성
- **기준**: 클릭 후 응답 < 100ms
- **측정**: GTK 이벤트 루프 지연
- **검증**: 50회 클릭 평균

---

## 품질 기준 (Quality Gates)

### QG-1: 코드 커버리지
- **기준**: 유닛 테스트 커버리지 ≥ 80%
- **도구**: pytest-cov
- **검증**: `pytest --cov=src/cmdtrace_gtk`

### QG-2: 타입 검사
- **기준**: mypy strict 모드 통과
- **도구**: mypy
- **검증**: `mypy src/ --strict`

### QG-3: 린팅
- **기준**: ruff 경고 0개
- **도구**: ruff
- **검증**: `ruff check src/`

### QG-4: 포맷팅
- **기준**: black 포맷 준수
- **도구**: black
- **검증**: `black --check src/`

---

## 검증 방법

### 자동화된 테스트
```bash
# 유닛 테스트
pytest tests/ -v

# 커버리지
pytest --cov=src/cmdtrace_gtk --cov-report=html

# 타입 검사
mypy src/ --strict

# 린팅
ruff check src/
```

### 수동 테스트 시나리오
1. **샘플 데이터 준비**: `~/.claude/projects/`에 JSONL 파일 배치
2. **애플리케이션 실행**: `python -m cmdtrace_gtk`
3. **기능 검증**: 각 AC 시나리오 수행
4. **결과 기록**: 통과/실패 여부 문서화

---

## Definition of Done

각 단계가 완료로 간주되기 위해서는:

1. **모든 인수 기준 충족**: 해당 단계의 모든 AC 통과
2. **테스트 커버리지**: 관련 코드 ≥ 80% 커버리지
3. **성능 기준**: 모든 PG 기준 충족
4. **품질 기준**: 모든 QG 기준 충족
5. **코드 리뷰**: 팀 리뷰 완료 (팀 모드인 경우)
6. **문서화**: README.md와 사용자 가이드 작성
