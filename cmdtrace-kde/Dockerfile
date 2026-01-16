# CmdTrace KDE - Docker 기반 빌드 및 테스트
# Copyright (c) 2026 kranian
# SPDX-License-Identifier: MIT

# ============================================
# Stage 1: 테스트 러너 (Unit Tests)
# ============================================
FROM python:3.10-slim AS test-runner

LABEL maintainer="kranian"
LABEL description="CmdTrace KDE unit test runner"

WORKDIR /app

# Install system dependencies for Poetry
RUN apt-get update && apt-get install -y --no-install-recommends \
    curl \
    && rm -rf /var/lib/apt/lists/*

# Install Poetry
ENV POETRY_HOME="/opt/poetry"
ENV PATH="$POETRY_HOME/bin:$PATH"
RUN curl -sSL https://install.python-poetry.org | python3 - \
    && poetry config virtualenvs.create false

# Copy dependency files first (for caching)
COPY pyproject.toml poetry.lock* ./

# Install dependencies (without PyQt6 GUI - not needed for mocked tests)
RUN poetry install --no-interaction --no-ansi --no-root

# Copy source code
COPY src/ ./src/
COPY tests/ ./tests/

# Set Python path
ENV PYTHONPATH="/app/src:$PYTHONPATH"

# Run tests by default
CMD ["pytest", "-v", "--cov=src", "--cov-report=term-missing", "--cov-report=html:coverage_report"]

# ============================================
# Stage 2: 빌드 환경 (DEB 패키징)
# ============================================
FROM python:3.10-slim AS builder

WORKDIR /build

# Install build dependencies
RUN apt-get update && apt-get install -y --no-install-recommends \
    curl \
    dpkg-dev \
    fakeroot \
    && rm -rf /var/lib/apt/lists/*

# Install Poetry
ENV POETRY_HOME="/opt/poetry"
ENV PATH="$POETRY_HOME/bin:$PATH"
RUN curl -sSL https://install.python-poetry.org | python3 - \
    && poetry config virtualenvs.create false

# Copy project files
COPY pyproject.toml poetry.lock* README.md ./
COPY src/ ./src/
COPY build/deb/DEBIAN ./deb-template/DEBIAN

# Build wheel package
RUN poetry build -f wheel

# ============================================
# Stage 3: DEB 패키지 생성
# ============================================
FROM ubuntu:22.04 AS packager

RUN apt-get update && apt-get install -y --no-install-recommends \
    python3 \
    python3-pip \
    dpkg-dev \
    && rm -rf /var/lib/apt/lists/*

WORKDIR /package

# Copy wheel and DEBIAN control
COPY --from=builder /build/dist/*.whl /package/
COPY --from=builder /build/deb-template/DEBIAN /package/deb/DEBIAN

# Create package structure
RUN mkdir -p /package/deb/opt/cmdtrace-kde \
    && mkdir -p /package/deb/usr/bin \
    && mkdir -p /package/deb/usr/share/applications \
    && mkdir -p /package/deb/usr/share/icons/hicolor/scalable/apps

# Install Python package to /opt
RUN pip3 install --target=/package/deb/opt/cmdtrace-kde /package/*.whl

# Create launcher script
RUN echo '#!/bin/bash' > /package/deb/usr/bin/cmdtrace-kde \
    && echo 'export PYTHONPATH="/opt/cmdtrace-kde:$PYTHONPATH"' >> /package/deb/usr/bin/cmdtrace-kde \
    && echo 'exec python3 -m cmdtrace_kde.main "$@"' >> /package/deb/usr/bin/cmdtrace-kde \
    && chmod 755 /package/deb/usr/bin/cmdtrace-kde

# Create desktop entry
RUN echo '[Desktop Entry]' > /package/deb/usr/share/applications/org.cmdtrace.kde.desktop \
    && echo 'Name=CmdTrace' >> /package/deb/usr/share/applications/org.cmdtrace.kde.desktop \
    && echo 'Comment=Claude Code Session Manager' >> /package/deb/usr/share/applications/org.cmdtrace.kde.desktop \
    && echo 'Exec=cmdtrace-kde' >> /package/deb/usr/share/applications/org.cmdtrace.kde.desktop \
    && echo 'Icon=org.cmdtrace.kde' >> /package/deb/usr/share/applications/org.cmdtrace.kde.desktop \
    && echo 'Terminal=false' >> /package/deb/usr/share/applications/org.cmdtrace.kde.desktop \
    && echo 'Type=Application' >> /package/deb/usr/share/applications/org.cmdtrace.kde.desktop \
    && echo 'Categories=Development;Utility;' >> /package/deb/usr/share/applications/org.cmdtrace.kde.desktop

# Calculate installed size and update control
RUN INSTALLED_SIZE=$(du -sk /package/deb | cut -f1) && \
    sed -i "s/^Installed-Size:.*/Installed-Size: $INSTALLED_SIZE/" /package/deb/DEBIAN/control 2>/dev/null || \
    echo "Installed-Size: $INSTALLED_SIZE" >> /package/deb/DEBIAN/control

# Build DEB package
RUN dpkg-deb --build /package/deb /package/cmdtrace-kde.deb

# ============================================
# Stage 4: 출력 스테이지 (최소 이미지)
# ============================================
FROM scratch AS output

COPY --from=packager /package/cmdtrace-kde.deb /cmdtrace-kde.deb
