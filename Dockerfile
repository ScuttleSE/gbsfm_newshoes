# --- Build stage: compile mysqlclient and install dependencies into a venv ---
FROM python:3.13-slim AS build

RUN apt-get update && \
    apt-get install -y --no-install-recommends build-essential pkg-config default-libmysqlclient-dev && \
    rm -rf /var/lib/apt/lists/*

RUN python -m venv /venv
ENV PATH=/venv/bin:$PATH
COPY requirements.txt /tmp/requirements.txt
RUN pip install --no-cache-dir -r /tmp/requirements.txt

# --- Runtime stage ---
FROM python:3.13-slim

LABEL org.opencontainers.image.source="https://github.com/ScuttleSE/gbsfm_newshoes"

# libmariadb3: MySQL client library for mysqlclient
# ffmpeg: audio extraction for !ytdl; nodejs: yt-dlp's YouTube JS challenges
RUN apt-get update && \
    apt-get install -y --no-install-recommends libmariadb3 ffmpeg nodejs tzdata && \
    rm -rf /var/lib/apt/lists/*

COPY --from=build /venv /venv
ENV PATH=/venv/bin:$PATH \
    PYTHONUNBUFFERED=1

RUN useradd --create-home --uid 1000 shoes && mkdir /data && chown shoes /data
WORKDIR /shoes
COPY *.py /shoes/

USER shoes
CMD ["python", "bot.py"]
