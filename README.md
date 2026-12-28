# ConnectFlow - Backend (Flask API)

[![CI](https://github.com/harshith1432/calltoConvey/actions/workflows/ci.yml/badge.svg)](https://github.com/harshith1432/calltoConvey/actions/workflows/ci.yml) [![License: MIT](https://img.shields.io/badge/License-MIT-yellow.svg)](LICENSE) ![Python](https://img.shields.io/badge/python-3.12-blue.svg)

Dedicated Python/Flask API service for ConnectFlow, configured for deployment on **Render**.

## 🏗 Architecture & Flow

- **Hosting Platform**: Render (Web Service)
- **Framework**: Python 3.11 + Flask + SQLAlchemy + Gunicorn
- **Frontend App**: Deployed separately on **Vercel**
- **CORS & Proxying**: Supports cross-origin requests and credentials from Vercel deployments (`https://*.vercel.app` and custom frontend domains) via `Flask-Cors`.

## 🚀 Local Development

```bash
# 1. Install dependencies
pip install -r requirements.txt

# 2. Run Flask dev server
python run.py
```

The server will start on `http://localhost:5000`.

## 🔒 Environment Variables for Render

Set these in your **Render Service Settings > Environment Variables**:

| Variable | Description |
|---|---|
| `FLASK_ENV` | `production` |
| `SECRET_KEY` | Long random secret string |
| `DATABASE_URL` | PostgreSQL / Supabase connection URI |
| `FRONTEND_URL` | Vercel deployment URL (e.g. `https://connectflow.vercel.app`) |
| `CORS_ORIGINS` | Comma-separated allowed origins (e.g. `https://connectflow.vercel.app,https://*.vercel.app`) |
| `BASE_URL` | Render public backend URL (e.g. `https://calltoconvey.onrender.com`) |
| `PUBLIC_BASE_URL` | Same as `BASE_URL` |
| `TWILIO_*` / `RAZORPAY_*` / `HOOMAN_*` | Third-party service credentials (see `.env.example`) |

## 🚢 Deploying to Render

1. Push this `custemer care` repository to GitHub.
2. In Render, select **New Web Service** (or use Blueprint with `render.yaml`).
3. Build Command: `pip install -r requirements.txt`
4. Start Command: `gunicorn -c gunicorn.conf.py 'app:create_app()'`
5. Add the required Environment Variables.
