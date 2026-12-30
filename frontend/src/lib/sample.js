// MADE-UP numbers for designing the evaluation page. Only loaded when VITE_SAMPLE=1, which the published site never sets.
const link = { url: 'https://example.com', source: 'Sample source' };

const KINDS = [['side', 7, 6], ['bigger', 9, 7], ['condition', 4, 3], ['claim', 1, 0], ['unsupported', 4, 4], [null, 25, 23]];
let id = 0;
const hardSentences = KINDS.flatMap(([mistake, total, right]) => Array.from({ length: total }, (_, i) => {
  id += 1;
  const flagged = mistake ? i < right : i >= right;
  const rounds = [0, 1, 2].map((round) => ({ flagged: id % 11 === 0 && round === 2 ? !flagged : flagged, result: `Made-up sentence ${id}, as the Checker would correct it.` }));
  return { ...link, id, mistake, label: mistake ? 'wrong' : 'correct', sentence: `Made-up sentence ${id}, long enough to show how a real one would look here.`, quote: 'Made-up words from an article', title: `Sample article ${(id % 15) + 1}`, rounds };
}));
const wrong = hardSentences.filter((s) => s.label === 'wrong').length;
export const hard = {
  sample: true, model: 'the usual model', sentences: hardSentences, review: { agreed: 41, replaced: 4, real: 23 },
  rounds: [0, 1, 2].map((n) => {
    const count = (label, flagged) => hardSentences.filter((s) => s.label === label && s.rounds[n].flagged === flagged).length;
    const [caught, alarms] = [count('wrong', true), count('correct', true)];
    return { date: '2026-12-31', caught, missed: wrong - caught, false_alarms: alarms, kept: count('correct', false), recall: caught / wrong, precision: caught / (caught + alarms), calls: 17 };
  }),
};

// [how many, true in the draft, true when published (null = removed)]
const sentences = [[137, true, true], [10, false, true], [7, false, null], [4, false, false], [1, true, false], [2, true, null]].flatMap(([many, before, after], group) => Array.from({ length: many }, (_, i) => {
  const draft = `Made-up sentence ${group + 1}.${i + 1}, as the Writer would write it.`;
  const changed = before !== after;
  return { ...link, id: `${group}-${i}`, before, after, draft, published: after === null ? null : changed ? draft.replace('as the Writer would write it', 'after the Checker changed it') : draft, quote: 'Made-up words from an article', story: `Sample story ${(i % 40) + 1}`, why: before && after ? '' : 'A made-up reason goes here.' };
}));
const DAYS = ['2027-01-01', '2027-01-02', '2027-01-03', '2027-01-04', '2027-01-05', '2027-01-06', '2027-01-07', '2027-01-08', '2027-01-09', '2027-01-10'];
const MINUTES = [7.4, 6.3, 8.1, 5.9, 7.8, 9.7, 6.6, 7.1, 10, 6.9];
const runs = DAYS.map((date, i) => {
  const ok = i !== 8;
  const calls = [15, 14, 17, 13, 16, 19, 14, 15, 20, 15][i];
  const seconds = Math.round(MINUTES[i] * 60);
  return {
    id: i + 1, date, kind: [0, 3, 5, 7].includes(i) ? 'edition' : 'rehearsal', ok, stories: ok ? [5, 5, 4, 5, 5, 3, 5, 4, 0, 5][i] : 2, minutes: MINUTES[i], calls, read: calls * 3900, written: calls * 520, dollars: calls * 0.0012,
    agents: [['Collector', 9, 0], ['Filter', 4, 1], ['Checker', 38, calls - 11], ['Boss', 6, 2], ['Writer', 17, 5], ['Waiting for limits', seconds - 74, 0]],
    steps: ok ? ['The Filter kept 10 of 60 stories.', 'The Checker accepted 8 of them.', 'The Boss sent 1 story back, and its rewrite passed.', 'The gate approved every story.'] : ['The Checker accepted only 4 stories.', 'Two texts could not be proven.', 'The time ran out with 2 finished stories, so nothing was published.'],
  };
});
const breaks = [
  ['The main model is down', true, 'The next model took over.'], ['Every model is down', true, 'The team saved its progress, and the next run finished.'], ['A page won’t open', true, 'The story was rejected, and a spare took its place.'],
  ['AI calls run out halfway', true, 'The next run continued from the notebook.'], ['A model returns broken text', true, 'The team asked again and got a usable answer.'], ['A page hides orders for the AI', true, 'The orders were removed before any agent read them.'],
  ['The team’s own code crashes', false, 'The old pipeline had to finish the edition.'], ['All 10 stories are bad', true, 'The Boss asked for the next best 10.'],
].map(([name, ok, step], i) => ({ id: i + 1, name, ok, steps: ['We broke this on purpose.', step] }));
export const runsData = { sample: true, runs, sentences, breaks, limits: { minutes: 10, calls: 20 } };
export { runsData as runs };
