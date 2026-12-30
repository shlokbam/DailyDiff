import { useEffect, useState } from 'react';
import { loadCheckerTest, loadHardTest, loadRuns } from '../lib/api';
import { average, faithfulness, percent, success, tidy } from '../lib/stats';
import CheckerTest from './CheckerTest';
import OldEvaluations from './OldEvaluations';
import { Faithfulness, Speed, Success } from './RunTests';

const SAMPLE = import.meta.env.VITE_SAMPLE === '1'; // made-up numbers for designing the page; never in the published site

const TABS = [
  ['checker', 'Checker', 'Can it spot a wrong sentence?', ({ easy, hard }) => {
    const recall = (test) => percent(average(test.rounds, 'recall'));
    return easy && [[recall(easy), 'recall'], hard ? [recall(hard), 'on hard ones', hard.sample] : [percent(average(easy.rounds, 'precision')), 'precision']];
  }],
  ['faithful', 'Faithfulness', 'Is what we publish true to the article?', ({ runs }) => {
    if (!runs) return null;
    const { trueAfter, out } = faithfulness(runs);
    return [[percent(trueAfter / out), 'of sentences', runs.sample]];
  }],
  ['success', 'Task success', 'Does it finish without help?', ({ runs }) => {
    if (!runs) return null;
    const { good, all } = success(runs);
    return [[`${good} of ${all}`, 'runs', runs.sample]];
  }],
  ['speed', 'Time and cost', 'What does one edition take?', ({ runs }) => runs && [[tidy(average(runs.runs, 'minutes')), 'minutes', runs.sample], [tidy(average(runs.runs, 'calls')), 'AI calls', runs.sample]]],
];

const SOON = {
  faithful: 'We’ll compare every sentence of 10 full runs with its article, before and after the Checker.',
  success: 'We’ll count how many of 10 full runs finish by themselves, and break things on purpose to see if the team recovers.',
  speed: 'We’ll save the time, AI calls and tokens of 10 full runs.',
};

function Checker({ easy, hard }) {
  const [level, setLevel] = useState('easy');
  const data = level === 'hard' && hard ? hard : easy;
  return (
    <>
      {hard && (
        <div className="pick" role="group" aria-label="Which test">
          <button type="button" aria-pressed={data === easy} onClick={() => setLevel('easy')}>Easy test, {easy.sentences.length} sentences</button>
          <button type="button" aria-pressed={data === hard} onClick={() => setLevel('hard')}>Hard test, {hard.sentences.length} sentences</button>
        </div>
      )}
      {data.sample && <Sample />}
      <CheckerTest data={data} hard={data === hard} />
    </>
  );
}

const Sample = () => <p className="sample"><strong>Sample data.</strong> These numbers and sentences are made up to design the page. They aren’t results.</p>;

export default function Evaluations() {
  const [data, setData] = useState({});
  const [failed, setFailed] = useState(false);
  const [tab, setTab] = useState('checker');
  useEffect(() => {
    const add = (key) => (value) => setData((known) => ({ ...known, [key]: value }));
    loadCheckerTest().then(add('easy')).catch(() => setFailed(true));
    // Missing until we have measured them
    const sample = SAMPLE ? import('../lib/sample') : null;
    loadHardTest().catch(() => sample?.then((m) => m.hard)).then(add('hard'));
    loadRuns().catch(() => sample?.then((m) => m.runs)).then(add('runs'));
  }, []);
  const move = (event) => {
    const step = { ArrowRight: 1, ArrowLeft: -1 }[event.key];
    if (!step) return;
    event.preventDefault();
    const next = TABS[(TABS.findIndex(([key]) => key === tab) + step + TABS.length) % TABS.length][0];
    setTab(next);
    document.getElementById(`tab-${next}`).focus();
  };
  const View = { faithful: Faithfulness, success: Success, speed: Speed }[tab];
  return (
    <div className="page">
      <h1>How often are we wrong?</h1>
      <p className="intro">AI agents write DailyDiff, and AI agents make mistakes. So we test them, and show every result here, including the bad ones.</p>
      <div className="tabs" role="tablist" aria-label="Tests">
        {TABS.map(([key, name, question, score]) => {
          const numbers = score(data);
          return (
            <button key={key} type="button" role="tab" id={`tab-${key}`} aria-selected={tab === key} aria-controls="test" tabIndex={tab === key ? 0 : -1} onClick={() => setTab(key)} onKeyDown={move}>
              <strong>{name}</strong>
              <span>{question}</span>
              {numbers ? <span className="now">{numbers.map(([value, unit, sample]) => <span key={unit}><b>{value}</b> {unit}{sample && <mark>sample</mark>}</span>)}</span> : <span className="now">Not measured yet</span>}
            </button>
          );
        })}
      </div>
      <div id="test" role="tabpanel" aria-labelledby={`tab-${tab}`}>
        {tab === 'checker' && data.easy && <Checker {...data} />}
        {tab === 'checker' && failed && <div className="note"><strong>We couldn’t load the results.</strong> Check your connection and refresh the page.</div>}
        {tab !== 'checker' && (data.runs ? <>{data.runs.sample && <Sample />}<View data={data.runs} /></> : <div className="note"><strong>Not measured yet.</strong> {SOON[tab]} The results will appear here, good or bad.</div>)}
      </div>
      <div className="facts old"><OldEvaluations /></div>
    </div>
  );
}
