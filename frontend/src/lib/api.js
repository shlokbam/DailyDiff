const LOCAL = ['localhost', '127.0.0.1'].includes(window.location.hostname);
const API_BASE = LOCAL ? 'http://localhost:8000/api' : 'https://dailydiff.onrender.com/api';

const getJson = async (url) => {
  const response = await fetch(url);
  if (!response.ok) throw new Error(`${url} returned ${response.status}`);
  return response.json();
};

const newestFirst = (editions) => [...editions].sort((a, b) => b.date.localeCompare(a.date));

// The static copy shows at once. The API can take a minute to wake up, so it only adds newer editions
export async function loadEditions(onUpdate) {
  let known = [];
  try {
    known = newestFirst(await getJson('/data/history.json'));
    if (known.length) onUpdate(known);
  } catch (error) {
    console.warn('Static editions unavailable:', error);
  }
  try {
    const live = await getJson(`${API_BASE}/briefs/archive?limit=25`);
    const dates = new Set(live.map((edition) => edition.date));
    known = newestFirst([...live, ...known.filter((edition) => !dates.has(edition.date))]);
    if (known.length) onUpdate(known);
  } catch (error) {
    console.warn('Live API unreachable, showing the static copy:', error);
  }
  return known.length > 0;
}

// Every headline found for one edition, or null when it wasn't saved
export async function loadCuts(date) {
  try {
    const rows = await getJson(`/data/cuts/${date}.json`);
    return Array.isArray(rows) && rows.length ? rows : null;
  } catch {
    return null;
  }
}

// How an edition was made. The index lists the dates the team finished, newest first
export const loadMadeDates = () => getJson('/data/made/index.json');
export const loadMade = async (date) => {
  const [made, headlines] = await Promise.all([getJson(`/data/made/${date}.json`), loadCuts(date)]);
  return { ...made, headlines: headlines || made.stories };
};

export const loadEvaluations = () => getJson('/eval_results.json');
export const loadCheckerTest = () => getJson('/checker_eval.json');
export const loadHardTest = () => getJson('/checker_hard.json');
export const loadRuns = () => getJson('/eval_runs.json');

const wait = (ms) => new Promise((resolve) => { setTimeout(resolve, ms); });

// action is "subscribe" or "unsubscribe". Both only send an email with a private link
export async function requestLink(action, email, attempt = 1) {
  const controller = new AbortController();
  const timer = setTimeout(() => controller.abort(), 70000); // the server can take a minute to wake up
  try {
    const response = await fetch(`${API_BASE}/${action}`, {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({ email }),
      signal: controller.signal,
    });
    const data = await response.json().catch(() => ({}));
    if (response.ok) return { ok: true, text: data.message || 'Check your inbox for an email from DailyDiff.' };
    if (response.status === 422) return { ok: false, text: 'Enter a full email address, like name@example.com.' };
    return { ok: false, text: typeof data.detail === 'string' ? data.detail : 'That didn’t work. Please try again in a few minutes.' };
  } catch {
    if (attempt === 1 && !controller.signal.aborted) {
      await wait(2000);
      return requestLink(action, email, 2);
    }
    return { ok: false, text: 'We couldn’t reach the server. It may still be starting up, so try again in a minute.' };
  } finally {
    clearTimeout(timer);
  }
}
