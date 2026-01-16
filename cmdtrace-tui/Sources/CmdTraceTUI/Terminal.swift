import Foundation
#if canImport(Glibc)
import Glibc
#endif

/// ANSI 이스케이프 코드 기반 터미널 제어
/// ncurses 의존성 없이 크로스 플랫폼 TUI 구현
public final class Terminal {
    public static let shared = Terminal()

    private var originalTermios: termios?
    private var isRawMode = false

    // ANSI 이스케이프 코드 상수
    public enum ANSI {
        // 커서 제어
        public static let clearScreen = "\u{001B}[2J"
        public static let clearLine = "\u{001B}[2K"
        public static let moveCursorHome = "\u{001B}[H"
        public static let hideCursor = "\u{001B}[?25l"
        public static let showCursor = "\u{001B}[?25h"
        public static let saveCursor = "\u{001B}[s"
        public static let restoreCursor = "\u{001B}[u"

        // 색상 - 전경색
        public static let reset = "\u{001B}[0m"
        public static let bold = "\u{001B}[1m"
        public static let dim = "\u{001B}[2m"
        public static let italic = "\u{001B}[3m"
        public static let underline = "\u{001B}[4m"
        public static let reverse = "\u{001B}[7m"

        public static let black = "\u{001B}[30m"
        public static let red = "\u{001B}[31m"
        public static let green = "\u{001B}[32m"
        public static let yellow = "\u{001B}[33m"
        public static let blue = "\u{001B}[34m"
        public static let magenta = "\u{001B}[35m"
        public static let cyan = "\u{001B}[36m"
        public static let white = "\u{001B}[37m"

        // 밝은 색상
        public static let brightBlack = "\u{001B}[90m"
        public static let brightRed = "\u{001B}[91m"
        public static let brightGreen = "\u{001B}[92m"
        public static let brightYellow = "\u{001B}[93m"
        public static let brightBlue = "\u{001B}[94m"
        public static let brightMagenta = "\u{001B}[95m"
        public static let brightCyan = "\u{001B}[96m"
        public static let brightWhite = "\u{001B}[97m"

        // 배경색
        public static let bgBlack = "\u{001B}[40m"
        public static let bgRed = "\u{001B}[41m"
        public static let bgGreen = "\u{001B}[42m"
        public static let bgYellow = "\u{001B}[43m"
        public static let bgBlue = "\u{001B}[44m"
        public static let bgMagenta = "\u{001B}[45m"
        public static let bgCyan = "\u{001B}[46m"
        public static let bgWhite = "\u{001B}[47m"

        /// 커서를 특정 위치로 이동
        public static func moveTo(row: Int, col: Int) -> String {
            return "\u{001B}[\(row);\(col)H"
        }

        /// 커서를 위로 이동
        public static func moveUp(_ n: Int = 1) -> String {
            return "\u{001B}[\(n)A"
        }

        /// 커서를 아래로 이동
        public static func moveDown(_ n: Int = 1) -> String {
            return "\u{001B}[\(n)B"
        }

        /// 커서를 오른쪽으로 이동
        public static func moveRight(_ n: Int = 1) -> String {
            return "\u{001B}[\(n)C"
        }

        /// 커서를 왼쪽으로 이동
        public static func moveLeft(_ n: Int = 1) -> String {
            return "\u{001B}[\(n)D"
        }

        /// 256색 전경색
        public static func fg256(_ color: Int) -> String {
            return "\u{001B}[38;5;\(color)m"
        }

        /// 256색 배경색
        public static func bg256(_ color: Int) -> String {
            return "\u{001B}[48;5;\(color)m"
        }
    }

    private init() {}

    /// Raw 모드 활성화 (키 입력을 즉시 처리)
    public func enableRawMode() {
        guard !isRawMode else { return }

        var raw = termios()
        tcgetattr(STDIN_FILENO, &raw)
        originalTermios = raw

        // Raw 모드 설정
        raw.c_lflag &= ~UInt32(ECHO | ICANON | ISIG | IEXTEN)
        raw.c_iflag &= ~UInt32(IXON | ICRNL | BRKINT | INPCK | ISTRIP)
        raw.c_oflag &= ~UInt32(OPOST)
        raw.c_cflag |= UInt32(CS8)

        // 최소 입력 문자 및 타임아웃 설정
        raw.c_cc.0 = 0  // VMIN
        raw.c_cc.1 = 1  // VTIME (0.1초 단위)

        tcsetattr(STDIN_FILENO, TCSAFLUSH, &raw)
        isRawMode = true

        // 커서 숨기기
        write(ANSI.hideCursor)
    }

    /// Raw 모드 비활성화
    public func disableRawMode() {
        guard isRawMode, var original = originalTermios else { return }

        tcsetattr(STDIN_FILENO, TCSAFLUSH, &original)
        isRawMode = false

        // 커서 보이기
        write(ANSI.showCursor)
        write(ANSI.reset)
    }

    /// 터미널 크기 가져오기
    public func getSize() -> (rows: Int, cols: Int) {
        var ws = winsize()
        if ioctl(STDOUT_FILENO, UInt(TIOCGWINSZ), &ws) == 0 {
            return (Int(ws.ws_row), Int(ws.ws_col))
        }
        // 기본값
        return (24, 80)
    }

    /// 화면 지우기
    public func clear() {
        write(ANSI.clearScreen)
        write(ANSI.moveCursorHome)
    }

    /// 문자열 출력
    public func write(_ text: String) {
        print(text, terminator: "")
        fflush(stdout)
    }

    /// 특정 위치에 문자열 출력
    public func writeAt(row: Int, col: Int, _ text: String) {
        write(ANSI.moveTo(row: row, col: col))
        write(text)
    }

    /// 키 입력 읽기 (non-blocking)
    public func readKey() -> KeyCode? {
        var buffer = [UInt8](repeating: 0, count: 4)
        let bytesRead = read(STDIN_FILENO, &buffer, 4)

        guard bytesRead > 0 else { return nil }

        // 이스케이프 시퀀스 처리
        if buffer[0] == 27 { // ESC
            if bytesRead == 1 {
                return .escape
            }
            if buffer[1] == 91 { // [
                switch buffer[2] {
                case 65: return .arrowUp
                case 66: return .arrowDown
                case 67: return .arrowRight
                case 68: return .arrowLeft
                case 72: return .home
                case 70: return .end
                case 51:
                    if buffer[3] == 126 { return .delete }
                default: break
                }
            }
            return .escape
        }

        // 특수 키
        switch buffer[0] {
        case 10, 13: return .enter
        case 127, 8: return .backspace
        case 9: return .tab
        case 3: return .ctrlC
        case 4: return .ctrlD
        case 17: return .ctrlQ
        default:
            if buffer[0] >= 32 && buffer[0] < 127 {
                return .char(Character(UnicodeScalar(buffer[0])))
            }
        }

        return nil
    }

    /// 프로그램 종료 시 정리
    deinit {
        disableRawMode()
    }
}

/// 키 코드 열거형
public enum KeyCode: Equatable {
    case char(Character)
    case enter
    case escape
    case backspace
    case delete
    case tab
    case arrowUp
    case arrowDown
    case arrowLeft
    case arrowRight
    case home
    case end
    case pageUp
    case pageDown
    case ctrlC
    case ctrlD
    case ctrlQ
}
