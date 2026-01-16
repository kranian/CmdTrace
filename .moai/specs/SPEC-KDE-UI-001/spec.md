---
id: SPEC-KDE-UI-001
version: "1.0.0"
status: "implemented"
created: "2026-01-16"
updated: "2026-01-16"
author: "kranian"
priority: "high"
---

## HISTORY

| 버전 | 날짜 | 작성자 | 변경 내용 |
|------|------|--------|-----------|
| 1.0.0 | 2026-01-16 | kranian | 초안 작성 |

---

# SPEC-KDE-UI-001: CmdTrace KDE 네이티브 UI

## 1. 개요

### 1.1 목적
CmdTrace의 KDE Plasma 데스크탑 환경을 위한 네이티브 UI 애플리케이션을 개발한다. Kirigami + QML 프레임워크를 사용하여 KDE 룩앤필에 완벽히 통합되는 사용자 경험을 제공하고, Python D-Bus 브릿지를 통해 기존 Swift CLI(cmdtrace-cli)와 연동한다.

### 1.2 범위
- Kirigami/QML 기반 KDE 네이티브 데스크탑 애플리케이션
- Python D-Bus 서비스를 통한 Swift CLI 연동
- macOS SwiftUI 버전과 동일한 핵심 기능 구현
- KDE Plasma 시스템 통합 (시스템 트레이, 알림, KRunner)

### 1.3 관련 문서
- SPEC-LINUX-PORT-001: GTK+ 기반 Linux 포팅 (GNOME 대상)
- SPEC-DOCKER-DEB-001: Docker 기반 DEB 패키징

### 1.4 용어 정의
| 용어 | 정의 |
|------|------|
| Kirigami | KDE의 공식 UI 프레임워크, QML 기반 |
| QML | Qt의 선언적 UI 언어 |
| D-Bus | Linux 데스크탑 IPC 표준 |
| pydbus | Python D-Bus 바인딩 라이브러리 |
| cmdtrace-cli | Swift 기반 CmdTrace CLI 도구 |

---

## 2. 환경

### 2.1 대상 플랫폼
| 항목 | 요구사항 |
|------|----------|
| OS | Ubuntu 22.04+ / Kubuntu 22.04+ / KDE Neon |
| Desktop | KDE Plasma 5.27+ |
| Qt | 6.4+ |
| Python | 3.10+ |
| Swift | 5.9+ (cmdtrace-cli 빌드용) |

### 2.2 의존성
| 패키지 | 버전 | 용도 |
|--------|------|------|
| kirigami2 | 5.100+ | KDE UI 프레임워크 |
| python3-pydbus | 0.6+ | D-Bus Python 바인딩 |
| python3-gi | 3.42+ | GObject Introspection |
| qtcharts | 6.4+ | 사용량 차트 |
| knotifications | 5.100+ | KDE 알림 통합 |

---

## 3. 전제조건 (Assumptions)

### A1: Swift CLI 재사용
**When** cmdtrace-cli가 설치되어 있고 JSON 출력을 지원하면,
**the system shall** Python D-Bus 서비스를 통해 CLI를 호출하여 세션 데이터를 획득한다.

### A2: D-Bus 세션 버스 가용성
**When** 사용자가 KDE Plasma 세션에 로그인하면,
**the system shall** D-Bus 세션 버스가 자동으로 활성화되어 있다고 가정한다.

### A3: Claude Code 세션 경로
**When** Claude Code가 설치되어 있으면,
**the system shall** `~/.claude/projects/*/sessions/*.jsonl` 경로에 세션 파일이 존재한다고 가정한다.

---

## 4. 기능 요구사항 (Functional Requirements)

### 4.1 핵심 기능 (Ubiquitous)

#### REQ-001: 세션 목록 표시
**The system shall** Claude Code 세션 목록을 Kirigami ListView로 표시한다.
- 세션 ID, 프로젝트명, 생성일시, 메시지 수 표시
- 무한 스크롤 또는 페이지네이션 지원
- 정렬 옵션: 날짜순, 프로젝트순, 메시지 수순

#### REQ-002: 세션 검색
**The system shall** 다중 검색 연산자를 지원하는 검색 기능을 제공한다.
- `content:` - 대화 내용 검색
- `title:` - 세션 제목 검색
- `tag:` - 태그 필터링
- `project:` - 프로젝트 필터링
- `date:` - 날짜 필터링 (today, yesterday, week, month, 날짜범위)

#### REQ-003: 대화 미리보기
**The system shall** 선택된 세션의 대화 내용을 미리보기로 표시한다.
- Human/Assistant 메시지 구분
- 마크다운 렌더링
- 코드 블록 구문 강조
- 이미지 첨부 표시

#### REQ-004: 태그 관리
**The system shall** 세션에 사용자 정의 태그를 추가/삭제할 수 있다.
- 중첩 태그 지원 (예: backend/api)
- 태그별 색상 지정
- 중요도 레벨 설정

#### REQ-005: 즐겨찾기 및 고정
**The system shall** 세션을 즐겨찾기에 추가하거나 목록 상단에 고정할 수 있다.

### 4.2 대시보드 기능 (Event-Driven)

#### REQ-006: 사용량 모니터링
**When** 사용자가 대시보드 탭을 선택하면,
**the system shall** 토큰 사용량, 비용, 모델별 사용 현황을 차트로 표시한다.
- QtCharts를 사용한 시각화
- 실시간 갱신 (설정 가능한 간격)
- 소진율 예측

#### REQ-007: 세션 통계
**When** 사용자가 통계 패널을 열면,
**the system shall** 30일 활동 차트, 프로젝트 분포, 태그 사용 현황을 표시한다.

### 4.3 세션 재개 기능 (State-Driven)

#### REQ-008: 터미널 재개
**While** 세션이 선택된 상태에서,
**when** 사용자가 재개 버튼을 클릭하면,
**the system shall** Konsole 또는 사용자 지정 터미널에서 `claude --resume {session_id}` 명령을 실행한다.

### 4.4 AI 요약 기능 (Optional)

#### REQ-009: AI 요약 생성
**If** 사용자가 AI 요약 기능을 활성화했다면,
**when** 요약 생성 버튼을 클릭하면,
**the system shall** 설정된 AI 프로바이더를 통해 세션 요약을 생성한다.
- 자동 제목 생성
- 핵심 요약 포인트
- 태그 제안

### 4.5 KDE 통합 기능 (Complex)

#### REQ-010: 시스템 트레이
**The system shall** KDE 시스템 트레이에 아이콘을 표시하고 빠른 메뉴를 제공한다.
- 최근 세션 목록
- 새 세션 시작
- 설정 열기

#### REQ-011: KDE 알림
**When** 새 세션이 감지되거나 사용량 임계값에 도달하면,
**the system shall** KDE 알림 시스템을 통해 사용자에게 알린다.

#### REQ-012: KRunner 통합
**When** 사용자가 KRunner에서 "cmdtrace" 또는 세션 ID를 검색하면,
**the system shall** 매칭되는 세션 목록을 결과로 표시한다.

#### REQ-013: 전역 단축키
**The system shall** KDE 전역 단축키를 등록하여 빠른 접근을 제공한다.
- 앱 표시/숨기기 토글
- 빠른 검색 열기

---

## 5. 비기능 요구사항 (Non-Functional Requirements)

### NFR-001: 성능
- 세션 목록 로딩: < 2초 (1000개 세션 기준)
- 검색 응답: < 500ms
- UI 프레임레이트: 60fps 유지

### NFR-002: 메모리
- 유휴 시: < 150MB
- 활성 시: < 300MB

### NFR-003: 접근성
- KDE 접근성 가이드라인 준수
- 키보드 탐색 완전 지원
- 고대비 테마 지원

### NFR-004: 국제화
- 한국어, 영어 기본 지원
- KDE 번역 프레임워크 통합 준비

---

## 6. 아키텍처

### 6.1 전체 구조

```
┌─────────────────────────────────────────────────────────┐
│                    Kirigami/QML UI                       │
│  ┌──────────┐ ┌──────────┐ ┌──────────┐ ┌──────────┐   │
│  │SessionList│ │DetailView│ │Dashboard │ │ Settings │   │
│  └──────────┘ └──────────┘ └──────────┘ └──────────┘   │
└─────────────────────────┬───────────────────────────────┘
                          │ D-Bus
┌─────────────────────────▼───────────────────────────────┐
│              Python D-Bus Service                        │
│  ┌──────────────────────────────────────────────────┐   │
│  │ org.cmdtrace.Service                              │   │
│  │  - ListSessions()      - GetSession(id)          │   │
│  │  - Search(query)       - GetStatistics()         │   │
│  │  - UpdateMetadata()    - GetUsage()              │   │
│  └──────────────────────────────────────────────────┘   │
└─────────────────────────┬───────────────────────────────┘
                          │ subprocess
┌─────────────────────────▼───────────────────────────────┐
│                   cmdtrace-cli (Swift)                   │
│  cmdtrace list --format json                             │
│  cmdtrace show <id> --format json --insights --messages  │
└─────────────────────────────────────────────────────────┘
```

### 6.2 디렉토리 구조

```
cmdtrace-kde/
├── src/
│   ├── main.py                 # 애플리케이션 진입점
│   ├── service/
│   │   ├── __init__.py
│   │   ├── dbus_service.py     # D-Bus 서비스 구현
│   │   └── cli_bridge.py       # cmdtrace-cli 호출 래퍼
│   └── qml/
│       ├── Main.qml            # 메인 윈도우
│       ├── SessionListPage.qml # 세션 목록
│       ├── DetailPage.qml      # 세션 상세
│       ├── DashboardPage.qml   # 대시보드
│       ├── SettingsPage.qml    # 설정
│       └── components/
│           ├── SessionCard.qml
│           ├── MessageBubble.qml
│           └── UsageChart.qml
├── data/
│   ├── org.cmdtrace.desktop    # .desktop 파일
│   ├── org.cmdtrace.metainfo.xml
│   └── icons/
├── po/                         # 번역 파일
└── packaging/
    ├── deb/                    # DEB 패키징
    └── flatpak/                # Flatpak 매니페스트
```

---

## 7. 제약사항

### C1: cmdtrace-cli 의존성
KDE UI는 cmdtrace-cli에 의존하며, CLI가 없으면 기능이 제한된다.

### C2: KDE Plasma 전용
이 애플리케이션은 KDE Plasma 환경에 최적화되어 있으며, 다른 데스크탑 환경에서는 완전한 기능을 보장하지 않는다.

### C3: Python 런타임 필요
D-Bus 서비스 실행을 위해 Python 3.10+ 런타임이 필요하다.

---

## 8. 참조

- [Kirigami 공식 문서](https://develop.kde.org/frameworks/kirigami/)
- [Qt for Python](https://doc.qt.io/qtforpython/)
- [KDE Human Interface Guidelines](https://develop.kde.org/hig/)
- [D-Bus 스펙](https://dbus.freedesktop.org/doc/dbus-specification.html)
- [pydbus 문서](https://github.com/LEW21/pydbus)
