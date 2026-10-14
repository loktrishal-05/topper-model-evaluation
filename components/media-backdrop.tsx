'use client';


import { useI18n } from './localization';
import { strings } from '@/lib/ui-strings';

import { useEffect, useRef, useState } from 'react';
import { copy } from '@/lib/i18n';

export function MediaBackdrop({ clips, active = 0, cycle = false, priority = false, paused = false, controls = false }: {
  clips: readonly string[]; active?: number; cycle?: boolean; priority?: boolean; paused?: boolean; controls?: boolean;
}) {
  const { strings, copy, t, locale } = useI18n();

  const root = useRef<HTMLDivElement>(null);
  const [index, setIndex] = useState(active);
  const [reduced, setReduced] = useState(true);
  const [visible, setVisible] = useState(false);
  const [stopped, setStopped] = useState(false);
  const [failed, setFailed] = useState<string[]>([]);
  useEffect(() => {
    const query = matchMedia(strings.s292);
    const update = () => setReduced(query.matches);
    update(); query.addEventListener('change', update);
    const observer = new IntersectionObserver(([entry]) => setVisible(entry.isIntersecting), { rootMargin: '120px' });
    if (root.current) observer.observe(root.current);
    return () => { query.removeEventListener('change', update); observer.disconnect(); };
  }, []);
  useEffect(() => setIndex(active), [active]);
  useEffect(() => {
    if (!cycle || reduced || stopped || paused || !visible) return;
    const timer = setInterval(() => setIndex(value => (value + 1) % clips.length), 8000);
    return () => clearInterval(timer);
  }, [cycle, reduced, stopped, paused, visible, clips.length]);
  useEffect(() => {
    const videos = root.current?.querySelectorAll('video');
    videos?.forEach(video => {
      if (Number(video.dataset.index) === index && visible && !reduced && !stopped && !paused && !document.hidden) {
        void video.play().catch(() => {});
      } else video.pause();
    });
    const handleVisibility = () => videos?.forEach(video => {
      if (document.hidden) video.pause();
      else if (Number(video.dataset.index) === index && visible && !reduced && !stopped && !paused) void video.play().catch(() => {});
    });
    document.addEventListener('visibilitychange', handleVisibility);
    return () => { videos?.forEach(video => video.pause()); document.removeEventListener('visibilitychange', handleVisibility); };
  }, [index, visible, reduced, stopped, paused, failed]);
  return <div ref={root} className="media-backdrop" data-reduced={reduced}>
    {clips.map((clip, i) => <div className={`media-layer ${index === i ? 'active' : ''}`} key={clip} aria-hidden="true">
      <img src={`/media/${clip}.jpg`} alt="" loading={priority && i === 0 ? 'eager' : 'lazy'} fetchPriority={priority && i === 0 ? 'high' : 'auto'} width={1216} height={684} />
      {!reduced && visible && !failed.includes(clip) && <video data-index={i} muted loop playsInline preload={priority && i === 0 ? 'auto' : 'none'} poster={`/media/${clip}.jpg`} onError={() => setFailed(value => value.includes(clip) ? value : [...value, clip])}>
        <source src={`/media/${clip}.webm`} type="video/webm" /><source src={`/media/${clip}.mp4`} type="video/mp4" />
      </video>}
    </div>)}
    {controls && !reduced && <button type="button" className="media-control" aria-pressed={stopped} onClick={() => setStopped(value => !value)}>{stopped ? copy.landing.resume : copy.landing.pause}</button>}
  </div>;
}
