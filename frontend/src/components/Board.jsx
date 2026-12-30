import { useRef, useState } from 'react';

export function Fact({ title, short, children }) {
  return <details><summary><b>{title}</b><span>{short}</span></summary><div className="in">{children}</div></details>;
}

// Before and after, the way DailyDiff shows everything
export function Lines({ before, after = [], same }) {
  return (
    <div className="lines">
      <p className={same ? undefined : 'out'}><span aria-label={same ? 'Unchanged' : 'Before'}>{same ? '=' : '−'}</span><span>{before}</span></p>
      {after.map((text) => <p className="in" key={text}><span aria-label="After">+</span><span>{text}</span></p>)}
    </div>
  );
}

// One square per result. groups: [{ name, text, rows, count? }], rows: [{ id, good, label }], view(row) shows the chosen one
export default function Board({ groups, first, view }) {
  const order = groups.flatMap((group) => group.rows);
  const [picked, setChosen] = useState(first);
  const chosen = order.some((row) => row.id === picked) ? picked : order[0].id;
  const board = useRef(null);
  // One Tab stop for the whole board; the arrow keys move inside it
  const move = (event) => {
    const step = { ArrowRight: 1, ArrowLeft: -1, ArrowDown: 10, ArrowUp: -10 }[event.key];
    if (!step) return;
    event.preventDefault();
    const next = order[order.findIndex((row) => row.id === chosen) + step];
    if (!next) return;
    setChosen(next.id);
    board.current.querySelector(`[data-id="${next.id}"]`).focus();
  };
  return (
    <div className="board" ref={board}>
      {groups.map(({ name, text, rows, count = `${rows.filter((row) => row.good).length} of ${rows.length}` }) => {
        const open = rows.find((row) => row.id === chosen);
        return (
          <section className="kind" key={name}>
            <div><h2>{name}</h2><p>{text} <strong>{count}</strong></p></div>
            <div className="sq" role="group" aria-label={name}>
              {rows.map((row) => (
                <button key={row.id} type="button" data-id={row.id} className={row.good ? undefined : 'm'} aria-pressed={row.id === chosen}
                  tabIndex={row.id === chosen ? 0 : -1} aria-label={row.label} onClick={() => setChosen(row.id)} onKeyDown={move}>
                  {row.good ? '+' : '−'}
                </button>
              ))}
            </div>
            {open && <div className="view" aria-live="polite">{view(open)}</div>}
          </section>
        );
      })}
    </div>
  );
}
