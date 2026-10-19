# ToxicShield API

A fine-tuned DistilBERT model that classifies text as **Non-Toxic** or one of:
Death Threat, Ethnicity Discrimination, Religious Attack, Vulgar Language, body_shaming.
It also works as a Facebook Page webhook that hides toxic comments automatically.

The service runs a compressed **ONNX int8** copy of the model (`toxicshield_onnx/`, ~68 MB, no PyTorch),
so it fits free hosting tiers with 512 MB RAM. The original PyTorch model stays in `toxicshield_model/`.

## Endpoints

| Method | Path | Auth | Purpose |
|---|---|---|---|
| GET | `/health` | none | Status, labels, whether Facebook is configured |
| POST | `/predict` | `X-API-Key` | `{"text": "..."}` → verdict |
| POST | `/predict/batch` | `X-API-Key` | `{"texts": [...]}` (max 64) |
| GET/POST | `/webhook` | Meta signature | Facebook Page webhook |
| GET | `/moderation/log` | `X-API-Key` | Recent moderation decisions |

Interactive docs: `/docs`

## Settings (environment variables)

| Name | Meaning |
|---|---|
| `API_KEY` | Required in the `X-API-Key` header for `/predict` and `/moderation/log` |
| `FB_VERIFY_TOKEN` | Any secret string; the same value goes into the Meta Webhooks setup |
| `FB_APP_SECRET` | Meta app → App settings → Basic → App secret |
| `FB_PAGE_ACCESS_TOKEN` | Long-lived Page access token (`pages_manage_engagement`, `pages_read_user_content`) |
| `TOXIC_THRESHOLD` | Minimum confidence to hide a comment (default `0.80`) |
| `HIDE_LABELS` | Comma-separated labels to hide; empty = all toxic labels |
| `DRY_RUN` | `true` (default) = only log, never hide. Set `false` to go live |
| `GRAPH_API_VERSION` | Graph API version (default `v24.0`) |
| `MODEL_BACKEND` | `onnx` (default when the ONNX file exists) or `torch` |
| `PREDICT_CHUNK_SIZE` | Texts per model run (default `2`; keeps memory low) |
| `DATABASE_URL` | Supabase **Session pooler** `postgresql://` address. Empty = local SQLite file `toxicshield.db` |
| `TOKEN_ENCRYPTION_KEY` | Fernet key that encrypts stored Page tokens. Never change it once Pages are connected |
| `JWT_SECRET` | Signs the app's login tokens |
| `FB_APP_ID`, `FB_LOGIN_CONFIG_ID` | Meta App ID and the Facebook Login for Business configuration ID |

## Code layout

```
app/
  main.py          app startup, routers
  config.py        settings from environment / .env
  classifier.py    model loading (ONNX or PyTorch)
  db.py, models.py database connection and tables
  security.py      API key, token encryption, login tokens (JWT)
  routes/          system, predict, webhook, facebook_admin
  services/        graph (Facebook Graph API), moderation (webhook handling)
```

The step-by-step plan for the Flutter app is in `docs/IMPLEMENTATION_PLAN.md`.

## Run locally

```
.venv\Scripts\python.exe -m uvicorn app.main:app --host 127.0.0.1 --port 8000
```
Settings are read from a `.env` file (see `.env.example`).

## Tools

| Command | What it does |
|---|---|
| `.venv\Scripts\python.exe tools\export_onnx.py` | Rebuild `toxicshield_onnx/` from `toxicshield_model/` (after retraining) |
| `.venv\Scripts\python.exe tools\compare_models.py [test.csv]` | Compare original vs compressed predictions |
| `.venv\Scripts\python.exe tools\measure_memory.py .venv-deploy\Scripts\python.exe` | Peak memory of the server |
| `.venv\Scripts\python.exe -m pytest -q tests` | Run the tests |

Install for development: `pip install -r requirements-dev.txt`. Deployment uses only `requirements.txt`.

## Deploy on Render (free)

`render.yaml` + `Dockerfile` describe the service. Push this folder to GitHub, then in Render choose
**New → Blueprint** and pick the repository. Render asks for the secret values.
