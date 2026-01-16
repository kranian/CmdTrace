# SPEC-KDE-UI-001 구현 계획

## 개요

| 항목 | 내용 |
|------|------|
| SPEC ID | SPEC-KDE-UI-001 |
| 예상 기간 | 6-9주 |
| 우선순위 | High |
| 복잡도 | Medium-High |

---

## 구현 단계

### Phase 1: 기반 구축 (1-2주)

#### 1.1 프로젝트 초기화
- [ ] `cmdtrace-kde/` 디렉토리 구조 생성
- [ ] Python 패키지 설정 (`pyproject.toml`, `setup.py`)
- [ ] Kirigami 프로젝트 템플릿 설정
- [ ] CMakeLists.txt 작성 (KDE 빌드 시스템)

#### 1.2 Python D-Bus 서비스 구현
- [ ] `org.cmdtrace.Service` D-Bus 인터페이스 정의
- [ ] `cli_bridge.py` - cmdtrace-cli 래퍼 구현
  ```python
  def list_sessions(format="json") -> List[Session]
  def get_session(session_id, insights=False, messages=False) -> SessionDetail
  def search(query) -> List[Session]
  ```
- [ ] `dbus_service.py` - D-Bus 서비스 노출
- [ ] 서비스 자동 시작 설정 (D-Bus 서비스 파일)

#### 1.3 기본 QML 구조
- [ ] `Main.qml` - Kirigami.ApplicationWindow 설정
- [ ] 페이지 네비게이션 구조 (PagePool, StackView)
- [ ] D-Bus 연결 헬퍼 구현

**검증 기준:**
- D-Bus 서비스가 `dbus-send`로 호출 가능
- 기본 Kirigami 윈도우가 실행됨

---

### Phase 2: 핵심 UI 구현 (2-3주)

#### 2.1 세션 목록 (REQ-001)
- [ ] `SessionListPage.qml` 구현
- [ ] `SessionCard.qml` 컴포넌트
- [ ] ListView + Model 바인딩
- [ ] 무한 스크롤 (IncrementalLoadingModel)
- [ ] 정렬 옵션 UI

#### 2.2 세션 상세 보기 (REQ-003)
- [ ] `DetailPage.qml` 구현
- [ ] `MessageBubble.qml` 컴포넌트
- [ ] 마크다운 렌더링 (TextArea + HTML)
- [ ] 코드 블록 구문 강조
- [ ] 스크롤 위치 유지

#### 2.3 검색 기능 (REQ-002)
- [ ] 검색 바 UI (Kirigami.SearchField)
- [ ] 검색 연산자 파싱 로직
- [ ] 실시간 검색 결과 표시
- [ ] 검색 히스토리

#### 2.4 태그 관리 (REQ-004, REQ-005)
- [ ] 태그 선택 다이얼로그
- [ ] 태그 생성/편집 UI
- [ ] 즐겨찾기/고정 토글 버튼
- [ ] 메타데이터 저장 (`~/.config/cmdtrace/metadata.json`)

**검증 기준:**
- 세션 목록이 정상 표시됨
- 검색이 즉시 반응함
- 태그 변경이 저장됨

---

### Phase 3: 대시보드 및 통계 (1-2주)

#### 3.1 사용량 모니터링 (REQ-006)
- [ ] `DashboardPage.qml` 구현
- [ ] `UsageChart.qml` - QtCharts 통합
- [ ] 토큰 사용량 바 차트
- [ ] 비용 추이 라인 차트
- [ ] 모델별 사용량 파이 차트

#### 3.2 세션 통계 (REQ-007)
- [ ] 30일 활동 히트맵
- [ ] 프로젝트별 세션 분포
- [ ] 태그 사용 빈도
- [ ] ccusage/claude-monitor 연동 (선택사항)

#### 3.3 설정 페이지
- [ ] `SettingsPage.qml` 구현
- [ ] CLI 경로 설정
- [ ] 터미널 앱 선택
- [ ] AI 프로바이더 설정
- [ ] 테마/외관 설정

**검증 기준:**
- 차트가 정상 렌더링됨
- 설정 변경이 즉시 적용됨

---

### Phase 4: KDE 통합 (1-2주)

#### 4.1 시스템 트레이 (REQ-010)
- [ ] KStatusNotifierItem 구현
- [ ] 트레이 메뉴 (최근 세션, 설정)
- [ ] 최소화 시 트레이로 숨기기

#### 4.2 KDE 알림 (REQ-011)
- [ ] KNotifications 연동
- [ ] 새 세션 감지 알림
- [ ] 사용량 임계값 알림

#### 4.3 KRunner 통합 (REQ-012)
- [ ] KRunner 플러그인 작성
- [ ] 세션 검색 쿼리 매칭
- [ ] 결과 클릭 시 앱 실행

#### 4.4 전역 단축키 (REQ-013)
- [ ] KGlobalAccel 연동
- [ ] 기본 단축키 등록
- [ ] 설정에서 변경 가능

#### 4.5 세션 재개 (REQ-008)
- [ ] Konsole D-Bus 연동
- [ ] 터미널 앱 선택 로직
- [ ] 명령어 실행 래퍼

**검증 기준:**
- 시스템 트레이 아이콘 표시
- KRunner에서 세션 검색 가능
- 전역 단축키 동작

---

### Phase 5: 패키징 및 배포 (1주)

#### 5.1 DEB 패키지
- [ ] `debian/` 디렉토리 구성
- [ ] control 파일 작성
- [ ] postinst/prerm 스크립트
- [ ] D-Bus 서비스 자동 설치
- [ ] Docker 빌드 스크립트 (SPEC-DOCKER-DEB-001 참조)

#### 5.2 Flatpak 패키지
- [ ] `org.cmdtrace.kde.yaml` 매니페스트
- [ ] Flathub 제출 준비
- [ ] 샌드박스 권한 설정

#### 5.3 문서화
- [ ] README.md 작성
- [ ] 설치 가이드
- [ ] 사용자 매뉴얼
- [ ] 개발자 가이드

**검증 기준:**
- DEB 패키지 설치 성공
- Flatpak 빌드 성공
- 문서 완성

---

## 기술 스택

| 분야 | 기술 | 버전 |
|------|------|------|
| UI 프레임워크 | Kirigami + QML | 5.100+ |
| 언어 | Python, QML | 3.10+, Qt 6 |
| IPC | D-Bus (pydbus) | 0.6+ |
| 차트 | QtCharts | 6.4+ |
| 알림 | KNotifications | 5.100+ |
| 빌드 | CMake, meson | 3.20+ |
| 패키징 | dpkg, flatpak-builder | - |

---

## 의존성 설치 (개발 환경)

```bash
# Ubuntu/Kubuntu 22.04+
sudo apt install \
    python3-dev python3-pip python3-venv \
    python3-pydbus python3-gi \
    qml6-module-qtquick qml6-module-qtcharts \
    kirigami2-dev extra-cmake-modules \
    libkf5notifications-dev libkf5globalaccel-dev \
    gettext

# Python 의존성
pip install pydbus PyGObject
```

---

## 위험 요소 및 완화 방안

| 위험 | 영향 | 완화 방안 |
|------|------|-----------|
| cmdtrace-cli 미설치 | 높음 | 경고 표시 + 설치 안내 |
| D-Bus 서비스 충돌 | 중간 | 고유 서비스명 사용 |
| Qt 버전 호환성 | 중간 | Qt 6.4+ 최소 요구 |
| 성능 문제 (대용량 세션) | 중간 | 가상 스크롤, 페이지네이션 |

---

## 마일스톤

| 마일스톤 | 예상 완료 | 산출물 |
|----------|-----------|--------|
| M1: 기반 구축 | Week 2 | D-Bus 서비스 + 기본 UI |
| M2: 핵심 기능 | Week 5 | 세션 목록/상세/검색/태그 |
| M3: 대시보드 | Week 7 | 사용량 차트 + 통계 |
| M4: KDE 통합 | Week 8 | 트레이/알림/KRunner |
| M5: 배포 준비 | Week 9 | DEB/Flatpak + 문서 |

---

## 테스트 전략

### 단위 테스트
- Python D-Bus 서비스 테스트 (pytest)
- CLI 브릿지 모킹 테스트

### 통합 테스트
- D-Bus 인터페이스 테스트
- UI 자동화 테스트 (AT-SPI)

### 수동 테스트
- KDE Plasma 환경 기능 검증
- 다양한 세션 크기 성능 테스트
- 접근성 검증
