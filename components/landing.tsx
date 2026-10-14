'use client';


import { useI18n, LanguageSwitcher } from './localization';
import { strings } from '@/lib/ui-strings';

import { useEffect, useRef, useState } from 'react';
import Link from 'next/link';
import { ArrowDown, ArrowRight, ArrowUpRight, CheckCircle, Pause, Play, Fingerprint, ShieldCheck, ArrowsLeftRight } from '@phosphor-icons/react';
import { gsap } from 'gsap';
import { ScrollTrigger } from 'gsap/ScrollTrigger';
import Lenis from 'lenis';
import { copy } from '@/lib/i18n';
import { Brand } from './brand';
import { MediaBackdrop } from './media-backdrop';

const heroClips = ['landing-1', 'landing-2', 'landing-3'] as const;

export function EvidencePreview() {
  const { strings, copy, t, locale } = useI18n();

  const [tab, setTab] = useState(0);
  const c = copy.landing;
  return <div className="evidence-preview">
    <header><Brand /><span className="preview-status">{c.preview}</span></header>
    <div className="preview-shell"><aside>{c.tabs.map((label, i) => <button key={label} className={tab === i ? 'selected' : ''} aria-pressed={tab === i} onClick={() => setTab(i)}>{i === 0 ? <ArrowsLeftRight size={20} /> : i === 1 ? <ShieldCheck size={20} /> : <Fingerprint size={20} />}{label}</button>)}</aside>
      <div className="preview-content" aria-live="polite"><div className="preview-caption"><span>{c.tabs[tab]}</span><ArrowUpRight size={20} /></div><h3>{c.previewTitles[tab]}</h3><p>{c.previewBodies[tab]}</p>
        {tab === 0 ? <div className="preview-measures">{c.previewLabels.map(label => <div key={label}><span>{label}</span><strong>—</strong><small>{c.noMeasurement}</small></div>)}</div> : <div className="preview-art"><img src={`/brand/${tab === 1 ? 'review' : 'reports'}.webp`} width={112} height={112} alt="" /><div><CheckCircle size={22} /><span>{c.previewBodies[tab]}</span></div></div>}
        <div className="preview-footnote"><span>{c.previewNote}</span><Link href="/workbench">{c.open}<ArrowRight size={16} /></Link></div>
      </div>
    </div>
  </div>;
}

export function Landing() {
  const { strings, copy, t, locale } = useI18n();

  const root = useRef<HTMLDivElement>(null);
  const [chapter, setChapter] = useState(0);
  const [paused, setPaused] = useState(false);
  const c = copy.landing;
  useEffect(() => {
    gsap.registerPlugin(ScrollTrigger);
    const mm = gsap.matchMedia();
    let lenis: Lenis | undefined;
    let tick: ((time: number) => void) | undefined;
    const context = gsap.context(() => {
      mm.add(strings.s278, () => {
        lenis = new Lenis({ lerp: .09, smoothWheel: true, anchors: true });
        lenis.on('scroll', ScrollTrigger.update);
        tick = time => lenis?.raf(time * 1000);
        gsap.ticker.add(tick); gsap.ticker.lagSmoothing(0);
        gsap.from(strings.s279, { opacity: 0, y: 60, filter: 'blur(12px)', duration: .8, stagger: .09, ease: 'expo.out', clearProps: 'filter' });
        gsap.from('.statement-word', { opacity: .18, stagger: .12, ease: 'none', scrollTrigger: { trigger: '.statement', start: strings.s280, end: strings.s281, scrub: .65 } });
        gsap.from('.dashboard-stage', { rotateX: 58, scale: .72, y: 90, transformOrigin: strings.s282, ease: 'none', scrollTrigger: { trigger: '.dashboard-reveal', start: strings.s283, end: strings.s284, scrub: .65 } });
        gsap.from(strings.s285, { strokeDashoffset: 1, ease: 'none', scrollTrigger: { trigger: '.landing-flow', start: strings.s280, end: strings.s286, scrub: .65 } });
        gsap.from('.flow-step', { opacity: 0, y: 24, duration: .6, stagger: .1, ease: 'power3.out', scrollTrigger: { trigger: '.landing-flow', start: strings.s287 } });
        return () => { if (tick) gsap.ticker.remove(tick); lenis?.destroy(); lenis = undefined; };
      });
      mm.add(strings.s288, () => {
        let current = 0;
        gsap.set('.hero-beat', { autoAlpha: 0, y: 35 });
        const timeline = gsap.timeline({ scrollTrigger: { trigger: '.hero-story', start: strings.s289, end: strings.s290, scrub: .65, onUpdate: self => {
          const next = self.progress < .34 ? 0 : self.progress < .66 ? 1 : 2;
          if (next !== current) { current = next; setChapter(next); }
        } } });
        timeline.to('.hero-intro', { autoAlpha: 0, y: -65, scale: .94, duration: .16 }, 0)
          .to('.hero-beat-0', { autoAlpha: 1, y: 0, duration: .10 }, .16)
          .to('.hero-beat-0', { autoAlpha: 0, y: -30, duration: .08 }, .33)
          .to('.hero-beat-1', { autoAlpha: 1, y: 0, duration: .10 }, .39)
          .to('.hero-beat-1', { autoAlpha: 0, y: -30, duration: .08 }, .60)
          .to('.hero-beat-2', { autoAlpha: 1, y: 0, duration: .10 }, .65)
          .to('.hero-progress-fill', { scaleX: 1, ease: 'none', duration: 1 }, 0);
      });
    }, root);
    const timer = requestAnimationFrame(() => ScrollTrigger.refresh());
    return () => { cancelAnimationFrame(timer); mm.revert(); context.revert(); };
  }, [locale]);
  return <div className="landing" ref={root} id="top">
    <a className="skip-link" href="#landing-content">{c.skip}</a>
    <nav className="landing-nav" aria-label={strings.s291}><Link href="/" aria-label={copy.brand}><Brand /></Link><div className="landing-nav-links"><a href="#how-it-works">{c.nav[0]}</a><a href="#evidence">{c.nav[1]}</a><Link href="/guide">{t('Watch the guide')}</Link></div><LanguageSwitcher /><Link href="/sign-in" className="nav-signin">{c.signIn}<ArrowUpRight size={17} /></Link></nav>
    <main id="landing-content" className="landing-main">
      <section className="hero-story" aria-label={c.headline}><div className="hero-sticky"><MediaBackdrop clips={heroClips} active={chapter} priority paused={paused} /><div className="hero-veil" />
        <div className="hero-intro"><h1>{c.headline}</h1><p>{c.lede}</p><div className="hero-actions"><Link className="button primary" href="/workbench">{c.open}<ArrowUpRight size={20} /></Link><a href="#how-it-works" className="hero-secondary">{c.explore}<ArrowDown size={18} /></a></div></div>
        <div className="hero-beats">{c.beats.map((beat, i) => <article key={beat.title} className={`hero-beat hero-beat-${i}`}><span className="beat-number">0{i + 1}</span><h2>{beat.title}</h2><p>{beat.body}</p><Link href="/workbench" className="text-button">{c.open}<ArrowRight size={20} /></Link></article>)}</div>
        <div className="hero-bottom"><div className="hero-chapters">{c.beats.map((beat, i) => <span key={beat.title} className={chapter === i ? 'active' : ''}><b>0{i + 1}</b>{beat.title}</span>)}</div><button className="motion-button" onClick={() => setPaused(value => !value)} aria-pressed={paused}>{paused ? <Play size={16} /> : <Pause size={16} />}{paused ? c.resume : c.pause}</button></div>
        <div className="hero-progress"><div className="hero-progress-fill" /></div>
      </div></section>
      <section className="statement landing-container"><h2>{c.statement.split(' ').map((word, i) => <span key={i} className="statement-word">{word} </span>)}</h2><p>{c.statementBody}</p></section>
      <section className="dashboard-reveal landing-container" id="evidence"><div className="landing-section-heading"><h2>{c.lens}</h2><p>{c.lensBody}</p></div><div className="dashboard-stage"><EvidencePreview /></div></section>
      <section className="landing-flow landing-container" id="how-it-works"><h2>{c.flowTitle}</h2><div className="flow-track"><svg className="flow-line" viewBox="0 0 1000 80" preserveAspectRatio="none" aria-hidden="true"><path d="M 60 40 C 180 0 240 80 360 40 S 570 0 660 40 S 860 80 940 40" pathLength={1} strokeDasharray="1" /></svg>{c.flow.map((step, i) => <article className="flow-step" key={step.title}><img src={`/brand/${step.icon}.webp`} alt="" width={80} height={80} /><span className="step-index">0{i + 1}</span><h3>{step.title}</h3><p>{step.body}</p></article>)}</div></section>
      <section className="landing-features landing-container"><h2>{c.featureTitle}</h2><div className="feature-layout">{c.features.map((feature, i) => <article key={feature.title} className={`landing-feature feature-${i}`}><div><h3>{feature.title}</h3><p>{feature.body}</p><Link href="/workbench">{c.open}<ArrowUpRight size={20} /></Link></div><img src={`/brand/${feature.icon}.webp`} width={220} height={220} alt="" /></article>)}</div></section>
      <section className="guide-teaser landing-container"><div><h2>{t('Defensible decisions, step by step.')}</h2><p>{t('Watch the TOPPER guide, then explore the workspace. Use the caption menu to choose your language.')}</p></div><Link className="button" href="/guide"><Play size={20} />{t('Watch the guide')}</Link></section>
      <section className="landing-closing"><MediaBackdrop clips={['landing-3']} controls /><div className="closing-veil" /><div className="landing-container"><h2>{c.closing}</h2><p>{c.closingBody}</p><Link href="/workbench" className="button primary">{c.open}<ArrowUpRight size={20} /></Link><Link href="/sign-up" className="closing-join">{c.join}<ArrowRight size={17} /></Link></div></section>
    </main>
    <footer className="landing-footer landing-container"><Brand /><span>{c.footer}</span><a href="#top">{c.backTop}<ArrowUpRight size={16} /></a></footer>
  </div>;
}
