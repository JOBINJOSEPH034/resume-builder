import { useMemo, useState } from 'react';
import { X, CheckCircle2, XCircle, Sparkles, ArrowRight, ArrowLeft, Lock, FileText, ShieldCheck } from 'lucide-react';
import { parseResumeText, uid } from '../utils.js';

export default function AtsUpdateModal({ report, resumeText, title, onClose, onMoveToStudio }) {
  const missingItems = useMemo(
    () => (report?.evidence || []).filter(item => !item.matched).map(item => item.requirement),
    [report]
  );
  const failedChecks = useMemo(
    () => [...(report?.checks || []), ...(report?.readability_checks || [])].filter(c => !c.passed),
    [report]
  );
  const parsedBase = useMemo(() => parseResumeText(resumeText || ''), [resumeText]);

  const [step, setStep] = useState('questions'); // 'questions' | 'preview'
  const [answers, setAnswers] = useState(() => {
    const init = {};
    missingItems.forEach(req => { init[req] = { knows: null, note: '' }; });
    return init;
  });
  const [targetTitle, setTargetTitle] = useState(parsedBase.personal?.title || '');
  const [summaryText, setSummaryText] = useState(parsedBase.summary || '');
  const [achievement, setAchievement] = useState('');

  const setKnows = (req, knows) => {
    setAnswers(prev => ({
      ...prev,
      [req]: { ...(prev[req] || { note: '' }), knows }
    }));
  };

  const setNote = (req, note) => {
    setAnswers(prev => ({
      ...prev,
      [req]: { ...(prev[req] || { knows: true }), note }
    }));
  };

  const confirmedSkills = useMemo(
    () => missingItems.filter(req => answers[req]?.knows === true),
    [missingItems, answers]
  );

  const scoreSummary = useMemo(() => {
    const baseOverall = report?.overall ?? 0;
    const reqCount = report?.requirement_count || 0;
    const baseMatched = report?.matched_count || 0;
    const newMatched = Math.min(reqCount, baseMatched + confirmedSkills.length);
    const baseJobMatch = report?.job_match ?? 0;
    const newJobMatch = reqCount > 0 ? Math.round((newMatched / reqCount) * 100) : baseJobMatch;
    const jobDelta = Math.max(0, newJobMatch - baseJobMatch);
    const bonus = (summaryText.trim() && !parsedBase.summary ? 4 : 0) + (achievement.trim() ? 4 : 0);
    const estimatedOverall = Math.min(100, Math.round(baseOverall + jobDelta * 0.55 + bonus));
    return { baseOverall, estimatedOverall, baseMatched, newMatched, reqCount };
  }, [report, confirmedSkills.length, summaryText, parsedBase.summary, achievement]);

  const updatedResume = useMemo(() => {
    const next = structuredClone(parsedBase);
    if (targetTitle.trim()) {
      next.personal.title = targetTitle.trim();
    }
    if (summaryText.trim()) {
      next.summary = summaryText.trim();
    }

    // Add only confirmed ("Yes") missing skills — never add "No" or unanswered items
    if (confirmedSkills.length > 0) {
      const existingLower = new Set(
        (next.skills || []).flatMap(group => (group.skills || []).map(s => s.toLowerCase()))
      );
      const toAdd = confirmedSkills.filter(s => !existingLower.has(s.toLowerCase()));
      if (toAdd.length > 0) {
        if (!Array.isArray(next.skills) || next.skills.length === 0) {
          next.skills = [{ id: uid(), category: 'Core & Role-Matched Skills', skills: toAdd }];
        } else {
          next.skills[0] = {
            ...next.skills[0],
            skills: [...(next.skills[0].skills || []), ...toAdd]
          };
        }
      }
    }

    // Append any user-provided context notes or achievement to experience bullets
    const extraBullets = [
      ...confirmedSkills
        .map(req => answers[req]?.note?.trim())
        .filter(Boolean),
      ...(achievement.trim() ? [achievement.trim()] : [])
    ];

    if (extraBullets.length > 0) {
      if (!Array.isArray(next.experience) || next.experience.length === 0) {
        next.experience = [{
          id: uid(),
          jobTitle: targetTitle.trim() || 'Relevant Experience',
          company: '',
          location: '',
          startDate: '',
          endDate: '',
          current: false,
          bullets: extraBullets.join('\n')
        }];
      } else {
        const first = next.experience[0];
        const existingBullets = (first.bullets || '').trim();
        first.bullets = existingBullets
          ? `${existingBullets}\n${extraBullets.join('\n')}`
          : extraBullets.join('\n');
      }
    }

    return next;
  }, [parsedBase, targetTitle, summaryText, confirmedSkills, answers, achievement]);

  const fullName = [updatedResume.personal.firstName, updatedResume.personal.lastName]
    .filter(Boolean)
    .join(' ') || 'Your Name';
  const contactLine = [
    updatedResume.personal.email,
    updatedResume.personal.phone,
    updatedResume.personal.location,
    updatedResume.personal.linkedin,
    updatedResume.personal.github,
    updatedResume.personal.website
  ].filter(Boolean).join(' · ');

  const detectedCounts = {
    skills: parsedBase.skills?.reduce((n, g) => n + (g.skills?.length || 0), 0) || 0,
    exp: parsedBase.experience?.filter(e => e.jobTitle || e.company || e.bullets).length || 0,
    proj: parsedBase.projects?.filter(p => p.name).length || 0,
    edu: parsedBase.education?.filter(e => e.degree || e.school).length || 0,
  };

  return (
    <div className="rc-ats-modal-backdrop" role="dialog" aria-modal="true" aria-labelledby="ats-update-title">
      <div className="rc-ats-modal">
        <div className="rc-ats-modal-head">
          <div>
            <span className="rc-eyebrow">
              {step === 'questions' ? 'STEP 1 OF 2 · VERIFY MISSING SKILLS' : 'STEP 2 OF 2 · ATS-FRIENDLY PREVIEW'}
            </span>
            <h2 id="ats-update-title">
              {step === 'questions'
                ? 'Update your resume with what you actually know'
                : 'Your updated ATS-friendly resume preview'}
            </h2>
          </div>
          <button className="rc-icon-button" aria-label="Close popup" onClick={onClose}>
            <X size={20} />
          </button>
        </div>

        {step === 'questions' ? (
          <div className="rc-ats-modal-body">
            <p className="rc-ats-modal-intro">
              Answer <strong>Yes</strong> only for skills or requirements you genuinely know. Items marked <strong>No</strong> will not be added.
            </p>
            <div className="rc-parsed-summary">
              Loaded from your uploaded resume: <strong>{detectedCounts.skills}</strong> skills · <strong>{detectedCounts.exp}</strong> experience · <strong>{detectedCounts.proj}</strong> projects · <strong>{detectedCounts.edu}</strong> education
            </div>

            {missingItems.length > 0 ? (
              <div className="rc-qa-list">
                {missingItems.map(req => {
                  const ans = answers[req] || { knows: null, note: '' };
                  return (
                    <div
                      key={req}
                      className={`rc-qa-item ${ans.knows === true ? 'is-yes' : ans.knows === false ? 'is-no' : ''}`}
                    >
                      <div className="rc-qa-row">
                        <div className="rc-qa-question">
                          <span>Do you know or have experience with</span>
                          <strong>{req}?</strong>
                        </div>
                        <div className="rc-qa-btns">
                          <button
                            type="button"
                            className={`rc-qa-btn ${ans.knows === true ? 'active-yes' : ''}`}
                            onClick={() => setKnows(req, true)}
                          >
                            <CheckCircle2 size={14} /> Yes, add it
                          </button>
                          <button
                            type="button"
                            className={`rc-qa-btn ${ans.knows === false ? 'active-no' : ''}`}
                            onClick={() => setKnows(req, false)}
                          >
                            <XCircle size={14} /> No, skip
                          </button>
                        </div>
                      </div>
                      {ans.knows === true && (
                        <input
                          className="rc-qa-note-input"
                          type="text"
                          value={ans.note}
                          maxLength={220}
                          onChange={e => setNote(req, e.target.value)}
                          placeholder={`Optional: how did you use ${req}? (e.g., Built APIs using ${req} reducing latency by 25%)`}
                        />
                      )}
                    </div>
                  );
                })}
              </div>
            ) : (
              <div className="rc-all-passed">
                <CheckCircle2 size={16} />
                <span>All detected job requirements were already found in your resume! You can still refine your headline, summary, or achievements below.</span>
              </div>
            )}

            <div className="rc-qa-extras">
              <h3>Related ATS improvements</h3>
              {failedChecks.length > 0 && (
                <p className="rc-fine">
                  Checks to strengthen: {failedChecks.map(c => c.label).join(' · ')}
                </p>
              )}
              <label>
                Target role headline
                <input
                  type="text"
                  value={targetTitle}
                  maxLength={120}
                  onChange={e => setTargetTitle(e.target.value)}
                  placeholder="e.g., Senior Frontend Engineer"
                />
              </label>
              <label>
                Professional summary (2–3 concise sentences)
                <textarea
                  rows={3}
                  value={summaryText}
                  maxLength={800}
                  onChange={e => setSummaryText(e.target.value)}
                  placeholder="Summarize your core experience, domain strengths, and measurable impact..."
                />
              </label>
              <label>
                Add a measurable achievement bullet (optional)
                <input
                  type="text"
                  value={achievement}
                  maxLength={240}
                  onChange={e => setAchievement(e.target.value)}
                  placeholder="e.g., Improved deployment reliability by 40% across 12 microservices"
                />
              </label>
            </div>
          </div>
        ) : (
          <div className="rc-ats-modal-body">
            <div className="rc-preview-score-strip">
              <div>
                <span>Current ATS score</span>
                <strong>{scoreSummary.baseOverall}/100</strong>
              </div>
              <div>
                <span>Estimated updated score</span>
                <strong className="is-boosted">
                  {scoreSummary.estimatedOverall}/100
                  {scoreSummary.estimatedOverall > scoreSummary.baseOverall && (
                    <em> +{scoreSummary.estimatedOverall - scoreSummary.baseOverall}</em>
                  )}
                </strong>
              </div>
              <div>
                <span>Requirements matched</span>
                <strong>{scoreSummary.newMatched}/{scoreSummary.reqCount}</strong>
              </div>
            </div>

            <div className="rc-preview-lock-banner">
              <Lock size={16} />
              <div>
                <strong>Preview only · download is disabled here</strong>
                <span>Move to Resume Studio to view your updated resume in any template (no plan needed to preview). To edit or download your PDF, choose a plan there.</span>
              </div>
            </div>

            <div
              className="rc-ats-preview-sheet"
              onContextMenu={e => e.preventDefault()}
              aria-label="Updated ATS-friendly resume preview"
            >
              <div className="rc-ats-sheet-head">
                <h3>{fullName}</h3>
                {updatedResume.personal.title && <div className="rc-ats-sheet-role">{updatedResume.personal.title}</div>}
                {contactLine && <div className="rc-ats-sheet-contact">{contactLine}</div>}
              </div>

              {updatedResume.summary && (
                <section className="rc-ats-sheet-sec">
                  <h4>SUMMARY</h4>
                  <p>{updatedResume.summary}</p>
                </section>
              )}

              {updatedResume.skills?.some(g => g.skills?.length > 0) && (
                <section className="rc-ats-sheet-sec">
                  <h4>SKILLS</h4>
                  <div className="rc-ats-sheet-skills">
                    {updatedResume.skills.flatMap(g => g.skills || []).map((skill, idx) => {
                      const isNew = confirmedSkills.some(s => s.toLowerCase() === skill.toLowerCase());
                      return (
                        <span key={`${skill}-${idx}`} className={isNew ? 'is-added' : ''}>
                          {skill}{isNew ? ' ★' : ''}
                        </span>
                      );
                    })}
                  </div>
                </section>
              )}

              {updatedResume.experience?.some(e => e.jobTitle || e.company || e.bullets) && (
                <section className="rc-ats-sheet-sec">
                  <h4>EXPERIENCE</h4>
                  {updatedResume.experience.filter(e => e.jobTitle || e.company || e.bullets).map((exp, idx) => (
                    <div key={exp.id || idx} className="rc-ats-sheet-item">
                      <div className="rc-ats-sheet-item-top">
                        <strong>{[exp.jobTitle, exp.company].filter(Boolean).join(' · ') || 'Experience'}</strong>
                        <span>{[exp.startDate, exp.current ? 'Present' : exp.endDate].filter(Boolean).join(' – ')}</span>
                      </div>
                      {exp.bullets && (
                        <ul>
                          {exp.bullets.split('\n').map(b => b.replace(/^[•\-*]\s*/, '').trim()).filter(Boolean).map((b, bi) => (
                            <li key={bi}>{b}</li>
                          ))}
                        </ul>
                      )}
                    </div>
                  ))}
                </section>
              )}

              {updatedResume.education?.some(ed => ed.degree || ed.school) && (
                <section className="rc-ats-sheet-sec">
                  <h4>EDUCATION</h4>
                  {updatedResume.education.filter(ed => ed.degree || ed.school).map((ed, idx) => (
                    <div key={ed.id || idx} className="rc-ats-sheet-item">
                      <div className="rc-ats-sheet-item-top">
                        <strong>{[ed.degree, ed.field].filter(Boolean).join(' in ') || ed.school}</strong>
                        <span>{[ed.startDate, ed.endDate].filter(Boolean).join(' – ')}</span>
                      </div>
                      {ed.school && <div className="rc-ats-sheet-sub">{ed.school}</div>}
                    </div>
                  ))}
                </section>
              )}

              {updatedResume.projects?.some(p => p.name) && (
                <section className="rc-ats-sheet-sec">
                  <h4>PROJECTS</h4>
                  {updatedResume.projects.filter(p => p.name).map((p, idx) => (
                    <div key={p.id || idx} className="rc-ats-sheet-item">
                      <div className="rc-ats-sheet-item-top">
                        <strong>{p.name}{p.tech ? ` (${p.tech})` : ''}</strong>
                        {p.link && <span className="rc-ats-sheet-link">{p.link}</span>}
                      </div>
                      {p.desc && <p>{p.desc}</p>}
                    </div>
                  ))}
                </section>
              )}

              {updatedResume.certifications?.some(c => c.name) && (
                <section className="rc-ats-sheet-sec">
                  <h4>CERTIFICATIONS</h4>
                  {updatedResume.certifications.filter(c => c.name).map((c, idx) => (
                    <div key={c.id || idx} className="rc-ats-sheet-item">
                      <strong>{c.name}</strong>
                      {(c.issuer || c.date) && <span className="rc-ats-sheet-sub"> · {[c.issuer, c.date].filter(Boolean).join(' · ')}</span>}
                    </div>
                  ))}
                </section>
              )}

              {updatedResume.languages?.some(l => l.language) && (
                <section className="rc-ats-sheet-sec">
                  <h4>LANGUAGES</h4>
                  <p>{updatedResume.languages.filter(l => l.language).map(l => l.proficiency ? `${l.language} (${l.proficiency})` : l.language).join(' · ')}</p>
                </section>
              )}
            </div>
          </div>
        )}

        <div className="rc-ats-modal-foot">
          {step === 'questions' ? (
            <>
              <div className="rc-ats-foot-info">
                <ShieldCheck size={15} />
                <span>{confirmedSkills.length} missing skill{confirmedSkills.length === 1 ? '' : 's'} selected to add</span>
              </div>
              <div className="rc-ats-foot-actions">
                <button type="button" className="rc-button" onClick={onClose}>Cancel</button>
                <button type="button" className="rc-button rc-primary" onClick={() => setStep('preview')}>
                  <Sparkles size={15} /> Generate ATS-friendly preview
                </button>
              </div>
            </>
          ) : (
            <>
              <button type="button" className="rc-button" onClick={() => setStep('questions')}>
                <ArrowLeft size={15} /> Back to questions
              </button>
              <button
                type="button"
                className="rc-button rc-primary"
                onClick={() => onMoveToStudio(updatedResume, title)}
              >
                <FileText size={15} /> Move to Resume Studio &amp; choose template <ArrowRight size={15} />
              </button>
            </>
          )}
        </div>
      </div>
    </div>
  );
}
