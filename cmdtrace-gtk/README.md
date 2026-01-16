# CmdTrace GTK 4

Claude Code 및 OpenCode 세션을 위한 GNOME 데스크톱 애플리케이션

GTK 4.14.5와 Libadwaita 1.5.0를 사용하여 제작된 현대적인 GNOME 애플리케이션입니다.

## 주요 기능

- **세션 탐색**: Claude Code 및 OpenCode 세션을 쉽게 찾고 탐색
- **검색**: 제목, 프로젝트, 내용으로 세션 검색
- **필터링**: 날짜별 그룹화, 즐겨찾기 필터링
- **대화 보기**: 전체 대화 내용을 깔끔하게 표시
- **한국어 지원**: 완전한 한국어 UI 지원
- **키보드 단축키**: 효율적인 키보드 네비게이션

## 시스템 요구사항

- Python 3.10 이상
- GTK 4.14.5 이상
- Libadwaita 1.5.0 이상
- PyGObject 3.50.0 이상

## 설치 방법

### Ubuntu/Debian

```bash
# 의존성 설치
sudo apt install python3-gi python3-gi-cairo gir1.2-adw-1

# 패키지 설치
pip install -e /path/to/cmdtrace-gtk
```

### Fedora

```bash
# 의존성 설치
sudo dnf install python3-gobject python3-pygobject3 libadwaita

# 패키지 설치
pip install -e /path/to/cmdtrace-gtk
```

### Arch Linux

```bash
# 의존성 설치
sudo pacman -S python-gobject libadwaita

# 패키지 설치
pip install -e /path/to/cmdtrace-gtk
```

## 실행 방법

```bash
cmdtrace-gtk
```

또는 Python에서 직접 실행:

```bash
python -m cmdtrace_gtk.main
```

## 키보드 단축키

| 단축키 | 동작 |
|--------|------|
| `Ctrl+F` 또는 `/` | 검색 |
| `Ctrl+K` | 검색창 포커스 |
| `ESC` | 검색 초기화 / 뒤로가기 |
| `F5` 또는 `Ctrl+R` | 새로고침 |
| `Alt+Left` 또는 `Back` | 뒤로가기 |

## 프로젝트 구조

```
cmdtrace-gtk/
├── src/cmdtrace_gtk/
│   ├── __init__.py
│   ├── main.py              # 애플리케이션 진입점
│   ├── ui/
│   │   ├── __init__.py
│   │   ├── main_window.py    # 메인 윈도우
│   │   ├── session_list.py   # 세션 목록 사이드바
│   │   └── session_detail.py # 세션 상세 뷰
│   └── service/
│       ├── __init__.py
│       ├── models.py         # 데이터 모델
│       └── session_service.py # 세션 관리 서비스
├── tests/
├── pyproject.toml
└── README.md
```

## 개발

### 개발 환경 설정

```bash
# 가상 환경 생성
python3 -m venv .venv
source .venv/bin/activate  # Linux/macOS
# 또는
.venv\Scripts\activate  # Windows

# 개발 의존성 설치
pip install -e ".[dev]"

# 테스트 실행 (GTK 없이)
CMDTRACE_SKIP_GTK=1 pytest

# 테스트 실행 (전체)
pytest

# 코드 커버리지 확인
pytest --cov=src/cmdtrace_gtk --cov-report=html

# 코드 포맷팅
ruff format src/ tests/

# 린트
ruff check src/ tests/
```

### 테스트

테스트 스위트는 3개의 주요 파일로 구성됩니다:

- **test_models.py**: 데이터 모델 유닛 테스트 (33개 테스트)
  - Enum 값 검증 (AgentType, MessageRole, FileChangeType 등)
  - 데이터클래스 기능 테스트 (TokenUsage, Session, Message 등)
  - 필터링 로직 테스트

- **test_session_service.py**: 백엔드 서비스 테스트 (19개 테스트)
  - JSONL 파싱 테스트
  - 비동기 세션 로딩 테스트
  - 메시지 및 인사이트 로딩 테스트
  - 필터링 및 타임스탬프 파싱 테스트

- **test_integration.py**: 통합 테스트 (GTK 의존)
  - 애플리케이션 초기화 테스트
  - 전체 워크플로우 테스트
  - 오류 처리 테스트

### 테스트 커버리지

현재 커버리지:
- **models.py**: 98% (데이터 모델)
- **session_service.py**: 50% (백엔드 서비스)
- **UI 컴포넌트**: 0% (GTK 환경 필요)

참고: UI 컴포넌트 테스트는 GTK 4 환경이 필요하므로 개별 테스트가 필요합니다.

### 빌드

```bash
# Wheel 빌드
python -m build

# PyInstaller로 실행 파일 생성
pyinstaller --onefile --windowed src/cmdtrace_gtk/main.py
```

## 변경 이력

### v1.1.0 (2026-01-17)

**버그 수정**
- 세션 선택 시 메시지가 표시되지 않는 버그 수정 (Double GLib.idle_add 문제)
- 예외 발생 시에도 로딩 상태가 정상적으로 해제되도록 개선

**아키텍처 개선**
- SessionService의 콜백 패턴 정리 (호출자가 스레드 안전성 담당)
- 의존성 주입(DI) 패턴 적용
- JSONL 스트리밍 파싱 구현

### v1.0.0 (2025-01-17)

- 초기 릴리스
- GTK 4 + Libadwaita 기반 GNOME 네이티브 UI
- Claude Code 및 OpenCode 세션 지원
- 검색 및 필터링 기능
- 키보드 단축키 지원

## 라이선스

MIT License

## 기여

이 프로젝트에 기여하고 싶으시다면 Pull Request를 환영합니다!
