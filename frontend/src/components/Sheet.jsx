import { plainDate } from '../lib/text';

export const LAST = 7;

const why = (story, did) => story.notes.findLast((note) => note.did === did)?.why;

// What one headline looks like after a step, and the short note below it
function look(story, step) {
  if (step === 0) return ['stay'];
  if (!story) return [step === 1 ? 'cut' : 'gone'];
  const { accepted, picked, published, first, spare } = story;
  if (step === 1) return ['stay', story.source];
  if (!accepted) return step === 2 ? ['cut', why(story, 'Rejected it') || 'Not checked'] : ['gone'];
  if (step === 2) return ['stay', why(story, 'Accepted it')];
  if (step === LAST) return published ? ['done', story.source] : ['gone'];
  if (step === 6) {
    if (published) return ['stay', spare ? 'A spare that passed' : first ? 'Passed the first time' : 'Passed after a rewrite'];
    return picked ? ['cut', why(story, 'Dropped it') || 'Its text could not be proven'] : ['gone'];
  }
  if (!picked) return ['spare', 'Ready as a spare'];
  if (step === 3) return ['stay', why(story, 'Picked it')];
  if (step === 4) return ['stay', 'Written, with a quote for each sentence'];
  return first ? ['stay', 'Every sentence matches its article'] : ['cut', why(story, 'Objected') || 'Not proven'];
}

// The day's headlines as one diff. It repeats what the text and the notebook say, so screen readers skip it
export default function Sheet({ made, step }) {
  const stories = new Map(made.stories.map((story) => [story.url, story]));
  const rows = made.headlines.map((headline) => [headline, ...look(stories.get(headline.url), step)]);
  const cut = rows.filter(([, state]) => state === 'cut' || state === 'gone').length;
  const spare = rows.filter(([, state]) => state === 'spare').length;
  const left = rows.length - cut - spare;
  const longest = Math.max(...made.headlines.map(({ title }) => title.length));
  return (
    <div className={`sheet${rows.length - cut > 8 ? ' tight' : ''}`} aria-hidden="true">
      <header>
        <span>{plainDate(made.date)}</span>
        <b>{step === LAST ? <span className="plus">+{left}</span> : <span>{left} left</span>}{spare > 0 && <span>{spare} spare</span>}{cut > 0 && <span className="minus">−{cut}</span>}</b>
      </header>
      <ol>
        {rows.map(([{ title, url }, state, note], i) => {
          const small = step === 0 || (step === 1 && state === 'cut') || state === 'gone';
          return (
            <li key={url + i} className={`${state} ${small ? 'thin' : 'big'}${step === 1 ? ' one' : ''}`} style={{ flexGrow: step === 0 ? 1 : undefined }}>
              <b>{!small && ({ cut: '−', done: '+' }[state] || '')}</b>
              {small ? <i style={{ width: `${Math.max(8, (title.length / longest) * 92)}%` }} /> : <div><strong>{title}</strong>{note && <span>{note}</span>}</div>}
            </li>
          );
        })}
      </ol>
    </div>
  );
}
