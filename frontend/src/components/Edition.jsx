import { useEffect, useState } from 'react';
import { prefersCalm } from '../lib/motion';
import { VERDICTS, count, inline, longDate, siteName, splitLead, webUrl } from '../lib/text';

const START = 700; // ms before the first headline is cut
const STEP = 26; // ms between headlines
const FIRST_SAVED = '2026-10-28'; // the first edition whose cut headlines were saved

function Story({ brief, open }) {
  const [lead, rest] = splitLead(brief.description);
  const site = siteName(brief.source_url);
  return (
    <article className="row keep">
      <span className="g" aria-hidden="true">+</span>
      <div className="b">
        <h2><a href={webUrl(brief.source_url)} target="_blank" rel="noreferrer">{brief.title}</a></h2>
        <div className={`shut body${open ? ' open' : ''}`}>
          <div>
            {lead && <p className="lead">{lead}</p>}
            <p className="rest">{inline(rest)}</p>
            <p className="why"><strong>Why it matters.</strong> {inline(brief.why_it_matters)}</p>
            <p className="meta">{brief.category}{site && ` from ${site}`}. For {String(brief.who_cares || 'developers').replace(/\.$/, '')}.</p>
          </div>
        </div>
      </div>
      <span className="verdict">{VERDICTS[brief.verdict] || brief.verdict}</span>
    </article>
  );
}

function CutGroup({ rows, cutting }) {
  const [shown, setShown] = useState(false);
  return (
    <section className="hunk">
      {!cutting && (
        <button className="fold" type="button" aria-expanded={shown} onClick={() => setShown(!shown)}>
          <span className="g" aria-hidden="true">−</span>
          <span>{count(rows.length, 'headline')} cut here</span>
          <u>{shown ? 'Hide' : 'Show'}</u>
        </button>
      )}
      <div className={`shut rows${cutting || shown ? ' open' : ''}`}>
        <div>
          {rows.map((row) => (
            <div className="row cutrow" key={row.index} style={{ '--d': `${row.index * STEP}ms` }}>
              <span className="g" aria-hidden="true">−</span>
              <span className="t"><a href={webUrl(row.url)} target="_blank" rel="noreferrer">{row.title}</a></span>
              <span className="src">{row.near ? 'Almost made it' : row.source}</span>
            </div>
          ))}
        </div>
      </div>
    </section>
  );
}

// "53 found. 48 cut. 5 kept." Counts along while the headlines are being struck out
function Tally({ cuts, cutting }) {
  const [passed, setPassed] = useState(0);
  useEffect(() => {
    if (!cutting) return undefined;
    const began = performance.now() + START;
    const timer = setInterval(() => setPassed(Math.min(cuts.length, Math.max(0, Math.floor((performance.now() - began) / STEP) + 1))), STEP);
    return () => clearInterval(timer);
  }, [cuts, cutting]);
  const cut = (cutting ? cuts.slice(0, passed) : cuts).filter((row) => row.kept === undefined).length;
  return (
    <h1 aria-label={`${cuts.length} found. ${cuts.filter((row) => row.kept === undefined).length} cut. ${cuts.filter((row) => row.kept !== undefined).length} kept.`}>
      <span>{cuts.length} found.</span> <span><span className="num">{cut}</span> cut.</span> <span><span className="num">{cuts.length - cut}</span> kept.</span>
    </h1>
  );
}

// cuts: every headline found, null when not saved, undefined while loading
export default function Edition({ edition, cuts, play }) {
  const [phase, setPhase] = useState(cuts && play && !prefersCalm() ? 'found' : 'done');

  useEffect(() => {
    if (phase !== 'found') return undefined;
    window.dispatchEvent(new CustomEvent('cut', { detail: { start: START, length: cuts.length * STEP } }));
    const timer = setTimeout(() => setPhase('cutting'), START);
    return () => clearTimeout(timer);
  }, [phase, cuts]);
  useEffect(() => {
    if (phase !== 'cutting') return undefined;
    const timer = setTimeout(() => setPhase('done'), cuts.length * STEP + 650);
    return () => clearTimeout(timer);
  }, [phase, cuts]);

  const cutting = phase !== 'done';
  const blocks = [];
  if (cuts) {
    cuts.forEach((row, index) => {
      const brief = edition.briefs[row.kept];
      if (brief) blocks.push({ brief });
      else if (blocks.at(-1)?.rows) blocks.at(-1).rows.push({ ...row, index });
      else blocks.push({ rows: [{ ...row, index }] });
    });
  } else {
    edition.briefs.forEach((brief) => blocks.push({ brief }));
  }

  return (
    <>
      <div className="head">
        <div>
          <p>{longDate(edition.date)}</p>
          {cuts ? <Tally cuts={cuts} cutting={cutting} /> : <h1>{edition.briefs.length} kept.</h1>}
        </div>
        {cuts && !prefersCalm() && <button className="link" type="button" disabled={cutting} onClick={() => setPhase('found')}>Replay the cut</button>}
      </div>
      <div className={`diff${phase === 'found' ? '' : ' struck'}${phase === 'cutting' ? ' animating' : ''}`}>
        {blocks.map((block, i) => (block.brief
          ? <Story key={i} brief={block.brief} open={!cutting} />
          : <CutGroup key={i} rows={block.rows} cutting={cutting} />))}
        {cuts === null && (
          <p className="nohead">
            {edition.date < FIRST_SAVED
              ? 'Cut headlines were first saved on 28 October 2026, so this edition shows only what was kept.'
              : 'The cut headlines for this edition aren’t available yet, so this shows only what was kept.'}
          </p>
        )}
      </div>
    </>
  );
}
