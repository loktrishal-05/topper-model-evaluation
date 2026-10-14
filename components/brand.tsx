'use client';
import { useI18n } from './localization';
import { copy } from '@/lib/i18n';

export function Brand({ compact = false }: { compact?: boolean }) {
  const { strings, copy, t, locale } = useI18n();

  return <span className={`topper-brand ${compact ? 'compact' : ''}`}><img src="/brand/logo-mark.webp" width={44} height={44} alt="" />{!compact && <span>{copy.brand}<span className="brand-dot">.</span></span>}</span>;
}
