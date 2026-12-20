# Contributing to Ready Candidate

Thank you for your interest in contributing to Ready Candidate!

## Getting Started

1. **Fork and clone** the repository:
   ```sh
   git clone https://github.com/JOBINJOSEPH034/resume-builder.git
   cd resume-builder
   ```

2. **Frontend setup** (Node.js 20+):
   ```sh
   npm ci
   npm run dev
   ```
   The frontend prefers `http://127.0.0.1:5175` and proxies `/api` requests to `http://127.0.0.1:8010`.

3. **Backend setup** (Python 3.11+):
   ```sh
   python -m venv .venv
   # Windows: .venv\Scripts\activate
   # macOS/Linux: source .venv/bin/activate
   pip install -r server/requirements.txt
   python server/manage.py migrate
   python server/manage.py runserver 127.0.0.1:8010
   ```

4. **Optional environment variables:** Copy `.env.example` to `server/.env.local` for local configuration. Never commit `.env*` files, API keys, or SQLite databases.

## Making Changes

- Create a focused branch from `main` (for example, `feat/template-preview` or `fix/ats-parser`).
- Keep changes minimal, clear, and consistent with existing code style.
- Add or update tests when changing backend logic, parsing, or security-sensitive code.
- Do not include personal credentials, local database backups, or generated `dist/` / `staticfiles/` artifacts in pull requests.

## Running Checks

Before opening a pull request, run:

```sh
npm run build
npm run lint
python server/manage.py test api
```

## Pull Requests

- Clearly describe the problem, your solution, and how you tested it.
- Include screenshots or short recordings for UI changes.
- Reference any related issue (for example, `Fixes #123`).

## License

By contributing, you agree that your contributions will be licensed under the [MIT License](LICENSE).
