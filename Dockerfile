# --- Build stage: compile mysqlclient and install dependencies into a venv ---
FROM python:3.14-slim AS build

RUN apt-get update && \
    apt-get install -y --no-install-recommends build-essential pkg-config default-libmysqlclient-dev && \
    rm -rf /var/lib/apt/lists/*

RUN python -m venv /venv
ENV PATH=/venv/bin:$PATH
COPY requirements.txt /tmp/requirements.txt
RUN pip install --no-cache-dir -r /tmp/requirements.txt

# --- Runtime stage ---
FROM python:3.14-slim

LABEL org.opencontainers.image.source="https://github.com/ScuttleSE/gbsfm_newshoes"

# libmariadb3: MySQL client library for mysqlclient
# ffmpeg: audio extraction for !ytdl
RUN apt-get update && \
    apt-get install -y --no-install-recommends libmariadb3 ffmpeg tzdata && \
    rm -rf /var/lib/apt/lists/*

# Node for yt-dlp's YouTube JS challenges. Debian's nodejs (20) is too old for
# yt-dlp, so take the binary from the official image. gbsfm.py expects /usr/bin/node.
COPY --from=node:24-trixie-slim /usr/local/bin/node /usr/bin/node

COPY --from=build /venv /venv
ENV PATH=/venv/bin:$PATH \
    PYTHONUNBUFFERED=1

RUN useradd --create-home --uid 1000 shoes && \
    mkdir /data /home/shoes/.cache && chown shoes /data /home/shoes/.cache
WORKDIR /shoes
COPY *.py /shoes/

USER shoes
CMD ["python", "bot.py"]
