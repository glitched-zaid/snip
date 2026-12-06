# Snip

A tiny URL shortener with a JSON API, built with **zero runtime dependencies** (Python standard library only).

![CI](https://github.com/glitched-zaid/snip/actions/workflows/ci.yml/badge.svg)

## Features

- REST-style JSON API plus HTTP redirects
- SQLite storage with idempotent inserts (same URL, same code)
- Base62 short codes derived from database IDs (no collisions, no random retries)
- Click tracking and a "top links" endpoint
- Input validation (http/https only, length limits, body size limits)
- Test suite (pytest) and GitHub Actions CI

## Quick start

```bash
git clone https://github.com/glitched-zaid/snip.git
cd snip
python -m snip --port 8000
```

```bash
# create a short link
curl -X POST localhost:8000/api/links \
  -H "Content-Type: application/json" \
  -d '{"url": "https://example.com/some/long/path"}'

# follow it
curl -i localhost:8000/2Bj

# stats and leaderboard
curl localhost:8000/api/links/2Bj
curl localhost:8000/api/links
```

## API

| Method | Path | Description |
|--------|------|-------------|
| POST | `/api/links` | Body `{"url": "..."}`. Returns 201 with `code`, `short_url`, `clicks`. |
| GET | `/api/links` | Top 10 links by clicks. |
| GET | `/api/links/<code>` | Stats for one link. |
| GET | `/<code>` | 302 redirect to the original URL and increments clicks. |

## How it works

1. A URL is inserted into SQLite; its auto-increment `id` is unique by construction.
2. The `id` (plus an offset so codes aren't 1 character long) is encoded in base62 (`snip/codec.py`).
3. Decoding a code gives the row ID back, so lookups are a primary-key read.

**Design trade-offs:** sequential IDs make codes guessable. That's fine for a demo, but a production system would add a salted/shuffled alphabet or random IDs. SQLite and `http.server` keep the project dependency-free; the storage layer is isolated so it could be swapped for Postgres or a framework like FastAPI.

## Project layout

```
snip/
  codec.py     base62 encode/decode
  storage.py   SQLite layer
  server.py    HTTP handler, validation, CLI
tests/         pytest suites for each layer
```

## Running tests

```bash
pip install pytest
pytest
```

## Ideas for extending it

- Custom aliases and link expiry
- Rate limiting per IP
- A small HTML front end
- Dockerfile and deployment to a free host

## License

MIT
