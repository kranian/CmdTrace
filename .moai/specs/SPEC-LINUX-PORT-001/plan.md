# SPEC-LINUX-PORT-001: 구현 계획

## 메타데이터

| 항목 | 내용 |
|------|------|
| **SPEC ID** | SPEC-LINUX-PORT-001 |
| **관련 문서** | [spec.md](./spec.md), [acceptance.md](./acceptance.md) |
| **작성일** | 2026-01-16 |
| **최종 수정** | 2026-01-16 |

---

## 1. 마일스톤 계획

### 우선순위 기반 마일스톤

```
Phase 0: 기술 평가 및 환경 구축      [Priority: Critical]
    ↓
Phase 1: CLI 코어 (MVP)              [Priority: High]
    ↓
Phase 2: GTK UI (기본 기능)          [Priority: High]
    ↓
Phase 3: 고급 기능                   [Priority: Medium]
    ↓
Phase 4: 배포 및 패키징              [Priority: Medium]
```

---

## 2. Phase 0: 기술 평가 및 환경 구축 (Primary Goal)

### 목표

GTK+ Swift 바인딩 평가 및 Linux 개발 환경 구축

### 작업 목록

| ID | 작업 | 우선순위 | 의존성 |
|----|------|----------|--------|
| P0-01 | Ubuntu 22.04 개발 환경 구축 | Critical | - |
| P0-02 | Swift for Linux 설치 및 검증 | Critical | P0-01 |
| P0-03 | GTK+ 4 개발 라이브러리 설치 | Critical | P0-01 |
| P0-04 | SwiftGtk 바인딩 평가 (POC) | Critical | P0-02, P0-03 |
| P0-05 | 기존 모델 코드 Linux 컴파일 테스트 | High | P0-02 |
| P0-06 | 대안 평가: Rust + GTK (gtk-rs) | Medium | P0-04 실패 시 |

### 기술 평가 기준

| 평가 항목 | 최소 기준 | 권장 기준 |
|-----------|-----------|-----------|
| SwiftGtk 안정성 | 컴파일 성공 | 예제 앱 동작 |
| Foundation API 호환성 | 코어 API 동작 | 전체 API 동작 |
| GTK+ 4 위젯 지원 | 기본 위젯 | 전체 위젯 |
| 빌드 시간 | < 10분 | < 5분 |

### 리스크 및 대응

| 리스크 | 확률 | 영향 | 대응 |
|--------|------|------|------|
| SwiftGtk 불안정 | 중간 | 높음 | Rust + GTK로 전환 |
| Foundation API 미지원 | 낮음 | 높음 | 네이티브 Linux API 사용 |
| 빌드 복잡성 | 중간 | 중간 | Docker 빌드 환경 |

---

## 3. Phase 1: CLI 코어 (MVP) (Primary Goal)

### 목표

세션 읽기, 검색, 내보내기 기능의 CLI 버전 구현

### 작업 목록

| ID | 작업 | 우선순위 | 의존성 |
|----|------|----------|--------|
| P1-01 | 프로젝트 구조 설계 (Swift Package) | Critical | P0 완료 |
| P1-02 | 데이터 모델 포팅 (Session, Message) | Critical | P1-01 |
| P1-03 | JSONL 파싱 서비스 포팅 | Critical | P1-02 |
| P1-04 | 검색 엔진 포팅 (연산자 포함) | High | P1-03 |
| P1-05 | CLI 인터페이스 구현 | High | P1-04 |
| P1-06 | 내보내기 기능 (Markdown, JSON) | Medium | P1-03 |
| P1-07 | 설정 파일 관리 | Medium | P1-01 |
| P1-08 | 단위 테스트 작성 | High | P1-02 ~ P1-06 |

### CLI 명령 명세

```bash
# 세션 목록
cmdtrace list [--project <name>] [--tag <tag>] [--limit <n>]

# 세션 검색
cmdtrace search <query> [--format json|table]

# 세션 상세
cmdtrace show <session-id>

# 내보내기
cmdtrace export <session-id> --format <md|json|txt|html> --output <file>

# 세션 재개
cmdtrace resume <session-id> [--terminal <app>]
```

### 출력 예시

```
$ cmdtrace list --limit 3
ID                                    TITLE                   MESSAGES  DATE
01JHHK9X2MPQR5...                    JWT 인증 구현            42        2026-01-15
01JHHK8Y3NQRS6...                    API 설계                 28        2026-01-14
01JHHK7Z4ORST7...                    DB 스키마                35        2026-01-13

$ cmdtrace search "content:JWT tag:backend"
Found 5 sessions matching query
...
```

---

## 4. Phase 2: GTK UI (기본 기능) (Secondary Goal)

### 목표

세션 브라우저 GUI 구현 (GTK+ 4 + Libadwaita)

### 작업 목록

| ID | 작업 | 우선순위 | 의존성 |
|----|------|----------|--------|
| P2-01 | GTK 앱 스켈레톤 생성 | Critical | P1 완료 |
| P2-02 | 메인 윈도우 레이아웃 | Critical | P2-01 |
| P2-03 | 사이드바 (세션 리스트) | High | P2-02 |
| P2-04 | 검색 바 UI | High | P2-03 |
| P2-05 | 세션 상세 뷰 | High | P2-02 |
| P2-06 | 메시지 렌더링 뷰 | High | P2-05 |
| P2-07 | 태그 관리 UI | Medium | P2-03 |
| P2-08 | 설정 다이얼로그 | Medium | P2-01 |
| P2-09 | 키보드 단축키 | Medium | P2-02 |
| P2-10 | 다크 모드 지원 | Medium | P2-01 |

### UI 컴포넌트 매핑

| macOS (SwiftUI) | Linux (GTK+ 4) |
|-----------------|----------------|
| NavigationSplitView | AdwNavigationSplitView |
| List | GtkListView |
| Text | GtkLabel |
| TextField | GtkEntry |
| Button | GtkButton |
| Menu | GtkPopoverMenu |
| Alert | AdwMessageDialog |

### 아키텍처

```
┌─────────────────────────────────────────────────────┐
│                    GTK Application                   │
├─────────────────────────────────────────────────────┤
│  ┌─────────────┐  ┌─────────────┐  ┌─────────────┐ │
│  │   Views     │  │  ViewModels │  │   Models    │ │
│  │  (GTK UI)   │←→│  (State)    │←→│  (Swift)    │ │
│  └─────────────┘  └─────────────┘  └─────────────┘ │
├─────────────────────────────────────────────────────┤
│  ┌─────────────────────────────────────────────────┐│
│  │              Services Layer                      ││
│  │  SessionService | SearchService | ConfigService ││
│  └─────────────────────────────────────────────────┘│
├─────────────────────────────────────────────────────┤
│  ┌─────────────────────────────────────────────────┐│
│  │              File System / External Tools        ││
│  │  ~/.claude/ | ccusage | claude-monitor          ││
│  └─────────────────────────────────────────────────┘│
└─────────────────────────────────────────────────────┘
```

---

## 5. Phase 3: 고급 기능 (Tertiary Goal)

### 목표

통계 대시보드, 터미널 통합, 선택적 클라우드 동기화

### 작업 목록

| ID | 작업 | 우선순위 | 의존성 |
|----|------|----------|--------|
| P3-01 | 통계 대시보드 UI | High | P2 완료 |
| P3-02 | matplotlib 차트 통합 | High | P3-01 |
| P3-03 | 30일 활동 차트 | Medium | P3-02 |
| P3-04 | 프로젝트 분포 차트 | Medium | P3-02 |
| P3-05 | 터미널 통합 (D-Bus) | Medium | P2 완료 |
| P3-06 | gnome-terminal 지원 | Medium | P3-05 |
| P3-07 | konsole 지원 | Low | P3-05 |
| P3-08 | alacritty 지원 | Low | P3-05 |
| P3-09 | AI 요약 기능 | Low | P2 완료 |
| P3-10 | 세션 비교 기능 | Low | P2-05 |

### 차트 통합 방식

```python
# Python matplotlib 스크립트
# cmdtrace-chart.py

import matplotlib.pyplot as plt
import json
import sys

def render_activity_chart(data_path, output_path):
    with open(data_path) as f:
        data = json.load(f)

    plt.figure(figsize=(10, 4))
    plt.bar(data['dates'], data['counts'])
    plt.title('30일 활동')
    plt.savefig(output_path)

if __name__ == '__main__':
    render_activity_chart(sys.argv[1], sys.argv[2])
```

```swift
// Swift에서 Python 스크립트 호출
func renderChart(data: ChartData) async throws -> URL {
    let dataPath = tempDirectory.appendingPathComponent("chart-data.json")
    try JSONEncoder().encode(data).write(to: dataPath)

    let outputPath = tempDirectory.appendingPathComponent("chart.png")

    let process = Process()
    process.executableURL = URL(fileURLWithPath: "/usr/bin/python3")
    process.arguments = ["cmdtrace-chart.py", dataPath.path, outputPath.path]
    try process.run()
    process.waitUntilExit()

    return outputPath
}
```

---

## 6. Phase 4: 배포 및 패키징 (Final Goal)

### 목표

DEB/RPM 패키지 생성 및 배포

### 작업 목록

| ID | 작업 | 우선순위 | 의존성 |
|----|------|----------|--------|
| P4-01 | 빌드 스크립트 작성 | Critical | P3 완료 |
| P4-02 | DEB 패키지 구성 | Critical | P4-01 |
| P4-03 | 데스크톱 엔트리 작성 | High | P4-02 |
| P4-04 | 아이콘 세트 생성 | Medium | P4-02 |
| P4-05 | man 페이지 작성 | Medium | P4-02 |
| P4-06 | RPM 패키지 구성 (선택) | Low | P4-01 |
| P4-07 | AppImage 생성 (선택) | Low | P4-01 |
| P4-08 | GitHub Release 자동화 | Medium | P4-02 |
| P4-09 | 설치 문서 작성 | High | P4-02 |
| P4-10 | 릴리즈 테스트 | Critical | P4-02 |

### 빌드 스크립트

```bash
#!/bin/bash
# build-linux.sh

set -e

VERSION="1.0.0"
ARCH="amd64"

# 빌드
swift build -c release

# DEB 디렉토리 구조 생성
mkdir -p build/deb/DEBIAN
mkdir -p build/deb/usr/bin
mkdir -p build/deb/usr/share/applications
mkdir -p build/deb/usr/share/icons/hicolor/256x256/apps

# 파일 복사
cp .build/release/cmdtrace build/deb/usr/bin/
cp resources/cmdtrace.desktop build/deb/usr/share/applications/
cp resources/cmdtrace.png build/deb/usr/share/icons/hicolor/256x256/apps/

# control 파일 생성
cat > build/deb/DEBIAN/control << EOF
Package: cmdtrace
Version: ${VERSION}
Architecture: ${ARCH}
Maintainer: CMDSPACE <johnfkoo951@gmail.com>
Depends: libgtk-4-1 (>= 4.0), libadwaita-1-0 (>= 1.4)
Section: utils
Priority: optional
Homepage: https://github.com/johnfkoo951/CmdTrace
Description: AI CLI 대화 내역 관리 도구
EOF

# DEB 패키지 생성
dpkg-deb --build build/deb cmdtrace_${VERSION}_${ARCH}.deb
```

### 데스크톱 엔트리

```ini
[Desktop Entry]
Name=CmdTrace
Comment=AI CLI 대화 내역 관리 도구
Exec=cmdtrace
Icon=cmdtrace
Terminal=false
Type=Application
Categories=Development;Utility;
Keywords=Claude;AI;CLI;Session;
```

---

## 7. 기술 의존성

### 필수 패키지

| 패키지 | 버전 | 설치 명령 |
|--------|------|-----------|
| Swift | 5.9+ | `apt install swift` (또는 swift.org에서 다운로드) |
| GTK+ 4 dev | 4.0+ | `apt install libgtk-4-dev` |
| Libadwaita dev | 1.4+ | `apt install libadwaita-1-dev` |
| Python 3 | 3.10+ | `apt install python3` |
| matplotlib | 3.8+ | `pip install matplotlib` |
| libsecret dev | 0.20+ | `apt install libsecret-1-dev` |

### 빌드 의존성

```bash
# Ubuntu 22.04/24.04 빌드 환경 설정
sudo apt update
sudo apt install -y \
    build-essential \
    libgtk-4-dev \
    libadwaita-1-dev \
    libsecret-1-dev \
    python3-matplotlib \
    pkg-config
```

### Swift 패키지 의존성 (예상)

```swift
// Package.swift
let package = Package(
    name: "CmdTrace",
    platforms: [
        .macOS(.v14)  // macOS 빌드용
        // Linux는 플랫폼 제약 없음
    ],
    dependencies: [
        .package(url: "https://github.com/rhx/SwiftGtk.git", from: "4.0.0"),
        .package(url: "https://github.com/apple/swift-argument-parser.git", from: "1.3.0"),
    ],
    targets: [
        .executableTarget(
            name: "cmdtrace-cli",
            dependencies: [
                .product(name: "ArgumentParser", package: "swift-argument-parser"),
            ]
        ),
        .executableTarget(
            name: "cmdtrace",
            dependencies: [
                .product(name: "Gtk", package: "SwiftGtk"),
            ]
        ),
    ]
)
```

---

## 8. 리스크 분석

### 기술적 리스크

| 리스크 | 확률 | 영향도 | 완화 전략 |
|--------|------|--------|-----------|
| SwiftGtk 바인딩 불안정 | 중간 | 높음 | Phase 0에서 조기 평가, Rust 대안 준비 |
| Foundation API 차이 | 낮음 | 중간 | 조건부 컴파일 (#if os(Linux)) |
| GTK 테마 불일치 | 낮음 | 낮음 | Libadwaita로 표준화 |
| 빌드 시간 증가 | 중간 | 낮음 | 증분 빌드, ccache 사용 |

### 일정 리스크

| 리스크 | 확률 | 영향도 | 완화 전략 |
|--------|------|--------|-----------|
| GTK 학습 곡선 | 높음 | 중간 | 프로토타입 우선, 문서 참조 |
| 예상치 못한 호환성 문제 | 중간 | 중간 | 단계별 검증, 롤백 계획 |
| 외부 의존성 변경 | 낮음 | 중간 | 버전 고정, 정기 업데이트 |

---

## 9. 품질 기준

### 코드 품질

- 테스트 커버리지: 80% 이상
- 린터: SwiftLint 통과
- 문서화: 공개 API 100% 문서화

### 성능 기준

| 지표 | 목표 |
|------|------|
| 앱 시작 시간 | < 2초 |
| 검색 응답 시간 | < 500ms |
| 메모리 사용량 | < 200MB |
| 세션 로딩 (100개) | < 1초 |

### 사용자 경험

- GNOME HIG 준수
- 키보드 탐색 완전 지원
- 스크린 리더 호환성
- 다국어 지원 (한국어, 영어)

---

## 10. 변경 이력

| 버전 | 날짜 | 작성자 | 변경 내용 |
|------|------|--------|-----------|
| 1.0.0 | 2026-01-16 | manager-spec | 초기 계획 작성 |
