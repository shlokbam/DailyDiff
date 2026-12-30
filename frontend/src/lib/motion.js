import { useEffect, useRef, useState } from 'react';

export const prefersCalm = () => window.matchMedia('(prefers-reduced-motion: reduce)').matches;

// True once most of the element has been on screen: charts play a single time
export function useSeen(share = 0.6) {
  const ref = useRef(null);
  const [seen, setSeen] = useState(prefersCalm);
  useEffect(() => {
    if (seen) return undefined;
    const observer = new IntersectionObserver(([entry]) => entry.isIntersecting && setSeen(true), { threshold: share });
    observer.observe(ref.current);
    return () => observer.disconnect();
  }, [seen, share]);
  return [ref, seen];
}
