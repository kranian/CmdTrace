#!/bin/bash
# CmdTrace TUI - Docker 기반 DEB 패키지 빌드 스크립트
# 사용법: ./build-docker.sh [옵션]
#
# 옵션:
#   --no-cache    Docker 캐시 없이 빌드
#   --help        도움말 표시

set -e

# 색상 정의
RED='\033[0;31m'
GREEN='\033[0;32m'
YELLOW='\033[1;33m'
NC='\033[0m' # No Color

# 스크립트 디렉토리로 이동
SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
cd "$SCRIPT_DIR"

# 버전 정보
VERSION="2.4.0"
OUTPUT_DIR="cmdtrace-tui/build"
OUTPUT_FILE="${OUTPUT_DIR}/cmdtrace-tui_${VERSION}_amd64.deb"

# 도움말 함수
show_help() {
    echo "CmdTrace TUI - Docker 기반 DEB 패키지 빌드"
    echo ""
    echo "사용법: $0 [옵션]"
    echo ""
    echo "옵션:"
    echo "  --no-cache    Docker 캐시 없이 빌드"
    echo "  --help        이 도움말 표시"
    echo ""
    echo "출력: ${OUTPUT_FILE}"
}

# Docker 설치 확인
check_docker() {
    if ! command -v docker &> /dev/null; then
        echo -e "${RED}오류: Docker가 설치되지 않았습니다.${NC}"
        echo "Docker 설치: https://docs.docker.com/engine/install/"
        exit 1
    fi

    if ! docker info &> /dev/null; then
        echo -e "${RED}오류: Docker 데몬이 실행되지 않거나 권한이 없습니다.${NC}"
        echo "Docker 서비스를 시작하거나 사용자를 docker 그룹에 추가하세요."
        exit 1
    fi
}

# 빌드 옵션 파싱
NO_CACHE=""
while [[ $# -gt 0 ]]; do
    case $1 in
        --no-cache)
            NO_CACHE="--no-cache"
            shift
            ;;
        --help|-h)
            show_help
            exit 0
            ;;
        *)
            echo -e "${RED}알 수 없는 옵션: $1${NC}"
            show_help
            exit 1
            ;;
    esac
done

# Docker 확인
check_docker

echo -e "${GREEN}========================================${NC}"
echo -e "${GREEN}CmdTrace TUI DEB 패키지 빌드 (Docker)${NC}"
echo -e "${GREEN}========================================${NC}"
echo ""

# 출력 디렉토리 생성
mkdir -p "$OUTPUT_DIR"

# 기존 파일 삭제
if [ -f "$OUTPUT_FILE" ]; then
    echo -e "${YELLOW}기존 패키지 파일 삭제: ${OUTPUT_FILE}${NC}"
    rm -f "$OUTPUT_FILE"
fi

# Docker 빌드 실행
echo -e "${GREEN}Docker 이미지 빌드 중...${NC}"
echo ""

BUILD_START=$(date +%s)

docker build \
    $NO_CACHE \
    -f cmdtrace-tui/Dockerfile \
    -t cmdtrace-tui-builder:latest \
    --target packager \
    .

# 빌드 결과물 추출
echo ""
echo -e "${GREEN}DEB 패키지 추출 중...${NC}"

# 임시 컨테이너에서 패키지 복사
CONTAINER_ID=$(docker create cmdtrace-tui-builder:latest)
docker cp "${CONTAINER_ID}:/package/output.deb" "$OUTPUT_FILE"
docker rm "$CONTAINER_ID" > /dev/null

BUILD_END=$(date +%s)
BUILD_TIME=$((BUILD_END - BUILD_START))

# 결과 확인
if [ -f "$OUTPUT_FILE" ]; then
    FILE_SIZE=$(du -h "$OUTPUT_FILE" | cut -f1)
    echo ""
    echo -e "${GREEN}========================================${NC}"
    echo -e "${GREEN}빌드 성공!${NC}"
    echo -e "${GREEN}========================================${NC}"
    echo ""
    echo "패키지 파일: ${OUTPUT_FILE}"
    echo "파일 크기: ${FILE_SIZE}"
    echo "빌드 시간: ${BUILD_TIME}초"
    echo ""
    echo "설치 명령:"
    echo "  sudo dpkg -i ${OUTPUT_FILE}"
    echo ""
    echo "패키지 정보 확인:"
    echo "  dpkg-deb -I ${OUTPUT_FILE}"
    echo ""
else
    echo -e "${RED}오류: 패키지 파일이 생성되지 않았습니다.${NC}"
    exit 1
fi
