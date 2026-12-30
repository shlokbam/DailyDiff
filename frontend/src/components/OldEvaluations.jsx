import { useEffect, useState } from 'react';
import { loadEvaluations } from '../lib/api';
import { useSeen } from '../lib/motion';
import { range } from '../lib/stats';
import { plainDate } from '../lib/text';

// "14/16 = 88% (...)" -> [14, 16]
const parts = (text) => (/^(\d+)\/(\d+)/.exec(text || '') || []).slice(1).map(Number);
const inverse = ([failed, total]) => [total - failed, total];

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

// Tests of the pipeline that wrote DailyDiff until 26 December 2026
export default function OldEvaluations() {
  const [data, setData] = useState(null);
  useEffect(() => {
    loadEvaluations().then(setData).catch(() => {});
  }, []);
  if (!data) return null;
  const caught = parts(data.verifier.bad_caught);
  const [low, high] = range(...caught);
  return (
    <details>
      <summary><b>Older tests</b><span>October 2026, of the simpler pipeline we used before.</span></summary>
      <div className="in">
      <p>Until 28 December 2026, a simpler pipeline wrote DailyDiff, with other agents and partly other AI models. We tested it on {plainDate(data.timestamp.slice(0, 10))}. These results say nothing about today’s Checker.</p>
      {tests(data).map(([name, text, score]) => <Test key={name} name={name} text={text} score={score} />)}
      <p>With this few tests, one result can move a score a lot. The Verifier caught {caught[0]} of {caught[1]} bad stories, but its true rate could be anywhere from about {low} to {high}.</p>
      <p>A second AI also rated the writing from 0 to 1. Faithfulness to the source averaged {data.editor.faithfulness_avg}, and usefulness of the “why it matters” lines averaged {data.analyst.usefulness_avg}. Nobody compared these ratings with human ones.</p>
      </div>
    </details>
  );
}
