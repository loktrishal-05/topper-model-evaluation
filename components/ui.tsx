'use client';
import { useI18n } from './localization';

import { strings } from '@/lib/ui-strings';
import { CircleNotch, ArrowRight, CheckCircle, WarningCircle } from '@phosphor-icons/react';
import type { ReactNode } from 'react';

export const Badge = ({ value }: { value: string }) => {
  const { strings, copy, t, locale } = useI18n();
return <span className={`badge ${['PASS', 'complete', 'owner'].includes(value) ? 'good' : ['FAIL', 'failed', 'critical'].includes(value) ? 'bad' : ['running', 'queued', 'reviewer'].includes(value) ? 'neutral' : 'muted'}`}><span className="status-dot" />{t(value.replaceAll('_', ' '))}</span>; };
export const Loading = ({ text }: { text?: string }) => {
  const { strings, copy, t, locale } = useI18n();
return <div className="loading" role="status"><CircleNotch className="spin" size={22} />{text || strings.s349}</div>; };
export const Empty = ({ title, children, action }: { title: string; children: ReactNode; action?: ReactNode }) => {
  const { strings, copy, t, locale } = useI18n();
return <div className="empty"><h3>{title}</h3><p>{children}</p>{action}</div>; };
export const SectionHead = ({ title, children, action }: { title: string; children?: ReactNode; action?: ReactNode }) => {
  const { strings, copy, t, locale } = useI18n();
return <div className="section-head"><div><h2>{title}</h2>{children && <p>{children}</p>}</div>{action}</div>; };
export const PageHead = ({ title, description, action }: { title: string; description: string; action?: ReactNode }) => {
  const { strings, copy, t, locale } = useI18n();
return <div className="page-head"><div><h1 tabIndex={-1}>{title}</h1><p>{description}</p></div>{action}</div>; };
export const Notice = ({ children, kind = 'info' }: { children: ReactNode; kind?: 'info' | 'warning' | 'success' }) => {
  const { strings, copy, t, locale } = useI18n();
return <div className={`notice ${kind}`} role={kind === 'warning' ? 'alert' : 'status'}>{kind === 'success' ? <CheckCircle size={19} /> : <WarningCircle size={19} />}<div>{children}</div></div>; };
export const LinkButton = ({ children, onClick }: { children: ReactNode; onClick: () => void }) => {
  const { strings, copy, t, locale } = useI18n();
return <button className="text-button" onClick={onClick}>{children}<ArrowRight size={16} /></button>; };
