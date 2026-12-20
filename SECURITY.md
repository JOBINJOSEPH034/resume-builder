# Security Policy

## Reporting a Vulnerability

Please **do not** report security vulnerabilities through public GitHub issues.

Instead, report them privately using **GitHub Security Advisories** ("Report a vulnerability" under the repository's **Security** tab).

Include as much detail as possible:
- Affected file(s), endpoint(s), or component(s)
- Steps to reproduce or a minimal proof of concept
- Potential impact

We will acknowledge reports as quickly as possible and work on a fix before public disclosure.

## Deployment Security Checklist

When self-hosting or deploying Ready Candidate to production:

- Always set `DEBUG=False`, a strong random `SECRET_KEY`, and a PostgreSQL `DATABASE_URL`.
- Never place private API keys (`LLM_API_KEY`, `RAZORPAY_KEY_SECRET`, `RAZORPAY_WEBHOOK_SECRET`, SMTP passwords) in `VITE_*` frontend variables.
- Configure exact `ALLOWED_HOSTS`, `CORS_ALLOWED_ORIGINS`, and `CSRF_TRUSTED_ORIGINS` values.
- Use a shared `REDIS_URL` cache when running multiple backend instances so rate limits are enforced consistently (note: `RATELIMIT_FAIL_OPEN = True` prevents API outages if the cache is unreachable).
- Leave `MIGRATE_SECRET` unset in production after running database migrations. The `/api/migrate/` endpoint accepts `POST` requests only with the secret in the `X-Migrate-Secret` header or JSON body.
- Do not enable Sentry session replay on pages containing user resume content.
