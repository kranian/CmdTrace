# SPEC-LINUX-PORT-001: CmdTrace Linux 포팅

## 메타데이터

| 항목 | 내용 |
|------|------|
| **SPEC ID** | SPEC-LINUX-PORT-001 |
| **제목** | CmdTrace Linux 포팅: macOS SwiftUI 앱을 Ubuntu 패키지로 변환 |
| **생성일** | 2026-01-16 |
| **상태** | Planned |
| **우선순위** | High |
| **담당자** | TBD |
| **Lifecycle Level** | spec-anchored |

---

## 1. 환경 (Environment)

### 1.1 현재 시스템 환경

- **소스 플랫폼**: macOS 14+ (Sonoma)
- **소스 언어**: Swift 5.9+ with SwiftUI
- **현재 버전**: v2.4.0-alpha
- **대상 플랫폼**: Ubuntu 22.04 LTS, 24.04 LTS

### 1.2 기술 스택 분석

#### 재사용 가능 (약 70%)

| 컴포넌트 | 설명 | 재사용 전략 |
|----------|------|-------------|
| 데이터 모델 | Session.swift, Message.swift, SessionInsights.swift | Swift 코드 직접 재사용 |
| JSONL 파싱 | SessionService의 파일 파싱 로직 | Swift 코드 직접 재사용 |
| 검색 알고리즘 | 정규식, 필터, 검색 연산자 | Swift 코드 직접 재사용 |
| 태그 관리 | 태그 CRUD, 색상, 중요도 | Swift 코드 직접 재사용 |
| 비용 계산 | 토큰 사용량, 번 레이트 | Swift 코드 직접 재사용 |
| 외부 도구 통합 | ccusage, claude-monitor 호출 | Shell 명령 재사용 |

#### 교체 필요 (약 30%)

| 컴포넌트 | 현재 | 대체 | 작업량 |
|----------|------|------|--------|
| UI 프레임워크 | SwiftUI | GTK+ 4 + Libadwaita | 대규모 |
| 차트 라이브러리 | Swift Charts | matplotlib/plotly | 중규모 |
| 클라우드 동기화 | CloudKit | Firebase/Supabase | 중규모 |
| 터미널 통합 | AppleScript | D-Bus/xdotool | 소규모 |
| API 키 저장 | Keychain | libsecret | 소규모 |

### 1.3 의존성 요구사항

#### Linux 빌드 환경

| 패키지 | 버전 | 용도 |
|--------|------|------|
| Swift | 5.9+ | 언어 런타임 |
| GTK+ | 4.0+ | UI 프레임워크 |
| Libadwaita | 1.4+ | GNOME 디자인 시스템 |
| Python | 3.10+ | 차트 렌더링 |
| matplotlib | 3.8+ | 통계 시각화 |
| libsecret | 0.20+ | API 키 저장 |

---

## 2. 가정 (Assumptions)

### 2.1 기술적 가정

| ID | 가정 | 신뢰도 | 검증 방법 |
|----|------|--------|-----------|
| A-01 | Swift for Linux가 Ubuntu 22.04+에서 안정적으로 동작 | 높음 | Swift.org 공식 지원 확인 |
| A-02 | GTK+ 4 Swift 바인딩이 충분히 성숙함 | 중간 | SwiftGtk 라이브러리 평가 |
| A-03 | 기존 데이터 모델이 수정 없이 Linux에서 컴파일 가능 | 높음 | Foundation API 호환성 |
| A-04 | ccusage, claude-monitor가 Linux에서 동일하게 동작 | 높음 | Node.js, Python 크로스 플랫폼 |

### 2.2 사용자 가정

| ID | 가정 | 신뢰도 | 검증 방법 |
|----|------|--------|-----------|
| A-05 | 대상 사용자가 GNOME/KDE 데스크톱 환경 사용 | 높음 | 개발자 환경 조사 |
| A-06 | 사용자가 Claude Code CLI를 이미 사용 중 | 높음 | 타겟 사용자 정의 |
| A-07 | 터미널 에뮬레이터로 gnome-terminal, konsole, alacritty 사용 | 중간 | 인기 터미널 조사 |

### 2.3 리스크 가정

| ID | 가정 | 영향도 | 대응 계획 |
|----|------|--------|-----------|
| A-08 | GTK+ Swift 바인딩 문제 시 Rust+GTK로 전환 가능 | 높음 | 기술 평가 Phase 0 포함 |
| A-09 | 클라우드 동기화 기능은 Phase 3에서 구현 | 중간 | MVP 범위 조정 |

---

## 3. 요구사항 (Requirements) - EARS 형식

### 3.1 Ubiquitous (시스템 전역) 요구사항

> 시스템은 **항상** [동작]해야 한다

| ID | 요구사항 |
|----|----------|
| U-01 | 시스템은 **항상** Claude Code 세션 파일(~/.claude/projects/*/sessions/*.jsonl)을 읽을 수 있어야 한다 |
| U-02 | 시스템은 **항상** UTF-8 인코딩을 사용하여 모든 텍스트를 처리해야 한다 |
| U-03 | 시스템은 **항상** 사용자의 홈 디렉토리(~) 경로를 올바르게 해석해야 한다 |
| U-04 | 시스템은 **항상** 세션 데이터를 읽기 전용으로 처리하고 원본 JSONL 파일을 수정하지 않아야 한다 |
| U-05 | 시스템은 **항상** 설정 및 메타데이터를 ~/.config/cmdtrace/ 디렉토리에 저장해야 한다 |

### 3.2 Event-Driven (이벤트 기반) 요구사항

> **WHEN** [이벤트] **THEN** [동작]

| ID | 이벤트 | 동작 |
|----|--------|------|
| E-01 | **WHEN** 사용자가 검색 쿼리를 입력 **THEN** 시스템은 500ms 이내에 필터링된 세션 목록을 표시해야 한다 |
| E-02 | **WHEN** 사용자가 세션을 선택 **THEN** 시스템은 해당 세션의 전체 대화 내용을 상세 뷰에 표시해야 한다 |
| E-03 | **WHEN** 사용자가 내보내기 버튼 클릭 **THEN** 시스템은 Markdown, JSON, Plain Text, HTML 형식 옵션을 제공해야 한다 |
| E-04 | **WHEN** 사용자가 세션 재개 버튼 클릭 **THEN** 시스템은 선택된 터미널 에뮬레이터에서 claude --resume 명령을 실행해야 한다 |
| E-05 | **WHEN** 새로운 세션 파일이 감지됨 **THEN** 시스템은 세션 목록을 자동으로 갱신해야 한다 |
| E-06 | **WHEN** 사용자가 태그를 생성/수정/삭제 **THEN** 시스템은 태그 데이터베이스를 즉시 저장해야 한다 |

### 3.3 State-Driven (상태 기반) 요구사항

> **IF** [조건] **THEN** [동작]

| ID | 조건 | 동작 |
|----|------|------|
| S-01 | **IF** 세션 목록이 비어있음 **THEN** 시스템은 "세션이 없습니다" 안내 메시지와 Claude Code 설치 가이드를 표시해야 한다 |
| S-02 | **IF** 검색 결과가 없음 **THEN** 시스템은 검색 조건 완화를 제안하는 도움말을 표시해야 한다 |
| S-03 | **IF** ccusage가 설치되지 않음 **THEN** 시스템은 사용량 모니터링 기능을 비활성화하고 설치 안내를 표시해야 한다 |
| S-04 | **IF** claude-monitor가 설치되지 않음 **THEN** 시스템은 TUI 모니터링 버튼을 숨겨야 한다 |
| S-05 | **IF** 다크 모드가 활성화됨 **THEN** 시스템은 GNOME/KDE 시스템 테마를 따라야 한다 |

### 3.4 Unwanted (금지) 요구사항

> 시스템은 [동작]**하지 않아야 한다**

| ID | 금지 동작 |
|----|----------|
| N-01 | 시스템은 원본 JSONL 세션 파일을 **수정하지 않아야 한다** |
| N-02 | 시스템은 API 키를 평문으로 **저장하지 않아야 한다** |
| N-03 | 시스템은 사용자 동의 없이 네트워크 요청을 **보내지 않아야 한다** |
| N-04 | 시스템은 세션 데이터를 외부 서버로 **전송하지 않아야 한다** (클라우드 동기화 제외) |
| N-05 | 시스템은 홈 디렉토리 외부의 파일을 **읽거나 쓰지 않아야 한다** |

### 3.5 Optional (선택적) 요구사항

> **가능하면** [동작] 제공

| ID | 선택적 기능 |
|----|-------------|
| O-01 | **가능하면** OpenCode 세션 (~/.opencode/sessions/) 지원 제공 |
| O-02 | **가능하면** Antigravity 세션 (~/.antigravity/sessions/) 지원 제공 |
| O-03 | **가능하면** AI 기반 세션 요약 기능 제공 (OpenAI, Anthropic, Gemini API) |
| O-04 | **가능하면** 세션 비교 기능 (Side-by-Side Diff) 제공 |
| O-05 | **가능하면** 통계 대시보드 (30일 활동 차트, 프로젝트 분포) 제공 |
| O-06 | **가능하면** 클라우드 동기화 (Firebase/Supabase) 제공 |
| O-07 | **가능하면** 키보드 단축키 커스터마이징 제공 |

---

## 4. 명세 (Specifications)

### 4.1 UI 아키텍처

```
+------------------------------------------------------------------+
|  CmdTrace for Linux                                    [_][□][X] |
+------------------------------------------------------------------+
|  [Sessions] [Dashboard] [Settings]                               |
+------------------------------------------------------------------+
|  +----------------+  +------------------------------------------+|
|  | Search: [____] |  | Session Detail                           ||
|  +----------------+  |                                          ||
|  | ○ All Sessions |  | Title: JWT 인증 구현                     ||
|  | ○ Favorites    |  | Project: api-server                      ||
|  | ○ Recent       |  | Tags: [backend] [auth]                   ||
|  +----------------+  |                                          ||
|  | Session List   |  | +--------------------------------------+ ||
|  | +------------+ |  | | User: JWT 토큰 생성 방법 알려줘      | ||
|  | | JWT 인증.. | |  | +--------------------------------------+ ||
|  | | API 설계.. | |  | | Assistant: JWT 토큰을 생성하려면... | ||
|  | | DB 스키마. | |  | +--------------------------------------+ ||
|  | +------------+ |  |                                          ||
|  +----------------+  +------------------------------------------+|
+------------------------------------------------------------------+
|  Sessions: 42 | Messages: 1,234 | Last Updated: 2 min ago        |
+------------------------------------------------------------------+
```

### 4.2 디렉토리 구조

```
~/.config/cmdtrace/
├── settings.json           # 애플리케이션 설정
├── session-metadata.json   # 커스텀 이름, 즐겨찾기
├── tag-database.json       # 태그 정의
└── summaries.json          # AI 생성 요약

~/.local/share/cmdtrace/
├── cache/                  # 세션 캐시
└── logs/                   # 애플리케이션 로그

~/.local/bin/
└── cmdtrace                # 실행 바이너리 (또는 /usr/bin/)
```

### 4.3 검색 연산자 명세

| 연산자 | 문법 | 예시 | 설명 |
|--------|------|------|------|
| content: | `content:<keyword>` | `content:JWT` | 대화 내용 검색 |
| title: | `title:<keyword>` | `title:인증` | 세션 제목 검색 |
| tag: | `tag:<tagname>` | `tag:backend` | 태그 필터링 |
| project: | `project:<name>` | `project:api-server` | 프로젝트별 필터링 |
| date: | `date:<range>` | `date:week` | 날짜 범위 필터 |
| regex: | `regex:<pattern>` | `regex:JWT.*token` | 정규식 검색 |
| messages: | `messages:<count>` | `messages:>10` | 메시지 개수 필터 |

### 4.4 배포 패키지 명세

#### DEB 패키지 (Ubuntu/Debian)

```
Package: cmdtrace
Version: 1.0.0
Architecture: amd64
Maintainer: CMDSPACE <johnfkoo951@gmail.com>
Depends: libgtk-4-1 (>= 4.0), libadwaita-1-0 (>= 1.4), python3-matplotlib
Section: utils
Priority: optional
Homepage: https://github.com/johnfkoo951/CmdTrace
Description: AI CLI 대화 내역 관리 도구
 Claude Code, OpenCode 등 AI CLI 도구의 세션을 관리하고
 검색할 수 있는 데스크톱 애플리케이션입니다.
```

#### 설치 경로

| 파일 | 경로 |
|------|------|
| 바이너리 | /usr/bin/cmdtrace |
| 데스크톱 엔트리 | /usr/share/applications/cmdtrace.desktop |
| 아이콘 | /usr/share/icons/hicolor/256x256/apps/cmdtrace.png |
| 문서 | /usr/share/doc/cmdtrace/ |

---

## 5. 추적성 태그

### 관련 문서

- `product.md`: 제품 요구사항 참조
- `tech.md`: 기술 스택 및 포팅 평가
- `structure.md`: 프로젝트 구조 참조

### 관련 SPEC

- (현재 없음 - 첫 번째 SPEC)

### 테스트 매핑

| 요구사항 ID | 테스트 케이스 |
|-------------|---------------|
| U-01 | TC-SESSION-READ-001 ~ 003 |
| E-01 | TC-SEARCH-PERF-001 |
| E-02 | TC-SESSION-DETAIL-001 |
| S-01 | TC-EMPTY-STATE-001 |
| N-01 | TC-READONLY-001 |

---

## 6. 변경 이력

| 버전 | 날짜 | 작성자 | 변경 내용 |
|------|------|--------|-----------|
| 1.0.0 | 2026-01-16 | manager-spec | 초기 SPEC 작성 |
