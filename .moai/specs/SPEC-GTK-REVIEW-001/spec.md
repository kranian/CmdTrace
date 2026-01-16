---
spec_id: SPEC-GTK-REVIEW-001
title: CmdTrace GTK 4 코드 및 성능 리뷰
status: Planned
priority: High
assigned: expert-refactoring
created: 2026-01-17
lifecycle: review
version: 1.0.0
---

# HISTORY

| 버전 | 날짜 | 변경사항 | 작성자 |
|-------|------|----------|--------|
| 1.0.0 | 2026-01-17 | 초기 SPEC 작성 | Alfred |

---

# SPEC-GTK-REVIEW-001: CmdTrace GTK 4 코드 및 성능 리뷰

## 환경 (Environment)

### 대상 모듈
- **모듈명**: cmdtrace-gtk
- **위치**: `/home/kranian/project/CmdTrace/cmdtrace-gtk/`
- **언어**: Python 3.10+
- **프레임워크**: GTK 4 + PyGObject + Libadwaita

### 코드베이스 현황
- **소스 파일**: 7개 (~2,741 라인)
- **테스트 파일**: 3개
- **관련 SPEC**: SPEC-GNOME-UI-001

### 분석 대상 파일
| 파일 | 라인 수 | 역할 |
|------|--------|------|
| `main.py` | 205 | 애플리케이션 진입점, CSS 설정 |
| `service/models.py` | 253 | 데이터 모델 (Session, Message 등) |
| `service/session_service.py` | 1,080 | 세션 로드, JSONL 파싱 |
| `ui/main_window.py` | 284 | 메인 윈도우, 레이아웃 |
| `ui/session_list.py` | 505 | 세션 목록 사이드바 |
| `ui/session_detail.py` | 414 | 세션 상세 뷰 |

---

## 가정 (Assumptions)

### 기술적 가정
1. **GTK 4 Thread Safety**: GTK 4 위젯은 메인 스레드에서만 조작해야 한다고 가정
2. **JSONL 파일 크기**: Claude Code 세션 파일이 수 MB까지 커질 수 있다고 가정
3. **동시 사용자**: 단일 사용자 데스크톱 애플리케이션으로 가정

### 리뷰 범위 가정
1. **코드 품질**: PEP 8, 타입 힌트, 에러 처리 검토
2. **성능**: 메모리 사용, 응답성, 비동기 처리 검토
3. **아키텍처**: 모듈 분리, 의존성, 테스트 가능성 검토

---

## 요구사항 (Requirements)

### 1. 코드 품질 리뷰 (Code Quality)

**WHEN** 코드 품질을 리뷰할 때 **THEN** 다음 항목을 검토해야 한다:

#### REQ-1.1: Import 정리
- [발견] `ui/session_list.py:504`에서 Pango가 파일 끝에 import됨
- [조치] 모든 import를 파일 상단으로 이동

#### REQ-1.2: 타입 힌트 완성
- [발견] 일부 메서드에 반환 타입 누락
- [조치] 모든 public 메서드에 타입 힌트 추가

#### REQ-1.3: TODO 항목 해결
- [발견] `session_list.py:239` - 즐겨찾기 구현 필요
- [발견] `session_list.py:349` - 필터 다이얼로그 구현 필요
- [조치] TODO 항목 구현 또는 이슈 등록

#### REQ-1.4: 에러 처리 개선
- [발견] 비동기 로드 실패 시 로그만 기록, 사용자 피드백 없음
- [조치] Toast 또는 상태 페이지로 에러 표시

### 2. 성능 리뷰 (Performance)

**WHEN** 성능을 리뷰할 때 **THEN** 다음 항목을 검토해야 한다:

#### REQ-2.1: Threading 패턴 최적화
```python
# 현재: 매번 새 이벤트 루프 생성 (비효율적)
def _load_sessions(self):
    def run_async_load():
        loop = asyncio.new_event_loop()  # 매번 생성
        asyncio.set_event_loop(loop)
        try:
            loop.run_until_complete(load_and_update())
        finally:
            loop.close()

# 개선: 공유 이벤트 루프 또는 ThreadPoolExecutor 사용
```
- [위치] `ui/main_window.py:187-216`, `ui/session_detail.py:222-255`
- [조치] asyncio 이벤트 루프 재사용 또는 ThreadPoolExecutor 패턴 적용

#### REQ-2.2: 세션 목록 업데이트 최적화
```python
# 현재: 모든 행 삭제 후 재생성
def _update_session_list(self):
    while (row := self._session_list.get_row_at_index(0)) is not None:
        self._session_list.remove(row)  # 전체 삭제
    # ... 전체 재생성
```
- [위치] `ui/session_list.py:242-276`
- [조치] 차등 업데이트(diff update) 또는 GtkListModel 기반 구현 검토

#### REQ-2.3: 대용량 JSONL 파싱 최적화
- [발견] 전체 파일을 메모리에 로드하여 파싱
- [위치] `service/session_service.py`
- [조치] 스트리밍 파싱 또는 청크 단위 처리 검토

#### REQ-2.4: 메시지 내용 렌더링 최적화
```python
# 현재: 5000자 하드코딩 제한
if len(content) > 5000:
    content = content[:5000] + "\n\n... (내용이 너무 길어서 잘림)"
```
- [위치] `ui/session_detail.py:396-402`
- [조치] 가상화 스크롤 또는 지연 로딩 검토

### 3. 아키텍처 리뷰 (Architecture)

**WHEN** 아키텍처를 리뷰할 때 **THEN** 다음 항목을 검토해야 한다:

#### REQ-3.1: 싱글톤 패턴 검토
```python
# 현재: 글로벌 인스턴스 패턴
_session_service_instance: Optional[SessionService] = None

def get_session_service() -> SessionService:
    global _session_service_instance
    if _session_service_instance is None:
        _session_service_instance = SessionService()
    return _session_service_instance
```
- [위치] `service/session_service.py`
- [조치] 의존성 주입(DI) 패턴 또는 애플리케이션 컨텍스트 검토

#### REQ-3.2: UI 컴포넌트 결합도
- [발견] SessionDetailView가 SessionService를 직접 참조
- [조치] Presenter/ViewModel 패턴으로 분리 검토

#### REQ-3.3: 시그널 명명 규칙
```python
__gsignals__ = {
    "session-selected": (GObject.SIGNAL_RUN_FIRST, None, (object,)),
    "refresh-requested": (GObject.SIGNAL_RUN_FIRST, None, ()),
    "agent-changed": (GObject.SIGNAL_RUN_FIRST, None, (object,)),
}
```
- [발견] 시그널 이름이 일관성 있음 (kebab-case)
- [상태] 양호

---

## 명세 (Specifications)

### SPEC-1: Threading 개선 명세

**목표**: asyncio 이벤트 루프 생성 오버헤드 제거

**현재 구현**:
- 매 비동기 작업마다 `asyncio.new_event_loop()` 호출
- `threading.Thread`로 별도 스레드 생성
- 작업 완료 후 `loop.close()` 호출

**개선 방안 A: ThreadPoolExecutor**
```python
from concurrent.futures import ThreadPoolExecutor

class CmdTraceApplication(Adw.Application):
    def __init__(self):
        super().__init__(...)
        self._executor = ThreadPoolExecutor(max_workers=2)

    def do_shutdown(self):
        self._executor.shutdown(wait=False)
        Adw.Application.do_shutdown(self)
```

**개선 방안 B: GLib 비동기 통합**
```python
# GLib의 비동기 I/O 사용
def _load_sessions_async(self):
    Gio.io_scheduler_push_job(
        self._load_sessions_job,
        GLib.PRIORITY_DEFAULT,
        None
    )
```

### SPEC-2: 세션 목록 최적화 명세

**목표**: 세션 목록 업데이트 시 불필요한 위젯 재생성 방지

**개선 방안: GtkListModel 기반 구현**
```python
class SessionListModel(GObject.Object, Gio.ListModel):
    """세션 목록을 위한 ListModel 구현"""

    def __init__(self):
        super().__init__()
        self._sessions: list[Session] = []

    def do_get_item_type(self):
        return SessionObject

    def do_get_n_items(self):
        return len(self._sessions)

    def do_get_item(self, position):
        if 0 <= position < len(self._sessions):
            return SessionObject(self._sessions[position])
        return None
```

### SPEC-3: 에러 처리 개선 명세

**목표**: 사용자에게 명확한 에러 피드백 제공

**개선 방안: Toast 알림**
```python
def _on_load_error(self, error: Exception):
    """에러 발생 시 Toast 표시"""
    toast = Adw.Toast(title=f"세션 로드 실패: {error}")
    toast.set_timeout(5)
    self._toast_overlay.add_toast(toast)
```

---

## 추적성 (Traceability)

### 태그 매핑

| 태그 | 관련 요구사항 |
|------|-------------|
| `code-quality` | REQ-1.1, REQ-1.2, REQ-1.3, REQ-1.4 |
| `performance` | REQ-2.1, REQ-2.2, REQ-2.3, REQ-2.4 |
| `architecture` | REQ-3.1, REQ-3.2, REQ-3.3 |

### 우선순위 매트릭스

| 요구사항 | 중요도 | 난이도 | 우선순위 |
|---------|-------|-------|---------|
| REQ-2.1 (Threading) | 높음 | 중간 | P1 |
| REQ-1.4 (에러 처리) | 높음 | 낮음 | P1 |
| REQ-1.1 (Import 정리) | 낮음 | 낮음 | P2 |
| REQ-2.2 (목록 최적화) | 중간 | 높음 | P2 |
| REQ-3.1 (싱글톤) | 중간 | 중간 | P3 |
| REQ-2.3 (JSONL 파싱) | 중간 | 높음 | P3 |

---

## 실행 계획 (Execution Plan)

### Phase 1: 즉시 수정 (Quick Wins)
1. Import 정리 (REQ-1.1)
2. 에러 처리 개선 - Toast 알림 추가 (REQ-1.4)
3. 타입 힌트 추가 (REQ-1.2)

### Phase 2: 성능 최적화
1. Threading 패턴 개선 (REQ-2.1)
2. 세션 목록 업데이트 최적화 (REQ-2.2)

### Phase 3: 아키텍처 개선 (선택)
1. 싱글톤 패턴 검토 (REQ-3.1)
2. UI-Service 결합도 개선 (REQ-3.2)
3. JSONL 스트리밍 파싱 (REQ-2.3)
