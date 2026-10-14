'use client';
import Link from 'next/link';
import { useEffect, useRef } from 'react';
import { useI18n, LanguageSwitcher } from './localization';
import { Brand } from './brand';
export function GuideVideo() {
  const { t, locale } = useI18n();
  const video = useRef<HTMLVideoElement>(null);
  useEffect(() => { if (video.current) for (const track of Array.from(video.current.textTracks)) track.mode = track.language === locale ? 'showing' : 'disabled'; }, [locale]);
  return <main className="guide-page"><header><Link href="/"><Brand /></Link><LanguageSwitcher /></header><div className="guide-content"><span className="eyebrow">{t('Product walkthrough')}</span><h1>{t('Defensible decisions, step by step.')}</h1><p>{t('Watch the TOPPER guide, then explore the workspace. Use the caption menu to choose your language.')}</p><video ref={video} controls playsInline preload="none" poster="/media/guide-poster.jpg" aria-label={t('TOPPER guide video')}><source src="/media/topper-guide.mp4" type="video/mp4" />{(['en','ta','hi','te'] as const).map(language => <track key={language} kind="subtitles" src={'/media/guide-' + language + '.vtt'} srcLang={language} label={{en:'English',ta:'தமிழ்',hi:'हिन्दी',te:'తెలుగు'}[language]} default={language === locale} />)}{t('Your browser does not support this video.')}</video><p className="guide-note">{t('The original video narration is in English. Translated captions are available in Tamil, Hindi and Telugu.')}</p><Link href="/workbench" className="button primary">{t('Open workbench')}</Link></div></main>;
}
