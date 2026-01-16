# CmdTrace KDE

CmdTrace KDE는 Claude Code 세션을 관리하기 위한 KDE Plasma 네이티브 데스크탑 애플리케이션입니다.

## 개요

- **UI 프레임워크**: Kirigami 5.100+ / QML (Qt 6.4+)
- **IPC**: Python D-Bus 브릿지 (`org.cmdtrace.Service`)
- **CLI 연동**: cmdtrace-cli (Swift) subprocess 호출
- **플랫폼**: Linux (KDE Plasma 통합)

## 주요 기능

### 세션 관리
- 세션 목록 조회 및 페이지네이션
- 세션 상세 정보 (대화 내용, 메타데이터)
- 세션 검색 (내용, 프로젝트, 태그 기반)
- 세션 재개 (터미널에서 `claude --resume` 실행)

### 사용량 모니터링
- 토큰 사용량 추적 (입력/출력/캐시)
- 예상 비용 계산 (Claude Sonnet 4 기준)
- 세션 인사이트 분석

### KDE 통합
- 시스템 트레이 지원
- KDE 알림 통합
- Konsole/터미널 연동

## 아키텍처

```
┌─────────────────────────────────────────────────────────┐
│                    Kirigami/QML UI                      │
│              (Qt 6.4+, Kirigami 5.100+)                │
└─────────────────────┬───────────────────────────────────┘
                      │ D-Bus IPC
                      ▼
┌─────────────────────────────────────────────────────────┐
│                 Python D-Bus Service                    │
│               (org.cmdtrace.Service)                    │
│  ┌─────────────────┐  ┌─────────────────────────────┐  │
│  │  SessionService │  │        CLIBridge            │  │
│  │  (D-Bus 인터페이스) │  │  (subprocess, shell=False) │  │
│  └─────────────────┘  └─────────────────────────────┘  │
└─────────────────────┬───────────────────────────────────┘
                      │ subprocess
                      ▼
┌─────────────────────────────────────────────────────────┐
│                   cmdtrace-cli (Swift)                  │
│              (세션 데이터 읽기/검색)                      │
└─────────────────────────────────────────────────────────┘
```

## 설치

### 요구사항

- Python 3.10+
- Qt 6.4+
- KDE Frameworks 5.100+
- cmdtrace-cli (PATH에 설치)

### Poetry로 설치

```bash
cd cmdtrace-kde
poetry install
```

### 개발 의존성 포함 설치

```bash
poetry install --with dev
```

## 실행

```bash
# Poetry 환경에서 실행
poetry run cmdtrace-kde

# 또는 직접 실행
python -m cmdtrace_kde.main
```

## 테스트

```bash
# 전체 테스트 실행
poetry run pytest

# 커버리지 포함
poetry run pytest --cov=src --cov-report=term-missing

# 특정 테스트 실행
poetry run pytest tests/test_models.py -v
```

### 테스트 현황

- **총 테스트**: 102개
- **커버리지**: 82%
- **테스트 범위**:
  - 모델 테스트 (`test_models.py`)
  - CLI 브릿지 테스트 (`test_cli_bridge.py`)
  - D-Bus 서비스 테스트 (`test_service.py`)

## 프로젝트 구조

```
cmdtrace-kde/
├── src/
│   ├── cmdtrace_kde/          # 메인 애플리케이션
│   │   ├── __init__.py
│   │   ├── main.py            # 진입점
│   │   └── application.py     # 앱 로직
│   ├── dbus/                  # D-Bus 레이어
│   │   ├── __init__.py
│   │   └── service.py         # SessionService
│   └── service/               # 비즈니스 로직
│       ├── __init__.py
│       ├── models.py          # 데이터 모델
│       └── cli_bridge.py      # CLI 래퍼
├── tests/                     # 테스트
│   ├── __init__.py
│   ├── test_models.py
│   ├── test_cli_bridge.py
│   └── test_service.py
├── pyproject.toml             # Poetry 설정
└── README.md
```

## 보안

- **subprocess 보안**: 모든 CLI 호출은 `shell=False`로 실행
- **입력 검증**: 사용자 입력은 별도 인자로 전달 (interpolation 없음)
- **D-Bus 권한**: 로컬 세션 버스만 사용

## API 참조

### D-Bus 인터페이스

**서비스**: `org.cmdtrace.Service`
**경로**: `/org/cmdtrace/Session`

#### 메서드

| 메서드 | 파라미터 | 반환 | 설명 |
|--------|----------|------|------|
| `ListSessions` | `limit: int` | `string (JSON)` | 세션 목록 조회 |
| `GetSession` | `session_id: string, include_messages: bool` | `string (JSON)` | 세션 상세 조회 |
| `GetSessionWithInsights` | `session_id: string` | `string (JSON)` | 인사이트 포함 조회 |
| `Search` | `query: string, limit: int` | `string (JSON)` | 세션 검색 |
| `ResumeSession` | `session_id: string` | `bool` | 터미널에서 재개 |
| `CheckCLIStatus` | - | `(bool, string)` | CLI 상태 확인 |

#### 시그널

| 시그널 | 파라미터 | 설명 |
|--------|----------|------|
| `SessionsChanged` | - | 세션 목록 변경 |
| `OperationError` | `operation: string, message: string` | 작업 오류 |
| `LoadingStateChanged` | `is_loading: bool, operation: string` | 로딩 상태 변경 |

## 라이선스

MIT License

Copyright (c) 2026 kranian
