export const VERDICTS = { INTEGRATE: 'Use it', READ: 'Read it', WATCH: 'Watch it' };

const formatDate = (iso, options) => new Date(`${iso}T00:00:00Z`).toLocaleDateString('en-GB', { timeZone: 'UTC', ...options });
export const longDate = (iso) => formatDate(iso, { weekday: 'long', day: 'numeric', month: 'long', year: 'numeric' });
export const shortDate = (iso) => formatDate(iso, { day: 'numeric', month: 'short', year: 'numeric' });
export const plainDate = (iso) => formatDate(iso, { day: 'numeric', month: 'long', year: 'numeric' });

export const count = (n, one, many = `${one}s`) => `${n} ${n === 1 ? one : many}`;

// Links come from scraped feeds, so only web addresses are ever clickable
export const webUrl = (url) => (/^https?:\/\//i.test(url || '') ? url : undefined);

export const siteName = (url) => {
  try {
    return new URL(url).hostname.replace(/^www\./, '');
  } catch {
    return '';
  }
};

// The Editor writes **bold** and `code`. Built as elements, never as raw HTML
export const inline = (text) => String(text ?? '').split(/(\*\*[\s\S]+?\*\*|`[^`]+`)/g).map((part, i) => {
  if (part.length > 4 && part.startsWith('**')) return <strong key={i}>{part.slice(2, -2)}</strong>;
  if (part.length > 2 && part.startsWith('`')) return <code key={i}>{part.slice(1, -1)}</code>;
  return part;
});

// Splits off the bold first sentence that every story opens with
export const splitLead = (description) => {
  const match = /^\s*\*\*([\s\S]+?)\*\*\s*/.exec(description || '');
  return match ? [match[1], description.slice(match[0].length)] : ['', description || ''];
};

const IST = 5.5 * 3600 * 1000;
const DAY = 24 * 3600 * 1000;

// Editions go out at 9:00 in India on Mondays, Wednesdays and Fridays, wherever the reader is
export function nextEdition(now = Date.now()) {
  for (let i = 0; i < 8; i += 1) {
    const india = new Date(now + IST + i * DAY);
    const at = Date.UTC(india.getUTCFullYear(), india.getUTCMonth(), india.getUTCDate(), 3, 30);
    if ([1, 3, 5].includes(india.getUTCDay()) && at > now) {
      return new Date(at).toLocaleDateString('en-GB', { timeZone: 'Asia/Kolkata', weekday: 'long', day: 'numeric', month: 'long' });
    }
  }
  return '';
}
