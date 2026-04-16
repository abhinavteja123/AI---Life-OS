# AI Life OS

Intelligent personal productivity assistant: **M1** NLP (sentence-transformers + spaCy) → **M2** Experta forward chaining → **M3** SQLite memory → **M4** A* + CSP → **M5** STRIPS-style DAG planner → **M6** RandomForest + Q-learning hooks.

**No external LLM APIs** — scheduling decisions come from the classical AI modules above.

## Layout

See `AI_Life_OS_Master_Prompt.md` in the parent folder for the full specification. This repo root is `ai-life-os/`.

## Quick start (local)

```bash
cd ai-life-os
python -m venv .venv
.venv\Scripts\activate   # Windows
pip install -r requirements.txt
# If experta + frozendict conflict:
pip install experta==1.9.4 --no-deps && pip install "frozendict>=2.3.4"
python -m spacy download en_core_web_sm

set PYTHONPATH=.
python -m uvicorn backend.main:app --host 0.0.0.0 --port 8000
```

Frontend:

```bash
cd frontend
npm install
npm run dev
```

Open the Vite URL (default `http://localhost:5173`). Set `VITE_API_URL` if the API is not on `http://localhost:8000`.

## Tests

```bash
set PYTHONPATH=.
python -m pytest backend/tests -q
```

## Docker

From `ai-life-os`:

```bash
docker compose up --build
```

Backend: `http://localhost:8000` · Frontend preview: `http://localhost:3000`

## API

- `POST /api/schedule` — `{ "text": "...", "user_id": "..." }`
- `POST /api/feedback` — completion outcomes for learning
- `GET /api/history/{user_id}`
- `GET /api/explain/{session_id}`
- `GET /health`

## Author

Abhinav Teja · SRM University AP · B.Tech CSE (AI & ML)
