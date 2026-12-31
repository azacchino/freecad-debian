FROM debian:12-slim
ENV DEBIAN_FRONTEND=noninteractive MAMBA_ROOT_PREFIX=/work/mamba
RUN apt-get update && apt-get install -y --no-install-recommends \
    ca-certificates curl git build-essential python3 python3-yaml python3-venv \
    pkg-config patchelf xz-utils zstd file desktop-file-utils \
    libgl1-mesa-dri libgl1 libegl1 libglu1-mesa libopengl0 libx11-6 libxext6 \
    libxrender1 libxi6 libxrandr2 libxcursor1 libxinerama1 libxkbcommon-x11-0 \
    libxcb-cursor0 libdbus-1-3 libfontconfig1 libnss3 libasound2 xvfb xauth \
    && rm -rf /var/lib/apt/lists/*
# Official static binary; fixed version and checksum, independent of the host.
RUN curl -fL --retry 3 https://github.com/mamba-org/micromamba-releases/releases/download/2.10.0-1/micromamba-linux-64 -o /usr/local/bin/micromamba \
    && echo '73ffc9f5294c552c6abf3c647a014e3076a19e6dccd01286302e923a1cba9d1d  /usr/local/bin/micromamba' | sha256sum -c - \
    && chmod +x /usr/local/bin/micromamba
RUN python3 -m venv /pack-tools && /pack-tools/bin/pip install --no-cache-dir conda-pack==0.8.1
COPY scripts /recipe/scripts
WORKDIR /work
ENTRYPOINT ["/recipe/scripts/build.sh"]

