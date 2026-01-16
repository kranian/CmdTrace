#!/bin/bash
# CmdTrace TUI DEB 패키지 빌드 스크립트
# Ubuntu 22.04+ 용

set -e

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
BUILD_DIR="$SCRIPT_DIR/build"
DEB_DIR="$BUILD_DIR/deb"
VERSION="2.4.0"
PACKAGE_NAME="cmdtrace-tui"

echo "=========================================="
echo "CmdTrace TUI DEB 패키지 빌드"
echo "버전: $VERSION"
echo "=========================================="

# Swift 컴파일러 확인
SWIFT_PATH="/usr/local/swift/usr/bin/swift"
if [ ! -f "$SWIFT_PATH" ]; then
    echo "오류: Swift 컴파일러를 찾을 수 없습니다: $SWIFT_PATH"
    echo "Swift 5.9+ 설치가 필요합니다."
    exit 1
fi

echo ""
echo "[1/5] Swift 버전 확인..."
$SWIFT_PATH --version

echo ""
echo "[2/5] Release 모드로 빌드 중..."
cd "$SCRIPT_DIR"
$SWIFT_PATH build -c release

echo ""
echo "[3/5] DEB 디렉토리 구조 준비..."
# 기존 빌드 정리
rm -rf "$DEB_DIR/usr/bin/"*

# 바이너리 복사
cp ".build/release/cmdtrace-tui" "$DEB_DIR/usr/bin/"
chmod 755 "$DEB_DIR/usr/bin/cmdtrace-tui"

echo ""
echo "[4/5] 문서 파일 생성..."
# copyright 파일 생성
cat > "$DEB_DIR/usr/share/doc/$PACKAGE_NAME/copyright" << 'EOFCOPY'
Format: https://www.debian.org/doc/packaging-manuals/copyright-format/1.0/
Upstream-Name: cmdtrace-tui
Source: https://github.com/cmdtrace/cmdtrace

Files: *
Copyright: 2024 CmdTrace Team
License: MIT

License: MIT
 Permission is hereby granted, free of charge, to any person obtaining a copy
 of this software and associated documentation files (the "Software"), to deal
 in the Software without restriction, including without limitation the rights
 to use, copy, modify, merge, publish, distribute, sublicense, and/or sell
 copies of the Software, and to permit persons to whom the Software is
 furnished to do so, subject to the following conditions:
 .
 The above copyright notice and this permission notice shall be included in all
 copies or substantial portions of the Software.
 .
 THE SOFTWARE IS PROVIDED "AS IS", WITHOUT WARRANTY OF ANY KIND, EXPRESS OR
 IMPLIED, INCLUDING BUT NOT LIMITED TO THE WARRANTIES OF MERCHANTABILITY,
 FITNESS FOR A PARTICULAR PURPOSE AND NONINFRINGEMENT. IN NO EVENT SHALL THE
 AUTHORS OR COPYRIGHT HOLDERS BE LIABLE FOR ANY CLAIM, DAMAGES OR OTHER
 LIABILITY, WHETHER IN AN ACTION OF CONTRACT, TORT OR OTHERWISE, ARISING FROM,
 OUT OF OR IN CONNECTION WITH THE SOFTWARE OR THE USE OR OTHER DEALINGS IN THE
 SOFTWARE.
EOFCOPY

# changelog 파일 생성
cat > "$DEB_DIR/usr/share/doc/$PACKAGE_NAME/changelog.Debian" << 'EOFLOG'
cmdtrace-tui (2.4.0) stable; urgency=medium

  * Initial Linux release
  * ANSI escape code based TUI implementation
  * Session browser with search functionality
  * Keyboard navigation support

 -- CmdTrace Team <cmdtrace@example.com>  $(date -R)
EOFLOG
gzip -9 -f "$DEB_DIR/usr/share/doc/$PACKAGE_NAME/changelog.Debian"

echo ""
echo "[5/5] DEB 패키지 생성..."
# 패키지 크기 계산
INSTALLED_SIZE=$(du -sk "$DEB_DIR" | cut -f1)
sed -i "s/^Installed-Size:.*/Installed-Size: $INSTALLED_SIZE/" "$DEB_DIR/DEBIAN/control" 2>/dev/null || \
    echo "Installed-Size: $INSTALLED_SIZE" >> "$DEB_DIR/DEBIAN/control"

# DEB 패키지 빌드
cd "$BUILD_DIR"
dpkg-deb --build deb "${PACKAGE_NAME}_${VERSION}_amd64.deb"

echo ""
echo "=========================================="
echo "빌드 완료!"
echo "패키지 위치: $BUILD_DIR/${PACKAGE_NAME}_${VERSION}_amd64.deb"
echo ""
echo "설치 방법:"
echo "  sudo dpkg -i $BUILD_DIR/${PACKAGE_NAME}_${VERSION}_amd64.deb"
echo ""
echo "실행 방법:"
echo "  cmdtrace-tui"
echo "=========================================="
