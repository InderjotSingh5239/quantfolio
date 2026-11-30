# Quantfolio — Complete Cloud Deployment Guide (Render + Vercel)

This guide provides step-by-step instructions for deploying the **Quantfolio** platform to production:
- **Frontend**: Next.js 14 App Router on **Vercel**
- **Backend**: FastAPI Web API on **Render**
- **Database**: PostgreSQL (with optional TimescaleDB) on **Render**
- **Background Tasks**: Redis + Celery (or synchronous eager mode for free-tier setups) on **Render**

---

## 1. Project Architecture Overview

```mermaid
graph LR
    User[User Browser] -->|HTTPS| Vercel[Vercel: Next.js Frontend]
    Vercel -->|REST API / JSON| RenderAPI[Render: FastAPI Backend]
    RenderAPI -->|Async SQLAlchemy / asyncpg| Postgres[(Render: PostgreSQL DB)]
    RenderAPI -->|Celery Tasks| Redis[(Render: Redis)]
    Redis -->|Queue Tasks| CeleryWorker[Render: Celery Worker]
    CeleryWorker -->|Read/Write Data| Postgres
```

### Pre-Deployment Optimizations Already Applied to Your Codebase:
1. **Database URL Auto-Normalization** in `backend/app/core/config.py`: Automatically converts Render's `postgres://` connection strings into `postgresql+asyncpg://` for FastAPI and `postgresql+psycopg2://` for Alembic migrations.
2. **Synchronous Driver Included**: `psycopg2-binary` added to `backend/requirements.txt` for zero-friction Alembic builds on Render.
3. **Trailing Slash Safety**: Both `frontend/src/services/api.ts` and `frontend/next.config.mjs` sanitize `NEXT_PUBLIC_API_URL` to remove trailing slashes and prevent double-slash (`//api/v1`) request errors.

---

## 2. Step 1: Prepare the Project & Push to GitHub

Both Vercel and Render deploy directly from a Git repository hosted on GitHub or GitLab.

### 1.1 Check Local Git Status
Open your terminal in the project root (`stock analyzer/`) and run:

```bash
# Initialize git if not already initialized
git init

# Verify that sensitive files are ignored
git status
```

> **Security Note**: Your `.gitignore` is already pre-configured to ignore `.env`, `.venv/`, `__pycache__/`, `frontend/node_modules/`, and `.next/`. Your secrets will never be committed to Git.

### 1.2 Commit the Codebase
```bash
git add .
git commit -m "feat: complete production-ready Quantfolio platform"
```

### 1.3 Push to GitHub
1. Go to [github.com/new](https://github.com/new) and create a repository (e.g. `quantfolio`). You can set it to **Private** or **Public**.
2. Run the commands shown by GitHub to push your local repository:

```bash
git branch -M main
git remote add origin https://github.com/<YOUR_GITHUB_USERNAME>/quantfolio.git
git push -u origin main
```

---

## 3. Step 2: Deploy the Backend on Render

You can deploy the backend using either **Manual Dashboard Setup** (recommended for full control and free tier) or **Render Blueprint** (`render.yaml`).

### Option A: Manual Setup (Recommended for Beginners & Free Tier)

#### Step 2.1: Create the PostgreSQL Database
1. Go to your [Render Dashboard](https://dashboard.render.com/) and click **New +** -> **PostgreSQL**.
2. Configure settings:
   - **Name**: `quantfolio-db`
   - **Database**: `quantfolio`
   - **User**: `postgres`
   - **Region**: Choose the region closest to you (e.g., *Oregon (US West)* or *Frankfurt (EU)*).
   - **Plan**: Select **Free** (or Starter/Standard for production without 30-day limits).
3. Click **Create Database**.
4. Once created, keep this page open and locate:
   - **Internal Database URL** (e.g. `postgres://postgres:password@dpg-xxx:5432/quantfolio`). You will use this in the next step!

---

#### Step 2.2: (Optional) Create Redis for Celery
> **Free Tier Tip**: If you want a 100% free setup without paid Redis, you can skip Redis! Simply set `CELERY_TASK_ALWAYS_EAGER=true` in Step 2.3. The FastAPI server will execute optimization and Monte Carlo calculations synchronously in-process.

If you prefer a dedicated Redis queue:
1. Click **New +** -> **Redis**.
2. **Name**: `quantfolio-redis`
3. **Plan**: Free (if available in region) or Starter ($7/mo), or use a free cloud Redis from [Upstash](https://upstash.com/).
4. Copy the **Internal Redis URL** (e.g. `redis://red-xxx:6379`).

---

#### Step 2.3: Create the FastAPI Web Service
1. In the Render Dashboard, click **New +** -> **Web Service**.
2. Select **Build and deploy from a Git repository**, then choose your `quantfolio` repository.
3. Configure the service settings:
   - **Name**: `quantfolio-api`
   - **Region**: Select the **same region** as your database!
   - **Branch**: `main`
   - **Root Directory**: `backend` *(Crucial! Tells Render your backend files are in `backend/`)*
   - **Runtime**: `Python 3`
   - **Build Command**:
     ```bash
     pip install -r requirements.txt && alembic upgrade head
     ```
     *(This installs all Python dependencies and applies database schema migrations automatically).*
   - **Start Command**:
     ```bash
     uvicorn app.main:app --host 0.0.0.0 --port $PORT
     ```
   - **Plan**: Select **Free** (or Starter).

4. Scroll down to **Environment Variables** and add the following:

| Key | Value | Purpose |
| :--- | :--- | :--- |
| `ENVIRONMENT` | `production` | Enables production logging and security policies |
| `DATABASE_URL` | *(Paste Internal Database URL from Step 2.1)* | Database connection string |
| `ALLOWED_ORIGINS` | `http://localhost:3000` *(You will update this with your Vercel URL later)* | CORS cross-origin access |
| `SECRET_KEY` | *(Generate a 32+ character random string)* | Security signature key |
| `CELERY_TASK_ALWAYS_EAGER` | `true` *(or `false` if using Redis)* | Runs tasks synchronously if no Redis is active |
| `REDIS_URL` | *(Internal Redis URL if created, otherwise leave blank)* | Redis connection |
| `CELERY_BROKER_URL` | *(Internal Redis URL if created, otherwise leave blank)* | Celery task queue broker |
| `CELERY_RESULT_BACKEND` | *(Internal Redis URL if created, otherwise leave blank)* | Celery task result backend |

5. Click **Create Web Service**.
6. Render will begin building. In 2-3 minutes, the status will show **Live**.
7. Copy your public Render URL from the top of the page (e.g. `https://quantfolio-api.onrender.com`).

---

#### Step 2.4: (Optional) Create the Celery Background Worker
*(Only required if `CELERY_TASK_ALWAYS_EAGER=false` and you created a Redis instance).*
1. Click **New +** -> **Background Worker**.
2. Select your `quantfolio` repository.
3. Settings:
   - **Name**: `quantfolio-worker`
   - **Root Directory**: `backend`
   - **Runtime**: `Python 3`
   - **Build Command**: `pip install -r requirements.txt`
   - **Start Command**: `celery -A app.workers.celery_app worker --loglevel=info`
4. Add the same `DATABASE_URL`, `REDIS_URL`, `CELERY_BROKER_URL`, and `CELERY_RESULT_BACKEND` environment variables.
5. Click **Create Background Worker**.

---

### Option B: Blueprint Deployment (`render.yaml`)
If you have a Render account with a billing method attached:
1. Click **New +** -> **Blueprint**.
2. Connect your GitHub repository.
3. Render will read `render.yaml` and provision `quantfolio-api`, `quantfolio-worker`, `quantfolio-db`, and `quantfolio-redis` automatically.
4. Click **Apply**.

---

## 4. Step 3: Deploy the Frontend on Vercel

Vercel is the native platform for Next.js and provides serverless edge rendering and global CDN distribution.

### Step 3.1: Import Your Repository
1. Log in to [Vercel](https://vercel.com/) (you can log in directly with your GitHub account).
2. Click **Add New...** -> **Project**.
3. Under **Import Git Repository**, find your `quantfolio` repo and click **Import**.

### Step 3.2: Configure Project Settings (Crucial)
1. **Project Name**: `quantfolio` (or any name you prefer).
2. **Framework Preset**: **Next.js** (Vercel detects this automatically).
3. **Root Directory**:
   - Click **Edit** next to Root Directory.
   - Select the `frontend` folder and click **Continue**.
   *(Important: If you skip this, Vercel will look for Next.js in the repository root and fail).*
4. **Build & Output Settings**: Leave as default:
   - Build Command: `next build` (or `npm run build`)
   - Output Directory: `.next`
   - Install Command: `npm install`

### Step 3.3: Add Environment Variables
Expand the **Environment Variables** section and add:

| Key | Value | Example |
| :--- | :--- | :--- |
| `NEXT_PUBLIC_API_URL` | Your Render Backend URL **without** a trailing slash | `https://quantfolio-api.onrender.com` |

*(Optional)* If you are using Clerk authentication:
- `NEXT_PUBLIC_CLERK_PUBLISHABLE_KEY`: `pk_live_...`
- `CLERK_SECRET_KEY`: `sk_live_...`

### Step 3.4: Deploy!
1. Click **Deploy**.
2. Vercel will run `npm install`, compile all 11 routes, and generate optimized production static pages.
3. In ~60 seconds, you will see the **Congratulations!** screen.
4. Click on the preview image or the domain link to visit your live site (e.g. `https://quantfolio.vercel.app` or `https://quantfolio-<your-username>.vercel.app`).

---

## 5. Step 4: Connect Vercel & Render (CORS Configuration)

To allow your Vercel frontend to fetch data from your Render backend securely:

1. Copy your live Vercel domain (e.g., `https://quantfolio.vercel.app`).
2. Go back to your [Render Dashboard](https://dashboard.render.com/) -> Click on `quantfolio-api`.
3. Go to **Environment** tab on the left.
4. Find the `ALLOWED_ORIGINS` variable.
5. Update its value to include your Vercel domain:
   ```text
   https://quantfolio.vercel.app,http://localhost:3000
   ```
   *(If you have a preview domain or custom domain, add them separated by commas).*
6. Click **Save Changes**. Render will automatically trigger a zero-downtime redeployment with the new CORS policy in ~30 seconds.

---

## 6. Step 5: Post-Deployment Verification & Testing

### 6.1 Verify Backend Health
Open your browser or terminal and test these three endpoints:

1. **Liveness Probe**:
   `https://quantfolio-api.onrender.com/health`
   - Expected Response: `{"status":"ok","app":"Quantfolio","version":"1.0.0"}`

2. **Readiness Probe (DB + Engine Check)**:
   `https://quantfolio-api.onrender.com/ready`
   - Expected Response: `{"status":"ready","database":"connected"}`

3. **Interactive Swagger API Documentation**:
   `https://quantfolio-api.onrender.com/docs`
   - You should see the interactive OpenAPI documentation with all endpoints (`/portfolios`, `/analytics`, `/optimization`, `/simulation`, `/transactions`, `/alerts`).

### 6.2 Seed Demo Data & Test Frontend
1. Open your live Vercel frontend URL in your browser.
2. If there are no portfolios yet, click the **"Seed Demo Portfolio"** button on the dashboard or go to Settings.
3. Verify the features:
   - **Dashboard**: Check Portfolio Value, Total Return, Max Drawdown, and Asset Allocation Donut.
   - **Holdings Table**: Inspect asset weights, PnL, and real-time market prices.
   - **Analytics Tab**: Check Sharpe Ratio, Sortino Ratio, VaR (95%), CVaR, and Correlation Matrix.
   - **Optimizer Tab**: Click **Run Mean-Variance Optimization**; verify the Efficient Frontier curve renders with recommended weights.
   - **Monte Carlo Simulator**: Run a 500-path simulation and inspect the probability fan chart.

---

## 7. Common Deployment Pitfalls & Exact Fixes

| Issue | Why It Happens | Exact Solution |
| :--- | :--- | :--- |
| **CORS Error**: `Blocked by CORS policy: No 'Access-Control-Allow-Origin' header` | Render backend `ALLOWED_ORIGINS` does not match the exact Vercel domain. | Check your Vercel URL in the browser address bar. Go to Render -> `quantfolio-api` -> Environment -> Set `ALLOWED_ORIGINS` to `https://your-exact-subdomain.vercel.app`. Do not forget `https://`. |
| **Render Web Service Spins Down / Freezes for 45s on First Load** | Free tier web services on Render go to sleep after 15 minutes of inactivity. | This is normal behavior on the Free tier. The first request takes 30-50s to wake up the service, after which it responds in milliseconds. To keep it awake 24/7, use an external uptime monitor (e.g. [UptimeRobot](https://uptimerobot.com/)) pinging `/health` every 10 minutes. |
| **Vercel Build Error**: `Cannot find module ... or package.json not found` | The Vercel Root Directory was not set to `frontend`. | Go to Vercel -> Project Settings -> General -> Root Directory -> Click **Edit** -> Set to `frontend` -> Save and redeploy. |
| **Database Connection Error**: `connection refused` or `password authentication failed` | Wrong database connection string or using External URL internally. | In Render Web Service, make sure you used the **Internal Database URL** from `quantfolio-db` (not the External URL). Internal URLs stay within Render's private network. |
| **Celery Tasks Pending / Not Finishing** | Celery worker is not running or Redis is unreachable. | Set `CELERY_TASK_ALWAYS_EAGER=true` in Render environment variables. This runs all background tasks immediately and synchronously inside FastAPI without needing Redis. |
| **Frontend Network Error**: `404 Not Found on /api/v1/...` | `NEXT_PUBLIC_API_URL` has a trailing slash or points to `localhost`. | Ensure `NEXT_PUBLIC_API_URL` on Vercel is `https://quantfolio-api.onrender.com` (no trailing slash). Our code auto-sanitizes trailing slashes, but double-check your Vercel environment variables. |

---

## 8. Safe Future Updates & Redeployment Workflow

Whenever you make improvements or add new features:

1. Make and test your changes locally:
   ```bash
   # Backend tests
   pytest backend/tests

   # Frontend build verification
   cd frontend && npm run build
   ```
2. Commit and push to GitHub:
   ```bash
   git add .
   git commit -m "feat: add new feature"
   git push origin main
   ```
3. **Automated Continuous Deployment**:
   - **Vercel** automatically detects changes in `frontend/`, builds the new version, and publishes it seamlessly.
   - **Render** automatically detects changes in `backend/`, runs `pip install -r requirements.txt && alembic upgrade head`, and restarts the server with zero downtime.
