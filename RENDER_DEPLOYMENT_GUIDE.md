# Render Deployment Guide

This guide deploys the **Isometric MTO Generator** on Render's **recurring free tier** — no credit card, no free trial, no expiring credits.

You will create two services from one GitHub repository:

| Service | Render type | Free plan | URL (derived from service name) |
| --- | --- | --- | --- |
| `isometric-mto-backend` | Web Service (Python / FastAPI) | `free` | `https://isometric-mto-backend.onrender.com` |
| `isometric-mto-frontend` | Static Site (Next.js static export) | Free | `https://isometric-mto-frontend.onrender.com` |

Both are declared in the root-level [`render.yaml`](render.yaml) Blueprint, so most settings are applied automatically.

---

## 1. Required accounts

1. **GitHub account** — the repository [`Akshay2266/isometric-mto-generator`](https://github.com/Akshay2266/isometric-mto-generator) must contain the latest code (including `render.yaml`). Push your changes first.
2. **Render account** — sign up at <https://render.com> using **"Sign up with GitHub"**. No payment information is required for the free plans used here.
3. **Google AI Studio account** (only if you want real Gemini extraction) — see section 3. The app also works without it in **mock mode**.

---

## 2. Required environment variables

### Backend (set in `render.yaml` automatically, except the secret)

| Variable | Value | Notes |
| --- | --- | --- |
| `GEMINI_API_KEY` | *your secret* | **Secret.** Entered manually in the Render Dashboard when creating the Blueprint. Leave empty to use mock mode. Never commit it. |
| `GEMINI_MODEL` | `gemini-2.5-flash` | Already in `render.yaml`. |
| `ENVIRONMENT` | `production` | Already in `render.yaml`. |
| `LOG_LEVEL` | `INFO` | Already in `render.yaml`. |
| `CORS_ALLOW_ORIGINS` | `["https://isometric-mto-frontend.onrender.com"]` | Already in `render.yaml`. Must match your frontend URL exactly. |
| `MAX_UPLOAD_SIZE_MB` | `20` | Already in `render.yaml`. |
| `PYTHON_VERSION` | `3.14.10` | Already in `render.yaml` — pins the Python version used for the build. |

Render injects `PORT` automatically; the start command uses it (`--port $PORT`).

### Frontend (set in `render.yaml` automatically)

| Variable | Value | Notes |
| --- | --- | --- |
| `NEXT_PUBLIC_API_BASE_URL` | `https://isometric-mto-backend.onrender.com` | **Embedded into the JavaScript at build time.** Changing it later requires a redeploy (Manual Deploy → Clear build cache & deploy). **Never put secrets in any `NEXT_PUBLIC_` variable.** |
| `NODE_VERSION` | `24.18.0` | Pins the Node.js version used by the build. |

> `GEMINI_API_KEY` exists **only** on the backend. It is never sent to the browser.

---

## 3. How to obtain a Gemini API key

1. Go to <https://aistudio.google.com/app/apikey> and sign in with a Google account.
2. Click **Create API key** (choose a Google Cloud project if prompted).
3. Copy the key (it starts with `AIza...`). Keep it private.

The Gemini API has a free tier for `gemini-2.5-flash`. If you skip this step, the backend runs in **mock mode**: every upload returns clearly-labelled sample MTO data and the UI shows a "Mock Mode" badge.

---

## 4. Connect GitHub to Render

1. Push your local commits to GitHub:

   ```powershell
   cd D:\Projects\isometric-mto-generator
   git status
   git add .
   git commit -m "Prepare for Render deployment"
   git push origin main
   ```

2. Sign in to <https://dashboard.render.com> with GitHub.
3. If this is your first time, Render asks to install its GitHub App:
   - Click **Get Started** / **New +** → **Blueprint**.
   - Choose **Configure account** → select **Only select repositories** → choose `isometric-mto-generator` → **Install**.
   - If you already connected GitHub, you can manage repository access at GitHub → Settings → Applications → Render → Configure.

---

## 5 & 6. Deploy the backend and frontend (Blueprint, one step)

The Blueprint creates and connects both services and wires them together.

1. In the Render Dashboard, click **New +** → **Blueprint**.
2. Select the repository `Akshay2266/isometric-mto-generator`.
3. Render reads `render.yaml` and shows a preview with two services:
   - `isometric-mto-backend` (Web Service, Free)
   - `isometric-mto-frontend` (Static Site, Free)
4. When prompted for **`GEMINI_API_KEY`**, paste your key — or leave it blank to stay in mock mode.
5. Click **Apply**.

What Render does next:

- **Backend**: builds from the `backend/` folder (`pip install -r requirements.txt`), then starts `uvicorn app.main:app --host 0.0.0.0 --port $PORT`. Render waits for `GET /api/v1/health` to return `200` before marking the deploy live.
- **Frontend**: builds from the `frontend/` folder (`npm run build` with `NEXT_PUBLIC_API_BASE_URL` set), then publishes the static files in `frontend/out/`.

First deploys take a few minutes. Wait until both services show **Live**.

> **Alternative — create the services manually** (only if you do not want to use the Blueprint):
>
> **Backend**: **New +** → **Web Service** → repo → Name `isometric-mto-backend`, Root Directory `backend`, Runtime **Python 3**, Build Command `pip install -r requirements.txt`, Start Command `uvicorn app.main:app --host 0.0.0.0 --port $PORT`, Instance Type **Free**, Health Check Path `/api/v1/health`. Add the backend environment variables from section 2.
>
> **Frontend**: **New +** → **Static Site** → repo → Name `isometric-mto-frontend`, Root Directory `frontend`, Build Command `npm run build`, Publish Directory `out`. Add `NEXT_PUBLIC_API_BASE_URL` = backend URL and `NODE_VERSION` = `24.18.0` **before** the first build.

---

## 7. Configure environment variables in the Dashboard

Blueprint variables are already set. To inspect or change them:

1. Open the service in the Render Dashboard → **Environment** tab.
2. Edit a value → **Save changes**. The service redeploys automatically.
3. For the frontend, because `NEXT_PUBLIC_API_BASE_URL` is baked in at build time, after changing it trigger **Manual Deploy → Clear build cache & deploy**.

Locally, copy the templates (both are already git-ignored when filled):

```powershell
Copy-Item backend\.env.example backend\.env
Copy-Item frontend\.env.example frontend\.env.local
```

---

## 8. Configure CORS

CORS is already set by `render.yaml`:

- Backend `CORS_ALLOW_ORIGINS` = `["https://isometric-mto-frontend.onrender.com"]`
- Only that origin receives `Access-Control-Allow-Origin`. Any other website is rejected (browsers block the request; preflight returns `400`).

If you **rename the frontend service** or attach a **custom domain**, update `CORS_ALLOW_ORIGINS` on the backend to the new origin (JSON array, e.g. `["https://mto.example.com"]`) and save.

Optional: to also allow Render preview URLs, add `CORS_ALLOW_ORIGIN_REGEX` on the backend, e.g. `https://isometric-mto-frontend.*\.onrender\.com`. Use this only if you need preview deployments; exact origins are safer.

---

## 9. How to verify both services

Replace names if you changed them.

**Backend**

1. Open `https://isometric-mto-backend.onrender.com/api/v1/health` in a browser. Expect:

   ```json
   {"status":"ok","environment":"production","mock_mode":false,"version":"0.1.0"}
   ```

   `mock_mode` is `false` when `GEMINI_API_KEY` is set; `true` if it is empty.
2. Open `https://isometric-mto-backend.onrender.com/docs` — Swagger UI should list `/api/v1/health`, `/api/v1/extract`, `/api/v1/export/csv`.
3. Optional API test with PowerShell (use any PNG/JPG/PDF):

   ```powershell
   curl.exe -X POST https://isometric-mto-backend.onrender.com/api/v1/extract `
     -F "file=@C:\path\to\drawing.png;type=image/png"
   ```

4. CORS check (should print the `access-control-allow-origin` header):

   ```powershell
   curl.exe -i -X OPTIONS https://isometric-mto-backend.onrender.com/api/v1/extract `
     -H "Origin: https://isometric-mto-frontend.onrender.com" `
     -H "Access-Control-Request-Method: POST"
   ```

**Frontend**

1. Open `https://isometric-mto-frontend.onrender.com`.
2. Upload a PNG, JPG, or PDF drawing and click **Upload & Process**.
3. You should see the results dashboard (metadata, summary, MTO table, warnings) and the **Download CSV** button should download a `.csv` file.
4. If you configured the key, `mode` in the response is `gemini` (check DevTools → Network → `extract`). If not, the page shows a **Mock Mode** badge and sample data.

---

## 10. Troubleshooting common failures

| Symptom | Likely cause | Fix |
| --- | --- | --- |
| Frontend shows "Could not reach the server…" | `NEXT_PUBLIC_API_BASE_URL` wrong, or backend still cold | Click **Manual Deploy → Clear build cache & deploy** on the frontend after confirming the backend URL. Wait ~60 s for the backend to wake, then retry. |
| Browser console: CORS error blocked | Origin mismatch | The backend's `CORS_ALLOW_ORIGINS` must exactly equal the frontend origin (`https://…`, no trailing slash). Update and save. |
| Backend health check fails / deploy fails at start | Missing dependency or bad start command | Check **Logs**. Confirm Start Command is `uvicorn app.main:app --host 0.0.0.0 --port $PORT` and Root Directory is `backend`. |
| Backend returns `mode: "mock"` though key is set | Key not saved, or Gemini call failed (quota/invalid key) | Check the backend **Logs** for "Gemini request failed". Verify `GEMINI_API_KEY` in the Environment tab. The app falls back to mock safely rather than erroring. |
| `429` from render.com during Blueprint creation | Free-plan limit on services/instance hours (750 h/month per workspace) | Free web services only run 750 h/month; they sleep when idle so this is usually fine. Remove unused services. |
| CSV download fails | Backend unreachable or timed out | Retry after the backend wakes; check Network tab for the actual error message. |
| Frontend build fails on `TypeScript` / `next build` | Node version drift | Keep `NODE_VERSION=24.18.0` and redeploy. |
| `NEXT_PUBLIC_API_BASE_URL` change has no effect | Value is baked in at build time | Redeploy with **Clear build cache & deploy**. |
| Upload rejected: "File exceeds maximum size" | File larger than 20 MB | Resize/compress the drawing. |

Logs are under the service → **Logs** tab.

---

## 11. Redeploy after future GitHub updates

With the Blueprint connection, **pushes to the `main` branch trigger automatic redeploys** of the affected service (only the service whose files changed, based on each service's Root Directory).

To deploy a specific commit without pushing:

1. Open the service → **Manual Deploy** → choose the branch/commit → **Deploy latest commit**.
2. For frontend env-var changes use **Clear build cache & deploy**.

Rollback: **Manual Deploy** → pick a previous deploy → **Redeploy**.

---

## 12. Free-tier limitations and cold-start behaviour

- **Spin-down**: a free web service that receives no traffic for ~15 minutes is stopped. The next request takes **about a minute** to start it (the UI request timeout is 150 s to cover this). The first upload after idle may show the loading state longer; retry once if it errors.
- **750 free instance hours per workspace per month** for web services; when exhausted, free web services pause until the next month.
- **Ephemeral filesystem**: uploaded files are only staged briefly to the OS temp directory and always deleted in a `finally` block; nothing is persisted, and the app keeps no state between requests. The CSV is generated in memory. No persistent disk is needed.
- **No shell access**, one instance, no autoscaling on free web services.
- **Static sites** are free but build minutes and outbound bandwidth count against workspace monthly allowances.
- **Sleeping is expected** — it is not an error. If you need always-on, that requires a paid plan, which this setup deliberately avoids.

---

## Quick checklist

- [ ] Pushed code including `render.yaml` and `backend/` / `frontend/` changes
- [ ] Render account connected to GitHub
- [ ] Blueprint applied (both services **Live**)
- [ ] `GEMINI_API_KEY` set on backend (or intentionally left empty for mock mode)
- [ ] `/api/v1/health` returns `status: ok`
- [ ] Frontend loads and a test upload returns results + CSV download
