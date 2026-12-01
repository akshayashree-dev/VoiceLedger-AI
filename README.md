# VoiceLedger AI

An offline-first conversational ledger built for the Scaler × Wispr Flow hackathon. VoiceLedger accepts natural-language money notes, parses them locally, and keeps transactions in SQLite. No API key, account, or `.env` file is needed to run it.

## Run with Docker

From the project root:

```powershell
docker compose up --build
```

Open [http://localhost:5000](http://localhost:5000). The container binds `0.0.0.0:5000` and publishes port `5000`; transaction data persists in `data/voiceledger.db`. Run detached with `docker compose up --build -d`, and stop with `docker compose down`.

The optional `.env.example` documents the future `GEMINI_API_KEY` setting. It is intentionally empty and is not loaded by Compose. The current Gemini interface is a no-network stub; all everyday parsing uses the local voice parser.

## Run locally

Python 3.11 or newer is recommended.

```powershell
py -m venv .venv
.\.venv\Scripts\Activate.ps1
pip install -r requirements.txt
python -m backend.app
```

The local server listens on `0.0.0.0:5000`. `DATABASE_PATH` may point to a different SQLite file; by default it is `data/voiceledger.db`, created automatically with WAL mode enabled.

## Voice and Wispr Flow

Click an example phrase or type directly in the large input. For browser dictation, press the microphone button and allow speech recognition. Alternatively, use Wispr Flow to dictate into the same focused input field, then press **Add to my story**. Natural phrases such as “I spent 180 rupees on lunch,” “Received 5000 rupees from freelance work,” and “Paid 750 for electricity” work offline. Compound entries can be joined with “and.” Optional spoken confirmation can be enabled below the input.

The parser uses explicit amount detection and a small set of transparent category rules. It never fabricates a missing amount. Browser speech recognition availability depends on the browser; typed input and Wispr Flow remain available if it is unsupported.

## API

All API responses are JSON, including application errors.

| Method | Endpoint | Purpose |
| --- | --- | --- |
| GET | `/api/health` | Runtime and local parser status |
| POST | `/api/parse` | Parse `{"text":"Spent 180 on lunch"}`; optionally save with `"auto_save": true` |
| GET | `/api/transactions` | List transactions; optional `type`, `limit`, and `offset` |
| POST | `/api/transactions` | Create a validated transaction |
| GET | `/api/transactions/<id>` | Fetch one transaction |
| PUT | `/api/transactions/<id>` | Replace transaction fields |
| DELETE | `/api/transactions/<id>` | Delete one transaction |
| GET | `/api/analytics/summary` | Income, expenses, balance, and count |
| GET | `/api/analytics/categories` | Aggregates by category and transaction type |
| GET | `/api/analytics/trends` | Six-month income and expense series |

Transaction fields are `amount`, `transaction_type` (`income` or `expense`), `category`, `description`, and `transaction_date` (`YYYY-MM-DD`). SQLite adds `id` and `created_at`.

## Architecture / pitch notes

- **Experience:** Storybook-inspired Memphis cards and inline SVG illustrations make the ledger approachable; the responsive dashboard pairs voice entry with editable transaction history.
- **Local-first core:** Flask routes call a deterministic offline parser, Pydantic validates write payloads, and parameterized SQLite queries persist entries with WAL and busy timeout.
- **Future-ready, not key-dependent:** `gemini_client.py` exposes an explicit not-configured response without making external requests. The current product and its core workflow work without it.
- **Operational simplicity:** Compose builds a single Python image, mounts only the data directory, and restarts the web service. No `.env` or external service is required.
- **Quality:** Focused pytest coverage exercises schema validation, parsing, CRUD, and empty/populated analytics.

## Tests

```powershell
pytest -v
```
