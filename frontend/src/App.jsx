import { useCallback, useEffect, useRef, useState } from 'react';
import Evaluations from './components/Evaluations';
import GiantCut from './components/GiantCut';
import Header from './components/Header';
import Home from './components/Home';
import HowItsMade from './components/HowItsMade';
import { loadEditions } from './lib/api';
import { prefersCalm } from './lib/motion';

const TITLES = {
  '#/': 'DailyDiff: up to five developer stories worth your time',
  '#/how-its-made': 'How it’s made | DailyDiff',
  '#/evaluations': 'Evaluations | DailyDiff',
};
const currentRoute = () => (TITLES[window.location.hash] ? window.location.hash : '#/');
// The unsubscribe link in emails without a private link lands here
const cameToLeave = new URLSearchParams(window.location.search).get('mode') === 'unsubscribe';

export default function App() {
  const [route, setRoute] = useState(currentRoute);
  const [editions, setEditions] = useState([]);
  const [failed, setFailed] = useState(false);
  const [leaving, setLeaving] = useState(cameToLeave);
  const [formAsked, setFormAsked] = useState(cameToLeave);
  const started = useRef(false);

  const load = useCallback(async () => {
    setFailed(false);
    if (!await loadEditions(setEditions)) setFailed(true);
  }, []);
  useEffect(() => {
    if (started.current) return;
    started.current = true;
    load();
  }, [load]);

  useEffect(() => {
    const go = () => {
      setRoute(currentRoute());
      window.scrollTo(0, 0);
    };
    window.addEventListener('hashchange', go);
    return () => window.removeEventListener('hashchange', go);
  }, []);
  useEffect(() => { document.title = TITLES[route]; }, [route]);

  // Bring the form into view once the home page is up. On phones it sits below the stories
  const ready = editions.length > 0 || failed;
  useEffect(() => {
    if (!formAsked || route !== '#/' || !ready) return undefined;
    const timer = setTimeout(() => {
      document.getElementById('subscribe')?.scrollIntoView({ behavior: prefersCalm() ? 'auto' : 'smooth', block: 'center' });
      document.getElementById('email')?.focus({ preventScroll: true });
      setFormAsked(false);
    }, 60);
    return () => clearTimeout(timer);
  }, [formAsked, route, ready]);

  const askToSubscribe = () => {
    setLeaving(false);
    setFormAsked(true);
    window.location.hash = '#/';
  };

  return (
    <>
      <GiantCut />
      <div className="wrap">
        <Header route={route} onSubscribe={askToSubscribe} />
        <main>
          {route === '#/' && <Home editions={editions} failed={failed} onRetry={load} leaving={leaving} onSwitch={setLeaving} />}
          {route === '#/how-its-made' && <HowItsMade />}
          {route === '#/evaluations' && <Evaluations />}
        </main>
        <footer>
          <span>DailyDiff reads the developer news and keeps up to five stories.</span>
          <a href="https://github.com/shlokbam/DailyDiff">Code on GitHub</a>
          <a href="https://shlokbam.in">Built by Shlok Bam</a>
        </footer>
      </div>
    </>
  );
}
