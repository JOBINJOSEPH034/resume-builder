# Ready Candidate public launch checklist

Last audited: 3 December 2026

## Implementation handoff

### API cost controls implemented

- The dashboard requests metadata for saved resumes and drafts. It fetches content for one item when the user opens it. Existing list callers can still request full records.
- The dashboard skips tutorials on initial load and skips the disabled offer request. Bodyless API requests no longer add a JSON content type.
- Report lists project only the advertised scores from stored JSON. Report creation reuses its locked usage row and checks each requirement once for evidence.
- The ATS rewrite sends only experience bullets and the job description. AI writing endpoints share the per-user writing rate limit. Set shared Redis before relying on that limit across workers.
- Staging measurement is pending. Compare request count, transferred bytes, database query time, API p95 latency, and provider token usage under representative traffic before estimating monthly hosting cost.

| Area | Completed locally | Remaining production work |
| --- | --- | --- |
| Hosting and data | Production requires PostgreSQL. Shared Redis is configurable. `GET /api/ready/` probes the database. | Choose the host and domain. Provision PostgreSQL and Redis, set backend environment variables, run migrations, and verify backups, restore, HTTPS and monitoring. |
| Razorpay and transactions | Live checkout requires the webhook secret, a support email, and HTTPS links for all three policies. Payment verification is throttled. Test-mode orders remain available with test credentials. | Finish merchant activation, configure capture and the signed webhook, then test both plans and verify reconciliation. Decide refund, invoice and transaction retention handling. Account deletion currently cascades to local transactions. |
| AI and LinkedIn | The workspace reports AI availability only when the admin switch and API key are configured. LinkedIn URL import is hidden until its connector is configured. | Choose the AI provider and model, verify privacy settings and run quality, latency and cost tests. LinkedIn paste/upload can launch independently. |
| Authentication and email | Account deletion requires an explicit boolean confirmation. Logout and deletion clear the production session cookie with matching SameSite settings. SMTP failures emit a generic server warning. | Configure and test production SMTP and Google sign-in. Verify recovery on real inboxes and browsers. Google can stay disabled if email access and recovery are ready. |
| Legal and support | Approved policy URLs can be supplied through backend settings. The workspace links to them and shows the configured support email on the plans page. | Supply approved privacy, terms and refund/cancellation pages, the support address, business identity, and decisions on retention, invoices and tax. Local draft text still serves as the preview fallback. |

1. Choose the production domain and host, and supply approved policy URLs and a support mailbox. Resolve transaction retention before accepting money.
2. Provision PostgreSQL and Redis, configure deployment settings, run migrations, and verify `/api/ready/` and the backup restore.
3. Set SMTP and optional Google settings, then test account creation, login, recovery and deletion on staging.
4. Set the AI provider key, endpoint and model. Run the Pro flows with sample data and verify usage limits.
5. Configure Razorpay test keys and the staging webhook. Test payments and replay handling, then provision live settings and make a controlled purchase.
6. Run the device/browser and PDF checks below before opening the release.

Enter credentials in the host's secret manager. Share the provider names, domains, approved links and confirmation that the secrets have been set.

## Current decision

**Not ready to accept public payments yet.** The core product builds and the automated backend suite passes, but production infrastructure, live integrations, legal/business details, and end-to-end launch tests are still required.

## What is already implemented

- React/Vite frontend and Django REST backend.
- Email/password accounts, cookie-based authentication, logout, profile management, and account deletion.
- Google sign-in/linking code with server-side token and nonce verification.
- Resume editor, 50 template models, preview, import, PDF printing, saved resumes, and plan-based access.
- Basic (INR 199) and Pro (INR 499) one-time plans, with prices and limits controlled in Django admin.
- Razorpay order creation, signature verification, captured-payment verification, signed webhook handling, ownership/amount/currency checks, and replay/downgrade protection.
- Pro AI endpoints for resume writing/review, LinkedIn review, and cover letters through an OpenAI-compatible provider.
- Resume/job-description assessment, including three configurable free checks and plan limits.
- Email OTP password recovery implementation.
- Privacy and Terms drafts, AI/ATS disclaimers, rate limits, input validation, resume HTML sanitization, and production security headers.
- Admin management for services, pricing, limits, users, transactions, content, and learning materials.

## P0 — required before public launch

### 1. Production hosting and data

- [ ] Choose and deploy a persistent Django host and managed PostgreSQL database. Do not rely on local SQLite or ephemeral serverless storage.
- [ ] Deploy the frontend and connect `/api` to the final backend. Prefer a same-origin proxy.
- [ ] Set `DEBUG=False`, a new strong `SECRET_KEY`, exact `ALLOWED_HOSTS`, `CORS_ALLOWED_ORIGINS`, `CSRF_TRUSTED_ORIGINS`, and `FRONTEND_URL`.
- [ ] Run all migrations in production and create a production administrator.
- [ ] Configure automated database backups, retention, monitoring, and alerts; perform one restore test.
- [ ] Configure a shared cache such as Redis so throttling works across backend instances. The current local-memory cache is not sufficient for multi-instance production.
- [ ] Confirm HTTPS, secure cookies, HSTS, DNS/custom domain, and health/error monitoring in the deployed environment.

### 2. Razorpay payment launch

- [ ] Complete Razorpay business/KYC activation and choose the final settlement account.
- [ ] Create fresh **live** `RAZORPAY_KEY_ID` and `RAZORPAY_KEY_SECRET`; never expose them in Vite/frontend variables.
- [ ] Create `RAZORPAY_WEBHOOK_SECRET` and register `https://<backend>/api/payments/webhook/` for `payment.captured`.
- [ ] Confirm automatic capture is enabled.
- [ ] Test Basic and Pro in test mode, then make controlled live purchases.
- [ ] Test success, user cancellation, failure, delayed webhook, duplicate/replayed callbacks, wrong signature, wrong amount, and Basic-to-Pro upgrade.
- [ ] Reconcile Razorpay payments with application transactions and document the manual support/refund process.
- [ ] Do not enable the admin payment switch until these tests pass.

### 3. AI integration

- [ ] Select an OpenAI-compatible provider/model that reliably supports JSON responses.
- [ ] Review the provider's data use, retention, geographic processing, and opt-out settings for resume and job-description content.
- [ ] Set server-only `LLM_API_KEY`, `LLM_BASE_URL`, and `LLM_MODEL`.
- [ ] Test every AI action with short, long, malformed, and prompt-injection-like resume/JD content.
- [ ] Check output quality for factual grounding: no invented employment, skills, dates, or metrics.
- [ ] Establish usage limits/cost alerts and a provider-failure fallback. Keep AI disabled in admin until complete.

### 4. Authentication and transactional email

- [ ] If Google sign-in ships at launch, configure the OAuth web client, consent screen, exact production JavaScript origin, and `GOOGLE_CLIENT_ID`.
- [ ] If enabled, test new Google registration, existing-account linking, duplicate email handling, logout, and rejected/expired tokens.
- [ ] Configure a production email provider and `EMAIL_HOST`, port, username, password, TLS/SSL, and `DEFAULT_FROM_EMAIL`.
- [ ] Configure SPF, DKIM, and DMARC for the sending domain.
- [ ] Test password-recovery delivery, expiry, attempt limits, one-time reset, and spam-folder behavior.

### 5. Legal, business, tax, and support

- [ ] Replace every draft placeholder in `src/components/LegalModals.jsx`. It currently explicitly says operator details, retention periods, refunds, taxes, and cancellation terms must be finalized.
- [ ] Publish final Privacy Policy, Terms of Service, Refund and Cancellation Policy, and contact/support details.
- [ ] Add the legal business/operator name, address, jurisdiction, effective date, grievance/support contact, data retention/deletion periods, subprocessors, and backup-deletion behavior.
- [ ] Decide refund eligibility and timing for one-time digital purchases, including consumed AI/download services.
- [ ] Confirm GST/tax obligations, invoice contents, pricing display, and Razorpay receipt handling with an accountant/legal adviser.
- [ ] Obtain legal review appropriate to the launch markets. Existing text is a product draft, not legal advice.

### 6. End-to-end release testing

- [ ] Test registration, login, logout, Google login, password recovery, and account deletion on production.
- [ ] Test unpaid preview, Basic purchase/access/limits, Pro purchase/access, and Basic-to-Pro upgrade.
- [ ] Test resume create/edit/save/reopen/import/download on desktop and real Android/iOS devices.
- [ ] Render and visually inspect PDFs for all 50 templates with one-page, multi-page, long-word, Unicode, empty, and photo/no-photo content.
- [ ] Test resume/JD checks, AI features, LinkedIn paste/PDF flow, cover letters, and service-disabled states.
- [ ] Run accessibility keyboard/focus checks and Chrome, Safari, Firefox, and Edge smoke tests.
- [ ] Test slow/offline connections, expired sessions, API failures, duplicate clicks, and payment recovery after closing checkout.
- [ ] Run dependency/security scanning and fix launch-critical findings.
- [ ] Prepare a rollback procedure and launch-day owner/contact list.

## P1 — strongly recommended at launch or immediately after

- [ ] Add structured server logs and privacy-safe exception monitoring; do not send resume text or secrets by default.
- [ ] Add uptime monitoring for frontend, API, database, email, AI, and payment webhook failures.
- [ ] Add product analytics only after consent/privacy review; avoid session replay on sensitive resume screens.
- [ ] Create support runbooks for payment captured but plan not activated, email not received, lost access, deletion, refunds, and AI incidents.
- [ ] Add automated CI for frontend build/lint and backend tests on every change.
- [ ] Add database/webhook reconciliation and an admin procedure for correcting entitlements safely.
- [ ] Establish a secrets-rotation and incident-response process.

## Remove, disable, or clean up before release

- [ ] Remove all user-visible draft/legal placeholder language after approved copy is ready.
- [x] Hide LinkedIn URL import until the connector is configured. Paste text and user-uploaded PDF are sufficient for launch.
- [x] Remove the unreferenced Vite and React starter SVGs. Both are recoverable from Git.
- [ ] Do not deploy or commit local databases, database backups, `.env.local`, `.runtime`, logs, test credentials, or generated `dist` files.
- [ ] Review the committed `server/staticfiles` directory; prefer generating static files during deployment unless the hosting design specifically requires committed copies.
- [ ] Replace the hard-coded backend destination in root `vercel.json` if the final backend URL changes.
- [ ] Keep advanced modules that are outside the current product scope out of navigation and marketing claims.

## Defer until after launch

- Career roadmap/path guidance.
- Interview practice and mock interviews.
- Job discovery, application tracking, and job-board integrations.
- Automated LinkedIn URL import; launch with paste/upload unless a compliant provider is selected.
- Subscriptions, proration, coupons, referrals, teams, and multiple pricing tiers.
- Complex AI agents, automatic content application, and background resume rewriting.
- Native mobile apps, collaboration, public resume pages, and advanced analytics.

## Recommended execution order

1. Finalize the product scope, business identity, policies, taxes, and support owner.
2. Provision production domain, Django hosting, PostgreSQL, Redis, backups, and monitoring.
3. Configure and verify Google/SMTP.
4. Configure and quality-test the AI provider with cost/privacy controls.
5. Complete Razorpay KYC, webhook, test-mode matrix, and controlled live transactions.
6. Run the full production/mobile/template test matrix and security review.
7. Enable payments and AI gradually, monitor closely, and only then announce publicly.

## Audit evidence

- `npm run build`: passed on 3 December 2026.
- `python scripts/manage_local.py test api --noinput`: 50 tests passed, including the live checkout configuration regression test.
- Local `GET /api/ready/` returned HTTP 200 with a reachable database.
- Django system check during the suite: no issues reported.
- Live Google, SMTP, AI-provider, Razorpay webhook/payment, production database, backup/restore, and deployed-browser tests were not performed because production credentials/infrastructure are not present in the repository.
- The working tree contains substantial uncommitted product changes; review and commit them as a coherent release before deployment.
