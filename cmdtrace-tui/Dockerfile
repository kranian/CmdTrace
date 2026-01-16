# CmdTrace TUI - Docker 기반 DEB 패키지 빌드
# Ubuntu 22.04 (Jammy) + Swift 5.9

# ============================================
# Stage 1: 빌드 환경
# ============================================
FROM swift:5.9-jammy AS builder

# 빌드 도구 설치
RUN apt-get update && apt-get install -y --no-install-recommends \
    dpkg-dev \
    fakeroot \
    gzip \
    && rm -rf /var/lib/apt/lists/*

# 작업 디렉토리 설정
WORKDIR /build

# cmdtrace-cli 소스 복사 (로컬 의존성)
COPY cmdtrace-cli /build/cmdtrace-cli

# cmdtrace-tui 소스 복사
COPY cmdtrace-tui /build/cmdtrace-tui

# Swift 패키지 의존성 해결 및 정적 빌드 (Swift 런타임 포함)
WORKDIR /build/cmdtrace-tui
RUN swift build -c release --static-swift-stdlib

# ============================================
# Stage 2: DEB 패키지 생성
# ============================================
FROM ubuntu:22.04 AS packager

# 패키징 도구 설치
RUN apt-get update && apt-get install -y --no-install-recommends \
    dpkg-dev \
    gzip \
    && rm -rf /var/lib/apt/lists/*

# 빌드 아티팩트 복사
WORKDIR /package
COPY --from=builder /build/cmdtrace-tui/.build/release/cmdtrace-tui /package/binary/
COPY --from=builder /build/cmdtrace-tui/build/deb /package/deb

# 바이너리 복사 및 패키지 빌드 스크립트
RUN mkdir -p /package/deb/usr/bin && \
    cp /package/binary/cmdtrace-tui /package/deb/usr/bin/ && \
    chmod 755 /package/deb/usr/bin/cmdtrace-tui

# 패키지 크기 계산 및 control 파일 업데이트
RUN INSTALLED_SIZE=$(du -sk /package/deb | cut -f1) && \
    sed -i "s/^Installed-Size:.*/Installed-Size: $INSTALLED_SIZE/" /package/deb/DEBIAN/control 2>/dev/null || \
    echo "Installed-Size: $INSTALLED_SIZE" >> /package/deb/DEBIAN/control

# DEB 패키지 생성
RUN dpkg-deb --build /package/deb /package/output.deb

# ============================================
# Stage 3: 출력 스테이지 (최소 이미지)
# ============================================
FROM scratch AS output

# 최종 DEB 패키지만 복사
COPY --from=packager /package/output.deb /cmdtrace-tui.deb