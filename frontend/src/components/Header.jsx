import { useEffect, useState } from 'react';
import { prefersCalm } from '../lib/motion';

const root = document.documentElement;
const savedTheme = () => {
  try {
    return localStorage.getItem('dd-theme');
  } catch {
    return null;
  }
};

function ThemeButton() {
  const [theme, setTheme] = useState(root.dataset.theme || 'light');
  useEffect(() => {
    root.dataset.theme = theme;
    document.querySelector('meta[name=theme-color]')?.setAttribute('content', theme === 'dark' ? '#13203A' : '#FAFCFD');
  }, [theme]);
  useEffect(() => {
    const device = window.matchMedia('(prefers-color-scheme: dark)');
    const follow = (event) => { if (!savedTheme()) setTheme(event.matches ? 'dark' : 'light'); };
    device.addEventListener('change', follow);
    return () => device.removeEventListener('change', follow);
  }, []);

  const other = theme === 'dark' ? 'light' : 'dark';
  const change = () => {
    try {
      localStorage.setItem('dd-theme', other);
    } catch { /* storage is blocked: the choice lasts for this visit */ }
    const apply = () => { root.dataset.theme = other; setTheme(other); };
    if (document.startViewTransition && !prefersCalm()) document.startViewTransition(apply).ready.catch(() => {}); // the theme still changes if the fade can't run
    else apply();
  };
  return (
    <button className="tt" type="button" onClick={change} aria-label={`Switch to ${other} theme`} title={`Switch to ${other} theme`}>
      <svg className="moon" width="20" height="20" viewBox="0 0 24 24" fill="currentColor" aria-hidden="true"><path d="M20.5 14.6A8.6 8.6 0 0 1 9.4 3.5a.6.6 0 0 0-.8-.7 9.8 9.8 0 1 0 12.6 12.6.6.6 0 0 0-.7-.8Z" /></svg>
      <svg className="sun" width="20" height="20" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2.2" strokeLinecap="round" aria-hidden="true"><circle cx="12" cy="12" r="4.2" fill="currentColor" /><path d="M12 2.5v2M12 19.5v2M2.5 12h2M19.5 12h2M5.3 5.3l1.4 1.4M17.3 17.3l1.4 1.4M18.7 5.3l-1.4 1.4M6.7 17.3l-1.4 1.4" /></svg>
    </button>
  );
}

const PAGES = [['#/', 'Editions'], ['#/how-its-made', 'How it’s made'], ['#/evaluations', 'Evaluations']];

export default function Header({ route, onSubscribe }) {
  return (
    <header className="top">
      <a className="logo" href="#/">
        <img src="/favicon.svg" width="30" height="30" alt="" />
        DailyDiff
      </a>
      <nav aria-label="Main">
        {PAGES.map(([href, name]) => <a key={href} href={href} aria-current={route === href ? 'page' : undefined}>{name}</a>)}
      </nav>
      <ThemeButton />
      <button className="btn" type="button" onClick={onSubscribe}>Subscribe</button>
    </header>
  );
}
