import { X } from 'lucide-react';

function PublishedPolicy({ title, url, onClose }) {
  const safeUrl = /^https?:\/\//i.test(String(url || '').trim()) ? url : '#';
  return (
    <div className="modal-overlay" onClick={e => e.target === e.currentTarget && onClose()} role="dialog" aria-modal="true" aria-label={title}>
      <div className="modal">
        <div className="modal-header">
          <div className="modal-title">{title}</div>
          <button className="modal-close" onClick={onClose} aria-label="Close"><X size={16} /></button>
        </div>
        <p><a href={safeUrl} target="_blank" rel="noopener noreferrer">Read the published {title}</a></p>
      </div>
    </div>
  );
}

export function PrivacyPolicyModal({ onClose, policyUrl, supportEmail }) {
  if (policyUrl) return <PublishedPolicy title="Privacy Policy" url={policyUrl} onClose={onClose} />;
  return (
    <div className="modal-overlay" onClick={e => e.target === e.currentTarget && onClose()} role="dialog" aria-modal="true" aria-label="Privacy Policy">
      <div className="modal" style={{ maxWidth: 680, maxHeight: '88vh', overflowY: 'auto' }}>
        <div className="modal-header">
          <div className="modal-title">🔒 Privacy Policy</div>
          <button className="modal-close" onClick={onClose} aria-label="Close privacy policy"><X size={16} /></button>
        </div>
        <div style={{ fontSize: '.83rem', color: 'var(--ink2)', lineHeight: 1.75, display: 'flex', flexDirection: 'column', gap: 16 }}>
          <p style={{ color: 'var(--muted)', fontSize: '.75rem' }}>Draft last updated: 5 November 2026 · Replace the operator details before launch</p>

          <section>
            <h3 style={{ fontSize: '.9rem', fontWeight: 700, color: 'var(--ink)', marginBottom: 6 }}>1. What We Collect</h3>
            <p>We collect account details such as your name and email address. Passwords are stored using Django's one-way password hashing. Resume drafts, cover letters, LinkedIn drafts, uploaded resume text, job descriptions, ATS-style reports, usage counters, and payment references may be stored when you save or submit them. Raw payment card or bank details are handled by the payment provider and are not stored by Ready Candidate.</p>
          </section>

          <section>
            <h3 style={{ fontSize: '.9rem', fontWeight: 700, color: 'var(--ink)', marginBottom: 6 }}>2. How We Use Your Data</h3>
            <ul style={{ paddingLeft: 18, display: 'flex', flexDirection: 'column', gap: 4 }}>
              <li>Authenticate your account and maintain your session</li>
              <li>Track PDF download usage against your plan quota</li>
              <li>Process promo codes and plan upgrades</li>
              <li>Provide saved documents, learning content, resume comparisons and account support</li>
              <li>Send relevant text to the configured AI provider only when you explicitly request an AI feature</li>
            </ul>
          </section>

          <section>
            <h3 style={{ fontSize: '.9rem', fontWeight: 700, color: 'var(--ink)', marginBottom: 6 }}>3. Cookies</h3>
            <p>We use a necessary, HttpOnly authentication cookie to maintain your login session. It expires after 24 hours. We do not enable advertising cookies or session-replay recording. The final production hosting provider may retain limited security logs such as IP address and request metadata.</p>
          </section>

          <section>
            <h3 style={{ fontSize: '.9rem', fontWeight: 700, color: 'var(--ink)', marginBottom: 6 }}>4. Third-Party Services</h3>
            <ul style={{ paddingLeft: 18, display: 'flex', flexDirection: 'column', gap: 4 }}>
              <li><strong>Hosting and database providers</strong> — store and serve account and application data after the final providers are selected</li>
              <li><strong>Configured AI provider</strong> — processes the text needed for a requested AI feature; review that provider's privacy and retention terms before launch</li>
              <li><strong>Razorpay</strong> — processes checkout and returns payment identifiers and status to Ready Candidate</li>
              <li><strong>Google</strong> — provides optional Google sign-in after it is configured</li>
            </ul>
          </section>

          <section>
            <h3 style={{ fontSize: '.9rem', fontWeight: 700, color: 'var(--ink)', marginBottom: 6 }}>5. Your Choices and Rights</h3>
            <ul style={{ paddingLeft: 18, display: 'flex', flexDirection: 'column', gap: 4 }}>
              <li><strong>Right to Access:</strong> Contact us to request a copy of your data</li>
              <li><strong>Delete:</strong> Delete individual documents and reports, or request account deletion from account settings</li>
              <li><strong>Correct:</strong> Correct your information or contact support for help</li>
              <li><strong>Withdraw:</strong> Stop using optional AI and Google services at any time</li>
            </ul>
          </section>

          <section>
            <h3 style={{ fontSize: '.9rem', fontWeight: 700, color: 'var(--ink)', marginBottom: 6 }}>6. Data Retention</h3>
            <p>We retain account data while the account is active and retain transaction records for the period required for accounting, fraud prevention, dispute handling, and law. Account deletion removes active user content, subject to required backups and legal retention. The final retention periods must be approved and published before launch.</p>
          </section>

          <section>
            <h3 style={{ fontSize: '.9rem', fontWeight: 700, color: 'var(--ink)', marginBottom: 6 }}>7. Contact</h3>
            <p>For privacy-related questions or data requests, contact: <strong>{supportEmail || 'your configured support email (set in Django Workspace Settings)'}</strong></p>
          </section>

          <div style={{ borderTop: '1px solid var(--border)', paddingTop: 16, display: 'flex', justifyContent: 'flex-end' }}>
            <button className="btn btn-primary" onClick={onClose}>Got it</button>
          </div>
        </div>
      </div>
    </div>
  );
}

export function TermsModal({ onClose, policyUrl }) {
  if (policyUrl) return <PublishedPolicy title="Terms of Service" url={policyUrl} onClose={onClose} />;
  return (
    <div className="modal-overlay" onClick={e => e.target === e.currentTarget && onClose()} role="dialog" aria-modal="true" aria-label="Terms of Service">
      <div className="modal" style={{ maxWidth: 680, maxHeight: '88vh', overflowY: 'auto' }}>
        <div className="modal-header">
          <div className="modal-title">📄 Terms of Service</div>
          <button className="modal-close" onClick={onClose} aria-label="Close terms of service"><X size={16} /></button>
        </div>
        <div style={{ fontSize: '.83rem', color: 'var(--ink2)', lineHeight: 1.75, display: 'flex', flexDirection: 'column', gap: 16 }}>
          <p style={{ color: 'var(--muted)', fontSize: '.75rem' }}>Draft last updated: 5 November 2026 · Business and refund details require final approval before launch</p>

          <section>
            <h3 style={{ fontSize: '.9rem', fontWeight: 700, color: 'var(--ink)', marginBottom: 6 }}>1. Acceptance of Terms</h3>
            <p>By creating an account or using Ready Candidate, you agree to these Terms of Service. If you do not agree, please do not use the service.</p>
          </section>

          <section>
            <h3 style={{ fontSize: '.9rem', fontWeight: 700, color: 'var(--ink)', marginBottom: 6 }}>2. What Ready Candidate Provides</h3>
            <p>Ready Candidate provides resume creation, templates, document saving, learning resources, cover-letter and LinkedIn tools, and resume-to-job-description assessments. Optional AI features may provide editable suggestions. <strong>AI-generated content is a suggestion only</strong> — you are responsible for reviewing its accuracy.</p>
          </section>

          <section>
            <h3 style={{ fontSize: '.9rem', fontWeight: 700, color: 'var(--ink)', marginBottom: 6 }}>3. User Responsibilities</h3>
            <ul style={{ paddingLeft: 18, display: 'flex', flexDirection: 'column', gap: 4 }}>
              <li>You must provide accurate information during registration</li>
              <li>You are responsible for maintaining the confidentiality of your password</li>
              <li>You must not attempt to bypass security, rate limits, or payment systems</li>
              <li>You must not upload malicious files or attempt to exploit the service</li>
              <li>You must not misrepresent your qualifications in any resume created using this tool</li>
            </ul>
          </section>

          <section>
            <h3 style={{ fontSize: '.9rem', fontWeight: 700, color: 'var(--ink)', marginBottom: 6 }}>4. Starter Plan & Pro Plan</h3>
            <p>Starter plan (₹199) accounts receive Resume Studio, Cover Letters, 5 saved resumes, 5 PDF downloads, and 5 ATS reports. Pro accounts (₹499) receive full LinkedIn Studio access, AI tools, 50 saved resumes, and unlimited downloads & ATS reports. Plan limits are enforced server-side.</p>
          </section>

          <section>
            <h3 style={{ fontSize: '.9rem', fontWeight: 700, color: 'var(--ink)', marginBottom: 6 }}>5. Payments, Cancellations and Refunds</h3>
            <p>Prices and included limits are shown before checkout. Payments are processed by Razorpay after production activation. Failed or unverified payments do not activate a plan. Refund eligibility, processing time, taxes, and cancellation terms must be stated in the final Refund and Cancellation Policy before accepting live payments. Contact support with the payment reference for billing help.</p>
          </section>

          <section>
            <h3 style={{ fontSize: '.9rem', fontWeight: 700, color: 'var(--ink)', marginBottom: 6 }}>6. Intellectual Property</h3>
            <p>Resume content you create belongs to you. Ready Candidate's application code, design, and AI prompts are the intellectual property of the creator (Jobin Joseph). You may not copy or redistribute the application.</p>
          </section>

          <section>
            <h3 style={{ fontSize: '.9rem', fontWeight: 700, color: 'var(--ink)', marginBottom: 6 }}>7. ATS and AI Disclaimer</h3>
            <p>Resume scores are explainable estimates based on extracted text and the requirements supplied by the user. They are not an employer's ATS score, do not test document layout perfectly, and do not guarantee selection, interviews, or employment. Do not add qualifications you do not possess.</p>
          </section>

          <section>
            <h3 style={{ fontSize: '.9rem', fontWeight: 700, color: 'var(--ink)', marginBottom: 6 }}>8. Termination</h3>
            <p>We reserve the right to suspend or terminate accounts that violate these terms. You may delete your account at any time from your Profile settings.</p>
          </section>

          <section>
            <h3 style={{ fontSize: '.9rem', fontWeight: 700, color: 'var(--ink)', marginBottom: 6 }}>9. Governing Law</h3>
            <p>These terms are governed by the laws of India. Any disputes will be resolved in the courts of Kerala, India.</p>
          </section>

          <div style={{ borderTop: '1px solid var(--border)', paddingTop: 16, display: 'flex', justifyContent: 'flex-end' }}>
            <button className="btn btn-primary" onClick={onClose}>I Understand</button>
          </div>
        </div>
      </div>
    </div>
  );
}
