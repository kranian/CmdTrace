# CmdTrace GTK - Docker 기반 DEB 패징
# Copyright (c) 2026 kranian
# SPDX-License-Identifier: MIT

# ============================================
# Stage 1: 테스트 러너 (Unit Tests)
# ============================================
FROM python:3.12-slim AS test-runner

LABEL maintainer="kranian"
LABEL description="CmdTrace GTK unit test runner"

WORKDIR /app

# Install system dependencies
RUN apt-get update && apt-get install -y --no-install-recommends \
    curl \
    && rm -rf /var/lib/apt/lists/*

# Install Poetry
ENV POETRY_HOME="/opt/poetry"
ENV PATH="$POETRY_HOME/bin:$PATH"
RUN curl -sSL https://install.python-poetry.org | python3 - \
    && poetry config virtualenvs.create false

# Copy dependency files first (for caching)
COPY pyproject.toml ./

# Install dependencies
RUN poetry install --no-interaction --no-ansi --no-root

# Copy source code
COPY src/ ./src/
COPY tests/ ./tests/

# Set Python path
ENV PYTHONPATH="/app/src:$PYTHONPATH"

# Run tests
CMD ["pytest", "-v", "--cov=src", "--cov-report=term-missing"]

# ============================================
# Stage 2: 빌드 환경 (DEB 패징)
# ============================================
FROM python:3.12-slim AS builder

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
COPY pyproject.toml ./
COPY README.md ./
COPY src/ ./src/
COPY build/deb/DEBIAN ./deb-template/DEBIAN

# Build wheel package
RUN poetry build -f wheel

# ============================================
# Stage 3: DEB 패키지 생성
# ============================================
FROM ubuntu:24.04 AS packager

RUN apt-get update && apt-get install -y --no-install-recommends \
    python3 \
    python3-pip \
    python3-gi \
    gir1.2-gtk-4.0 \
    gir1.2-adw-1 \
    dpkg-dev \
    && rm -rf /var/lib/apt/lists/*

WORKDIR /package

# Copy wheel and DEBIAN control
COPY --from=builder /build/dist/*.whl /package/
COPY --from=builder /build/deb-template/DEBIAN /package/deb/DEBIAN

# Create package structure
RUN mkdir -p /package/deb/opt/cmdtrace-gtk \
    && mkdir -p /package/deb/usr/bin \
    && mkdir -p /package/deb/usr/share/applications \
    && mkdir -p /package/deb/usr/share/icons/hicolor/scalable/apps

# Install Python packages to target (--no-deps: system python3-gi 사용)
RUN pip3 install --target=/package/deb/opt/cmdtrace-gtk --break-system-packages --no-deps \
    /package/*.whl

# Create launcher script
RUN echo '#!/bin/bash' > /package/deb/usr/bin/cmdtrace-gtk \
    && echo 'export PYTHONPATH="/opt/cmdtrace-gtk:$PYTHONPATH"' >> /package/deb/usr/bin/cmdtrace-gtk \
    && echo 'export GI_TYPELIB=""' >> /package/deb/usr/bin/cmdtrace-gtk \
    && echo 'exec python3 -m cmdtrace_gtk.main "$@"' >> /package/deb/usr/bin/cmdtrace-gtk \
    && chmod +x /package/deb/usr/bin/cmdtrace-gtk

# Create desktop entry
COPY build/deb/usr/share/applications/cmdtrace-gtk.desktop /package/deb/usr/share/applications/

# Create icon directory and copy icon
RUN mkdir -p /package/deb/usr/share/icons/hicolor/scalable/apps
COPY build/deb/usr/share/icons/hicolor/scalable/apps/cmdtrace-gtk.svg /package/deb/usr/share/icons/hicolor/scalable/apps/

# Set proper permissions
RUN chmod 644 /package/deb/usr/share/applications/cmdtrace-gtk.desktop \
    && chmod 644 /package/deb/usr/share/icons/hicolor/scalable/apps/cmdtrace-gtk.svg

# Build DEB package
RUN cd /package && dpkg-deb --build deb cmdtrace-gtk_0.1.0_amd64.deb

# Clean up build artifacts (optional, for image size)
RUN rm -rf /package/opt/cmdtrace-gtk/*.egg-info \
    && rm -rf /package/opt/cmdtrace-gtk/__pycache__ \
    && apt-get clean \
    && rm -rf /var/lib/apt/lists/*

# Set working directory to root for proper path handling
WORKDIR /

# Keep DEB package
CMD ["bash", "-c", "ls -lah /package/*.deb"]

# ============================================
# Stage 4: 실행 환경 (런타임 테스트용)
# ============================================
# FROM ubuntu:24.04 AS runtime
#
# RUN apt-get update && apt-get install -y --no-install-recommends \
#     python3 \
#     python3-gi \
#     gir1.2-gtk-4.0 \
#     gir1.2 ├adwaita-1 \
#     && rm -rf /var/lib/apt/lists/*
#
# WORKDIR /app
#
# # Copy DEB package and install
# COPY --from=packager /package/*.deb /tmp/
# RUN dpkg -i /tmp/*.deb
#
# # Test application
# RUN python3 -c "import gi; gi.require_version('Gtk', '4.0'); from gi.repository import Gtk; print('GTK 4 OK')" \
#     && python3 -c "import cmdtrace_gtk.main; print('Import OK')" \
#     && cmdtrace-gtk --version
#
# CMD ["bash", "-c", "cmdtrace-gtk --help"]
# ============================================