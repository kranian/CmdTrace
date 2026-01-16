# Plan: 세션 메시지 표시 버그 수정

## 문제 분석

### 증상
좌측 사이드바에서 세션을 선택하면 대화 내용이 표시되지 않음

### 근본 원인: Double GLib.idle_add 패턴

**문제 코드 1** - `ui/session_detail.py:246`:
```python
callback=lambda m: GLib.idle_add(self._on_messages_loaded, m)
```

**문제 코드 2** - `service/session_service.py:466`:
```python
GLib.idle_add(lambda: callback(messages))
```

**결과**: 콜백이 두 번 감싸져서 `GLib.idle_add(lambda: GLib.idle_add(...))` 형태가 됨
- 중첩된 idle_add 호출이 콜백 체인을 파손시킴
- 메시지가 로드되어도 UI에 반영되지 않음

---

## 수정 계획

### 1. load_messages 메서드 수정

**파일**: `src/cmdtrace_gtk/service/session_service.py`

#### 1.1 GLib.idle_add 제거 (라인 466)

**변경 전**:
```python
if callback:
    GLib.idle_add(lambda: callback(messages))
```

**변경 후**:
```python
if callback:
    callback(messages)
```

#### 1.2 예외 처리 시 콜백 호출 추가 (라인 470-472)

**변경 전**:
```python
except Exception as e:
    logger.error(f"메시지 로드 중 오류: {e}", exc_info=True)
    return []
```

**변경 후**:
```python
except Exception as e:
    logger.error(f"메시지 로드 중 오류: {e}", exc_info=True)
    if callback:
        callback([])
    return []
```

### 2. load_sessions 메서드 수정 (동일 패턴)

**파일**: `src/cmdtrace_gtk/service/session_service.py`

#### 2.1 GLib.idle_add 제거 (라인 96)

**변경 전**:
```python
if callback:
    GLib.idle_add(lambda: callback(sessions))
```

**변경 후**:
```python
if callback:
    callback(sessions)
```

#### 2.2 예외 처리 시 콜백 호출 추가 (라인 100-102)

**변경 전**:
```python
except Exception as e:
    logger.error(f"세션 로드 중 오류 발생: {e}", exc_info=True)
    return []
```

**변경 후**:
```python
except Exception as e:
    logger.error(f"세션 로드 중 오류 발생: {e}", exc_info=True)
    if callback:
        callback([])
    return []
```

---

## 수정 파일 요약

| 파일 | 라인 | 변경 사항 |
|------|------|----------|
| `service/session_service.py` | 96 | `GLib.idle_add` 제거 |
| `service/session_service.py` | 100-102 | 예외 시 콜백 호출 |
| `service/session_service.py` | 466 | `GLib.idle_add` 제거 |
| `service/session_service.py` | 470-472 | 예외 시 콜백 호출 |

---

## 검증 계획

1. **구문 검증**: `python3 -m py_compile src/cmdtrace_gtk/service/session_service.py`
2. **Docker 테스트**: `docker compose up --build` 후 GUI 실행
3. **기능 테스트**:
   - 세션 목록 로드 확인
   - 세션 선택 시 메시지 표시 확인

---

## 예상 결과

- 세션 선택 시 메시지가 정상적으로 표시됨
- 오류 발생 시에도 로딩 상태가 해제됨
