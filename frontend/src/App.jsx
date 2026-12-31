import { useEffect, useRef, useState } from "react";

const EMPTY_FORM = {
  issue_url: "",
  repository_url: "",
  title: "",
  report: "",
  steps_to_reproduce: "",
  expected_behavior: "",
  actual_behavior: "",
  version: "",
  environment: "",
};

const EXAMPLE = {
  ...EMPTY_FORM,
  repository_url: "https://github.com/fastapi/fastapi",
  title: "Background task exception is not visible after TestClient request",
  report:
    "A background task raises an exception after the response returns. The TestClient request still appears successful and I cannot find the error in the test output.",
  steps_to_reproduce:
    "1. Register a background task that raises an exception.\n2. Call the endpoint using TestClient.\n3. Inspect the response and test output.",
  expected_behavior: "The exception should be observable to the test or documented as expected behavior.",
  actual_behavior: "The request appears successful and the exception is not visible in the test output.",
  version: "FastAPI current release",
  environment: "Python 3.12, pytest, Starlette TestClient",
};

const STATUS_LABELS = {
  possible_duplicate: "Possible duplicate",
  related_reports: "Related reports",
  needs_reproduction: "Needs reproduction details",
  potentially_actionable: "Ready for a reproduction attempt",
  insufficient_information: "More information needed",
};

function GitHubMark() {
  return (
    <svg viewBox="0 0 24 24" aria-hidden="true">
      <path d="M12 0C5.37 0 0 5.37 0 12c0 5.3 3.44 9.8 8.2 11.39.6.11.82-.26.82-.58v-2.04c-3.34.73-4.04-1.61-4.04-1.61-.55-1.39-1.33-1.76-1.33-1.76-1.09-.75.08-.73.08-.73 1.21.08 1.84 1.24 1.84 1.24 1.07 1.83 2.81 1.3 3.5.99.11-.78.42-1.31.76-1.61-2.67-.3-5.47-1.33-5.47-5.93 0-1.31.47-2.38 1.24-3.22-.12-.3-.54-1.52.12-3.18 0 0 1.01-.32 3.3 1.23.96-.27 1.98-.4 3-.4s2.05.13 3 .4c2.29-1.55 3.3-1.23 3.3-1.23.66 1.66.24 2.88.12 3.18.77.84 1.23 1.91 1.23 3.22 0 4.61-2.81 5.62-5.48 5.92.43.37.82 1.1.82 2.22v3.29c0 .32.22.69.83.57C20.56 21.8 24 17.3 24 12 24 5.37 18.63 0 12 0z" />
    </svg>
  );
}

function Field({ label, name, value, onChange, placeholder, multiline = false, rows = 3, required = false, maxLength }) {
  const common = {
    id: name,
    name,
    value,
    onChange,
    placeholder,
    required,
    maxLength,
    autoComplete: "off",
  };
  return (
    <label className="field" htmlFor={name}>
      <span>{label}</span>
      {multiline ? <textarea {...common} rows={rows} /> : <input {...common} type={name.endsWith("url") ? "url" : "text"} />}
    </label>
  );
}

function Section({ title, children, className = "" }) {
  return (
    <section className={`result-section ${className}`}>
      <h3>{title}</h3>
      {children}
    </section>
  );
}

function safeLink(value) {
  try {
    const url = new URL(value);
    return url.protocol === "https:" ? url.href : null;
  } catch {
    return null;
  }
}

function EvidenceCard({ item, source }) {
  if (typeof item === "string") return <p className="evidence-line">{item}</p>;
  if (!item || typeof item !== "object") return null;
  const link = safeLink(item.url);
  return (
    <article className="source-card">
      <div className="source-meta">{item.source || source || "Retrieved source"}</div>
      {link ? (
        <a href={link} target="_blank" rel="noreferrer">{item.title || link}<span aria-hidden="true"> ↗</span></a>
      ) : <strong>{item.title || "Evidence"}</strong>}
      {item.snippet && <p>{item.snippet}</p>}
    </article>
  );
}

function Review({ result }) {
  const parts = result.report_parts || {};
  const groups = result.evidence_groups || {};
  const history = [
    ...(result.candidates || []).map((candidate) => ({
      title: candidate.title,
      url: candidate.url,
      snippet: candidate.rationale || candidate.snippet,
      source: `GitHub issue · ${candidate.relationship.replaceAll("_", " ")}`,
    })),
    ...(Array.isArray(groups.retrieved) ? groups.retrieved : []),
  ];
  const fields = [
    ["Observed", parts.observed_behavior],
    ["Expected", parts.expected_behavior],
    ["Reproduction", parts.steps_to_reproduce],
  ];

  return (
    <div className="review-result">
      <div className="review-heading">
        <div>
          <span className={`status-badge status-${result.status}`}>{STATUS_LABELS[result.status] || result.status.replaceAll("_", " ")}</span>
          <h2>{result.summary}</h2>
        </div>
        <span className="confidence">{result.confidence} confidence</span>
      </div>

      <Section title="Report check">
        <div className="report-parts">
          {fields.map(([label, value]) => (
            <div className="report-part" key={label}>
              <span>{label}</span>
              <p>{value || "Not found in the report"}</p>
            </div>
          ))}
        </div>
      </Section>

      {!!result.missing_information?.length && (
        <Section title="Details to ask for">
          <ul className="plain-list">
            {result.missing_information.map((gap, index) => (
              <li key={`${gap.field}-${index}`}>
                <strong>{gap.field.replaceAll("_", " ")}</strong>
                <span>{gap.question || gap.explanation}</span>
              </li>
            ))}
          </ul>
        </Section>
      )}

      <Section title="Related history and context">
        {history.length ? (
          <div className="source-list">{history.map((item, index) => <EvidenceCard key={`${item.url || item.title}-${index}`} item={item} />)}</div>
        ) : <p className="quiet">No related source surfaced. That does not rule out an earlier report.</p>}
      </Section>

      {result.suggested_next_steps?.length > 0 && (
        <Section title="Next steps">
          <ul className="plain-list">
            {result.suggested_next_steps.map((step, index) => <li key={index}>{step}</li>)}
          </ul>
        </Section>
      )}

      {groups.inferred?.length > 0 && (
        <details className="inference-details">
          <summary>Inferred notes</summary>
          <div className="source-list">{groups.inferred.map((item, index) => <EvidenceCard key={index} item={item} source="Inference" />)}</div>
        </details>
      )}

      {!!result.limitations?.length && (
        <details className="inference-details">
          <summary>Limits and cautions</summary>
          <ul className="plain-list">{result.limitations.map((item, index) => <li key={index}>{item}</li>)}</ul>
        </details>
      )}
      <p className="review-source">Analysis: {result.analysis_source}</p>
    </div>
  );
}

function Onboarding({ onComplete }) {
  const dialogRef = useRef(null);
  const startRef = useRef(null);

  useEffect(() => {
    const dialog = dialogRef.current;
    if (!dialog) return undefined;
    dialog.showModal();
    startRef.current?.focus();
    return () => {
      if (dialog.open) dialog.close();
    };
  }, []);

  function dismiss(event) {
    event?.preventDefault();
    onComplete();
  }

  return (
    <dialog
      className="onboarding-dialog"
      ref={dialogRef}
      aria-labelledby="onboarding-title"
      aria-describedby="onboarding-description"
      onCancel={dismiss}
    >
      <div className="onboarding-content">
        <button className="onboarding-close" type="button" onClick={dismiss} aria-label="Close welcome guide">×</button>
        <p className="onboarding-eyebrow">A quick start</p>
        <h2 id="onboarding-title">Welcome to IssueLens</h2>
        <p id="onboarding-description" className="onboarding-description">Review a bug report in three steps.</p>
        <ol className="onboarding-steps">
          <li><span className="step-number">01</span><div><strong>Add an issue</strong><p>Paste a public GitHub URL or enter the report.</p></div></li>
          <li><span className="step-number step-mint">02</span><div><strong>Check the evidence</strong><p>See missing details and related project history.</p></div></li>
          <li><span className="step-number step-peach">03</span><div><strong>Review before acting</strong><p>Matches are leads. GitHub stays read-only.</p></div></li>
        </ol>
        <button className="submit-button onboarding-start" type="button" ref={startRef} onClick={dismiss}>Start reviewing</button>
      </div>
    </dialog>
  );
}

export default function App() {
  const [form, setForm] = useState(EMPTY_FORM);
  const [result, setResult] = useState(null);
  const [error, setError] = useState("");
  const [busy, setBusy] = useState(false);
  const [showOnboarding, setShowOnboarding] = useState(() => {
    try {
      return window.localStorage.getItem("issuelens-onboarding-complete") !== "true";
    } catch {
      return true;
    }
  });

  function completeOnboarding() {
    try {
      window.localStorage.setItem("issuelens-onboarding-complete", "true");
    } catch {
      // The guide still closes when browser storage is unavailable.
    }
    setShowOnboarding(false);
  }

  function update(event) {
    setForm((current) => ({ ...current, [event.target.name]: event.target.value }));
  }

  async function submit(event) {
    event.preventDefault();
    setBusy(true);
    setError("");
    setResult(null);
    try {
      const payload = {
        ...form,
        issue_url: form.issue_url.trim() || null,
        repository_url: form.repository_url.trim() || null,
      };
      const response = await fetch("/api/triage", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify(payload),
      });
      const data = await response.json().catch(() => ({}));
      if (!response.ok) throw new Error(data.detail || "The review could not be completed.");
      setResult(data);
    } catch (requestError) {
      setError(requestError.message || "Could not reach the IssueLens API.");
    } finally {
      setBusy(false);
    }
  }

  function loadExample() {
    setForm(EXAMPLE);
    setResult(null);
    setError("");
  }

  return (
    <div className="page-shell">
      <header className="topbar">
        <a className="brand" href="/" aria-label="IssueLens home">
          <img src="/IssueLens.png" alt="" />
          <span>IssueLens</span>
        </a>
        <a className="github-link" href="https://github.com/oblivionium/issue-lens" target="_blank" rel="noreferrer" aria-label="IssueLens source code on GitHub" title="Source on GitHub">
          <GitHubMark />
        </a>
      </header>

      <main>
        <section className="intro">
          <p className="eyebrow">Issue investigation</p>
          <h1>Make bug reports<br className="desktop-break" /> easier to investigate.</h1>
          <p>Check reproduction details and compare relevant project history.</p>
        </section>

        <div className="workspace">
          <section className="panel intake-panel">
            <div className="panel-title">
              <div><span className="step-number">01</span><h2>Issue details</h2></div>
              <button className="text-button" type="button" onClick={loadExample}>Load example</button>
            </div>
            <form onSubmit={submit} aria-busy={busy}>
              <Field label="Public issue URL · optional" name="issue_url" value={form.issue_url} onChange={update} placeholder="https://github.com/org/project/issues/123" />
              <p className="field-hint">IssueLens reads the title and body. Comments are not fetched.</p>
              <div className="manual-fields">
                <Field label="Repository URL" name="repository_url" value={form.repository_url} onChange={update} placeholder="https://github.com/org/project" required={!form.issue_url} />
                <Field label="Issue title" name="title" value={form.title} onChange={update} placeholder="What happened?" required={!form.issue_url} maxLength={200} />
                <Field label="Report details" name="report" value={form.report} onChange={update} placeholder="Describe what you observed, what you expected, and what you tried." multiline rows={5} required={!form.issue_url} maxLength={8000} />
              </div>
              <details className="extra-fields">
                <summary>Reproduction details</summary>
                <div className="field-grid">
                  <Field label="Project version" name="version" value={form.version} onChange={update} placeholder="e.g. 2.4.1" maxLength={200} />
                  <Field label="Environment" name="environment" value={form.environment} onChange={update} placeholder="OS, runtime, dependencies" maxLength={1000} />
                  <Field label="Steps to reproduce" name="steps_to_reproduce" value={form.steps_to_reproduce} onChange={update} placeholder="List each action in order." multiline rows={3} maxLength={4000} />
                  <Field label="Expected behavior" name="expected_behavior" value={form.expected_behavior} onChange={update} placeholder="What did you expect?" multiline rows={3} maxLength={2000} />
                  <Field label="Actual behavior" name="actual_behavior" value={form.actual_behavior} onChange={update} placeholder="What happened instead?" multiline rows={3} maxLength={2000} />
                </div>
              </details>
              <p className="safety-note">Public issues only · GitHub is read-only · submitted code is never run.</p>
              <button className="submit-button" type="submit" disabled={busy}>
                {busy ? <><span className="spinner" aria-hidden="true" /> Reviewing report…</> : "Review issue"}
              </button>
            </form>
          </section>

          <section className="panel review-panel" aria-live="polite" aria-busy={busy}>
            <div className="panel-title"><div><span className="step-number step-mint">02</span><h2>Evidence review</h2></div></div>
            {busy ? (
              <div className="empty-state"><span className="loading-orbit" aria-hidden="true" /><p>Checking the report and looking for relevant history.</p></div>
            ) : error ? (
              <div className="error-state"><strong>Review failed</strong><p>{error}</p></div>
            ) : result ? (
              <Review result={result} />
            ) : (
              <div className="empty-state"><div className="empty-mark" aria-hidden="true">↗</div><p>Your review will appear here with report gaps, related history, and practical next steps.</p></div>
            )}
          </section>
        </div>
      </main>

      {showOnboarding && <Onboarding onComplete={completeOnboarding} />}
    </div>
  );
}
