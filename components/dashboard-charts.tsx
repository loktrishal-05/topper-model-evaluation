'use client';


import { useI18n } from './localization';
import { strings } from '@/lib/ui-strings';

import { BarChart, Bar, XAxis, YAxis, CartesianGrid, Tooltip, ResponsiveContainer, Cell, Legend } from 'recharts';
import { copy } from '@/lib/i18n';

export function DistributionChart({ data, onSelect, verdict = false }: { data: { name: string; count: number }[]; onSelect: (value: string) => void; verdict?: boolean }) {
  const { strings, copy, t, locale } = useI18n();

  return <div className="dashboard-chart"><ResponsiveContainer width="100%" height={220} minWidth={0}>
    <BarChart data={data} margin={{ top: 16, right: 8, left: -24, bottom: 4 }} accessibilityLayer>
      <CartesianGrid vertical={false} stroke="#d5e1dd" strokeDasharray="3 4" /><XAxis dataKey="name" tickFormatter={t} tickLine={false} axisLine={false} tick={{ fill: '#50666A', fontSize: 12 }} /><YAxis allowDecimals={false} tickLine={false} axisLine={false} tick={{ fill: '#50666A', fontSize: 12 }} />
      <Tooltip cursor={{ fill: '#E5EFEC' }} contentStyle={{ border: 0, borderRadius: 12, boxShadow: '0 8px 24px #18333718' }} />
      <Bar dataKey="count" name={copy.dashboard.count} radius={[5, 5, 0, 0]} maxBarSize={64} isAnimationActive={false} onClick={entry => onSelect(String(entry.name))}>
        {data.map((entry, i) => <Cell key={entry.name} fill={verdict ? entry.name === 'PASS' ? '#236B45' : entry.name === 'FAIL' ? '#A44338' : '#815417' : ['#126B62', '#346F91', '#638276'][i % 3]} />)}
      </Bar>
    </BarChart>
  </ResponsiveContainer></div>;
}

export function ModelChart({ data }: { data: { name: string; baseline: number; candidate: number }[] }) {
  const { strings, copy, t, locale } = useI18n();

  return <div className="dashboard-chart"><ResponsiveContainer width="100%" height={240} minWidth={0}><BarChart data={data} margin={{ top: 20, right: 20, left: 0, bottom: 4 }} accessibilityLayer>
    <CartesianGrid vertical={false} stroke="#d5e1dd" strokeDasharray="3 4" /><XAxis dataKey="name" tickLine={false} axisLine={false} tick={{ fill: '#50666A', fontSize: 12 }} /><YAxis tickLine={false} axisLine={false} tick={{ fill: '#50666A', fontSize: 12 }} domain={['auto', 'auto']} />
    <Tooltip cursor={{ fill: '#E5EFEC' }} contentStyle={{ border: 0, borderRadius: 12 }} /><Legend />
    <Bar dataKey="baseline" name={copy.dashboard.baseline} fill="#346F91" radius={[5, 5, 0, 0]} maxBarSize={90} isAnimationActive={false} />
    <Bar dataKey="candidate" name={copy.dashboard.candidate} fill="#126B62" radius={[5, 5, 0, 0]} maxBarSize={90} isAnimationActive={false} />
  </BarChart></ResponsiveContainer></div>;
}
