# ToxicShield – Handoff

_Last updated: 25 October 2026. Read this first, then `docs/IMPLEMENTATION_PLAN.md` (the 32-step plan)._

ToxicShield is a fine-tuned DistilBERT hate-speech classifier, served as a FastAPI service that moderates
comments on a Facebook Page automatically. The next phase is a Flutter Android app that lets a Page owner log
in with Facebook, connect Pages and review flagged comments (for a teacher demo, not the Play Store).

---

## 1. Current status at a glance

| Area | Status |
|---|---|
| Live API | ✅ `https://toxicshield-api.onrender.com` (Render free tier, Docker). `/health` → `status ok`, `database ok`, `dry_run false` |
| Facebook moderation | ✅ Live. Page **"Toxic Shield"** connected; toxic comments from **anyone** are hidden within seconds (tested with the owner and with a second person who is not an app tester) |
| Database | ✅ Supabase PostgreSQL 17 (Tokyo session pooler). Tables `users`, `pages`, `comments`, `login_codes` created. **Not used by the moderation flow yet** (that is step 15) |
| Code | ✅ Restructured into the `app/` package; **32 tests pass** |
| Repo | ✅ Private GitHub repo `Habiba317806/toxicshield-api`, branch `main`; every push auto-deploys to Render |
| Presentation | ✅ `presentation/ToxicShield_Report.pdf` (10 pages) and `ToxicShield_Presentation.pptx` (14 slides, speaker notes) |
| Flutter tooling | 🟡 Flutter 3.47.7, JDK 17 and Android SDK installed in `F:\dev`; `flutter doctor` green. **Android NDK download incomplete**, so APK builds fail until it's finished |
| Phone | ❌ Not connected yet (step 4) |
| Flutter app / Facebook login | ❌ Not started (steps 11–27) |

**Implementation plan progress:** steps 1–3 and 5–10 done; step 4 (phone) and the NDK part of step 3 are open.

---

## 2. What was built, in order

1. **Local model + API.** Python 3.13 venv, FastAPI: `/predict`, `/predict/batch`, `/health`, API-key protection (`X-API-Key`).
2. **Facebook webhook.** `GET /webhook` handshake; `POST /webhook` verifies `X-Hub-Signature-256` (HMAC-SHA256 with the App Secret), classifies new comments in a background task, and hides the toxic ones through the Graph API (`is_hidden=true`). It ignores the Page's own comments, retries on timeouts and 5xx errors, and safe mode (`DRY_RUN`) only logs.
3. **Model compression.** ONNX export + int8 dynamic quantization (`tools/export_onnx.py`): 268 MB → **68 MB**. Peak RAM went from 1,882 MB to about **300 MB** (memory arena off, batches processed in chunks of 2), so it fits Render's 512 MB free tier. The server runs without PyTorch.
4. **Deployment.** Hugging Face Docker Spaces became paid, so the service moved to **Render free**, deploying from GitHub (`render.yaml` + `Dockerfile`).
5. **Meta app.** A Business app ("Manage everything on your Page") with 5 Page permissions; a never-expiring Page token; the webhook registered through the API (`POST /facebook/setup`); privacy and data-deletion pages; the app switched to **Live** (Development mode only delivers test webhooks).
6. **Evaluation and data audit.** On 2,500 unseen Jigsaw comments the compressed model makes the same hide decision as the original 94–99% of the time. The training data has noisy "Death Threat" rows, mixed-up Religious/Ethnicity labels, and no Non-Toxic or body_shaming rows in `merged_toxicity_dataset.csv`. See the PDF report, sections 5–6.
7. **Project moved** from the Desktop to `F:\Hate Speech Classifier`, because C: is nearly full.
8. **Plan steps 6–10.** `app/` package, SQLAlchemy models, Fernet token encryption, JWT login tokens, Supabase connected live.
9. **Dev tooling (step 3).** Flutter + Android toolchain in `F:\dev`.

---

## 3. Code layout

```
app/
  main.py            FastAPI app, startup (loads model, creates DB tables), routers
  config.py          settings from env / .env (strips stray whitespace from all values)
  classifier.py      ONNX (default) or PyTorch backend, same predict() output
  db.py, models.py   SQLAlchemy engine/session, tables users/pages/comments/login_codes
  security.py        API key, Fernet encrypt/decrypt of Page tokens, JWT create/read
  state.py           shared runtime objects (the classifier)
  legal_pages.py     /privacy and /data-deletion HTML
  routes/            system (/, /health, legal), predict, webhook, facebook_admin
  services/          graph (Graph API calls), moderation (signature, parsing, hide decision, logs)
tests/               test_api.py (webhook, hiding, API key, diagnostics), test_foundation.py (DB, crypto, JWT)
tools/               export_onnx.py, compare_models.py, measure_memory.py, dev_setup/ (tool install scripts)
toxicshield_onnx/    deployed int8 model (committed)
toxicshield_model/   original PyTorch model (safetensors NOT in Git: too big for GitHub)
presentation/        report + slides and their build scripts
docs/IMPLEMENTATION_PLAN.md
```

Run locally: `start_server.bat` (or `.venv\Scripts\python.exe -m uvicorn app.main:app --port 8000`), docs at `/docs`.
Tests: `.venv\Scripts\python.exe -m pytest -q tests`. `.venv-deploy` is a slim, PyTorch-free environment that matches production.

---

## 4. Settings and secrets

Secrets live **only** in the local `.env` (git-ignored) and in **Render → toxicshield-api → Environment**. Never commit them or paste them into chat.

| Variable | Where set | Notes |
|---|---|---|
| `API_KEY` | `.env` + Render | Required for `/predict`, `/facebook/*`, `/moderation/log` |
| `FB_VERIFY_TOKEN` | `.env` + Render | Webhook handshake |
| `FB_APP_SECRET` | `.env` + Render | Signature checks, appsecret_proof |
| `FB_PAGE_ACCESS_TOKEN` | `.env` + Render | Single-Page mode; never expires (checked via `debug_token`) |
| `DATABASE_URL` | `.env` + Render | Supabase **Session pooler** URI. The password contains `@` and `&`, so it **must be URL-encoded** (`%40`, `%26`) |
| `TOKEN_ENCRYPTION_KEY` | `.env` + Render | Fernet key. **Never change it** once Pages are stored encrypted |
| `JWT_SECRET` | `.env` + Render | Signs app login tokens |
| `DRY_RUN` | Render `false`, `.env` `true` | Local runs never hide anything on Facebook |
| `CONTACT_EMAIL` | Render | Shown on the privacy pages |
| `FB_APP_ID`, `FB_LOGIN_CONFIG_ID` | **empty, to do** | Needed for step 11+ (Guide E in the plan) |

Other accounts the user owns: GitHub `Habiba317806`, Hugging Face `Habiba317` (logged in on this PC, not used for hosting), Meta app **ToxicShield** (ID 1132501559338278), Supabase project `toxicshield`, Render service `toxicshield-api`.

---

## 5. Key decisions (and why)

| Decision | Reason |
|---|---|
| Render free instead of Hugging Face / Cloud Run | HF Docker Spaces need PRO; Cloud Run needs a bank card; there is no university email for Azure for Students |
| ONNX int8 model in production | Fits 512 MB; ~4× faster; same hide decisions 94–99% of the time |
| Hide (not delete) by default | Reversible ("unhide"), and the commenter doesn't notice. Delete is planned as a per-Page option |
| Confidence threshold 0.80, all toxic labels hidden | A balance between false alarms and catching abuse |
| Webhook registered through the Graph API (`/facebook/setup`) | The Meta dashboard didn't show a Webhooks menu for this app type |
| Meta app in Live mode, no App Review | Live is required for real webhooks; without App Review only people with an app role can *connect* Pages, which is enough for the demo |
| `render.yaml` does **not** set `DRY_RUN` / `TOXIC_THRESHOLD` values | The Blueprint overwrote values changed in the dashboard |
| Facebook login runs on the server (planned) | Tokens never reach the phone; no Facebook SDK setup in Flutter |
| Web app vs Flutter → **Flutter APK** | The user chose Flutter; the APK is installed directly, no Play Store |
| All dev tools and caches on F: | C: has only a few GB free |
| Supabase (not Render Postgres) | Free and persistent. Note: free projects pause after ~1 week of no use |

---

## 6. Gotchas learned the hard way

- PowerPoint refuses shapes with **negative width or height** even when the validator passes them (`presentation/build_deck.js` handles it with `flipV`).
- Don't edit files with PowerShell `Get-Content`/`Set-Content` without `-Encoding utf8`, because it garbles non-ASCII characters.
- A Page token must be made from the **extended** user token, or it expires in about an hour.
- Values pasted into Render may carry a trailing newline. `config.py` now strips them; this broke `DATABASE_URL` once.
- On the free Render plan the first request after 15 minutes idle takes up to about a minute. Open `/health` before a demo.
- Facebook's "hide" keeps the comment visible to its author and the author's friends. That is expected.
- The new Android CLI (`android.exe`, which replaces `sdkmanager`) has **no `--licenses` step**: installing a package is agreeing to the licence (the user agreed on 19 Oct). Gradle **cannot auto-install** SDK parts with it, so install needed packages yourself.
- int8 results can differ slightly between CPUs (PC vs Render) on borderline comments.

---

## 7. Development environment (`F:\dev`)

| Item | Path / value |
|---|---|
| Flutter 3.47.7 (Dart 3.13.5) | `F:\dev\flutter` (analytics disabled; web/windows targets off) |
| JDK 17 (Temurin 17.0.20.1) | `F:\dev\jdk-17` (`flutter config --jdk-dir`); the system Java 20 is unchanged |
| Android SDK | `F:\dev\android-sdk`: cmdline-tools 23.0, platform-tools, platforms/android-36, build-tools/36.1.0 |
| Caches (user env vars) | `GRADLE_USER_HOME=F:\dev\gradle-home`, `PUB_CACHE=F:\dev\pub-cache`, `ANDROID_HOME`/`ANDROID_SDK_ROOT=F:\dev\android-sdk`, `ANDROID_USER_HOME=F:\dev\android-user`; PATH has flutter\bin and platform-tools |
| Downloads | `F:\dev\downloads` (verified zips; can be deleted later) |
| Test app | `F:\dev\sample_app`. `flutter build apk` fails until the NDK is installed |
| Setup scripts | `tools/dev_setup/` (download, install, SDK packages, NDK, test build) |

**Open item: NDK 28.2.13676358 (713 MB).** On 19 Oct the internet connection dropped partway; the partial file
`F:\dev\downloads\ndk-28.2.13676358.zip` is kept. Run
`powershell -NoProfile -ExecutionPolicy Bypass -File tools\dev_setup\install_ndk.ps1`. It resumes the download,
waits out connection drops, only checks the SHA1 once the file is complete (deleting a damaged file so the next run starts
fresh), and unpacks to `F:\dev\android-sdk\ndk\28.2.13676358`. Then run `tools\dev_setup\test_build.ps1` to confirm an APK builds.

---

## 8. Next steps

1. 🤖 **Finish the NDK** (resume the download) and **build the test APK**.
2. 👤 **Step 4: phone.** Enable USB debugging, connect with a data cable, allow the PC (plan Guide C). 🤖 Then check `flutter devices`.
3. 👤 **Steps 12–13: Meta login settings** (plan Guide E): add the redirect URI
   `https://toxicshield-api.onrender.com/auth/facebook/callback`, send the **Configuration ID** and **App ID** (not secret),
   and add `FB_APP_ID` and `FB_LOGIN_CONFIG_ID` in Render.
4. 🤖 **Step 11 + 14: Facebook login.** `/auth/facebook/start` and `/callback`, encrypt and store Page tokens, auto-subscribe, one-time code → `toxicshield://auth`.
5. 🤖 **Steps 15–19: multi-Page moderation + app API.** Save comments to the DB; per-Page settings; hide/unhide/delete; `/me`, `/pages`, `/comments`, `/stats`, `/scan`, `/labels`; memory check and live test.
6. 🤖/👤 **Steps 20–27: Flutter app.** Screens from the design, real login, real data, APK.
7. 🤖/👤 **Steps 28–32: test checklist, fixes, demo script, backup video.**

Later (optional): clean the training data and add a proper test set; Bangla/Banglish data; Instagram and YouTube.

---

## 9. How to resume

Tell Claude: **"Continue the ToxicShield implementation plan from step N"**, or **"Read HANDOFF.md and continue"**.

The user prefers simple English, one step at a time, and an explicit split of who does what (🤖 / 👤). They enter
every secret into websites themselves.
