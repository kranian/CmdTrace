#!/bin/bash
# CmdTrace GTK - DEB 패키지 빌드 스크립트
# Copyright (c) 2026 kranian
# SPDX-License-Identifier: MIT

set -e

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
cd "$SCRIPT_DIR"

# 색상 정의
RED='\033[0;31m'
GREEN='\033[0;32m'
YELLOW='\033[1;33m'
NC='\033[0m' # No Color

echo -e "${GREEN}🔨 CmdTrace GTK DEB 패키지 빌드 시작${NC}"
echo "========================================"

# 출력 디렉토리 생성
OUTPUT_DIR="$SCRIPT_DIR/dist"
mkdir -p "$OUTPUT_DIR"

# Docker 빌드
echo -e "${YELLOW}📦 Docker 이미지 빌드 중...${NC}"
docker build -t cmdtrace-gtk-builder .

# 임시 컨테이너 생성 및 DEB 파일 추출
echo -e "${YELLOW}📤 DEB 파일 추출 중...${NC}"
CONTAINER_ID=$(docker create cmdtrace-gtk-builder)
docker cp "$CONTAINER_ID:/package/cmdtrace-gtk_0.1.0_amd64.deb" "$OUTPUT_DIR/"
docker rm "$CONTAINER_ID" > /dev/null

# 결과 확인
if [ -f "$OUTPUT_DIR/cmdtrace-gtk_0.1.0_amd64.deb" ]; then
    echo ""
    echo -e "${GREEN}✅ 빌드 성공!${NC}"
    echo "========================================"
    echo -e "📁 출력 파일: ${GREEN}$OUTPUT_DIR/cmdtrace-gtk_0.1.0_amd64.deb${NC}"
    echo ""
    echo "패키지 정보:"
    dpkg-deb --info "$OUTPUT_DIR/cmdtrace-gtk_0.1.0_amd64.deb" 2>/dev/null || true
    echo ""
    echo "설치 방법:"
    echo -e "  ${YELLOW}sudo dpkg -i $OUTPUT_DIR/cmdtrace-gtk_0.1.0_amd64.deb${NC}"
    echo -e "  ${YELLOW}sudo apt-get install -f${NC}  # 의존성 설치"
else
    echo -e "${RED}❌ 빌드 실패: DEB 파일을 찾을 수 없습니다${NC}"
    exit 1
fi
