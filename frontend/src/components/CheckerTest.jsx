import { average, percent, range, tidy } from '../lib/stats';
import { plainDate, webUrl } from '../lib/text';
import Board, { Fact, Lines } from './Board';

const KINDS = [
  ['side', 'Wrong side or group', 'A number or result is given to the wrong thing, or turned around.'],
  ['bigger', 'Bigger claim', 'The sentence promises more than the article does.'],
  ['condition', 'Missing condition', 'A limit or exception is left out.'],
  ['claim', 'A maker’s claim as a fact', 'Only the maker or author says it, but it reads as proven.'],
  ['unsupported', 'Not in the article', 'The article doesn’t say it, or something unfinished is called finished.'],
  [null, 'Correct sentences', 'The Checker should leave these alone.'],
];

const FIRST = { easy: 7, hard: 31 }; // examples anyone can follow: who won, and who gets it for free

const alwaysRight = (row) => row.rounds.every((round) => round.flagged === (row.label === 'wrong'));

function verdict(row) {
  const flags = row.rounds.filter((round) => round.flagged).length;
  if (flags && flags < row.rounds.length) return `Flagged in ${flags} of ${row.rounds.length} rounds`;
  if (row.label === 'correct') return flags ? 'Correct, but flagged by mistake' : 'Correct, and left alone';
  if (!flags) return 'Wrong, and missed';
  return row.rounds.every((round) => round.result) ? 'Wrong, and fixed' : 'Wrong, and removed';
}

function Sentence({ row }) {
  const fixes = [...new Set(row.rounds.map((round) => round.flagged && round.result).filter(Boolean))];
  return (
    <>
      <h3>{verdict(row)}</h3>
      <Lines before={row.sentence} after={fixes} same={!row.rounds.some((round) => round.flagged)} />
      <dl>
        <dt>Article says</dt><dd>“{row.quote}”</dd>
        <dt>Source</dt><dd><a href={webUrl(row.url)}>{row.title}</a>, {row.source}</dd>
        <dt>Our answer</dt><dd>{row.label === 'correct' ? 'Correct.' : `Wrong. ${KINDS.find(([key]) => key === row.mistake)[2]}`}</dd>
      </dl>
    </>
  );
}

function EasyFacts() {
  return (
    <>
      <p>An AI assistant, Claude, wrote the sentences and the answers. A second model, gpt-oss-120b, then answered all 100 without seeing them and agreed on 89. We checked the other 11 against their articles, kept 8 and replaced 3 that were debatable.</p>
      <p>Shlok looked at 15 of the sentences himself, but many topics were too specialised to judge with certainty.</p>
    </>
  );
}

function HardFacts({ review }) {
  return (
    <>
      <p>An AI assistant, Claude, decided the answers before the Checker saw any sentence. A second model, gpt-oss-120b, then answered all 50 with the whole article and agreed on {review.agreed}. We checked the others against their articles, replaced {review.replaced} that were debatable and reworded {review.reworded}. No second model checked those {review.replaced + review.reworded} new sentences.</p>
      <p>The second model also writes our stories, so on the {review.real} sentences our own Writer wrote, its agreement counts for less.</p>
    </>
  );
}

export default function CheckerTest({ data: { rounds, sentences, model, review }, hard }) {
  const wrong = sentences.filter((row) => row.label === 'wrong').length;
  const correct = sentences.length - wrong;
  const caught = average(rounds, 'caught');
  const alarms = average(rounds, 'false_alarms');
  const [low, high] = range(caught, wrong);
  const changed = sentences.filter((row) => new Set(row.rounds.map((round) => round.flagged)).size > 1).length;
  const several = rounds.length > 1;
  const groups = KINDS.map(([key, name, text]) => ({
    name, text, rows: sentences.filter((row) => row.mistake === key).map((row) => ({ ...row, good: alwaysRight(row), label: `${verdict(row)}: ${row.sentence}` })).sort((a, b) => b.good - a.good),
  })).filter((group) => group.rows.length);
  return (
    <>
      <div className="scores">
        <div><b>{percent(average(rounds, 'recall'))}</b><strong>Recall</strong><span>It caught {tidy(caught)} of the {wrong} wrong sentences.</span></div>
        <div><b>{percent(average(rounds, 'precision'))}</b><strong>Precision</strong><span>{tidy(caught)} of the {tidy(caught + alarms)} sentences it flagged were really wrong.</span></div>
        <div><b>{sentences.length - changed}</b><strong>Steady answers</strong><span>{several ? `Same decision in all ${rounds.length} rounds, out of ${sentences.length} sentences.` : 'One round so far.'}</span></div>
      </div>
      <div className="note">
        {hard ? <><strong>These are the hard ones.</strong> One small word changes the meaning, or the proof is in another part of the article.</>
          : <><strong>This is an easy test.</strong> We planted the mistakes ourselves, and most of them are clear. Expect lower scores on real stories.</>}
      </div>
      <p className="hint">Choose any square to see that sentence. + means the Checker got it right{several ? ' in every round' : ''}, − means it didn’t.</p>
      <Board key={hard ? 'hard' : 'easy'} groups={groups} first={hard ? FIRST.hard : FIRST.easy} view={(row) => <Sentence row={row} />} />
      <div className="facts">
        <Fact title="Every round" short={several ? `${rounds.length} rounds. ${changed ? `The decision changed on ${changed} sentences.` : `Same decision on all ${sentences.length} sentences.`}` : 'One round so far.'}>
          <div className="scroll">
            <table>
              <thead><tr><th scope="col">Round</th><th scope="col">Caught</th><th scope="col">Missed</th><th scope="col">Flagged by mistake</th><th scope="col">Recall</th><th scope="col">Precision</th><th scope="col">AI calls</th></tr></thead>
              <tbody>
                {rounds.map((round, i) => (
                  <tr key={i}><th scope="row">{i + 1}</th><td>{round.caught}</td><td>{round.missed}</td><td>{round.false_alarms}</td><td>{percent(round.recall)}</td><td>{percent(round.precision)}</td><td>{round.calls}</td></tr>
                ))}
              </tbody>
            </table>
          </div>
          <p>Recall is caught ÷ all {wrong} wrong sentences. Precision is caught ÷ everything it flagged. We repeat the test because an AI can change its mind.</p>
        </Fact>
        <Fact title="How we made the test" short={`${new Set(sentences.map((row) => row.url)).size} new articles, and the same Checker that runs for real editions.`}>
          <ul>
            <li>The articles come from DailyDiff’s own sources. None of them had been used to build the Checker.</li>
            {hard ? <li>Our own Writer wrote {review.real} of the {sentences.length} sentences, mistakes included. We wrote the rest to be harder to judge. {wrong} are wrong and {correct} are correct.</li>
              : <li>We wrote {correct} correct and {wrong} wrong sentences about them, with 10 of each kind of mistake.</li>}
            <li>The Checker got each sentence, its quote and the text around that quote, as it does for a real edition. It never saw our answers.</li>
            <li>We used the real Checker code and its usual model, {model}, with no backup model.</li>
            <li>A sentence counts as flagged when the Checker changes or removes it.</li>
            <li>We didn’t change the Checker after seeing the results. Last tested on {plainDate(rounds.at(-1).date)}.</li>
          </ul>
        </Fact>
        <Fact title="Who decided the right answers" short="An AI assistant, checked by a second AI. It isn’t human-labelled.">
          {hard ? <HardFacts review={review} /> : <EasyFacts />}
        </Fact>
        <Fact title="What this can’t tell you" short={`It’s a small test: the true recall could be from about ${low} to ${high}.`}>
          <ul>
            <li><strong>The assistant that wrote the test also helped build the Checker.</strong> {hard ? 'It knows which kinds of mistakes the Checker looks for.' : 'The planted mistakes are of kinds the Checker is told to look for, which makes the test easier.'}</li>
            <li><strong>Half the sentences are wrong on purpose.</strong> Real editions have far fewer mistakes, so precision would be different there.</li>
            <li><strong>It tests single sentences.</strong> A story can have only true sentences and still leave out something important.</li>
          </ul>
        </Fact>
      </div>
    </>
  );
}
