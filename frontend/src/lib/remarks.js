// What we learned afterwards, written by hand. Editions without a remark simply show the agents' own notes.
export const REMARKS = {
  '2026-12-30': {
    'glibc-local-privilege-escalation': 'This was a loss. The facts were fine, and only the “why it matters” line failed. Now only that line is written again.',
    'unauthorized-exfiltration': 'This was a loss too, for the same reason, and it was the biggest news of the day.',
    'how-typescript-7-1': 'The Checker was wrong. It trusted its own old memory over the article. Now it must show the line that proves a story false, or the story stays.',
  },
  '2026-12-28': {
    'realpython.com': 'This was our mistake. Our code gave the Checker the site’s menus instead of the article. It now starts from the article.',
  },
};

export const remarkFor = (date, url) => Object.entries(REMARKS[date] || {}).find(([part]) => url.includes(part))?.[1];
