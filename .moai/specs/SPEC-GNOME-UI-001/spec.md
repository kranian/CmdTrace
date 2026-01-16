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

# HISTORY

| 버전 | 날짜 | 변경사항 | 작성자 |
|-------|------|----------|--------|
| 1.1.0 | 2026-01-17 | 구현 완료 및 버그 수정 (Double GLib.idle_add 문제 해결) | Alfred |
| 1.0.0 | 2025-01-17 | 초기 SPEC 작성 | Alfred |

---

# SPEC-GNOME-UI-001: CmdTrace GTK 4 네이티브 버전 구현

## 환경 (Environment)

### 타겟 플랫폼
- **운영체제**: Ubuntu 24.04+ (GNOME 데스크톱 환경)
- **GTK 버전**: GTK 4.14.5+
- **Libadwaita**: 1.5.0+ (GNOME HIG 준수)
- **Python**: 3.10+

### 기술 스택
- **언어**: Python 3.10+
- **UI 프레임워크**: GTK 4 + PyGObject
- **차트 라이브러리**: matplotlib
- **패키지 관리**: pyproject.toml

### 개발 환경
- **IDE**: VS Code (Python extension) 또는 GNOME Builder
- **테스트**: pytest
- **코드 품질**: ruff, black, mypy

---

## 가정 (Assumptions)

### 기술적 가정
1. **GTK 4 가용성**: Ubuntu 24.04 기본 저장소에 GTK 4.14.5+가 포함되어 있다고 가정
2. **Python 호환성**: Swift 구조체와 Python dataclass 간의 매핑이 가능하다고 가정
3. **JSONL 호환성**: Claude Code 세션 파일 형식이 변경되지 않는다고 가정

### 비즈니스 가정
1. **사용자 기반**: GNOME 데스크톱을 사용하는 Linux 개발자가 주요 타겟
2. **기능 패리티**: macOS 버전의 핵심 기능을 제공해야 한다고 가정

### 검증 방법
- GTK 4 버전 확인: `dpkg -l libgtk-4-1`
- Python 테스트: JSONL 파싱 유닛 테스트 작성
- 기능 목록 비교: macOS 버전과의 기능 매트릭스 작성

---

## 요구사항 (Requirements)

### 1. Swift Core 포팅 (Ubiquitous)

시스템은 Swift로 작성된 핵심 모델과 서비스 로직을 Python으로 포팅해야 한다.

**WHEN** Python 서비스 계층이 초기화될 때 **THEN** 시스템은 다음을 제공해야 한다:
- `service/models.py`: Session, Message 데이터 클래스
- `service/session_service.py`: SessionService 클래스
- `service/json_parser.py`: JSONL 파일 파싱 모듈
- `service/file_scanner.py`: 프로젝트 디렉토리 스캐너

**포팅 범위**:
- `Sources/Models/Session.swift` → `service/models.py`의 Session class
- `Sources/Models/Message.swift` → `service/models.py`의 Message class
- `Sources/Services/SessionService.swift` → `service/session_service.py`

### 2. 세션 관리 (Event-Driven)

**WHEN** 사용자가 세션 로드를 요청할 때 **THEN** 시스템은 Claude Code 세션 파일을 스캔하고 파싱해야 한다.

**세션 로드 요구사항**:
- `~/.claude/projects/*/sessions/*.jsonl` 파일 스캔
- JSONL 형식 파싱 (UTF-8 인코딩)
- 세션 메타데이터 추출 (제목, 프로젝트, 메시지 수, 타임스탬프)
- 최근 활동 순 정렬

**IF** 세션 파일이 손상되었거나 읽을 수 없으면 **THEN** 시스템은 해당 세션을 건너뛰고 로그를 기록해야 한다.

### 3. GTK 4 UI 구현 (State-Driven)

**IF** 사용자가 애플리케이션을 시작하면 **THEN** 시스템은 GTK 4 기반 메인 윈도우를 표시해야 한다.

**UI 구조**:
- `ui/main_window.py`: Gtk.ApplicationWindow (ContentView.swift 참고)
- `ui/session_list.py`: 세션 리스트 위젯 (SidebarView.swift 참고)
- `ui/search_bar.py`: 검색 입력 필터
- `ui/session_detail.py`: 세션 상세 뷰 (DetailView.swift 참고)
- `ui/statistics.py`: 통계 대시보드 (StatisticsView.swift 참고)

**WHILE** 애플리케이션이 실행 중인 동안 **WHEN** 사용자가 세션을 선택하면 **THEN** 상세 뷰가 업데이트되어야 한다.

### 4. 검색 기능 (Event-Driven)

**WHEN** 사용자가 검색어를 입력하면 **THEN** 시스템은 필터링된 세션 목록을 표시해야 한다.

**검색 연산자 지원**:
- `content:텍스트` - 대화 내용 검색
- `title:텍스트` - 세션 제목 검색
- `tag:이름` - 태그 필터링
- `project:이름` - 프로젝트 필터링
- `regex:패턴` - 정규식 검색

**IF** 검색 결과가 없으면 **THEN** "No sessions found" 메시지를 표시해야 한다.

### 5. 태그 관리 (State-Driven)

**IF** 사용자가 세션에 태그를 추가하면 **THEN** 시스템은 태그를 메타데이터에 저장하고 UI에 반영해야 한다.

**태그 기능**:
- 중첩 태그 지원 (`backend/api`, `frontend/ui`)
- 태그 색상 지정
- 중요 태그 표시 (별표)
- 태그 브라우저 (폴더 구조 또는 플랫 리스트)

**WHEN** 사용자가 태그를 클릭하면 **THEN** 해당 태그가 있는 세션만 표시되어야 한다.

### 6. 통계 대시보드 (Optional)

**가능하면** 시스템은 다음 통계를 제공해야 한다:
- 전체 세션 수
- 전체 메시지 수
- 프로젝트별 세션 분포
- 30일 활동 차트 (matplotlib 사용)

---

## 명세 (Specifications)

### SPEC-1: 데이터 모델 포팅

**Session 데이터 클래스**:
```python
@dataclass
class Session:
    id: str
    title: str
    project: str
    preview: str
    message_count: int
    last_activity: datetime
    first_timestamp: Optional[datetime]
    custom_name: Optional[str]
    tags: List[str]
    project_folder: Optional[str]
    file_name: Optional[str]

    @property
    def display_title(self) -> str:
        return self.custom_name or self.preview[:50]

    @property
    def project_name(self) -> str:
        return self.project.split("/")[-1]
```

**Message 데이터 클래스**:
```python
@dataclass
class Message:
    id: UUID
    role: MessageRole  # user, assistant
    content: str
    timestamp: Optional[datetime]
    tool_uses: Optional[List[ToolUse]]
    model_id: Optional[str]
    agent_id: Optional[str]
    is_tool_use: bool = False
```

### SPEC-2: JSONL 파싱

**parse_session_file 함수**:
- 입력: `jsonl_file_path: Path`
- 출력: `Session` 객체
- 동작:
  1. 파일을 라인 단위로 읽기
  2. 각 라인을 JSON으로 파싱
  3. sessionId, timestamp, message 추출
  4. ISO8601 타임스탬프를 datetime으로 변환
  5. 메시지 수 집계

**에러 처리**:
- `json.JSONDecodeError`: 해당 라인을 건너뜀
- `IOError`: 빈 Session 반환 또는 예상 전파

### SPEC-3: GTK UI 구조

**MainWindow 클래스**:
```python
class MainWindow(Gtk.ApplicationWindow):
    def __init__(self, app: Gtk.Application):
        super().__init__(application=app)
        self.set_default_size(1200, 800)
        self.set_title("CmdTrace")

        # Paned layout (sidebar + detail)
        self.paned = Gtk.Paned(orientation=Gtk.Orientation.HORIZONTAL)
        self.set_child(self.paned)

        # Session list (sidebar)
        self.session_list = SessionList()
        self.paned.set_start_child(self.session_list)

        # Session detail (main content)
        self.session_detail = SessionDetail()
        self.paned.set_end_child(self.session_detail)
```

**SessionList 클래스**:
- `Gtk.Box` (vertical) 상속
- `SearchBar` 위젯 (상단)
- `Gtk.ListView` (세션 목록)
- `Gtk.ScrolledWindow` (스크롤 가능)

### SPEC-4: 검색 구현

**SearchFilter 클래스**:
```python
class SearchFilter:
    def __init__(self, sessions: List[Session]):
        self.sessions = sessions

    def filter(self, query: str) -> List[Session]:
        # 쿼리 파싱 (operator:value 형식)
        operators = self._parse_query(query)

        filtered = self.sessions
        for op in operators:
            if op.name == "content":
                filtered = [s for s in filtered if op.value in s.preview]
            elif op.name == "tag":
                filtered = [s for s in filtered if op.value in s.tags]
            # ... 기타 연산자

        return filtered
```

### SPEC-5: 통계 차트

**matplotlib 통합**:
- `FigureCanvasGTK4Agg` 백엔드 사용
- 30일 활동 바 차트
- 프로젝트 분포 파이 차트
- 태그 사용 분포 가로 바 차트

---

## Traceability (추적성)

### 태그 매핑

| 태그 | 관련 요구사항 |
|------|-------------|
| `core-porting` | Swift Core 포팅 (REQ-1) |
| `session-management` | 세션 관리 (REQ-2) |
| `gtk-ui` | GTK 4 UI 구현 (REQ-3) |
| `search` | 검색 기능 (REQ-4) |
| `tags` | 태그 관리 (REQ-5) |
| `statistics` | 통계 대시보드 (REQ-6) |

### 파일 구조

```
cmdtrace-gtk/
├── src/cmdtrace_gtk/
│   ├── __init__.py
│   ├── main.py                 # 진입점
│   ├── application.py          # Gtk.Application
│   ├── service/                # REQ-1: Core 포팅
│   │   ├── __init__.py
│   │   ├── models.py           # Session, Message
│   │   ├── session_service.py  # SessionService
│   │   ├── json_parser.py      # JSONL 파싱
│   │   └── file_scanner.py     # 파일 스캔
│   └── ui/                     # REQ-3: GTK UI
│       ├── __init__.py
│       ├── main_window.py      # MainWindow
│       ├── session_list.py     # SessionList
│       ├── search_bar.py       # SearchBar
│       ├── session_detail.py   # SessionDetail
│       └── statistics.py       # StatisticsView
├── tests/
│   ├── test_models.py
│   ├── test_session_service.py
│   ├── test_json_parser.py
│   └── test_ui.py
├── pyproject.toml
└── README.md
```
