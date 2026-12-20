# Ready Candidate implementation

1. Preserve the existing editor, templates, import, ATS analysis and print flow.
2. Introduce a dashboard-first workspace with Resume Studio, LinkedIn Studio,
   Cover Letters, Tutorials, and Account & Plans. Exclude career roadmaps,
   interviews and application tracking.
3. Store resumes and profile documents against the authenticated user. Validate
   content and enforce ownership on every read and write.
4. Add Django admin controls for public content, YouTube tutorials, account
   limits, AI availability, payment pricing and service availability. Legacy free offers/promos are disabled.
5. Connect signed Razorpay checkout and server-side payment verification.
6. Rename the interface and splash to Ready Candidate; create a responsive,
   accessible forest/ivory visual system with contrasting editorial accents.
7. Verify builds, user isolation, content validation, payment rules and browser
   rendering. Document hosting configuration and external integration needs.

## Current delivery

- 50 resume models available to Basic and Pro; unpaid accounts preview sample content.
- Basic ₹199; Pro ₹499. LinkedIn, cover letters and AI require Pro.
- Django admin branding, service switches and CRUD for users, saved work, transactions and learning materials.
- Learning supports YouTube, HTTPS resources and written lessons.
- Local frontend 5175 and Django 8010 respond successfully.
- 49 backend tests pass, all 50 template models render, and the production build passes.
- Live Razorpay transactions and AI provider calls await server credentials. Public hosting is not yet deployed.
- Desktop and 390px mobile browser inspections pass without console errors.

## Extended service implementation

- Added frontend and Django admin email OTP recovery with expiry, guess limits, hashed codes and one-use reset authorization.
- Added Pro summary, experience, skills and resume-review assistance with explicit review/apply controls.
- Added existing LinkedIn profile review, export upload and authorized provider URL-import adapter.
- Added resume upload as a source for cover-letter generation.
- Added on-site YouTube players and shared administrator-configurable AI provider/model settings.
- Razorpay test credentials are configured locally; unpaid Basic and Pro order creation succeeded. A simulated checkout payment, public HTTPS webhook URL and webhook secret remain pending.
- Awaiting external SMTP, AI and authorized profile-provider credentials for live end-to-end verification.

## Mobile workflow correction

- Unpaid users have a separate preview-only gallery, without misleading editor section navigation.
- Editing actions explain plan access in an accessible dialog and lead to Account & plans.
- Paid mobile users can select sections, use Previous/Next, and retain typed content.
- Added dismissible success/error notices and themed confirmation dialogs.
- Paid and guest mobile flows were checked with an isolated UI fixture; no real accounts or payment entitlements were changed for those checks.

## Google access and template previews

- Added Google Identity Services sign-up/sign-in with server-side verification, browser-bound single-use nonces and explicit existing-account linking.
- Existing email registration/login remain supported; duplicate email registrations across Google and password accounts are blocked.
- Set GOOGLE_CLIENT_ID and authorized origins in Google Cloud to activate Google login. Real Google authentication remains pending those external settings.
- Template cards now show lazy-loaded miniature resume designs. Every card opens a full sample preview on desktop and mobile without payment or account creation.
- Preview sizing accounts for modal padding and viewport changes, while editing/download access remains plan-controlled.

## Existing resume and job-description assessment

- Signed-in unpaid users receive three administrator-configurable completed
  comparisons. Reopening an identical saved report is free; deleting it does not
  restore usage. Basic uses its included report allowance and Pro is unlimited.
- PDF, DOCX and TXT extraction happens in the browser. The deterministic report
  separates job-requirement coverage, content checks and extracted-text
  readability, and shows source evidence and limitations for every score.
- Users can edit the extracted text, review or correct detected requirements,
  recheck, compare saved snapshots, export edited plain text and delete reports.
  AI revision guidance is optional and only runs when a Pro user requests it.
- Resume checks are owner-scoped, rate-limited and controlled from Django admin.
  Scores are not represented as an employer ATS result or hiring guarantee.

## Launch readiness work

- Google authentication and Razorpay are credential-ready but remain disabled or
  incomplete until their production settings and live end-to-end tests exist.
- Production-only HTTPS, HSTS, explicit host/origin, secure cookie, clickjacking,
  content sniffing and referrer protections are configured. The outer WSGI CORS
  adapter no longer reflects arbitrary origins.
- Browser session replay is removed; error monitoring is opt-in and excludes
  default personal information. Imported resume HTML is sanitized before preview.
- Privacy and Terms drafts now describe saved resume/ATS data, optional AI,
  Google sign-in, Razorpay and deletion. Final operator identity, retention,
  refund/cancellation, invoice and tax language still requires business/legal approval.
