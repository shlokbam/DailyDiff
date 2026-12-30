import { useSeen } from '../lib/motion';
import { count, plainDate } from '../lib/text';

// One square per story: what is left, what waits as a spare or failed the check, what this step cut
function Stack({ left, spare = 0, failed = 0, cut = 0, done }) {
  return (
    <span className={`stack${cut > 20 ? ' many' : ''}`} aria-hidden="true">
      {Array.from({ length: left + spare + failed + cut }, (_, i) => {
        const kind = i < left ? (done ? 'k' : undefined) : i < left + spare ? 's' : i < left + spare + failed ? 'f' : 'c';
        return <i key={i} className={kind} style={{ '--i': i }} />;
      })}
    </span>
  );
}

function Loop({ wide, used, ask, answer, day }) {
  return (
    <p className={`loop${wide ? ' wide' : ''}${used ? ' used' : ''}`}>
      <span><b>{ask}</b> {answer} <em>{day}</em></span>
    </p>
  );
}

// The whole run at a glance. n: the numbers from HowItsMade, onChoose: opens a step
export default function StepMap({ n, date, moreAsked, onChoose }) {
  const [ref, seen] = useSeen(0.3);
  const steps = [
    ['Collector', 'finds stories', { left: n.found }],
    ['Filter', 'scores them', { left: n.best, cut: n.found - n.best }],
    ['Checker', 'opens each page', { left: n.accepted, cut: n.rejected }],
    ['Boss', 'picks the mix', { left: n.picked, spare: n.accepted - n.picked }],
    ['Writer', 'writes them', { left: n.picked }],
    ['Checker', 'compares every sentence', { left: n.first, failed: n.failed }],
    ['Boss', 'fixes or replaces', { left: n.final, cut: Math.max(0, n.picked + n.spares - n.final) }],
    ['Gate', 'has the last word', { left: n.final, done: true }],
  ];
  const helped = [n.rewritten && count(n.rewritten, 'rewrite'), n.spares && count(n.spares, 'spare')].filter(Boolean).join(' and ');
  const loops = {
    3: <Loop used={moreAsked} ask="Too few good stories?" answer="Check the next best 10." day={moreAsked ? 'Used that day.' : 'Not needed that day.'} />,
    6: <Loop wide used={Boolean(helped)} ask="Text not proven?" answer="Write it again, or use a spare." day={helped ? `That day: ${helped}.` : 'Not needed that day.'} />,
  };
  return (
    <div className={`map${seen ? ' on' : ''}`} ref={ref}>
      <ol>
        {steps.map(([name, does, stack], i) => (
          <li key={i} className={stack.done ? 'end' : undefined}>
            <button type="button" onClick={() => onChoose(i)}>
              <Stack {...stack} />
              <span className="sum"><b>{stack.left}</b>{stack.cut > 0 && <em className="minus">−{stack.cut}</em>}{stack.failed > 0 && <em className="minus">{stack.failed} failed</em>}{stack.spare > 0 && <em>{stack.spare} spare</em>}</span>
              <strong>{name}</strong>
              <span className="does">{does}</span>
            </button>
            {loops[i]}
          </li>
        ))}
      </ol>
      <p className="legend">
        <span>Each square is one story from {plainDate(date)}.</span>
        <span><i /> Still in</span><span><i className="s" /> Spare</span><span><i className="f" /> Failed the check</span><span><i className="c" /> Cut</span><span><i className="k" /> Published</span>
      </p>
    </div>
  );
}
