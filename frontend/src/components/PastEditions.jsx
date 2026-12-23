import { useState } from 'react';
import { count, shortDate } from '../lib/text';

const matches = (brief, term) => `${brief.title} ${brief.description} ${brief.why_it_matters}`.toLowerCase().includes(term);

export default function PastEditions({ editions, onPick }) {
  const [search, setSearch] = useState('');
  const [all, setAll] = useState(false);
  const term = search.trim().toLowerCase();

  let rows;
  let note = null;
  if (term) {
    const hits = editions.flatMap((edition) => edition.briefs.filter((brief) => matches(brief, term)).map((brief) => [edition.date, brief.title]));
    rows = hits.slice(0, 30);
    note = hits.length > 30 ? `First 30 of ${hits.length} stories` : count(hits.length, 'story', 'stories');
    if (!hits.length) note = <><strong>No stories mention “{search.trim()}”.</strong> Try a tool name, like Docker or React.</>;
  } else {
    rows = (all ? editions : editions.slice(0, 7)).map((edition) => [edition.date, edition.briefs[0]?.title || 'No stories that day']);
  }

  return (
    <section className="past">
      <h2>Past editions</h2>
      <input type="search" placeholder="Search every story" aria-label="Search every story" value={search} onChange={(event) => setSearch(event.target.value)} />
      <div className="pastlist">
        {note && <p role="status">{note}</p>}
        {rows.map(([date, title], i) => (
          <button className="ed" type="button" key={`${date}-${i}`} onClick={() => onPick(date)}>
            <span>{shortDate(date)}</span><span>{title}</span>
          </button>
        ))}
        {!term && !all && editions.length > 7 && <p><button className="link" type="button" onClick={() => setAll(true)}>Show all {editions.length} editions</button></p>}
      </div>
    </section>
  );
}
