import Foundation
import CmdTraceCore

/// CmdTrace TUI 애플리케이션
public final class TUIApp {
    private let terminal = Terminal.shared
    private let sessionService: SessionService

    private var sessions: [Session] = []
    private var selectedIndex = 0
    private var scrollOffset = 0
    private var isRunning = false
    private var searchQuery = ""
    private var isSearchMode = false

    // UI 상태
    private var terminalSize: (rows: Int, cols: Int) = (24, 80)

    public init(sessionService: SessionService) {
        self.sessionService = sessionService
    }

    /// 애플리케이션 실행
    public func run() {
        setupSignalHandler()
        terminal.enableRawMode()
        isRunning = true

        loadSessions()
        render()

        // 메인 이벤트 루프
        while isRunning {
            if let key = terminal.readKey() {
                handleInput(key)
                render()
            }
            usleep(10000) // 10ms 대기
        }

        cleanup()
    }

    /// 세션 로드
    private func loadSessions() {
        do {
            sessions = try sessionService.loadAllSessions()
                .sorted { $0.lastActivity > $1.lastActivity }
        } catch {
            sessions = []
        }
    }

    /// 화면 렌더링
    private func render() {
        terminalSize = terminal.getSize()
        terminal.clear()

        renderHeader()
        renderSessionList()
        renderFooter()

        if isSearchMode {
            renderSearchBar()
        }
    }

    /// 헤더 렌더링
    private func renderHeader() {
        let title = " CmdTrace TUI - 세션 브라우저 "
        let padding = String(repeating: "─", count: max(0, (terminalSize.cols - title.count) / 2))

        terminal.writeAt(row: 1, col: 1,
            "\(Terminal.ANSI.bold)\(Terminal.ANSI.cyan)" +
            padding + title + padding +
            "\(Terminal.ANSI.reset)")

        // 세션 정보
        let info = " 총 \(sessions.count)개 세션 "
        terminal.writeAt(row: 2, col: 1,
            "\(Terminal.ANSI.dim)" + info + "\(Terminal.ANSI.reset)")
    }

    /// 세션 목록 렌더링
    private func renderSessionList() {
        let startRow = 4
        let visibleRows = terminalSize.rows - 7 // 헤더(3) + 푸터(4)

        // 필터링된 세션
        let filteredSessions = filterSessions()

        // 스크롤 오프셋 조정
        if selectedIndex < scrollOffset {
            scrollOffset = selectedIndex
        } else if selectedIndex >= scrollOffset + visibleRows {
            scrollOffset = selectedIndex - visibleRows + 1
        }

        for i in 0..<visibleRows {
            let sessionIndex = i + scrollOffset
            let row = startRow + i

            if sessionIndex < filteredSessions.count {
                let session = filteredSessions[sessionIndex]
                let isSelected = sessionIndex == selectedIndex

                renderSessionRow(row: row, session: session, isSelected: isSelected)
            } else {
                // 빈 행
                terminal.writeAt(row: row, col: 1, String(repeating: " ", count: terminalSize.cols))
            }
        }
    }

    /// 개별 세션 행 렌더링
    private func renderSessionRow(row: Int, session: Session, isSelected: Bool) {
        let prefix = isSelected ? "▶ " : "  "
        let bg = isSelected ? Terminal.ANSI.reverse : ""
        let reset = Terminal.ANSI.reset

        // 날짜 포맷
        let dateStr = session.shortDate + " " + session.lastMessageTime

        // 메시지 수
        let msgCount = session.messageCount

        // 세션 제목
        let title: String
        if !session.displayTitle.isEmpty {
            let displayTitle = session.displayTitle
            title = displayTitle.count > 40 ? String(displayTitle.prefix(37)) + "..." : displayTitle
        } else {
            title = session.resumeId.prefix(8).description
        }

        // 프로젝트 이름
        let projectName = session.projectName.prefix(15).description

        // 행 구성
        let line = String(format: "%@%@%@%@ │ %@ │ %3d msgs │ %@%@",
            bg, prefix, Terminal.ANSI.cyan, dateStr, projectName, msgCount, title, reset)

        // 행 출력
        terminal.writeAt(row: row, col: 1, line)
    }

    /// 푸터 렌더링
    private func renderFooter() {
        let footerRow = terminalSize.rows - 2

        // 구분선
        terminal.writeAt(row: footerRow - 1, col: 1,
            "\(Terminal.ANSI.dim)" + String(repeating: "─", count: terminalSize.cols) + "\(Terminal.ANSI.reset)")

        // 키 안내
        let help = " ↑↓:이동 │ Enter:선택 │ /:검색 │ r:새로고침 │ q:종료 "
        terminal.writeAt(row: footerRow, col: 1,
            "\(Terminal.ANSI.dim)" + help + "\(Terminal.ANSI.reset)")

        // 현재 선택 정보
        let filteredSessions = filterSessions()
        if !filteredSessions.isEmpty {
            let posInfo = " [\(selectedIndex + 1)/\(filteredSessions.count)] "
            terminal.writeAt(row: footerRow, col: terminalSize.cols - posInfo.count,
                "\(Terminal.ANSI.cyan)" + posInfo + "\(Terminal.ANSI.reset)")
        }
    }

    /// 검색창 렌더링
    private func renderSearchBar() {
        let searchRow = terminalSize.rows - 3
        let searchPrompt = " 검색: "
        let searchLine = searchPrompt + searchQuery + "█"

        terminal.writeAt(row: searchRow, col: 1,
            "\(Terminal.ANSI.bgBlue)\(Terminal.ANSI.white)" +
            searchLine +
            String(repeating: " ", count: max(0, terminalSize.cols - searchLine.count)) +
            "\(Terminal.ANSI.reset)")
    }

    /// 세션 필터링
    private func filterSessions() -> [Session] {
        guard !searchQuery.isEmpty else { return sessions }

        let query = searchQuery.lowercased()
        return sessions.filter { session in
            session.displayTitle.lowercased().contains(query) ||
            session.projectName.lowercased().contains(query) ||
            session.preview.lowercased().contains(query)
        }
    }

    /// 입력 처리
    private func handleInput(_ key: KeyCode) {
        if isSearchMode {
            handleSearchInput(key)
            return
        }

        switch key {
        case .arrowUp, .char("k"):
            moveSelection(-1)
        case .arrowDown, .char("j"):
            moveSelection(1)
        case .pageUp:
            moveSelection(-(terminalSize.rows - 7))
        case .pageDown:
            moveSelection(terminalSize.rows - 7)
        case .home, .char("g"):
            selectedIndex = 0
        case .end, .char("G"):
            let filtered = filterSessions()
            selectedIndex = max(0, filtered.count - 1)
        case .enter:
            selectSession()
        case .char("/"):
            isSearchMode = true
            searchQuery = ""
        case .char("r"):
            loadSessions()
        case .char("q"), .ctrlQ, .ctrlC:
            isRunning = false
        case .escape:
            searchQuery = ""
        default:
            break
        }
    }

    /// 검색 모드 입력 처리
    private func handleSearchInput(_ key: KeyCode) {
        switch key {
        case .escape, .enter:
            isSearchMode = false
            selectedIndex = 0
            scrollOffset = 0
        case .backspace:
            if !searchQuery.isEmpty {
                searchQuery.removeLast()
            }
        case .char(let c):
            searchQuery.append(c)
            selectedIndex = 0
            scrollOffset = 0
        default:
            break
        }
    }

    /// 선택 이동
    private func moveSelection(_ delta: Int) {
        let filtered = filterSessions()
        guard !filtered.isEmpty else { return }

        selectedIndex = max(0, min(filtered.count - 1, selectedIndex + delta))
    }

    /// 세션 선택
    private func selectSession() {
        let filtered = filterSessions()
        guard selectedIndex < filtered.count else { return }

        let session = filtered[selectedIndex]
        showSessionDetail(session)
    }

    /// 세션 상세 보기
    private func showSessionDetail(_ session: Session) {
        var detailScrollOffset = 0
        var inDetailView = true

        // 메시지 로드
        var messages: [Message] = []
        do {
            messages = try sessionService.loadMessages(for: session)
        } catch {
            messages = []
        }

        while inDetailView {
            terminal.clear()
            renderSessionDetailView(session, messages: messages, scrollOffset: detailScrollOffset)

            if let key = terminal.readKey() {
                switch key {
                case .escape, .char("q"), .backspace:
                    inDetailView = false
                case .arrowUp, .char("k"):
                    detailScrollOffset = max(0, detailScrollOffset - 1)
                case .arrowDown, .char("j"):
                    detailScrollOffset += 1
                case .pageUp:
                    detailScrollOffset = max(0, detailScrollOffset - (terminalSize.rows - 6))
                case .pageDown:
                    detailScrollOffset += terminalSize.rows - 6
                default:
                    break
                }
            }
            usleep(10000)
        }
    }

    /// 세션 상세 화면 렌더링
    private func renderSessionDetailView(_ session: Session, messages: [Message], scrollOffset: Int) {
        terminalSize = terminal.getSize()

        // 헤더
        let title = " 세션 상세 "
        let padding = String(repeating: "─", count: max(0, (terminalSize.cols - title.count) / 2))
        terminal.writeAt(row: 1, col: 1,
            "\(Terminal.ANSI.bold)\(Terminal.ANSI.cyan)" + padding + title + padding + "\(Terminal.ANSI.reset)")

        // 세션 정보
        let dateFormatter = DateFormatter()
        dateFormatter.dateFormat = "yyyy-MM-dd HH:mm:ss"
        let startStr = dateFormatter.string(from: session.lastActivity)

        terminal.writeAt(row: 2, col: 1,
            "\(Terminal.ANSI.dim) 프로젝트: \(session.projectName) │ 마지막: \(startStr) │ 메시지: \(session.messageCount)개\(Terminal.ANSI.reset)")

        // 구분선
        terminal.writeAt(row: 3, col: 1,
            "\(Terminal.ANSI.dim)" + String(repeating: "─", count: terminalSize.cols) + "\(Terminal.ANSI.reset)")

        // 메시지 목록
        var currentRow = 4

        for (index, msg) in messages.enumerated() {
            if index < scrollOffset { continue }
            if currentRow >= terminalSize.rows - 2 { break }

            // 역할에 따른 표시
            let rolePrefix: String
            let roleColor: String
            if msg.role == .user {
                rolePrefix = "👤 User: "
                roleColor = Terminal.ANSI.green
            } else {
                rolePrefix = "🤖 Claude: "
                roleColor = Terminal.ANSI.blue
            }

            // 메시지 내용
            let content = msg.content
            let lines = content.components(separatedBy: "\n")

            // 첫 줄 (역할 포함)
            let firstLine = lines.first ?? ""
            let displayFirstLine = firstLine.count > terminalSize.cols - 15
                ? String(firstLine.prefix(terminalSize.cols - 18)) + "..."
                : firstLine

            terminal.writeAt(row: currentRow, col: 1,
                roleColor + rolePrefix + "\(Terminal.ANSI.reset)" + displayFirstLine)
            currentRow += 1

            // 추가 줄 (최대 3줄까지)
            for (_, line) in lines.dropFirst().prefix(3).enumerated() {
                if currentRow >= terminalSize.rows - 2 { break }
                let displayLine = line.count > terminalSize.cols - 4
                    ? String(line.prefix(terminalSize.cols - 7)) + "..."
                    : line
                terminal.writeAt(row: currentRow, col: 3,
                    "\(Terminal.ANSI.dim)" + displayLine + "\(Terminal.ANSI.reset)")
                currentRow += 1
            }

            // 줄이 더 있으면 생략 표시
            if lines.count > 4 {
                terminal.writeAt(row: currentRow, col: 3,
                    "\(Terminal.ANSI.dim)... (\(lines.count - 4)줄 더)\(Terminal.ANSI.reset)")
                currentRow += 1
            }

            currentRow += 1 // 메시지 간 간격
        }

        // 푸터
        terminal.writeAt(row: terminalSize.rows - 1, col: 1,
            "\(Terminal.ANSI.dim) ↑↓:스크롤 │ q/ESC:돌아가기 \(Terminal.ANSI.reset)")
    }

    /// 시그널 핸들러 설정
    private func setupSignalHandler() {
        signal(SIGINT) { _ in
            Terminal.shared.disableRawMode()
            exit(0)
        }
        signal(SIGTERM) { _ in
            Terminal.shared.disableRawMode()
            exit(0)
        }
    }

    /// 정리
    private func cleanup() {
        terminal.disableRawMode()
        terminal.clear()
        print("CmdTrace TUI를 종료합니다.")
    }
}
