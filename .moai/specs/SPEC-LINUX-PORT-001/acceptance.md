# SPEC-LINUX-PORT-001: 인수 기준

## 메타데이터

| 항목 | 내용 |
|------|------|
| **SPEC ID** | SPEC-LINUX-PORT-001 |
| **관련 문서** | [spec.md](./spec.md), [plan.md](./plan.md) |
| **작성일** | 2026-01-16 |
| **최종 수정** | 2026-01-16 |

---

## 1. Phase 0 인수 기준: 기술 평가 및 환경 구축

### TC-P0-001: Swift for Linux 설치 검증

```gherkin
Feature: Swift for Linux 환경 구축
  개발자로서
  Linux에서 Swift 코드를 컴파일하기 위해
  Swift 컴파일러가 올바르게 설치되어야 한다

  Scenario: Swift 버전 확인
    Given Ubuntu 22.04 또는 24.04 시스템이 준비됨
    When "swift --version" 명령을 실행
    Then Swift 버전이 5.9 이상으로 표시됨

  Scenario: Swift 패키지 빌드 테스트
    Given Swift가 설치됨
    And 테스트용 Swift 패키지가 준비됨
    When "swift build" 명령을 실행
    Then 빌드가 에러 없이 완료됨
    And 실행 파일이 .build/debug/ 디렉토리에 생성됨
```

### TC-P0-002: GTK+ 4 개발 환경 검증

```gherkin
Feature: GTK+ 4 개발 환경 구축
  개발자로서
  GTK 기반 UI를 개발하기 위해
  GTK+ 4 개발 라이브러리가 설치되어야 한다

  Scenario: GTK+ 4 라이브러리 설치 확인
    Given Ubuntu 시스템이 준비됨
    When "pkg-config --modversion gtk4" 명령을 실행
    Then GTK 버전이 4.0 이상으로 표시됨

  Scenario: Libadwaita 설치 확인
    Given GTK+ 4가 설치됨
    When "pkg-config --modversion libadwaita-1" 명령을 실행
    Then Libadwaita 버전이 1.4 이상으로 표시됨
```

### TC-P0-003: SwiftGtk 바인딩 평가

```gherkin
Feature: SwiftGtk 바인딩 동작 검증
  개발자로서
  Swift에서 GTK UI를 구현하기 위해
  SwiftGtk 바인딩이 올바르게 동작해야 한다

  Scenario: SwiftGtk Hello World 빌드
    Given SwiftGtk 의존성이 Package.swift에 추가됨
    And 간단한 GTK 윈도우 코드가 작성됨
    When "swift build" 명령을 실행
    Then 빌드가 에러 없이 완료됨

  Scenario: SwiftGtk 윈도우 표시
    Given SwiftGtk Hello World 앱이 빌드됨
    When 앱을 실행
    Then GTK 윈도우가 화면에 표시됨
    And 윈도우 타이틀이 올바르게 표시됨
```

### TC-P0-004: 기존 모델 코드 호환성 테스트

```gherkin
Feature: macOS 코드의 Linux 호환성
  개발자로서
  코드 재사용을 극대화하기 위해
  기존 Swift 모델 코드가 Linux에서 컴파일되어야 한다

  Scenario: Session 모델 컴파일
    Given Session.swift 파일이 준비됨
    And SwiftUI import가 제거됨
    When Linux에서 컴파일 시도
    Then 컴파일이 성공함

  Scenario: Message 모델 컴파일
    Given Message.swift 파일이 준비됨
    When Linux에서 컴파일 시도
    Then 컴파일이 성공함

  Scenario: Foundation API 호환성
    Given JSONDecoder를 사용하는 코드가 준비됨
    When Linux에서 JSON 파싱 테스트 실행
    Then macOS와 동일한 결과가 반환됨
```

---

## 2. Phase 1 인수 기준: CLI 코어 (MVP)

### TC-P1-001: 세션 목록 표시

```gherkin
Feature: CLI 세션 목록
  사용자로서
  모든 Claude Code 세션을 확인하기 위해
  세션 목록을 조회할 수 있어야 한다

  Scenario: 기본 세션 목록 조회
    Given Claude Code 세션 파일이 ~/.claude/projects/에 존재함
    When "cmdtrace list" 명령을 실행
    Then 세션 목록이 테이블 형식으로 표시됨
    And 각 세션의 ID, 제목, 메시지 수, 날짜가 표시됨

  Scenario: 세션 개수 제한
    Given 10개 이상의 세션이 존재함
    When "cmdtrace list --limit 5" 명령을 실행
    Then 최대 5개의 세션만 표시됨

  Scenario: 프로젝트별 필터링
    Given 여러 프로젝트의 세션이 존재함
    When "cmdtrace list --project api-server" 명령을 실행
    Then api-server 프로젝트의 세션만 표시됨

  Scenario: JSON 출력 형식
    Given 세션이 존재함
    When "cmdtrace list --format json" 명령을 실행
    Then 유효한 JSON 배열이 출력됨
```

### TC-P1-002: 세션 검색

```gherkin
Feature: CLI 세션 검색
  사용자로서
  특정 내용이 포함된 세션을 찾기 위해
  검색 기능을 사용할 수 있어야 한다

  Scenario: 키워드 검색
    Given "JWT"가 포함된 세션이 존재함
    When "cmdtrace search JWT" 명령을 실행
    Then "JWT"가 포함된 세션 목록이 표시됨

  Scenario: 검색 연산자 - content:
    Given 대화 내용에 "authentication"이 있는 세션이 존재함
    When "cmdtrace search content:authentication" 명령을 실행
    Then 해당 세션이 검색 결과에 포함됨

  Scenario: 검색 연산자 - tag:
    Given "backend" 태그가 붙은 세션이 존재함
    When "cmdtrace search tag:backend" 명령을 실행
    Then 태그가 일치하는 세션만 표시됨

  Scenario: 복합 검색
    Given 다양한 세션이 존재함
    When "cmdtrace search content:JWT tag:backend date:week" 명령을 실행
    Then 모든 조건을 만족하는 세션만 표시됨

  Scenario: 검색 성능
    Given 100개 이상의 세션이 존재함
    When 검색 쿼리를 실행
    Then 500ms 이내에 결과가 반환됨
```

### TC-P1-003: 세션 상세 조회

```gherkin
Feature: CLI 세션 상세 보기
  사용자로서
  특정 세션의 전체 대화 내용을 확인하기 위해
  세션 상세 정보를 조회할 수 있어야 한다

  Scenario: 세션 상세 조회
    Given 세션 ID가 "01JHHK9X2MPQR5ABC"인 세션이 존재함
    When "cmdtrace show 01JHHK9X2MPQR5ABC" 명령을 실행
    Then 세션의 메타데이터가 표시됨
    And 모든 대화 메시지가 순서대로 표시됨

  Scenario: 존재하지 않는 세션 조회
    Given 세션 ID "nonexistent"가 존재하지 않음
    When "cmdtrace show nonexistent" 명령을 실행
    Then "세션을 찾을 수 없습니다" 에러 메시지가 표시됨
    And 종료 코드가 1임
```

### TC-P1-004: 세션 내보내기

```gherkin
Feature: CLI 세션 내보내기
  사용자로서
  세션 내용을 다른 형식으로 저장하기 위해
  내보내기 기능을 사용할 수 있어야 한다

  Scenario: Markdown 내보내기
    Given 세션 ID가 "01JHHK9X2MPQR5ABC"인 세션이 존재함
    When "cmdtrace export 01JHHK9X2MPQR5ABC --format md --output session.md" 명령을 실행
    Then session.md 파일이 생성됨
    And 파일 내용이 유효한 Markdown 형식임
    And 모든 대화 내용이 포함됨

  Scenario: JSON 내보내기
    Given 세션이 존재함
    When "cmdtrace export <session-id> --format json --output session.json" 명령을 실행
    Then session.json 파일이 생성됨
    And 파일 내용이 유효한 JSON 형식임

  Scenario: Plain Text 내보내기
    Given 세션이 존재함
    When "cmdtrace export <session-id> --format txt --output session.txt" 명령을 실행
    Then session.txt 파일이 생성됨
    And 파일에 마크업 없이 대화 내용만 포함됨
```

### TC-P1-005: 설정 관리

```gherkin
Feature: CLI 설정 관리
  사용자로서
  앱 설정을 관리하기 위해
  설정 파일이 올바르게 처리되어야 한다

  Scenario: 기본 설정 생성
    Given ~/.config/cmdtrace/ 디렉토리가 존재하지 않음
    When cmdtrace를 처음 실행
    Then ~/.config/cmdtrace/ 디렉토리가 생성됨
    And settings.json 파일이 기본값으로 생성됨

  Scenario: 설정 로드
    Given 커스텀 설정이 ~/.config/cmdtrace/settings.json에 저장됨
    When cmdtrace를 실행
    Then 커스텀 설정이 올바르게 적용됨
```

---

## 3. Phase 2 인수 기준: GTK UI

### TC-P2-001: 메인 윈도우

```gherkin
Feature: GTK 메인 윈도우
  사용자로서
  그래픽 인터페이스를 통해 세션을 관리하기 위해
  메인 윈도우가 올바르게 표시되어야 한다

  Scenario: 앱 시작
    Given Ubuntu 데스크톱 환경이 준비됨
    When cmdtrace GUI 앱을 실행
    Then 메인 윈도우가 2초 이내에 표시됨
    And 윈도우 제목이 "CmdTrace"로 표시됨

  Scenario: 레이아웃 구성
    Given 앱이 실행됨
    When 메인 윈도우를 확인
    Then 사이드바 (세션 목록)가 왼쪽에 표시됨
    And 상세 뷰가 오른쪽에 표시됨

  Scenario: 윈도우 크기 조절
    Given 앱이 실행됨
    When 윈도우 크기를 조절
    Then 사이드바와 상세 뷰 비율이 유지됨
    And 최소 크기 제한이 적용됨 (800x600)
```

### TC-P2-002: 세션 목록 UI

```gherkin
Feature: GTK 세션 목록
  사용자로서
  세션을 시각적으로 탐색하기 위해
  세션 목록이 사이드바에 표시되어야 한다

  Scenario: 세션 목록 표시
    Given Claude Code 세션이 존재함
    When 앱을 실행
    Then 사이드바에 세션 목록이 표시됨
    And 각 세션의 제목과 날짜가 표시됨

  Scenario: 세션 선택
    Given 세션 목록이 표시됨
    When 세션 항목을 클릭
    Then 해당 세션이 선택됨
    And 상세 뷰에 세션 내용이 표시됨

  Scenario: 스크롤
    Given 20개 이상의 세션이 존재함
    When 세션 목록을 스크롤
    Then 부드럽게 스크롤됨
    And 모든 세션에 접근 가능함
```

### TC-P2-003: 검색 UI

```gherkin
Feature: GTK 검색 기능
  사용자로서
  특정 세션을 빠르게 찾기 위해
  검색 바를 사용할 수 있어야 한다

  Scenario: 검색 바 표시
    Given 앱이 실행됨
    When 사이드바를 확인
    Then 검색 입력 필드가 상단에 표시됨

  Scenario: 실시간 검색
    Given 검색 바에 포커스가 있음
    When "JWT"를 입력
    Then 500ms 이내에 필터링된 세션 목록이 표시됨
    And 검색어와 일치하는 세션만 표시됨

  Scenario: 검색 지우기
    Given 검색어가 입력됨
    When 검색 필드를 지움
    Then 전체 세션 목록이 다시 표시됨

  Scenario: 키보드 단축키
    Given 앱이 실행됨
    When Ctrl+F를 누름
    Then 검색 바에 포커스가 이동함
```

### TC-P2-004: 세션 상세 뷰

```gherkin
Feature: GTK 세션 상세 뷰
  사용자로서
  선택한 세션의 대화 내용을 확인하기 위해
  상세 뷰가 올바르게 표시되어야 한다

  Scenario: 대화 내용 표시
    Given 세션이 선택됨
    When 상세 뷰를 확인
    Then 세션의 모든 메시지가 표시됨
    And 사용자/어시스턴트 메시지가 구분됨

  Scenario: 코드 블록 표시
    Given 코드 블록이 포함된 메시지가 있음
    When 해당 메시지를 확인
    Then 코드 블록이 구문 강조 표시됨
    And 복사 버튼이 표시됨

  Scenario: 메시지 스크롤
    Given 긴 대화가 있는 세션이 선택됨
    When 상세 뷰를 스크롤
    Then 부드럽게 스크롤됨
    And 모든 메시지에 접근 가능함
```

### TC-P2-005: 다크 모드

```gherkin
Feature: GTK 다크 모드 지원
  사용자로서
  시스템 테마에 맞는 UI를 사용하기 위해
  다크 모드가 지원되어야 한다

  Scenario: 시스템 다크 모드 자동 감지
    Given GNOME 다크 모드가 활성화됨
    When cmdtrace를 실행
    Then 앱이 다크 테마로 표시됨

  Scenario: 라이트 모드
    Given GNOME 라이트 모드가 활성화됨
    When cmdtrace를 실행
    Then 앱이 라이트 테마로 표시됨

  Scenario: 테마 전환
    Given 앱이 실행 중임
    When 시스템 테마를 변경
    Then 앱 테마가 자동으로 변경됨
```

---

## 4. Phase 3 인수 기준: 고급 기능

### TC-P3-001: 통계 대시보드

```gherkin
Feature: 통계 대시보드
  사용자로서
  사용 패턴을 분석하기 위해
  통계 대시보드를 확인할 수 있어야 한다

  Scenario: 30일 활동 차트
    Given 최근 30일간 세션 데이터가 존재함
    When 대시보드 탭을 선택
    Then 30일 활동 막대 차트가 표시됨
    And 각 날짜별 세션/메시지 수가 표시됨

  Scenario: 프로젝트 분포 차트
    Given 여러 프로젝트의 세션이 존재함
    When 대시보드를 확인
    Then 프로젝트별 분포 파이 차트가 표시됨

  Scenario: 데이터 없음 상태
    Given 세션이 없음
    When 대시보드 탭을 선택
    Then "데이터가 없습니다" 메시지가 표시됨
```

### TC-P3-002: 터미널 통합

```gherkin
Feature: 터미널 통합
  사용자로서
  세션을 빠르게 재개하기 위해
  터미널에서 명령을 실행할 수 있어야 한다

  Scenario: gnome-terminal에서 세션 재개
    Given gnome-terminal이 설치됨
    And 세션이 선택됨
    When "터미널에서 재개" 버튼을 클릭
    Then gnome-terminal이 열림
    And "claude --resume <session-id>" 명령이 실행됨

  Scenario: 터미널 앱 선택
    Given 여러 터미널 앱이 설치됨
    When 설정에서 기본 터미널을 선택
    Then 선택한 터미널이 기본값으로 저장됨

  Scenario: 터미널 미설치 시
    Given gnome-terminal이 설치되지 않음
    When "터미널에서 재개" 버튼을 클릭
    Then "터미널 앱을 찾을 수 없습니다" 메시지가 표시됨
```

---

## 5. Phase 4 인수 기준: 배포

### TC-P4-001: DEB 패키지 설치

```gherkin
Feature: DEB 패키지 설치
  사용자로서
  쉽게 앱을 설치하기 위해
  DEB 패키지를 설치할 수 있어야 한다

  Scenario: dpkg를 통한 설치
    Given cmdtrace_1.0.0_amd64.deb 파일이 다운로드됨
    When "sudo dpkg -i cmdtrace_1.0.0_amd64.deb" 명령을 실행
    Then 설치가 성공적으로 완료됨
    And /usr/bin/cmdtrace 파일이 존재함

  Scenario: apt를 통한 의존성 해결
    Given DEB 패키지 설치 시 의존성 에러 발생
    When "sudo apt-get install -f" 명령을 실행
    Then 누락된 의존성이 자동으로 설치됨
    And cmdtrace가 정상 동작함

  Scenario: 데스크톱 엔트리 등록
    Given 패키지가 설치됨
    When GNOME 앱 메뉴를 확인
    Then "CmdTrace" 앱이 표시됨
    And 클릭 시 앱이 실행됨
```

### TC-P4-002: 패키지 제거

```gherkin
Feature: DEB 패키지 제거
  사용자로서
  앱을 정리하기 위해
  패키지를 제거할 수 있어야 한다

  Scenario: 패키지 제거
    Given cmdtrace가 설치됨
    When "sudo apt remove cmdtrace" 명령을 실행
    Then 패키지가 제거됨
    And /usr/bin/cmdtrace 파일이 삭제됨

  Scenario: 설정 보존
    Given cmdtrace가 설치됨
    And ~/.config/cmdtrace/에 설정이 저장됨
    When "sudo apt remove cmdtrace" 명령을 실행
    Then ~/.config/cmdtrace/ 디렉토리는 보존됨

  Scenario: 완전 제거
    Given cmdtrace가 설치됨
    When "sudo apt purge cmdtrace" 명령을 실행
    Then 패키지와 시스템 설정이 모두 제거됨
```

---

## 6. 비기능 요구사항 인수 기준

### TC-NFR-001: 성능

```gherkin
Feature: 성능 요구사항
  사용자로서
  빠른 반응을 경험하기 위해
  앱이 성능 기준을 충족해야 한다

  Scenario: 앱 시작 시간
    Given Ubuntu 데스크톱 환경이 준비됨
    When cmdtrace를 실행
    Then 2초 이내에 메인 윈도우가 표시됨

  Scenario: 세션 로딩 시간
    Given 100개의 세션이 존재함
    When 앱을 시작
    Then 1초 이내에 모든 세션 목록이 표시됨

  Scenario: 검색 응답 시간
    Given 100개 이상의 세션이 존재함
    When 검색 쿼리를 입력
    Then 500ms 이내에 결과가 표시됨

  Scenario: 메모리 사용량
    Given 앱이 1시간 동안 실행됨
    When 메모리 사용량을 측정
    Then 200MB를 초과하지 않음
```

### TC-NFR-002: 보안

```gherkin
Feature: 보안 요구사항
  사용자로서
  데이터를 안전하게 보호하기 위해
  앱이 보안 기준을 충족해야 한다

  Scenario: API 키 저장
    Given AI API 키가 설정됨
    When 설정 파일을 확인
    Then API 키가 평문으로 저장되지 않음
    And libsecret을 통해 암호화되어 저장됨

  Scenario: 읽기 전용 세션 처리
    Given 세션 파일이 존재함
    When 앱에서 세션을 조회/검색/내보내기
    Then 원본 JSONL 파일이 수정되지 않음

  Scenario: 네트워크 접근 제한
    Given 앱이 실행 중임
    When 네트워크 트래픽을 모니터링
    Then AI 요약 기능 외에는 네트워크 요청이 발생하지 않음
```

### TC-NFR-003: 접근성

```gherkin
Feature: 접근성 요구사항
  사용자로서
  다양한 방식으로 앱을 사용하기 위해
  접근성이 지원되어야 한다

  Scenario: 키보드 탐색
    Given 앱이 실행됨
    When Tab 키로 탐색
    Then 모든 UI 요소에 접근 가능함

  Scenario: 스크린 리더 호환
    Given Orca 스크린 리더가 활성화됨
    When 앱을 사용
    Then 모든 UI 요소가 읽혀짐

  Scenario: 고대비 모드
    Given GNOME 고대비 테마가 활성화됨
    When 앱을 실행
    Then 모든 텍스트와 요소가 명확하게 표시됨
```

---

## 7. 완료 정의 (Definition of Done)

### Phase 0 완료 조건

- [ ] Swift 5.9+가 Ubuntu에서 정상 동작 확인
- [ ] GTK+ 4 개발 환경 구축 완료
- [ ] SwiftGtk 바인딩 POC 성공 (또는 대안 확정)
- [ ] 기존 모델 코드 Linux 컴파일 성공
- [ ] 기술 평가 보고서 작성

### Phase 1 완료 조건

- [ ] CLI 기본 명령 (list, search, show, export) 구현
- [ ] 모든 검색 연산자 동작 확인
- [ ] 단위 테스트 커버리지 80% 이상
- [ ] CLI 도움말 및 man 페이지 작성
- [ ] TC-P1-* 모든 테스트 케이스 통과

### Phase 2 완료 조건

- [ ] GTK 메인 윈도우 및 레이아웃 구현
- [ ] 세션 목록 및 상세 뷰 구현
- [ ] 검색 UI 구현 및 실시간 필터링 동작
- [ ] 다크 모드 지원
- [ ] TC-P2-* 모든 테스트 케이스 통과

### Phase 3 완료 조건

- [ ] 통계 대시보드 구현 (matplotlib 통합)
- [ ] 터미널 통합 (최소 gnome-terminal)
- [ ] 선택적 기능 1개 이상 구현
- [ ] TC-P3-* 모든 테스트 케이스 통과

### Phase 4 완료 조건

- [ ] DEB 패키지 생성 및 설치 테스트
- [ ] 데스크톱 엔트리 및 아이콘 등록
- [ ] 설치 문서 작성
- [ ] TC-P4-* 모든 테스트 케이스 통과
- [ ] GitHub Release 생성

### 전체 프로젝트 완료 조건

- [ ] 모든 Phase 완료 조건 충족
- [ ] 비기능 요구사항 테스트 통과
- [ ] 사용자 문서 작성 (README, 설치 가이드)
- [ ] 릴리즈 노트 작성
- [ ] 최소 1주일 베타 테스트 완료

---

## 8. 변경 이력

| 버전 | 날짜 | 작성자 | 변경 내용 |
|------|------|--------|-----------|
| 1.0.0 | 2026-01-16 | manager-spec | 초기 인수 기준 작성 |
