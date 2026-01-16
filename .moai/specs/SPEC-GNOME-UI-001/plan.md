---
spec_id: SPEC-GNOME-UI-001
title: CmdTrace GTK 4 네이티브 버전 구현
status: Planned
priority: High
assigned: workflow-spec
created: 2025-01-17
lifecycle: spec-first
version: 1.0.0
---

# SPEC-GNOME-UI-001: 구현 계획

## 개요

본 문서는 CmdTrace GTK 4 네이티브 버전의 구현 계획을 정의한다. Swift Core를 Python으로 포팅하고 GTK 4 UI를 구현하는 3단계 접근 방식을 따른다.

---

## 1단계: Swift Core → Python 포팅 (우선순위: 높음)

### 목표
Swift로 작성된 핵심 모델과 서비스 로직을 Python으로 포팅하여 독립 실행형 백엔드를 구축한다.

### 작업 항목

#### 1.1 데이터 모델 포팅
- **소스**: `Sources/Models/Session.swift`, `Sources/Models/Message.swift`
- **대상**: `src/cmdtrace_gtk/service/models.py`
- **작업**:
  - `Session` struct → `@dataclass Session`
  - `Message` struct → `@dataclass Message`
  - `MessageRole` enum → Python `Literal` 또는 `Enum`
  - `ToolUse` struct → `@dataclass ToolUse`
  - 계산 프로퍼티를 `@property` 메서드로 변환

**매핑 예시**:
```swift
// Swift
struct Session: Identifiable, Codable {
    let id: String
    let title: String
    var displayTitle: String { customName ?? preview.prefix(50) }
}
```

```python
# Python
from dataclasses import dataclass
from datetime import datetime
from typing import Optional, List

@dataclass
class Session:
    id: str
    title: str
    custom_name: Optional[str] = None
    preview: str = ""

    @property
    def display_title(self) -> str:
        return self.custom_name or self.preview[:50]
```

#### 1.2 SessionService 포팅
- **소스**: `Sources/Services/SessionService.swift`
- **대상**: `src/cmdtrace_gtk/service/session_service.py`
- **작업**:
  - `actor SessionService` → `class SessionService` (async/await 사용)
  - `loadClaudeSessions()` 메서드 포팅
  - `parseClaudeSession()` 메서드 포팅
  - `loadClaudeMessages()` 메서드 포팅

**설계 고려사항**:
- Swift의 `async/await` → Python의 `async/await`
- FileManager → `pathlib.Path`
- ISO8601DateFormatter → `datetime.fromisoformat()`

#### 1.3 JSONL 파서 구현
- **대상**: `src/cmdtrace_gtk/service/json_parser.py` (신규)
- **기능**:
  - `parse_session_file(path: Path) -> Session`
  - `parse_messages(content: str) -> List[Message]`
  - `parse_timestamp(iso_string: str) -> datetime`

**구현 전략**:
```python
def parse_session_file(path: Path) -> Optional[Session]:
    """JSONL 파일을 파싱하여 Session 객체를 반환한다."""
    try:
        content = path.read_text(encoding="utf-8")
        lines = [line for line in content.split("\n") if line.strip()]

        session_data = extract_session_metadata(lines)
        return Session(**session_data)
    except (IOError, json.JSONDecodeError) as e:
        logger.warning(f"Failed to parse {path}: {e}")
        return None
```

#### 1.4 파일 스캐너 구현
- **대상**: `src/cmdtrace_gtk/service/file_scanner.py` (신규)
- **기능**:
  - `scan_claude_projects(base_path: Path) -> List[Path]`
  - `find_session_files(project_dir: Path) -> List[Path]`
  - `get_project_name(path: Path) -> str`

### 위험 요소 및 완화

| 위험 | 영향 | 완화 전략 |
|------|------|-----------|
| Swift 특정 기능 호환성 | 높음 | Python 네이티브 패턴으로 재설계 |
| JSONL 파싱 성능 | 중간 | 라인 스트리밍 및 제너레이터 사용 |
| 타입 안전성 손실 | 중간 | mypy strict 모드 사용 |

---

## 2단계: GTK UI 기본 구현 (우선순위: 높음)

### 목표
GTK 4와 Libadwaita를 사용하여 기본 UI 레이아웃을 구현하고 Core 서비스와 연동한다.

### 작업 항목

#### 2.1 메인 윈도우 구현
- **소스 참고**: `Sources/Views/ContentView.swift`
- **대상**: `src/cmdtrace_gtk/ui/main_window.py`
- **구조**:
  - `Gtk.ApplicationWindow` 상속
  - `Gtk.Paned` (좌측 사이드바 + 우측 상세)
  - `Adw.Application` 통합 (Libadwaita)

**레이아웃 구조**:
```
MainWindow
├── Paned (horizontal)
│   ├── Pane 1: SessionList (sidebar)
│   └── Pane 2: SessionDetail (content)
└── HeaderBar (toolbar)
```

#### 2.2 세션 리스트 구현
- **소스 참고**: `Sources/Views/SidebarView.swift`
- **대상**: `src/cmdtrace_gtk/ui/session_list.py`
- **구성 요소**:
  - `SearchBar` 위젯
  - `Gtk.ListView` (세션 항목)
  - `Gtk.ScrolledWindow`
  - 태그 필터 버튼들

**세션 행 위젯**:
```python
class SessionRow(Gtk.Box):
    def __init__(self, session: Session):
        super().__init__(orientation=Gtk.Orientation.VERTICAL, spacing=8)

        # Title row
        title_row = Gtk.Box(orientation=Gtk.Orientation.HORIZONTAL, spacing=8)
        self.append(title_row)

        # Preview
        preview = Gtk.Label(label=session.preview, wrap=True)
        preview.add_css_class("dim-label")
        self.append(preview)

        # Metadata row
        meta_row = Gtk.Box(orientation=Gtk.Orientation.HORIZONTAL, spacing=8)
        # Project badge, time, message count
        self.append(meta_row)
```

#### 2.3 검색 바 구현
- **소스 참고**: `Sources/Views/SidebarView.swift` (SearchField)
- **대상**: `src/cmdtrace_gtk/ui/search_bar.py`
- **기능**:
  - 텍스트 입력 필드
  - 검색 아이콘
  - 지우기 버튼
  - 연산자 지원 (`tag:`, `project:`, 등)

#### 2.4 Core-UI 연동
- **대상**: `src/cmdtrace_gtk/application.py`
- **기능**:
  - `SessionService` 인스턴스 생성
  - 세션 로드 및 UI 업데이트
  - 선택 이벤트 처리

**상태 관리**:
```python
class Application(Adw.Application):
    def __init__(self):
        super().__init__(application_id="com.cmdtrace.gtk")
        self.session_service = SessionService()
        self.sessions: List[Session] = []
        self.selected_session: Optional[Session] = None

    async def load_sessions(self):
        self.sessions = await self.session_service.load_sessions(AgentType.CLAUDE)
        self.window.session_list.update_sessions(self.sessions)
```

### 위험 요소 및 완화

| 위험 | 영향 | 완화 전략 |
|------|------|-----------|
| GTK 4 학습 곡선 | 중간 | Libadwaita 예제 참조, GNOME Builder 사용 |
| 비동기 UI 업데이트 | 높음 | GLib.idle_add 또는 asyncio 통합 |
| 메모리 사용량 | 중간 | 가상화 리스트 (Gtk.ListView) 사용 |

---

## 3단계: 고급 기능 (우선순위: 중간)

### 목표
세션 상세 뷰, 통계 대시보드, 고급 검색 기능을 구현한다.

### 작업 항목

#### 3.1 세션 상세 뷰
- **소스 참고**: `Sources/Views/DetailView.swift`
- **대상**: `src/cmdtrace_gtk/ui/session_detail.py`
- **구성 요소**:
  - 세션 헤더 (제목, 프로젝트, 태그)
  - 메시지 리스트 (사용자/어시스턴트 메시지)
  - 코드 블록 하이라이팅
  - 툴 사용 표시

**메시지 위젯**:
```python
class MessageRow(Gtk.Box):
    def __init__(self, message: Message):
        super().__init__(orientation=Gtk.Orientation.VERTICAL, spacing=4)

        # Header (role, timestamp, model)
        header = self._create_header(message)
        self.append(header)

        # Content (text or tool result)
        content = Gtk.Label(label=message.content, wrap=True, selectable=True)
        self.append(content)
```

#### 3.2 통계 대시보드
- **소스 참고**: `Sources/Views/StatisticsView.swift`
- **대상**: `src/cmdtrace_gtk/ui/statistics.py`
- **구성 요소**:
  - 개요 카드 (전체 세션, 메시지, 프로젝트, 태그)
  - 30일 활동 차트 (matplotlib)
  - 프로젝트 분포 차트
  - 태그 사용 차트

**matplotlib 통합**:
```python
from matplotlib.backends.backend_gtk4agg import FigureCanvasGTK4Agg
import matplotlib.pyplot as plt

class ActivityChart(Gtk.Box):
    def __init__(self, sessions: List[Session]):
        super().__init__()

        fig, ax = plt.subplots(figsize=(10, 3))
        # 데이터 준비
        daily_counts = self._calculate_daily_counts(sessions)
        ax.bar(daily_counts.keys(), daily_counts.values())
        ax.set_title("Activity (Last 30 Days)")

        canvas = FigureCanvasGTK4Agg(fig)
        self.append(canvas)
```

#### 3.3 태그 브라우저
- **소스 참고**: `Sources/Views/SidebarView.swift` (TagBrowserView)
- **대상**: `src/cmdtrace_gtk/ui/tag_browser.py`
- **기능**:
  - 중첩 태그 트리 뷰
  - 태그별 세션 수 표시
  - 태그 색상 표시
  - 태그 컨텍스트 메뉴

#### 3.4 GNOME 통합
- **D-Bus 서비스**: 세션 재개 기능
- **데스크톱 엔트리**: `/usr/share/applications/cmdtrace.desktop`
- **아이콘**: `/usr/share/icons/hicolor/scalable/apps/cmdtrace.svg`

### 위험 요소 및 완화

| 위험 | 영향 | 완화 전략 |
|------|------|-----------|
| matplotlib 성능 | 중간 | 차트 캐싱, 백그라운드 렌더링 |
| 대용량 메시지 렌더링 | 높음 | 가상화 스크롤, 지연 로딩 |
| D-Bus 권한 | 낮음 | 사용자 세션 버스 사용 |

---

## 기술 접근 방식

### Swift → Python 포팅 전략

**1. 데이터 구조 매핑**:

| Swift | Python |
|-------|--------|
| `struct` | `@dataclass` |
| `enum` | `Literal` 또는 `Enum` |
| `Optional` | `Optional[T]` |
| `Array` | `List` |
| `Dictionary` | `Dict` |
| `Date` | `datetime` |

**2. 비동기 패턴**:

| Swift | Python |
|-------|--------|
| `async func` | `async def` |
| `await` | `await` |
| `Task.run` | `asyncio.create_task()` |
| `actor` | `asyncio.Lock` (부분적) |

**3. 에러 처리**:

| Swift | Python |
|-------|--------|
| `do-catch` | `try-except` |
| `Result` | `Union[T, Exception]` 또는 예외 전파 |
| `guard` | `if not ...: raise` |

### GTK 4 아키텍처

**1. 위젯 계층 구조**:
```
Gtk.Application
    └── Gtk.ApplicationWindow
            ├── Adw.HeaderBar
            └── Gtk.Paned
                    ├── Gtk.Box (sidebar)
                    │   ├── SearchBar
                    │   ├── TagFilterButtons
                    │   └── Gtk.ListView (sessions)
                    └── Gtk.Box (detail)
                            ├── SessionHeader
                            └── Gtk.ScrolledWindow
                                    └── Gtk.ListView (messages)
```

**2. 시그널-콜백 연결**:
```python
def setup_signals(self):
    # 세션 선택 시그널
    self.session_list.connect("session-selected", self.on_session_selected)

    # 검색 변경 시그널
    self.search_bar.connect("search-changed", self.on_search_changed)

def on_session_selected(self, list_widget, session):
    self.session_detail.load_session(session)
```

---

## 종속성 및 버전

### 핵심 패키지
```
[project]
name = "cmdtrace-gtk"
version = "1.0.0"
requires-python = ">=3.10"

dependencies = [
    "PyGObject>=3.48.0",      # GTK 4 바인딩
    "Pycairo>=1.25.0",        # Cairo 드로잉
    "matplotlib>=3.8.0",      # 차트 렌더링
]

[project.optional-dependencies]
dev = [
    "pytest>=8.0.0",
    "pytest-asyncio>=0.23.0",
    "ruff>=0.3.0",
    "black>=24.0.0",
    "mypy>=1.9.0",
]
```

### GTK 4 요구사항
```
libgtk-4-1 (>= 4.14.5)
libadwaita-1-0 (>= 1.5.0)
python3-gi-4.0 (>= 3.48.0)
```

---

## 일정 및 마일스톤

### 마일스톤 1: Core 포팅 완료
- 완료 기준: 모든 유닛 테스트 통과
- 산출물: `service/` 모듈 완료
- 검증: JSONL 파일 파싱 테스트 통과

### 마일스톤 2: GTK UI 기본 구현
- 완료 기준: 세션 목록 표시 및 선택 가능
- 산출물: `ui/main_window.py`, `ui/session_list.py`
- 검증: 애플리케이션 실행 및 세션 로드

### 마일스톤 3: 고급 기능 구현
- 완료 기준: 통계 차트 및 태그 브라우저 작동
- 산출물: `ui/statistics.py`, `ui/tag_browser.py`
- 검증: 모든 UI 기능 동작

---

## 다음 단계

1. **초기화**: `pyproject.toml` 생성 및 가상 환경 설정
2. **테스트 데이터**: 샘플 JSONL 파일 준비
3. **순차적 구현**: 1단계 → 2단계 → 3단계 순서로 진행
4. **지속적 통합**: 각 단계 완료 시 테스트 실행

---

## 연관 SPEC

- **의존**: 없음 (독립적인 Linux 포팅)
- **참고**: macOS 버전 SPEC (현재 구현)
