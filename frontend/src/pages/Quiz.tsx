import { useEffect, useRef, useState } from "react";
import { Link, useParams } from "react-router-dom";
import { useApi } from "../auth";
import type { ApiError } from "../api";
import { Card, ErrorNote, Loading, Pill } from "../components/ui";
import { formatSeconds, parseServerDate, waitText } from "../util";
import type { QuizResult, StartedAttempt } from "../types";

export function QuizPage() {
  const api = useApi();
  const skill = decodeURIComponent(useParams().skill ?? "");
  const [attempt, setAttempt] = useState<StartedAttempt | null>(null);
  const [error, setError] = useState<ApiError | Error | null>(null);
  const [index, setIndex] = useState(0);
  const [answers, setAnswers] = useState<Record<number, number>>({});
  const [now, setNow] = useState(Date.now());
  const [result, setResult] = useState<QuizResult | null>(null);
  const [submitting, setSubmitting] = useState(false);
  const sent = useRef(false);

  useEffect(() => {
    let cancelled = false;
    api.startVerification(skill).then((a) => { if (!cancelled) setAttempt(a); })
      .catch((e) => { if (!cancelled) setError(e); });
    return () => { cancelled = true; };
  }, [api, skill]);

  useEffect(() => {
    if (!attempt || result) return;
    const t = setInterval(() => setNow(Date.now()), 1000);
    return () => clearInterval(t);
  }, [attempt, result]);

  const remaining = attempt ? (parseServerDate(attempt.expires_at).getTime() - now) / 1000 : 0;

  async function submit() {
    if (!attempt || sent.current) return;
    sent.current = true;
    setSubmitting(true);
    try {
      setResult(await api.submitVerification(attempt.attempt_id,
        Object.entries(answers).map(([n, c]) => ({ number: Number(n), choice: c }))));
    } catch (e) { setError(e as Error); sent.current = false; }
    finally { setSubmitting(false); }
  }
  useEffect(() => {
    if (attempt && !result && remaining <= 0) void submit();   // time is up: send what we have
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [remaining <= 0, attempt, result]);

  if (error && !attempt) {
    // The server's message already says how long to wait after a failed attempt.
    return (<><h1>{skill}</h1><ErrorNote message={error.message} /><Link className="button" to="/verify">Back</Link></>);
  }
  if (!attempt) return <Loading label="Preparing your questions..." />;

  if (result) {
    return (
      <>
        <h1>{skill}</h1>
        <Card>
          <p className="center"><Pill tone={result.passed ? "good" : "bad"}>{result.passed ? "Passed" : "Not passed"}</Pill></p>
          <p className="lead center">{result.correct} of {result.total} correct</p>
          {result.passed
            ? <p className="center">You earned the Verified badge for {result.skill}. Your match scores will now count it in full.</p>
            : <p className="center">You need {result.pass_correct} to pass.{result.retry_after_seconds ? ` You can try again in about ${waitText(result.retry_after_seconds)}.` : ""}</p>}
        </Card>
        {result.review.length > 0 && (
          <Card title="Questions to learn from">
            <ul className="list">
              {result.review.map((r) => (
                <li key={r.number}>
                  <strong>Question {r.number}</strong>
                  <p>Your answer: {r.your_answer ?? <em>not answered</em>}</p>
                  <p>Correct answer: <strong>{r.correct_answer}</strong></p>
                  <p className="muted">{r.why}</p>
                </li>
              ))}
            </ul>
          </Card>
        )}
        <Link className="button primary" to="/verify">Back to skills</Link>
      </>
    );
  }

  const q = attempt.questions[index];
  const last = index === attempt.questions.length - 1;
  const unanswered = attempt.questions.filter((x) => answers[x.number] === undefined).length;
  return (
    <>
      <div className="row">
        <h1>{skill}</h1>
        <span className={`timer ${remaining < 60 ? "low" : ""}`} role="timer" aria-label="Time left">{formatSeconds(remaining)}</span>
      </div>
      <ErrorNote message={error?.message ?? null} />
      <p className="muted">Question {index + 1} of {attempt.questions.length}</p>
      <Card>
        <p className="question">{q.text}</p>
        {q.code && <pre className="code" tabIndex={0}><code>{q.code}</code></pre>}
        <div role="radiogroup" aria-label="Answers">
          {q.options.map((o, i) => (
            <label key={i} className={`option ${answers[q.number] === i ? "picked" : ""}`}>
              <input type="radio" name={`q${q.number}`} checked={answers[q.number] === i}
                     onChange={() => setAnswers((a) => ({ ...a, [q.number]: i }))} />
              <span className="letter">{"ABCD"[i]}</span><span>{o}</span>
            </label>
          ))}
        </div>
      </Card>
      <div className="row">
        <button disabled={index === 0} onClick={() => setIndex(index - 1)}>Previous</button>
        {last
          ? <button className="primary" disabled={submitting} onClick={submit}>{submitting ? "Sending..." : "Submit answers"}</button>
          : <button className="primary" onClick={() => setIndex(index + 1)}>Next</button>}
      </div>
      {last && unanswered > 0 && <p className="muted center">{unanswered} unanswered. Unanswered questions count as wrong.</p>}
    </>
  );
}
