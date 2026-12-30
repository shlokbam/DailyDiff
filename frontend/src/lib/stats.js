export const percent = (value) => `${Math.round(value * 100)}%`;
export const average = (rows, key) => rows.reduce((sum, row) => sum + row[key], 0) / rows.length;
export const tidy = (value) => Number(value.toFixed(1)).toLocaleString('en');

// Wilson 95% interval, as in tests/evals/common.py
export function range(passed, total) {
  const z = 1.96;
  const p = passed / total;
  const base = 1 + (z * z) / total;
  const middle = p + (z * z) / (2 * total);
  const spread = z * Math.sqrt((p * (1 - p)) / total + (z * z) / (4 * total * total));
  return [(middle - spread) / base, (middle + spread) / base].map(percent);
}

// before / after: is the sentence true to its article? after is null when it was removed
export const faithfulness = ({ sentences }) => {
  const out = sentences.filter((s) => s.after !== null);
  return { all: sentences.length, trueBefore: sentences.filter((s) => s.before).length, out: out.length, trueAfter: out.filter((s) => s.after).length };
};

export const success = ({ runs }) => ({ good: runs.filter((run) => run.ok).length, all: runs.length });
