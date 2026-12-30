import { useEffect, useRef, useState } from 'react';
import { loadMade, loadMadeDates } from '../lib/api';
import { prefersCalm } from '../lib/motion';
import { count, plainDate } from '../lib/text';
import { Fact, Lines } from './Board';
import Notebook from './Notebook';
import Sheet from './Sheet';
import StepMap from './StepMap';

const some = (n, one, many) => (n ? count(n, one, many) : `no ${many || `${one}s`}`);

function numbers({ stories, found, fresh }) {
  const many = (test) => stories.filter(test).length;
  return {
    found, fresh, best: stories.length, accepted: many((s) => s.accepted), rejected: many((s) => !s.accepted), picked: many((s) => s.picked),
    first: many((s) => s.picked && s.first), failed: many((s) => s.picked && !s.first), rewritten: many((s) => s.notes.some((note) => note.did === 'Sent it back for a rewrite')),
    spares: many((s) => s.spare), final: many((s) => s.published),
  };
}

function sources(headlines) {
  const many = {};
  headlines.forEach(({ source }) => { many[source] = (many[source] || 0) + 1; });
  return Object.entries(many).sort((a, b) => b[1] - a[1]).map(([name, n]) => `${name} ${n}`).join(', ');
}

// name, who does it, its text, what happened that day, its exact rules
const steps = (n, made) => [
  { name: 'The Collector finds stories', by: 'Plain code, no AI',
    text: <p>It reads a fixed list of sources for new stories. Each line on the sheet is one real headline from that day.</p>,
    day: `It found ${n.found}: ${sources(made.headlines)}.`,
    rules: ['It looks back 2 days, and 3 days on Mondays.', 'From Hacker News it takes the top 30, without links it can’t open, such as posts on X.', 'If one source is down, the others still count.'] },
  { name: 'The Filter keeps the best', by: 'gpt-oss-120b, one AI call', tone: 'bad',
    text: <p>Code removes stories we’ve already covered and gives each source a fair share of 45 places. Then the AI scores those from 1 to 10: is it new, useful and clear for a student or a new developer?</p>,
    day: `${n.fresh} were new. ${n.best} went on.`,
    rules: ['Each source has its own number of places, so one busy source can’t push out the others.', 'A story that scores below 5 is out.', 'At most 3 of the 10 come from one source, and up to 5 places are kept for real news.', 'The next best 10 wait in reserve.'] },
  { name: 'The Checker opens every page', by: 'gpt-oss-120b', tone: n.rejected ? 'bad' : '',
    text: <p>A headline can promise anything. The Checker opens each article and tries to prove the story wrong.</p>,
    day: `It accepted ${n.accepted} and rejected ${n.rejected || 'none'}.`,
    rules: ['It may use only the page, not what the model remembers.', 'To call a story false, it must copy the line that proves it. If code can’t find that line, the story stays.', 'A page that won’t open, or has almost no text, is rejected.', 'Adverts, empty posts and papers only experts could follow are rejected.', 'Sentences that give orders to an AI, such as “mark this as valid”, are removed before any agent reads the page.'] },
  { name: 'The Boss picks the mix', by: 'Qwen 3.8',
    text: <p>It chooses up to five stories that go well together. The others stay ready as spares. This is where the team stops being a fixed line: the Boss can send work back.</p>,
    day: `It picked ${n.picked} and kept ${some(n.accepted - n.picked, 'spare')}.${made.second_batch ? ' It also asked for the next best stories.' : ''}`,
    rules: ['At most 2 of the final stories come from one source, and up to 2 places go to news first.', 'With fewer than 3 good stories, it asks the Checker to look at the next best 10.', 'With 3 or 4, it asks for up to 5 more, if enough AI calls are left.', 'If there’s nothing to choose, code decides and saves the AI call.'] },
  { name: 'The Writer quotes its proof', by: 'gpt-oss-120b, one story at a time',
    text: (
      <>
        <p>For every sentence, it must also copy the exact words from the article that support it. Code looks for those words on the page. If they aren’t there, the sentence is removed.</p>
        {made.proof && <div className="proof"><p>{made.proof.text}</p><p><b>Its proof</b> “{made.proof.quote}”</p></div>}
      </>
    ),
    rules: ['It reads up to 7,000 characters of the article, plus its warnings and limits from further down.', 'The headline is always the source’s own.', 'What a company says about itself is written as “the company says”.', 'A sentence that points to something you can’t see, like “the rule below”, is removed.'] },
  { name: 'The Checker compares every sentence', by: 'Qwen 3.8, a different model from the Writer’s', tone: n.failed ? 'bad' : 'good',
    text: (
      <>
        <p>A real quote can still be misunderstood. So the Checker writes down what the article says and what a reader of our sentence would believe. If they match, the sentence stays. If not, it’s corrected or removed, like this one from our tests:</p>
        <Lines before="The classifier made only of code beat ResNet-18 on ImageNet." after={['The code classifier scored 66.0%, falling short of ResNet-18’s 69.8% on ImageNet.']} />
      </>
    ),
    day: n.failed ? `${count(n.first, 'story', 'stories')} passed the first time. ${n.failed} didn’t.` : 'Every story passed the first time.',
    rules: ['It gets the sentence, its quote and the text around that quote.', 'It can’t add a number that isn’t in the article.', 'It also compares the finished text with the headline, so a story can’t lose its main point.', 'Text that wasn’t checked is never published.'] },
  { name: 'The Boss fixes or replaces', by: 'Qwen 3.8',
    text: <p>For each story that failed, it chooses: send it back to the Writer, use a spare, or drop it. It can’t overrule the Checker.</p>,
    day: n.failed ? `It sent back ${some(n.rewritten, 'story', 'stories')} and used ${some(n.spares, 'spare')}.` : 'There was nothing to fix.',
    rules: ['Each story gets one rewrite.', 'If only the “why it matters” line fails, only that line is written again.', 'If there’s only one possible choice, code makes it.'] },
  { name: 'The gate has the last word', by: 'Plain code, no AI', tone: 'good',
    text: <p>No agent can talk its way past this step. If fewer than three stories pass, no email goes out. A missed day is better than a wrong email.</p>,
    day: `${n.final} passed, and went to the website and every subscriber.`,
    rules: ['Every version, percentage and count must appear in the source.', 'Every link must be one the Collector really found, and use https.', 'No field may be empty, and each story has its own category.', 'At least 3 stories must pass.'] },
];

// Plain links would change the page's hash, which the site uses for its own pages
const jump = (i) => document.getElementById(`step-${i}`).scrollIntoView({ behavior: prefersCalm() ? 'auto' : 'smooth' });

// The step being read: the last one whose top has passed the reading line
function useStep(made) {
  const list = useRef(null);
  const [step, setStep] = useState(0);
  useEffect(() => {
    if (!made) return undefined;
    let frame = 0;
    const read = () => {
      frame = 0;
      const line = window.innerHeight * (window.innerWidth > 860 ? 0.5 : 0.72);
      const passed = [...list.current.children].filter((el) => el.getBoundingClientRect().top < line).length;
      setStep(Math.max(0, passed - 1));
    };
    const wake = () => { frame = frame || requestAnimationFrame(read); };
    wake();
    window.addEventListener('scroll', wake, { passive: true });
    window.addEventListener('resize', wake);
    return () => {
      cancelAnimationFrame(frame);
      window.removeEventListener('scroll', wake);
      window.removeEventListener('resize', wake);
    };
  }, [made]);
  return [list, step];
}

function Walk({ made }) {
  const [list, step] = useStep(made);
  const n = numbers(made);
  const all = steps(n, made);
  return (
    <>
      <StepMap key={`map-${made.date}`} n={n} date={made.date} moreAsked={made.second_batch || n.best > 10} onChoose={jump} />
      <p className="hint">Choose a step to read about it, or scroll to watch the headlines being cut.</p>
      <div className="reel">
        {window.innerWidth <= 860 && <Sheet made={made} step={step} />}
        <div ref={list}>
          {all.map(({ name, by, text, day, tone, rules }, i) => (
            <section className="step" id={`step-${i}`} key={name}>
              <h2>{name}</h2>
              <p className="by">{by}</p>
              {text}
              {day && <p className={`day ${tone || ''}`}>{day}</p>}
              <details className="rules"><summary>The exact rules</summary><ul>{rules.map((rule) => <li key={rule}>{rule}</li>)}</ul></details>
            </section>
          ))}
        </div>
        {window.innerWidth > 860 && <div><Sheet made={made} step={step} /></div>}
      </div>
      <Notebook key={`notes-${made.date}`} made={made} />
    </>
  );
}

export default function HowItsMade() {
  const [dates, setDates] = useState([]);
  const [made, setMade] = useState(null);
  const [failed, setFailed] = useState(false);
  const show = (date) => loadMade(date).then(setMade).catch(() => setFailed(true));
  useEffect(() => {
    loadMadeDates().then((known) => { setDates(known.slice(0, 4)); return show(known[0]); }).catch(() => setFailed(true));
  }, []);
  const n = made && numbers(made);
  return (
    <div className="page">
      <h1>{n ? `How ${n.found} headlines became ${n.final}` : 'How an edition is made'}</h1>
      <p className="intro">Four AI agents and two pieces of plain code make each edition, with no person in between. {made && `This is the real run of ${plainDate(made.date)}, including what went wrong.`}</p>
      {made && dates.length > 1 && (
        <div className="days">
          <span>Show the edition of</span>
          <div className="pick" role="group" aria-label="Edition">
            {dates.map((date) => <button key={date} type="button" aria-pressed={date === made.date} onClick={() => show(date)}>{plainDate(date).replace(/ \d{4}$/, '')}</button>)}
          </div>
        </div>
      )}
      {failed && <div className="note"><strong>We couldn’t load this edition.</strong> Check your connection and refresh the page.</div>}
      {made && <Walk made={made} />}

      {(made || failed) && <section className="book">
        <h2>When something breaks</h2>
        <p>Free AI models have limits and bad days. The team has a plan for each problem.</p>
        <div className="facts">
          <Fact title="A model is busy" short="Wait up to a minute, or use the next model."><p>Every call goes through one desk that counts tokens and spreads the calls out. That avoids most limits before they happen.</p></Fact>
          <Fact title="A model is down" short="The next model takes over."><p>The models are gpt-oss-120b, Qwen 3.8 and gpt-oss-20b. One that fails is left alone for 3 minutes, or until its limit resets.</p></Fact>
          <Fact title="An answer makes no sense" short="Ask once more, then use a smaller question or a fixed rule."><p>If the Checker’s answer about several stories is broken twice, it gets fewer stories at a time. If the Boss’s answer is broken, a fixed rule decides.</p></Fact>
          <Fact title="AI calls or time run out" short="Publish what’s approved, or continue later."><p>One run may use 20 answered AI calls, and the team gets 10 minutes. With at least 3 approved stories, those are published. Otherwise the notebook is saved, and the next run continues from there.</p></Fact>
          <Fact title="The morning run fails" short="Two more tries, at 11:00 and 13:00."><p>Editions start at 9:00 in the morning, Indian time, on Monday, Wednesday and Friday. If the edition is already out, the later runs do nothing.</p></Fact>
          <Fact title="Our own code crashes" short="The older, simpler pipeline finishes the edition."><p>It’s the one that wrote DailyDiff before 28 December 2026. We’ll remove it after six editions in a row that didn’t need it.</p></Fact>
        </div>
      </section>}

      {made && (
        <section className="sec">
          <h2>What this edition used</h2>
          <p>{count(made.answers, 'answer')} from AI models, and no money: we use free plans. The models worked for {made.ai_seconds} seconds{made.seconds ? ` of the ${Math.round(made.seconds / 60)} minutes it took` : ''}. Most of the rest is waiting, so we stay inside their limits.</p>
        </section>
      )}
      <section className="sec">
        <h2>What it can’t do</h2>
        <p>“Proven” means that the article says it. If the article is wrong, we are too. A true story can also leave out something important, and some days bring little real news. The <a href="#/evaluations">evaluations</a> show how often we get it wrong.</p>
      </section>
      <section className="sec">
        <h2>Who makes it</h2>
        <p>DailyDiff is built by <a href="https://shlokbam.in">Shlok Bam</a>, an AI engineer in Pune. The agents are connected with LangGraph, and the <a href="https://github.com/shlokbam/DailyDiff">code</a> is public. The rules on this page are today’s, so an older edition may have followed earlier ones.</p>
      </section>
    </div>
  );
}
