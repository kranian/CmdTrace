# SPEC-KDE-UI-001 인수 기준

## 개요

| 항목 | 내용 |
|------|------|
| SPEC ID | SPEC-KDE-UI-001 |
| 작성일 | 2026-01-16 |
| 검증 방법 | 수동 테스트 + 자동화 테스트 |

---

## 1. 핵심 기능 인수 테스트

### AC-001: 세션 목록 표시

**Scenario 1: 기본 세션 목록 로딩**
```gherkin
Given cmdtrace-cli가 설치되어 있고
And Claude Code 세션이 5개 이상 존재할 때
When CmdTrace KDE 앱을 실행하면
Then 세션 목록이 2초 이내에 표시되고
And 각 세션에 ID, 프로젝트명, 날짜, 메시지 수가 표시된다
```

**Scenario 2: 빈 세션 목록 처리**
```gherkin
Given Claude Code 세션이 없을 때
When CmdTrace KDE 앱을 실행하면
Then "세션이 없습니다" 안내 메시지가 표시되고
And Claude Code 설치 안내 링크가 제공된다
```

**Scenario 3: 대용량 세션 로딩**
```gherkin
Given 1000개 이상의 세션이 존재할 때
When 세션 목록을 스크롤하면
Then 추가 세션이 점진적으로 로딩되고
And UI가 끊김 없이 60fps를 유지한다
```

---

### AC-002: 세션 검색

**Scenario 1: 내용 검색**
```gherkin
Given 세션 목록이 표시된 상태에서
When 검색창에 "content:authentication"을 입력하면
Then 대화 내용에 "authentication"이 포함된 세션만 필터링되고
And 검색 결과가 500ms 이내에 표시된다
```

**Scenario 2: 복합 검색**
```gherkin
Given 세션 목록이 표시된 상태에서
When 검색창에 "tag:backend project:api date:week"을 입력하면
Then 세 조건을 모두 만족하는 세션만 표시되고
And 검색 조건이 시각적으로 구분되어 표시된다
```

**Scenario 3: 날짜 범위 검색**
```gherkin
Given 세션 목록이 표시된 상태에서
When 검색창에 "date:2026-01-01..2026-01-15"를 입력하면
Then 해당 기간의 세션만 필터링된다
```

---

### AC-003: 대화 미리보기

**Scenario 1: 세션 상세 보기**
```gherkin
Given 세션 목록이 표시된 상태에서
When 특정 세션을 클릭하면
Then 해당 세션의 대화 내용이 상세 페이지에 표시되고
And Human/Assistant 메시지가 시각적으로 구분된다
```

**Scenario 2: 마크다운 렌더링**
```gherkin
Given 세션 상세 페이지가 열린 상태에서
When 메시지에 마크다운 문법이 포함되어 있으면
Then 헤더, 리스트, 볼드, 이탤릭이 올바르게 렌더링되고
And 코드 블록에 구문 강조가 적용된다
```

**Scenario 3: 긴 대화 스크롤**
```gherkin
Given 100개 이상의 메시지가 있는 세션을 열었을 때
When 대화 내용을 스크롤하면
Then 스크롤이 부드럽게 동작하고
And 메모리 사용량이 300MB를 초과하지 않는다
```

---

### AC-004: 태그 관리

**Scenario 1: 태그 추가**
```gherkin
Given 세션 상세 페이지가 열린 상태에서
When 태그 추가 버튼을 클릭하고 "backend/api"를 입력하면
Then 새 태그가 세션에 추가되고
And 태그가 영구적으로 저장된다
```

**Scenario 2: 태그 색상 변경**
```gherkin
Given 세션에 태그가 있는 상태에서
When 태그를 길게 눌러 색상 선택 메뉴를 열면
Then 색상을 변경할 수 있고
And 변경된 색상이 모든 세션에 적용된다
```

---

### AC-005: 즐겨찾기 및 고정

**Scenario 1: 즐겨찾기 추가**
```gherkin
Given 세션 목록이 표시된 상태에서
When 세션의 별 아이콘을 클릭하면
Then 세션이 즐겨찾기에 추가되고
And 즐겨찾기 필터에서 확인할 수 있다
```

**Scenario 2: 세션 고정**
```gherkin
Given 세션 목록이 표시된 상태에서
When 세션을 우클릭하고 "고정"을 선택하면
Then 해당 세션이 목록 최상단에 고정되고
And 고정 표시(핀 아이콘)가 표시된다
```

---

## 2. 대시보드 인수 테스트

### AC-006: 사용량 모니터링

**Scenario 1: 토큰 사용량 차트**
```gherkin
Given 대시보드 탭을 선택했을 때
When ccusage가 설치되어 있으면
Then 토큰 사용량 차트가 표시되고
And 모델별(Opus, Sonnet, Haiku) 사용량이 구분된다
```

**Scenario 2: 사용량 갱신**
```gherkin
Given 대시보드가 표시된 상태에서
When 설정된 갱신 간격(30초)이 지나면
Then 사용량 데이터가 자동으로 갱신되고
And 갱신 시간이 표시된다
```

---

### AC-007: 세션 통계

**Scenario 1: 30일 활동 차트**
```gherkin
Given 대시보드 탭을 선택했을 때
When 통계 패널을 펼치면
Then 30일간 일별 세션 수 히트맵이 표시되고
And 날짜를 클릭하면 해당 날짜 세션으로 필터링된다
```

---

## 3. KDE 통합 인수 테스트

### AC-008: 세션 재개

**Scenario 1: Konsole에서 재개**
```gherkin
Given 세션 상세 페이지가 열린 상태에서
And 터미널 앱이 Konsole로 설정되어 있을 때
When 재개 버튼을 클릭하면
Then Konsole이 열리고
And "claude --resume {session_id}" 명령이 실행된다
```

---

### AC-010: 시스템 트레이

**Scenario 1: 트레이 아이콘 표시**
```gherkin
Given CmdTrace KDE 앱이 실행 중일 때
When 시스템 트레이를 확인하면
Then CmdTrace 아이콘이 표시되고
And 클릭 시 앱이 활성화된다
```

**Scenario 2: 트레이 메뉴**
```gherkin
Given 시스템 트레이에 아이콘이 있을 때
When 아이콘을 우클릭하면
Then 최근 세션 목록이 표시되고
And "새 세션", "설정", "종료" 메뉴가 있다
```

---

### AC-011: KDE 알림

**Scenario 1: 새 세션 알림**
```gherkin
Given CmdTrace가 백그라운드에서 실행 중이고
And 알림이 활성화되어 있을 때
When 새 Claude Code 세션이 생성되면
Then KDE 알림이 표시되고
And 클릭 시 해당 세션이 열린다
```

---

### AC-012: KRunner 통합

**Scenario 1: 세션 검색**
```gherkin
Given KRunner가 열린 상태에서
When "cmdtrace api"를 입력하면
Then 제목에 "api"가 포함된 세션 목록이 결과로 표시되고
And 결과 클릭 시 CmdTrace 앱에서 해당 세션이 열린다
```

---

### AC-013: 전역 단축키

**Scenario 1: 앱 토글**
```gherkin
Given CmdTrace 앱이 실행 중이고
And 전역 단축키가 Meta+Shift+C로 설정되어 있을 때
When Meta+Shift+C를 누르면
Then 앱이 포커스되거나 숨겨진다
```

---

## 4. 비기능 요구사항 검증

### NFR-001: 성능 테스트

**테스트 케이스: 세션 목록 로딩 시간**
```
조건: 1000개 세션, 콜드 스타트
기대값: < 2초
측정 방법: 앱 시작부터 첫 세션 표시까지 시간 측정
```

**테스트 케이스: 검색 응답 시간**
```
조건: 1000개 세션에서 content: 검색
기대값: < 500ms
측정 방법: 검색어 입력부터 결과 표시까지 시간 측정
```

---

### NFR-002: 메모리 테스트

**테스트 케이스: 유휴 상태 메모리**
```
조건: 앱 실행 후 5분 대기
기대값: < 150MB
측정 방법: htop 또는 KSysGuard로 RSS 측정
```

**테스트 케이스: 활성 상태 메모리**
```
조건: 대용량 세션 열람 + 대시보드 + 검색 활성
기대값: < 300MB
측정 방법: htop 또는 KSysGuard로 RSS 측정
```

---

### NFR-003: 접근성 테스트

**테스트 케이스: 키보드 네비게이션**
```
조건: 마우스 없이 앱 사용
기대값: 모든 기능에 키보드로 접근 가능
검증 항목:
- Tab으로 모든 컨트롤 순회 가능
- Enter/Space로 버튼 활성화
- 화살표 키로 목록 탐색
- Escape로 다이얼로그 닫기
```

**테스트 케이스: 스크린 리더 호환성**
```
조건: Orca 스크린 리더 활성화
기대값: 모든 UI 요소가 음성으로 안내됨
검증 항목:
- 버튼 레이블 읽기
- 목록 항목 읽기
- 상태 변경 알림
```

---

## 5. 통합 테스트 체크리스트

### 설치 테스트
- [ ] DEB 패키지 설치 성공 (Ubuntu 22.04)
- [ ] DEB 패키지 설치 성공 (Kubuntu 22.04)
- [ ] Flatpak 설치 성공
- [ ] 의존성 자동 해결 확인

### 업그레이드 테스트
- [ ] 이전 버전에서 업그레이드 시 설정 유지
- [ ] 메타데이터(태그, 즐겨찾기) 마이그레이션 성공

### 제거 테스트
- [ ] 패키지 제거 후 잔여 파일 없음
- [ ] D-Bus 서비스 정리 확인

---

## 6. 최종 인수 기준 요약

| 카테고리 | 테스트 케이스 | 필수 여부 |
|----------|---------------|-----------|
| 세션 목록 | AC-001 Scenario 1-3 | 필수 |
| 검색 | AC-002 Scenario 1-3 | 필수 |
| 대화 미리보기 | AC-003 Scenario 1-3 | 필수 |
| 태그 관리 | AC-004 Scenario 1-2 | 필수 |
| 즐겨찾기 | AC-005 Scenario 1-2 | 필수 |
| 대시보드 | AC-006, AC-007 | 선택 |
| 세션 재개 | AC-008 | 필수 |
| 시스템 트레이 | AC-010 | 필수 |
| KDE 알림 | AC-011 | 선택 |
| KRunner | AC-012 | 선택 |
| 전역 단축키 | AC-013 | 선택 |
| 성능 | NFR-001 | 필수 |
| 메모리 | NFR-002 | 필수 |
| 접근성 | NFR-003 | 필수 |

**합격 기준**: 필수 항목 100% 통과 + 선택 항목 70% 이상 통과
