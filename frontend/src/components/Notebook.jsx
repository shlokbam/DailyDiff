import { useState } from 'react';
import { remarkFor } from '../lib/remarks';
import { count, plainDate, webUrl } from '../lib/text';
import { Lines } from './Board';

// What each note means, in plain words. The second value colours it
const MEANING = {
  'Accepted it': ['Opened the article. It says what the headline promises.', 'good'],
  'Kept it': ['The Checker wanted to reject it, but showed no proof. So the code kept it.', 'good'],
  'Rejected it': ['Opened the article and turned the story down.', 'bad'],
  'Picked it': ['Chose it for this edition.', 'good'],
  'Wrote it': ['Wrote the story. Each sentence needs a quote from the article.'],
  'Rewrote it': ['Wrote the story again.'],
  'Rewrote why it matters': ['Wrote only the “why it matters” line again.'],
  'Corrected it': ['Compared each sentence with the article, and changed what didn’t match closely enough.'],
  Objected: ['Stopped the story, because something couldn’t be proven.', 'bad'],
  'Approved it': ['Approved it. Every sentence has its proof.', 'good'],
  'Sent it back for a rewrite': ['Gave it back to the Writer for a second try.', 'back bad'],
  'Dropped it': ['Took it out of the edition.', 'bad'],
  'Used it as a spare': ['Brought it in, to replace a story that failed.', 'good'],
};

function ending({ accepted, published, spare, notes }) {
  const did = (...any) => notes.some((note) => any.includes(note.did));
  const again = did('Rewrote it', 'Rewrote why it matters');
  if (published) return ['yes', spare ? 'Published, as a spare' : again ? 'Published, after a rewrite' : 'Published'];
  if (!accepted) return ['no', did('Rejected it') ? 'Rejected by the Checker' : 'Not checked'];
  if (did('Dropped it')) return ['no', again ? 'Rewritten, then dropped' : 'Written, then dropped'];
  return ['idle', 'Good, but not needed'];
}

function Changes({ rows }) {
  const show = ([before, after]) => <Lines key={before} before={before} after={after ? [after] : []} />;
  return (
    <>
      {show(rows[0])}
      {rows.length > 1 && <details><summary>Show {count(rows.length - 1, 'more change')}</summary>{rows.slice(1).map(show)}</details>}
    </>
  );
}

function Page({ story, made }) {
  const [state] = ending(story);
  const remark = remarkFor(made.date, story.url);
  return (
    <article className="sheetpage" aria-live="polite">
      <header>
        <h3>{story.title}</h3>
        <p>Found on {story.source}. <a href={webUrl(story.url)}>Read the article</a></p>
      </header>
      <ol className="trail">
        <li className="good"><b>Filter</b><div><p>Chose it from {made.found} headlines{story.score ? `, with a score of ${story.score} out of 10` : ''}.</p></div></li>
        {story.notes.map(({ who, did, why, changes }, i) => {
          const [text, tone] = MEANING[did] || [did];
          return (
            <li key={i} className={tone}>
              <b>{who}</b>
              <div>
                <p>{text}</p>
                {did !== 'Corrected it' && changes.length > 0 && <p className="said">{who === 'Writer' ? 'The code removed this, because its quote isn’t in the article:' : 'Removed, because the article doesn’t say it:'}</p>}
                {changes.length > 0 && <Changes rows={changes} />}
                {why && <p className="said">{did === 'Objected' ? why : `Its note: “${why}”`}</p>}
              </div>
            </li>
          );
        })}
        {state === 'idle' && <li><b>Boss</b><div><p>Kept it as a spare, but didn’t need it.</p></div></li>}
        {state === 'yes' && <li className="good"><b>Gate</b><div><p>Found nothing wrong, so the story was published.</p></div></li>}
      </ol>
      {remark && <p className="note"><strong>What we learned.</strong> {remark}</p>}
      {story.text.length > 0 && (
        <section className="final">
          <h4>What readers got</h4>
          <p>Choose a sentence to see its proof.</p>
          {story.text.map(({ text, quote }) => <details key={text}><summary>{text}</summary><p>The article says: “{quote}”</p></details>)}
        </section>
      )}
    </article>
  );
}

const SIGN = { yes: '+', no: '−', idle: '=' };

export default function Notebook({ made }) {
  const rank = { yes: 0, no: 1, idle: 2 };
  const stories = [...made.stories].sort((a, b) => rank[ending(a)[0]] - rank[ending(b)[0]] || b.notes.length - a.notes.length);
  const [chosen, setChosen] = useState(stories[0].url);
  return (
    <section className="book">
      <h2>Follow one story</h2>
      <p>The agents never talk to each other. They pass one notebook around: each agent reads the notes about a story, does its job and adds its own. Choose one of the {stories.length} stories the Filter kept on {plainDate(made.date)}, and read its notes from top to bottom.</p>
      <ul className="notebook" style={{ gridTemplateRows: `repeat(${stories.length}, auto) 1fr` }}>
        {stories.map((story) => {
          const [state, end] = ending(story);
          return (
            <li key={story.url} className={state}>
              <button type="button" aria-pressed={story.url === chosen} onClick={() => setChosen(story.url)}>
                <b aria-hidden="true">{SIGN[state]}</b><span><strong>{story.title}</strong><span>{end}</span></span>
              </button>
              {story.url === chosen && <Page story={story} made={made} />}
            </li>
          );
        })}
      </ul>
    </section>
  );
}
