# ToxicShield – Implementation Plan (Flutter app + multi-Page backend)

_Saved 19 October 2026. Goal: a Flutter Android app (APK, no Play Store) where a Facebook Page owner logs in
with Facebook, connects Pages, and sees/controls toxic comments — for a project demo to the teacher._

Legend: 🤖 = Claude does it · 👤 = you do it (needs your accounts, passwords, secrets, phone, or a licence acceptance)

---

## Where things stand today

| Item | State |
|---|---|
| Live API | `https://toxicshield-api.onrender.com` (Render free tier, Docker, auto-deploys from GitHub `main`) |
| Repo | Private GitHub repo `toxicshield-api` |
| Model in production | `toxicshield_onnx/model_int8.onnx` (68 MB, ~293 MB peak RAM) |
| Facebook | Meta app **Live**, Page "Toxic Shield" connected, webhook `page/feed` active, never-expiring Page token in Render |
| Hiding | `DRY_RUN=false` → real hiding is on. Comments from **anyone** are delivered (tested) |
| Tests | 19 automated tests passing (`.venv\Scripts\python.exe -m pytest -q tests`) |
| Docs | `presentation/ToxicShield_Report.pdf`, `presentation/ToxicShield_Presentation.pptx` |

## ⚠️ Before starting: free disk space

The PC had **only 1.8 GB free on C:**. Flutter + Android SDK + Gradle caches need about **10 GB**.
**Solved:** the project now lives on **F:** (`F:\Hate Speech Classifier`, ~310 GB free) and the tools will be installed in `F:\dev\`.
Freeing a little space on C: is still wise (Windows and Gradle caches use it).

Other facts from the PC check: Windows 11, Intel i3-1115G4, 8 GB RAM, Java 20 installed (Flutter's Android
build works best with **JDK 17**, which 🤖 will install separately without touching Java 20), Node.js 24 installed,
no Android Studio. An Android **emulator** is too heavy for 8 GB RAM — test on a **real phone** instead.

---

## Architecture (target)

```
📱 Flutter app (APK)  ──HTTPS + JWT──►  ☁️ FastAPI on Render  ──►  🗄️ Supabase PostgreSQL (free)
                                          │  /auth/*  /pages/*  /comments/*  /stats/*  /scan  /webhook
                                          ▼
                                   Facebook Graph API + Webhooks (all connected Pages)
```

Facebook login runs **on the server** (app opens a browser → server ↔ Facebook → app gets a one-time code →
exchanges it for a JWT). Facebook tokens never touch the phone; no Facebook SDK in Flutter.

---

## The 32 steps

### Phase 0 – Preparation

| # | Who | Step | How / Done when |
|---|---|---|---|
| 1 | 👤 | Create Supabase project | See **Guide A**. Done: you say "Supabase ready". |
| 2 | 👤 | Copy the **Session pooler** connection string | See **Guide A** step 6. Keep it private (Notepad). |
| 3 | 🤖 | Install **Flutter SDK**, **Android command-line tools + SDK**, **JDK 17** in `F:\dev\` (no admin needed; C: is nearly full). Needs 👤 to **accept the Android SDK licence** (Guide B). | `flutter doctor` shows Flutter + Android toolchain OK. |
| 4 | 👤 | Enable **USB debugging** on your Android phone | See **Guide C**. |
| 5 | 🤖 | Run `flutter doctor`, fix anything missing; connect phone and confirm `flutter devices` lists it | Phone listed. |

### Phase 1 – Backend foundation

| # | Who | Step | Done when |
|---|---|---|---|
| 6 | 🤖 | Restructure code into `app/` (config, db, models, security, routes/, services/) keeping all current features | All existing tests pass; live service unchanged |
| 7 | 🤖 | Database tables (SQLAlchemy; SQLite for tests, Postgres in production): `users`, `pages`, `comments`, `login_codes` | Tables created in tests |
| 8 | 🤖 | Generate `TOKEN_ENCRYPTION_KEY` (Fernet) and `JWT_SECRET` into local `.env` | Keys in `.env` (never committed) |
| 9 | 👤 | Add `DATABASE_URL`, `TOKEN_ENCRYPTION_KEY`, `JWT_SECRET` in Render | See **Guide D** |
| 10 | 🤖 | Push; check `/health` shows `"database": "ok"`; re-measure RAM (< 512 MB) | Live and connected |

### Phase 2 – Facebook login and connecting Pages

| # | Who | Step | Done when |
|---|---|---|---|
| 11 | 🤖 | `/auth/facebook/start` + `/auth/facebook/callback`: code → user token → long-lived token → `/me` → `/me/accounts` → encrypt + save Page tokens → subscribe each Page → redirect `toxicshield://auth?code=…` | Tests pass |
| 12 | 👤 | Add the OAuth redirect URI in the Meta app | See **Guide E** |
| 13 | 👤 | Send Claude the **Configuration ID** of "ToxicShield test" (not secret); add `FB_APP_ID` and `FB_LOGIN_CONFIG_ID` in Render | See **Guide E** |
| 14 | 🤖+👤 | Test login in a browser; Claude confirms your Page is in the database | Page "connected" |

### Phase 3 – Moderation for all Pages

| # | Who | Step | Done when |
|---|---|---|---|
| 15 | 🤖 | Webhook routes by `entry.id` → that Page's token + settings; every comment saved to `comments` | Test comment in DB |
| 16 | 🤖 | Per-Page settings: safe mode, threshold, categories to hide, action **Hide / Delete** | Tests pass |
| 17 | 🤖 | Hide / Unhide / Delete endpoints (Graph API `is_hidden`, `DELETE /{comment-id}`) with retries | Tests pass |

### Phase 4 – API for the app

| # | Who | Step | Done when |
|---|---|---|---|
| 18 | 🤖 | Endpoints (JWT `Authorization: Bearer`): `POST /auth/session`, `GET /me`, `GET/PATCH/DELETE /pages[/{id}]`, `GET /comments` (filters: page, label, status, cursor), `GET /comments/{id}`, `POST /comments/{id}/hide|unhide|delete`, `GET /stats/summary?days=7`, `GET /stats/daily?days=7|30`, `POST /scan`, `GET /labels` | All on `/docs`, all tested |
| 19 | 🤖 | Push, memory check, live end-to-end test | Login → comment → hidden → visible via API |

### Phase 5 – Flutter app

| # | Who | Step | Done when |
|---|---|---|---|
| 20 | 🤖 | `flutter create toxicshield_app`; packages: `go_router`, `flutter_riverpod`, `dio`, `flutter_secure_storage`, `flutter_web_auth_2`, `fl_chart`, `url_launcher`, `intl`; theme (navy `1E2050`, violet `6C5CE7`, category colours); bottom nav Home / Scan / Stats / Settings | App opens on phone |
| 21 | 🤖 | All screens with sample data: Welcome, Login, Connect accounts, Dashboard, Flagged comments, Comment details, Statistics, Settings, Scan | Every screen visible |
| 22 | 👤 | Run it on your phone, send a list of changes | See **Guide F** |
| 23 | 🤖 | Real login: browser → back to app via `toxicshield://`; JWT in secure storage; log out | You log in from the app |
| 24 | 🤖 | Real data on every screen; auto-refresh flagged list every 15 s; loading/empty/error states; "server waking up" retry | All screens show real data |
| 25 | 👤 | Second review and final changes | Happy with it |
| 26 | 🤖 | App icon + name, `flutter build apk --release` | `app-release.apk` ready |
| 27 | 👤 | Install the APK on your phone | See **Guide G** |

### Phase 6 – Testing and demo

| # | Who | Step | Done when |
|---|---|---|---|
| 28 | 🤖 | Full test checklist (~15 tests) | Checklist file ready |
| 29 | 👤 | Run the checklist with your Page and a friend; report failures | All pass |
| 30 | 🤖 | Fix bugs found | Re-test passes |
| 31 | 🤖 | 5-minute demo script, slide diagram update, model evaluation table | Files ready |
| 32 | 👤 | Practise once, record a backup video, optionally add teacher as **Tester** | See **Guide H** |

---

## Database design

```
users       (id, fb_user_id UNIQUE, name, picture_url, created_at)
pages       (id = FB Page ID, user_id → users, name, picture_url, token_encrypted, connected_at,
             dry_run BOOL DEFAULT true, threshold REAL DEFAULT 0.80, hide_labels TEXT[] DEFAULT '{}',
             action TEXT DEFAULT 'hide')            -- hide | delete
comments    (id = FB comment ID, page_id → pages, post_id, message, author_name, created_at,
             label, confidence, scores JSONB, is_toxic BOOL,
             action TEXT, is_hidden BOOL, error TEXT, updated_at)
login_codes (code, user_id, expires_at)             -- one-time codes, 2-minute lifetime
```

New environment variables: `DATABASE_URL`, `TOKEN_ENCRYPTION_KEY`, `JWT_SECRET`, `FB_APP_ID`, `FB_LOGIN_CONFIG_ID`.
New Python packages: `sqlalchemy`, `psycopg[binary]`, `pyjwt`, `cryptography`.

## Flutter project layout

```
toxicshield_app/lib/
  main.dart
  core/      config.dart · api_client.dart · auth_storage.dart · router.dart · theme.dart
  models/    user · page · comment · stats · prediction
  features/  splash · login · connect · dashboard · comments (list + detail) · stats · settings · scan
  widgets/   label_chip · stat_card · donut_chart · platform_tile · bottom_nav
```

---

## Detailed guides for your steps

### Guide A – Supabase (steps 1–2)
1. Go to **https://supabase.com** → **Start your project** → sign up (GitHub sign-in is easiest).
2. **New project**: Organization = your personal one; Name `toxicshield`; **Database password** → click
   *Generate*, then **save it in a safe place** (you need it in step 6); Region **Southeast Asia (Singapore)**;
   Plan **Free** → **Create new project** (takes ~2 minutes).
3. Wait until the dashboard says the project is ready.
4. Click **Connect** (top of the project page).
5. Choose **Session pooler** (not "Direct connection" — Render cannot reach the direct address).
6. Copy the URI. It looks like `postgresql://postgres.xxxx:[YOUR-PASSWORD]@aws-0-ap-southeast-1.pooler.supabase.com:5432/postgres`.
   Replace `[YOUR-PASSWORD]` with the database password from step 2. Keep this in Notepad — **don't send it to Claude**.
7. Note: free projects **pause after ~1 week without use**. Open the Supabase dashboard before a demo and click
   **Restore** if it is paused.

### Guide B – Accept the Android SDK licence (step 3)
Claude cannot accept licence agreements for you. When Claude says the SDK is downloaded:
1. Open the **Terminal** in the app (or PowerShell) and run the command Claude gives you, e.g.
   `F:\dev\android-sdk\cmdline-tools\latest\bin\sdkmanager.bat --licenses`
2. Read each licence and type **y** + Enter for each one.
3. Tell Claude "licences accepted".

### Guide C – USB debugging on your phone (step 4)
1. Phone **Settings → About phone** → tap **Build number** 7 times (enter your PIN if asked) → "You are now a developer".
2. **Settings → System → Developer options** (on some phones: Settings → Additional settings) → turn on
   **USB debugging**.
3. Connect the phone to the PC with a **data** USB cable. On the phone, tap **Allow** on
   "Allow USB debugging?" (tick "Always allow from this computer").
4. Tell Claude "phone connected".

### Guide D – Add values in Render (step 9)
1. **https://dashboard.render.com** → **toxicshield-api** → **Environment**.
2. **Add Environment Variable** for each:
   - `DATABASE_URL` → the Supabase string from Guide A step 6
   - `TOKEN_ENCRYPTION_KEY` → copy from your local `.env` file (Claude puts it there)
   - `JWT_SECRET` → copy from your local `.env` file
3. **Save, rebuild, and deploy**. Wait for **Live**. Never paste these into chat or screenshots.

### Guide E – Meta app login settings (steps 12–13)
1. **https://developers.facebook.com/apps** → **ToxicShield**.
2. Left menu → **Facebook Login for Business** → **Settings**.
3. **Valid OAuth Redirect URIs** → add `https://toxicshield-api.onrender.com/auth/facebook/callback` → **Save changes**.
4. **Facebook Login for Business → Configurations** → open **ToxicShield test** → copy its **Configuration ID**
   (a number). Send it to Claude — it is not secret.
5. **App settings → Basic** → copy the **App ID** (not secret).
6. In Render → Environment add `FB_APP_ID` and `FB_LOGIN_CONFIG_ID` with those numbers → Save, rebuild, and deploy.

### Guide F – Review the app on your phone (step 22)
1. Phone connected (Guide C). Claude runs the app on it.
2. Go through every screen. Write a list: screen name → what to change (text, colour, layout, missing item).
3. Send the list to Claude. Screenshots are fine **if no tokens or e-mails are visible**.

### Guide G – Install the APK (step 27)
1. Copy `toxicshield_app\build\app\outputs\flutter-apk\app-release.apk` to the phone (USB, Google Drive, or e-mail it to yourself).
2. Open it on the phone → allow **Install unknown apps** for the app you opened it from → **Install**.
3. Open **ToxicShield** → Continue with Facebook.

### Guide H – Demo day (step 32)
1. Day before: open the Supabase dashboard (restore if paused); open the app once; record a backup screen video.
2. If the teacher wants to connect **their own** Page: Meta app → **App roles → Roles → Add people → Tester**;
   they accept at **https://developers.facebook.com/requests**.
3. 5 minutes before: open `https://toxicshield-api.onrender.com/health` to wake the server.
4. Demo flow: open app → Scan a sentence → someone posts a toxic comment → Flagged comments shows it **Hidden**
   → open details → **Unhide** → Dashboard / Statistics.

---

## Rules
- Never send passwords, tokens, keys or the database string in chat or screenshots.
- One step at a time; Claude says when its step is done, you say when yours is done.
- Backend steps 6–19 and Flutter steps 20–22 can run in parallel once Flutter is installed.

## To resume
Tell Claude: **"Continue the ToxicShield implementation plan from step N"** (see `docs/IMPLEMENTATION_PLAN.md`).
