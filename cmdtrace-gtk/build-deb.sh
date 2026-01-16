#!/bin/bash
# CmdTrace GTK - Docker 기반 DEB 패징 스크립트
# Copyright (c) 2026 kranian
# SPDX-License-Identifier: MIT

set -e  # 오류 시 중지

echo "🐳 CmdTrace GTK - DEB 패키징 시작"
echo ""

# 컬러러 이미지 이름
IMAGE_NAME="cmdtrace-gtk:builder"
PACKAGER_NAME="cmdtrace-gtk:packager"
TESTER_NAME="cmdtrace-gtk:tester"

# 1. Docker 이미지 빌드
echo "📦 Step 1: Docker 이미지 빌드..."
if docker compose -f docker-compose.yml build build-gtk; then
    echo "✅ 이미지 빌드 완료"
else
    echo "❌ 이미지 빌드 실패"
    exit 1
fi

echo ""

# 2. DEB 패키지 생성
echo "📦 Step 2: DEB 패키지 생성..."
if docker compose -f docker-compose.yml run --rm packager; then
    echo "✅ DEB 패키지 생성 완료"
else
    echo "❌ DEB 패키지 생성 실패"
    exit 1
fi

echo ""

# 3. DEB 패키지 확인
echo "📦 Step 3: DEB 패키지 확인..."
DEB_FILE=$(ls build/*.deb 2>/dev/null | head -1)
if [ -n "$DEB_FILE" ]; then
    echo "✅ DEB 패키지 생성됨: $DEB_FILE"
    ls -lh "build/$DEB_FILE"
else
    echo "❌ DEB 패키지를 찾을 수 없음"
    exit 1
fi

echo ""
echo "🎉 DEB 패키징 완료!"
echo ""
echo "설치 방법:"
echo "  sudo dpkg -i build/$DEB_FILE"
echo ""
echo "테스트 방법:"
echo "  docker compose -f docker-compose.yml run test-gtk"
