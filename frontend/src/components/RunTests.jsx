import { useState } from 'react';
import { average, faithfulness, percent, range, success, tidy } from '../lib/stats';
import { plainDate, webUrl } from '../lib/text';
import Board, { Fact, Lines } from './Board';

// All three views read the same full runs: runs[], sentences[] and breaks[] in eval_runs.json
const runName = (run) => `${run.kind === 'edition' ? 'Edition' : 'Rehearsal'} of ${plainDate(run.date)}`;

const OUTCOMES = [
  ['fixed', 'Caught by the Checker', 'The Writer got it wrong. The Checker fixed or removed it.', 'Wrong, and caught', (s) => !s.before && s.after !== false],
  ['missed', 'Published wrong', 'The Checker missed it, or made it wrong.', 'Published, but wrong', (s) => s.after === false],
  ['lost', 'Removed for no reason', 'It was true, but the Checker took it out.', 'True, but removed', (s) => s.before && s.after === null],
  ['kept', 'True from the start', 'The Writer got it right and the Checker left it true.', 'Published, and true', (s) => s.before && s.after],
];

export function Faithfulness({ data }) {
  const { all, trueBefore, out, trueAfter } = faithfulness(data);
  const [low, high] = range(trueAfter, out);
  const groups = OUTCOMES.map(([key, name, text, title, test]) => ({
    name, text, rows: data.sentences.filter(test).map((s) => ({ ...s, title, good: key === 'kept' || key === 'fixed', label: `${title}: ${s.draft}` })),
  })).filter((group) => group.rows.length).map((group) => ({ ...group, count: group.rows.length }));
  return (
    <>
      <div className="change">
        {[['−', 'Writer’s draft', trueBefore, all, 'out'], ['+', 'After the Checker', trueAfter, out, 'in']].map(([sign, name, good, total, kind]) => (
          <div className={kind} key={name}>
            <i aria-hidden="true">{sign}</i>
            <div><strong>{name}</strong><span>{good} of {total} sentences are true to the article</span></div>
            <b>{percent(good / total)}</b>
            <u aria-hidden="true"><s style={{ width: percent(good / total) }} /></u>
          </div>
        ))}
      </div>
      <p className="hint">Every square is one sentence from {data.runs.length} full runs. Choose one to see the draft, the published text and the article.</p>
      <Board groups={groups} view={(s) => (
        <>
          <h3>{s.title}</h3>
          <Lines before={s.draft} after={s.published && s.published !== s.draft ? [s.published] : []} same={s.published === s.draft} />
          <dl>
            <dt>Article says</dt><dd>“{s.quote}”</dd>
            <dt>Source</dt><dd><a href={webUrl(s.url)}>{s.story}</a>, {s.source}</dd>
            {s.why && <><dt>Why</dt><dd>{s.why}</dd></>}
          </dl>
        </>
      )} />
      <div className="facts">
        <Fact title="How we count" short="True sentences ÷ all sentences, before and after the Checker.">
          <ul>
            <li>A sentence is true when a reader would believe only what the article says.</li>
            <li>The draft is the Writer’s text after code has removed sentences without a real quote.</li>
            <li>A removed sentence no longer counts, because nobody reads it.</li>
            <li>We count every sentence of every finished story in these runs. We don’t choose the good ones.</li>
          </ul>
        </Fact>
        <Fact title="Who judges the sentences" short="An AI assistant that isn’t part of the team. It isn’t a human judge.">
          <p>Claude compares each sentence with its article. The models that write and check our stories never judge their own work. Claude also helped build DailyDiff, so it isn’t fully independent.</p>
        </Fact>
        <Fact title="What this can’t tell you" short={`The true score could be from about ${low} to ${high}.`}>
          <ul>
            <li><strong>True to the article isn’t the same as true.</strong> If the article is wrong, our story is wrong too.</li>
            <li><strong>It doesn’t measure what’s missing.</strong> A story can be faithful and still leave out something important.</li>
          </ul>
        </Fact>
      </div>
    </>
  );
}

export function Success({ data }) {
  const { good, all } = success(data);
  const held = data.breaks.filter((item) => item.ok).length;
  const five = data.runs.filter((run) => run.stories === 5).length;
  const groups = [
    { name: 'Full runs', text: 'It finished 3 or more stories by itself.', rows: data.runs.map((run) => ({ ...run, id: `run-${run.id}`, good: run.ok, name: runName(run) })) },
    { name: 'Things we broke on purpose', text: 'The team still finished, or stopped safely.', rows: data.breaks.map((item) => ({ ...item, id: `break-${item.id}`, good: item.ok })) },
  ].map((group) => ({ ...group, rows: group.rows.map((row) => ({ ...row, label: `${row.good ? 'Passed' : 'Failed'}: ${row.name}` })) }));
  return (
    <>
      <div className="scores">
        <div><b>{percent(good / all)}</b><strong>Task success</strong><span>{good} of {all} runs finished 3 or more stories without help.</span></div>
        <div><b>{held} of {data.breaks.length}</b><strong>Recovered</strong><span>Times it coped with something we broke on purpose.</span></div>
        <div><b>{five}</b><strong>Full editions</strong><span>Runs that reached all 5 stories.</span></div>
      </div>
      <p className="hint">Choose any square to see what happened.</p>
      <Board groups={groups} view={(row) => (
        <>
          <h3>{row.name}</h3>
          <ol className="steps">{row.steps.map((step) => <li key={step}>{step}</li>)}</ol>
          {row.stories !== undefined && <dl><dt>Stories</dt><dd>{row.stories} finished</dd><dt>Time</dt><dd>{tidy(row.minutes)} minutes</dd><dt>AI calls</dt><dd>{row.calls}</dd></dl>}
        </>
      )} />
      <div className="facts">
        <Fact title="What counts as success" short="At least 3 stories pass every check, with no help from us or the old pipeline.">
          <ul>
            <li>Every run counts, also the bad ones.</li>
            <li>If a run pauses and the next one finishes it alone, that is a success.</li>
            <li>If the old pipeline has to finish the edition, that is a failure.</li>
            <li>The agents stay the same for all {all} runs. If we change them, we start counting again.</li>
          </ul>
        </Fact>
        <Fact title="How we break things" short="We replace one part with a broken one and watch what the team does.">
          <p>These tests use prepared answers instead of real AI models, so they show how the code recovers, not how well the models write.</p>
        </Fact>
        <Fact title="What this can’t tell you" short={`${all} runs are few: the true rate could be from about ${range(good, all).join(' to ')}.`}>
          <p>A finished edition isn’t always an interesting one. This number says that the system did its job, not that the news was exciting.</p>
        </Fact>
      </div>
    </>
  );
}

const MEASURES = [
  ['minutes', 'Minutes', (run) => run.minutes, (v) => `${tidy(v)} min`],
  ['calls', 'AI calls', (run) => run.calls, (v) => tidy(v)],
  ['tokens', 'Tokens', (run) => run.read + run.written, (v) => `${tidy(v / 1000)}k`],
];

export function Speed({ data }) {
  const [measure, setMeasure] = useState('minutes');
  const [chosen, setChosen] = useState(0);
  const [, , value, show] = MEASURES.find(([key]) => key === measure);
  const limit = data.limits[measure];
  const most = Math.max(limit || 0, ...data.runs.map(value)) * 1.04;
  const run = data.runs[chosen];
  return (
    <>
      <div className="scores">
        <div><b>{tidy(average(data.runs, 'minutes'))} min</b><strong>Time for one edition</strong><span>On average, from the first source to the last check.</span></div>
        <div><b>{tidy(average(data.runs, 'calls'))}</b><strong>AI calls</strong><span>On average. The limit is {data.limits.calls}.</span></div>
        <div><b>₹0</b><strong>What we pay</strong><span>We use free plans. On a paid plan, one edition would cost about ${average(data.runs, 'dollars').toFixed(2)}.</span></div>
      </div>
      <div className="pick" role="group" aria-label="What to show">
        {MEASURES.map(([key, name]) => <button key={key} type="button" aria-pressed={key === measure} onClick={() => setMeasure(key)}>{name}</button>)}
      </div>
      <div className="speed">
        <div className="bars">
          {data.runs.map((row, i) => (
            <button key={row.id} type="button" aria-pressed={i === chosen} onClick={() => setChosen(i)}>
              <span>{plainDate(row.date).replace(/ \d{4}$/, '')}</span>
              <span className="track"><i style={{ width: `${(value(row) / most) * 100}%` }} />{limit && <em style={{ left: `${(limit / most) * 100}%` }} />}</span>
              <b>{show(value(row))}</b>
            </button>
          ))}
          <p>{limit ? `The line is the limit: ${show(limit)}.` : 'Tokens are pieces of words the models read and write.'}</p>
        </div>
        <div className="view" aria-live="polite">
          <h3>{runName(run)}</h3>
          <table>
            <thead><tr><th scope="col">Who</th><th scope="col">Seconds</th><th scope="col">AI calls</th></tr></thead>
            <tbody>{run.agents.map(([name, seconds, calls]) => <tr key={name}><th scope="row">{name}</th><td>{seconds}</td><td>{calls || 'None'}</td></tr>)}</tbody>
          </table>
        </div>
      </div>
      <div className="facts">
        <Fact title="Why it takes minutes" short="Most of the time is waiting, not thinking.">
          <p>Our free plan allows about 8,000 tokens a minute for each model. When the next question would go over that, the team waits. The table counts this waiting on its own line.</p>
        </Fact>
        <Fact title="How we count the cost" short="Tokens used, times the provider’s public prices.">
          <p>We pay nothing today. The paid price is what the same tokens would cost at our provider’s listed prices, without hosting or email.</p>
        </Fact>
      </div>
    </>
  );
}
