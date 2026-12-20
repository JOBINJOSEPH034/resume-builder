# Ready Candidate

[![License: MIT](https://img.shields.io/badge/License-MIT-green.svg)](LICENSE)
[![CI](https://github.com/JOBINJOSEPH034/resume-builder/actions/workflows/ci.yml/badge.svg)](https://github.com/JOBINJOSEPH034/resume-builder/actions/workflows/ci.yml)

An open-source, dashboard-first career workspace built with **React 19 + Vite** and **Django + Django REST Framework**.

## Features

- **ATS Resume Check & Guided Q&A:** Upload a PDF, DOCX, or TXT resume, compare it against a real job description, inspect color-coded match evidence, answer Yes/No questions on missing skills (only adding what you actually know), and preview your updated ATS-friendly resume with score estimates.
- **Resume Studio:** 50 customizable resume templates with a split-screen live preview, zoomable multi-page preview modal, section editor, resume import, and PDF printing.
- **LinkedIn Studio & Cover Letters:** Draft and save consistent headlines, about sections, and role-specific cover letters.
- **Learning Library:** Curated video lessons, written guides, and resource links managed in Django admin.
- **Optional Integrations:**
  - OpenAI-compatible LLM provider (`LLM_API_KEY`, `LLM_BASE_URL`, `LLM_MODEL`) for AI drafting/parsing.
  - Google Sign-In (`GOOGLE_CLIENT_ID`) using Google Identity Services ID tokens.
  - Razorpay checkout & webhooks (`RAZORPAY_KEY_ID`, `RAZORPAY_KEY_SECRET`, `RAZORPAY_WEBHOOK_SECRET`) for optional hosted monetization.
  - SMTP email OTP password recovery.
- **Django Admin:** Manage workspace settings, announcements, plans/limits, tutorials, users, resumes, reports, and transactions.

## Tech Stack

| Layer | Technologies |
| --- | --- |
| Frontend | React 19, Vite 7, Lucide Icons, `pdfjs-dist`, `mammoth` |
| Backend | Django 5+, Django REST Framework, Gunicorn, WhiteNoise |
| Database | SQLite (local dev), PostgreSQL (production via `DATABASE_URL`) |
| Optional Services | Redis (shared cache/throttling), Sentry (opt-in error tracking), Razorpay, Google OAuth, OpenAI-compatible API |

## Quick Start

### Prerequisites

- **Node.js** 20+
- **Python** 3.11+

### 1. Frontend

```sh
npm ci
npm run dev
```

The frontend prefers `http://127.0.0.1:5175` and proxies `/api` requests to `http://127.0.0.1:8010`.

### 2. Backend

```sh
python -m venv .venv
# Windows: .venv\Scripts\activate
# macOS/Linux: source .venv/bin/activate
pip install -r server/requirements.txt
python server/manage.py migrate
python server/manage.py createsuperuser  # optional, for Django admin
python server/manage.py runserver 127.0.0.1:8010
```

### 3. Production Preview (local)

```sh
npm run build
node scripts/serve-build.mjs
```

On Windows, you can also run `powershell -File scripts/start-local.ps1` after `npm run build` to start both servers in the background.

## Configuration

Copy `.env.example` to `server/.env.local` for optional local integrations. Never commit `.env*` files, API keys, or SQLite databases.

See [HOSTING.md](HOSTING.md) for deployment, PostgreSQL migration, Django admin, Razorpay, Google OAuth, and SMTP setup instructions.

## Tests & Checks

```sh
npm run build
npm run lint
python server/manage.py test api
```

## Contributing

Contributions are welcome! Please read [CONTRIBUTING.md](CONTRIBUTING.md) and our [Code of Conduct](CODE_OF_CONDUCT.md) before opening a pull request.

## Security

Please report vulnerabilities privately as described in [SECURITY.md](SECURITY.md).

## License

This project is licensed under the [MIT License](LICENSE).
