This is the discord-bot fot gbs.fm

Lots of odd functionality, and I bet the code it weird AF.

Anyhoo...this is what we've got.

## Running with Docker Compose

```sh
cp .env.example .env    # then fill in the values
mkdir -p data           # optional: put cookies.txt here for !ytdl (must be writable by uid 1000)
docker compose up -d --build
```

All settings live in `.env` and are read by `config.py`; don't put secrets in `config.py`.

To pick up new code or a newer yt-dlp (YouTube breaks it regularly), rebuild:

```sh
git pull && docker compose build --pull && docker compose up -d
```
