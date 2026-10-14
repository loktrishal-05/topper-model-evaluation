'use client';

import { createContext, useContext, useEffect, useMemo, useState } from 'react';
import type { ReactNode } from 'react';
import { copy as englishCopy } from '@/lib/i18n';
import { strings as englishStrings } from '@/lib/ui-strings';
import ta from '@/lib/locales/ta.json';
import hi from '@/lib/locales/hi.json';
import te from '@/lib/locales/te.json';

export type Locale = 'en' | 'ta' | 'hi' | 'te';
export const languages = { en: 'English', ta: 'தமிழ்', hi: 'हिन्दी', te: 'తెలుగు' } as const;
export const speechLanguages = { en: 'en-IN', ta: 'ta-IN', hi: 'hi-IN', te: 'te-IN' } as const;
const catalogs: Record<Locale, Record<string, string>> = { en: {}, ta, hi, te };
const technicalKeys = new Set(['s262', ...Array.from({length:13}, (_,index) => 's' + (278 + index)), 's292', 's325', 's327', 's360', 's366', 's374', 's432', 's433']);
export function translate(text: string, locale: Locale): string { return catalogs[locale][text] || text; }
export function translateCurrent(text: string) {
  const language = typeof document === 'undefined' ? 'en' : document.documentElement.lang;
  return translate(text, language in languages ? language as Locale : 'en');
}
function localize(value: unknown, t: (value: string) => string, key = ''): unknown {
  if (typeof value === 'string') return key === 'icon' || technicalKeys.has(key) ? value : t(value);
  if (Array.isArray(value)) return value.map(item => localize(item, t));
  if (typeof value === 'function') {
    const template = value(...Array.from({ length: value.length }, (_, index) => '{' + index + '}'));
    return (...args: unknown[]) => t(template).replace(/\{(\d+)\}/g, (_: string, index: string) => String(args[Number(index)]));
  }
  if (value && typeof value === 'object') return Object.fromEntries(Object.entries(value).map(([key, item]) => [key, localize(item, t, key)]));
  return value;
}
type Context = { locale: Locale; setLocale: (locale: Locale) => void; t: (text: string) => string; copy: typeof englishCopy; strings: typeof englishStrings };
const LocaleContext = createContext<Context>({ locale: 'en', setLocale: () => {}, t: text => text, copy: englishCopy, strings: englishStrings });
export function LocaleProvider({ children }: { children: ReactNode }) {
  const [locale, setLocale] = useState<Locale>('en');
  useEffect(() => {
    try { const saved = localStorage.getItem('topper-language'); if (saved && saved in languages) setLocale(saved as Locale); } catch {}
  }, []);
  useEffect(() => {
    document.documentElement.lang = locale;
    try { localStorage.setItem('topper-language', locale); } catch {}
    document.title = translate(englishCopy.metadata.title, locale);
  }, [locale]);
  const value = useMemo(() => {
    const t = (text: string) => translate(text, locale);
    return { locale, setLocale, t, copy: localize(englishCopy, t) as typeof englishCopy, strings: localize(englishStrings, t) as typeof englishStrings };
  }, [locale]);
  return <LocaleContext.Provider value={value}>{children}</LocaleContext.Provider>;
}
export const useI18n = () => useContext(LocaleContext);
export function LanguageSwitcher() {
  const { locale, setLocale, t } = useI18n();
  return <label className="language-switcher"><span aria-hidden="true">文 / A</span><span className="sr-only">{t('Language')}</span><select aria-label={t('Language')} data-testid="language-selector" value={locale} onChange={event => setLocale(event.target.value as Locale)}>{Object.entries(languages).map(([key, name]) => <option key={key} value={key}>{name}</option>)}</select></label>;
}
