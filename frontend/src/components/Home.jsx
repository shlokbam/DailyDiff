import { useEffect, useState } from 'react';
import { loadCuts } from '../lib/api';
import { prefersCalm } from '../lib/motion';
import Edition from './Edition';
import PastEditions from './PastEditions';
import SubscribeForm from './SubscribeForm';

function Loading() {
  return (
    <>
      <div className="head"><h1>Getting the latest edition</h1></div>
      <div className="diff" aria-hidden="true">
        {[62, 48, 70, 41, 55, 66, 38, 58, 49, 64].map((width) => <div className="ghost" key={width}><i style={{ width: `${width}%` }} /></div>)}
      </div>
    </>
  );
}

function Unavailable({ onRetry }) {
  return (
    <>
      <div className="head"><h1>Edition unavailable</h1></div>
      <div className="diff blank">
        <h2>We couldn’t load this edition</h2>
        <p>Check your connection and try again. If it keeps happening, the server may be starting up, which takes up to a minute.</p>
        <button className="btn" type="button" onClick={onRetry}>Try again</button>
      </div>
    </>
  );
}

export default function Home({ editions, failed, onRetry, leaving, onSwitch }) {
  const [picked, setPicked] = useState(null);
  const [cuts, setCuts] = useState({}); // date -> every headline found (null: not saved)
  const [played, setPlayed] = useState(false);
  const edition = editions.find((item) => item.date === picked) || editions[0];
  const date = edition?.date;

  useEffect(() => {
    if (!date || cuts[date] !== undefined) return undefined;
    let current = true;
    loadCuts(date).then((rows) => current && setCuts((known) => ({ ...known, [date]: rows })));
    return () => { current = false; };
  }, [date, cuts]);

  const pick = (next) => {
    setPlayed(true); // the cut plays by itself only for the edition the visitor arrived on
    setPicked(next);
    window.scrollTo({ top: 0, behavior: prefersCalm() ? 'auto' : 'smooth' });
  };

  let main = <Loading />;
  if (failed && !edition) main = <Unavailable onRetry={onRetry} />;
  else if (edition && cuts[date] !== undefined) main = <Edition key={date} edition={edition} cuts={cuts[date]} play={!played} />;

  return (
    <div className="cols">
      {main}
      {editions.length > 0 && <PastEditions editions={editions} onPick={pick} />}
      <aside id="subscribe">
        <SubscribeForm key={leaving} leaving={leaving} onSwitch={onSwitch} />
        <div className="key">
          <p><b>Use it</b> means it’s worth trying in your work now.</p>
          <p><b>Read it</b> means the idea is worth your time.</p>
          <p><b>Watch it</b> means it’s early, so check back later.</p>
        </div>
      </aside>
    </div>
  );
}
