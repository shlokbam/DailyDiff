import { useSeen } from '../lib/motion';

// One real run: data/runs/2026-12-21.json
const FOUND = 53;
const STAGES = [
  { left: 53, cut: 0, name: 'Scout collects', text: 'It gathers new posts, projects and releases from a fixed list of sources, such as GitHub, Hacker News, Dev.to and freeCodeCamp. For this edition it found 53.' },
  { left: 42, cut: 11, name: 'Repeats go first', text: 'Anything DailyDiff has already covered is dropped. 11 went here, without using an AI model.' },
  { left: 10, cut: 32, name: 'Skeptic cuts hardest', text: 'It asks whether a working developer or student would really use this, and keeps at most 10. It cut 32 headlines in 3.7 seconds.' },
  { left: 10, cut: 0, name: 'Researcher and Verifier check the facts', text: 'The Researcher opens each source and reads it. The Verifier compares the claims with what the source says. All 10 passed this time.' },
  { left: 10, cut: 0, name: 'Analyst gives a verdict', text: 'It writes why each story matters, who it’s for, and whether to use it, read it or watch it.' },
  { left: 5, cut: 5, name: 'Editor keeps five', text: 'It picks at most one story per category and writes the version you read.', last: true },
];

function Bars({ left, cut, last }) {
  const [ref, seen] = useSeen();
  const kind = (i) => {
    if (i < left) return last ? 'k' : undefined;
    return i < left + cut ? 'c' : 'x';
  };
  return (
    <div className={`marks${seen ? ' on' : ''}`} ref={ref} aria-hidden="true">
      {Array.from({ length: FOUND }, (_, i) => <i key={i} className={kind(i)} style={{ '--i': last ? i : Math.max(0, i - left) }} />)}
    </div>
  );
}

export default function HowItsMade() {
  return (
    <div className="page">
      <h1>How 53 headlines became 5</h1>
      <p className="intro">This is the real run behind the edition of 21 December 2026. Each bar is one headline. Red bars were cut at that step.</p>
      <div style={{ marginTop: 30 }}>
        {STAGES.map((stage) => (
          <section className="stage" key={stage.name}>
            <div className="n">{stage.left}</div>
            <div>
              <h2>{stage.name}</h2>
              <p>{stage.text}</p>
              <Bars {...stage} />
            </div>
          </section>
        ))}
      </div>
      <section className="gate">
        <h2>One last gate, with no AI in it</h2>
        <p>Plain code checks every story before anything is sent:</p>
        <ul>
          <li>Every version, percentage and count in a story must appear in its source.</li>
          <li>Every link must be one the Scout actually found.</li>
          <li>At least three stories must survive.</li>
        </ul>
        <p>If fewer than three pass, no email goes out. A missed day is better than a wrong email.</p>
      </section>
      <section className="sec">
        <h2>What one edition costs</h2>
        <p>This run used 4 AI calls, down from as many as 22 in the first version. The AI steps took 14 seconds in total. If one model fails, the next takes over: gpt-oss-120b, then Qwen, then gpt-oss-20b, then Mistral.</p>
        <p>If a morning run stops halfway, the next attempt continues from the last finished step.</p>
      </section>
      <section className="sec">
        <h2>Who makes it</h2>
        <p>DailyDiff is built by <a href="https://shlokbam.in">Shlok Bam</a>, an AI engineer in Pune. The <a href="https://github.com/shlokbam/DailyDiff">code</a> is public, and the <a href="#/evaluations">evaluations</a> show how well each agent does its job.</p>
      </section>
    </div>
  );
}
