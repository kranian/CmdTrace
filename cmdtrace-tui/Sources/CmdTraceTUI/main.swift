import Foundation
import CmdTraceCore

// CmdTrace TUI 메인 진입점
print("CmdTrace TUI 시작 중...")

// 세션 서비스 초기화
let sessionService = SessionService()

// TUI 애플리케이션 실행
let app = TUIApp(sessionService: sessionService)
app.run()
