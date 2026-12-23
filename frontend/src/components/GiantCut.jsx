import { useEffect, useRef } from 'react';
import { prefersCalm } from '../lib/motion';

const ease = (t) => (t < 0.5 ? 4 * t ** 3 : 1 - (-2 * t + 2) ** 3 / 2);
const clamp = (v) => Math.min(1, Math.max(0, v));

// The page background: one huge minus that turns into a plus as you scroll.
// It also opens while headlines are being cut (the "cut" event from Edition.jsx).
export default function GiantCut() {
  const ref = useRef(null);
  useEffect(() => {
    const shape = ref.current;
    const calm = prefersCalm();
    let turn = 0;
    let cut = null;
    let frame = 0;
    let last = 0;

    const target = (now) => {
      if (calm) return 1;
      const room = document.documentElement.scrollHeight - window.innerHeight;
      const scrolled = room > 40 ? clamp(window.scrollY / Math.min(room, window.innerHeight * 1.4)) : 0;
      if (!cut) return scrolled;
      const progress = (now - cut.at) / cut.length;
      if (progress > 1.7) cut = null;
      return progress > 0 ? Math.max(scrolled, clamp(progress)) : scrolled;
    };
    const draw = (now) => {
      frame = 0;
      const goal = target(now);
      turn += (goal - turn) * (calm ? 1 : Math.min(1, ((now - last) / 1000) * 3.2));
      if (Math.abs(goal - turn) < 0.002) turn = goal;
      last = now;
      shape.style.setProperty('--turn', ease(turn).toFixed(4));
      if (turn !== goal || cut) frame = requestAnimationFrame(draw); // rests when nothing is moving
    };
    const wake = () => {
      if (frame) return;
      last = performance.now();
      frame = requestAnimationFrame(draw);
    };
    const resize = () => {
      shape.style.setProperty('--len', `${Math.round(Math.hypot(window.innerWidth, window.innerHeight) * 0.78)}px`);
      wake();
    };
    const onCut = (event) => {
      cut = { at: performance.now() + event.detail.start, length: event.detail.length };
      wake();
    };

    resize();
    window.addEventListener('scroll', wake, { passive: true });
    window.addEventListener('resize', resize);
    window.addEventListener('cut', onCut);
    return () => {
      cancelAnimationFrame(frame);
      window.removeEventListener('scroll', wake);
      window.removeEventListener('resize', resize);
      window.removeEventListener('cut', onCut);
    };
  }, []);
  return <div className="giant" ref={ref} aria-hidden="true"><i /><i /></div>;
}
