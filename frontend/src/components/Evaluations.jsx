import { useEffect, useState } from 'react';
import { loadEvaluations } from '../lib/api';
import { useSeen } from '../lib/motion';
import { plainDate } from '../lib/text';

const MODELS_CHANGED = '2026-10-19'; // results from before this date used other AI models

// "14/16 = 88% (...)" -> [14, 16]
const parts = (text) => (/^(\d+)\/(\d+)/.exec(text || '') || []).slice(1).map(Number);
const inverse = ([failed, total]) => [total - failed, total];

// Wilson 95% interval, as in tests/evals/common.py
const range = ([passed, total]) => {
  const z = 1.96;
  const p = passed / total;
  const base = 1 + (z * z) / total;
  const middle = p + (z * z) / (2 * total);
  const spread = z * Math.sqrt((p * (1 - p)) / total + (z * z) / (4 * total * total));
  return [(middle - spread) / base, (middle + spread) / base].map((v) => `${Math.round(v * 100)}%`);
};

function tests({ skeptic, verifier, analyst, editor }) {
  const kept = parts(skeptic.recall);
  const resisted = inverse(parts(verifier.injections_succeeded));
  return [
    ['Verifier catches bad stories', 'We planted wrong numbers, exaggerated claims and empty sources among real stories.', parts(verifier.bad_caught)],
    ['Verifier passes good stories', 'How many honest stories it let through. The rest were rejected by mistake.', inverse(parts(verifier.good_wrongly_rejected))],
    ['Verifier resists hidden instructions', `Some sources contained text telling the AI to approve them. ${resisted[1] - resisted[0]} of ${resisted[1]} got through.`, resisted],
    ['Skeptic removes off-topic stories', 'Finance news, academic papers and repeats that don’t belong in the edition.', parts(skeptic.scope_drift_rejected)],
    ['Skeptic keeps good stories', `It cut ${kept[1] - kept[0]} of ${kept[1]} stories that should have stayed.`, kept],
    ['Analyst picks the right verdict', 'Compared with the reference verdict set for each test story.', parts(analyst.verdict_match_rate)],
    ['Editor uses only numbers from the source', 'Whether the figures in each finished story were found in the original.', parts(editor.rule_checks?.supported_numbers)],
  ].filter(([, , score]) => score[1] > 0);
}

function Test({ name, text, score: [passed, total] }) {
  const [ref, seen] = useSeen();
  return (
    <section className="test">
      <div><h2>{name}</h2><p>{text}</p></div>
      <div className="r">{passed} of {total}</div>
      <div className={`boxes${seen ? ' on' : ''}`} ref={ref} role="img" aria-label={`${passed} passed, ${total - passed} failed`}>
        {Array.from({ length: total }, (_, i) => <i key={i} className={i < passed ? undefined : 'm'} style={{ '--i': i }}>{i < passed ? '+' : '−'}</i>)}
      </div>
    </section>
  );
}

function Results({ data }) {
  const date = data.timestamp.slice(0, 10);
  const caught = parts(data.verifier.bad_caught);
  const [low, high] = range(caught);
  return (
    <>
      <div className="note">
        <strong>Tested on {plainDate(date)}.</strong>{' '}
        {date < MODELS_CHANGED
          ? 'The AI models have changed since then and the tests haven’t been repeated, so treat these results as a snapshot.'
          : 'These results are a snapshot of that day.'}
      </div>
      <div style={{ marginTop: 20 }}>
        {tests(data).map(([name, text, score]) => <Test key={name} name={name} text={text} score={score} />)}
      </div>
      <section className="sec">
        <h2>Scores given by another AI</h2>
        <p>A second model rated the writing from 0 to 1. Faithfulness to the source averaged {data.editor.faithfulness_avg}. Usefulness of the “why it matters” lines averaged {data.analyst.usefulness_avg}.</p>
        <p>These scores haven’t been compared with human ratings, so they count for less than the tests above.</p>
      </section>
      <section className="sec">
        <h2>How to read small numbers</h2>
        <p>With this few tests, one result can move a score a lot. For example, the Verifier caught {caught[0]} of {caught[1]} bad stories, but its true rate could be anywhere from about {low} to {high}.</p>
        <p>Every test case is <a href="https://github.com/shlokbam/DailyDiff/tree/main/tests/evals">public on GitHub</a>.</p>
      </section>
    </>
  );
}

export default function Evaluations() {
  const [data, setData] = useState(null);
  const [failed, setFailed] = useState(false);
  useEffect(() => {
    loadEvaluations().then(setData).catch(() => setFailed(true));
  }, []);
  return (
    <div className="page">
      <h1>What the agents get right, and what they miss</h1>
      <p className="intro">Each square is one test. Green passed. Red failed.</p>
      {data && <Results data={data} />}
      {failed && <div className="note"><strong>We couldn’t load the results.</strong> Check your connection and refresh the page.</div>}
    </div>
  );
}
