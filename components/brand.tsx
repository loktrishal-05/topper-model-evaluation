import { copy } from '@/lib/i18n';

export function Brand({ compact = false }: { compact?: boolean }) {
  return <span className={`topper-brand ${compact ? 'compact' : ''}`}><img src="/brand/logo-mark.webp" width={44} height={44} alt="" />{!compact && <span>{copy.brand}<span className="brand-dot">.</span></span>}</span>;
}
