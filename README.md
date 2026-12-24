# Krikbuzz Live

A real-time cricket match centre with AI: live simulated scores, over predictions, a leaderboard, fan chat and a match assistant.

**To install and learn it, follow [docs/STEPS.md](docs/STEPS.md).**

![Dashboard](docs/screenshots/dashboard.png)
![Mobile](docs/screenshots/mobile.png)

## Technology

React, Vite, Axios, React Router, Django, Django REST Framework, Channels, Daphne, JWT, PostgreSQL, Redis, Google Gemini.

## Folders

    backend/   config/ (settings)  accounts/ (users)  matches/ (cricket, API, WebSocket, AI, tests)
    frontend/  src/api  src/realtime  src/context  src/components  src/pages
    docs/      step-by-step guide and screenshots

## API

| Method and path | Login | Purpose |
|---|---|---|
| GET `/api/health` | no | Health check |
| POST `/api/auth/signup`, `login`, `refresh`, `logout` | no | Accounts |
| GET `/api/auth/me` | yes | Profile |
| GET `/api/matches`, `/api/matches/:id` | no | Matches, score, scorecard |
| GET `/api/matches/:id/balls?since=` | no | Balls after a sequence number |
| GET, POST `/api/matches/:id/predictions` | yes | `{innings, over, bucket}` |
| GET `/api/matches/:id/leaderboard` | no | Rankings |
| GET, POST `/api/matches/:id/chat` | POST only | `{text}`; 422 abusive, 429 too fast |
| POST `/api/matches/:id/ask` | yes | `{question}` returns `{answer}` |
| GET `/api/matches/:id/summary` | no | Innings summary and 3 highlights |
| POST `/api/matches/:id/simulate` | admin | `{action: start, pause, reset or step}` |

## How live updates work

Address: `/ws?matchId=demo&since=0`

- PostgreSQL is the source of truth. A new connection first replays every ball after `since`.
- One hub per match on each server reads new data once and shares it with all connected fans.
- Redis signals "something changed" between servers. Hubs also check the database every 0.25 seconds.
- There is no endless background process. Connected viewers drive `tick()`; a row lock and a unique `(match, seq)` constraint prevent duplicate balls.
- The demo loops: after a game ends, the next one begins. The last 20 games are kept.

## Database models

| Model | Purpose |
|---|---|
| CustomUser | Email login and role |
| Match | Teams, status, latest sequence number |
| Innings | One team's batting turn |
| Ball | One delivery; all scores are calculated from these |
| AICommentary | Gemini's sentence, stored apart so it never delays a ball |
| Prediction | One guess per user per over |
| ChatMessage | Moderated messages |
| RateHit | Counts actions for rate limits |

## AI

- Signup and login return `token` (plus a `refresh` token).
- Commentary is written after the ball is sent. A rule-based sentence shows until then, or for good if Gemini fails.
- Common match questions are answered directly from the database. Others go to Gemini with match data only, and answers containing unknown numbers are refused.
- Chat is checked by a small word list and then Gemini. If Gemini is down, only the word list applies.
- These checks reduce AI mistakes but cannot rule them all out.

## Environment variables

See `backend/.env.example` and `frontend/.env.example`.

## Testing

    cd backend
    python manage.py test

Load test (resets the demo match, so use it only locally): start the server, `pip install websockets`, then `python loadtest.py EMAIL PASSWORD`.

Local Linux results (Python 3.14, PostgreSQL 16, Redis, one Daphne process): 50 of 50 clients received identical balls in order without duplicates. Time from a ball being saved to arriving: median 24 ms, 95th percentile 39 ms, maximum 40 ms. Two servers sharing Redis also delivered identical balls. This does not predict speed over the internet or on Vercel.

## Known limits

- The match advances only while someone is watching or polling it.
- On Vercel, connections close at the function's time limit and reconnect. The 1-second target has not been tested there.
- Login tokens are kept in browser local storage, which a cross-site scripting bug could read.
- Login rate limiting is counted separately on each server.
- The frontend shows one match (`demo`).
- Accessibility has basic keyboard and screen-reader support but has not been tested with a screen reader.
- Bonus features (push notifications, offline PWA, voice) are not built.
- Not tested: Vercel deployment and live Gemini calls.

## At 100,000 fans

The open connections would break first: many server instances are needed, each holding memory per fan. Next come database connections (use a pooler) and mass reconnects after a restart, which all ask for replay at once. A managed real-time service would be worth considering.

## Interview talking points

- **Why calculate the score from balls?** One source of truth, so totals cannot drift.
- **How are duplicate balls prevented?** Row lock with `skip_locked`, plus a unique constraint.
- **How does reconnect work?** The client sends its last sequence number; the server returns everything after it.
- **Why are predictions safe from late entries?** Submitting and bowling lock the same match row.
- **Why check permissions on the server?** Anyone can call the API without using the buttons.
