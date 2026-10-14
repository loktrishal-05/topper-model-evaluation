'use client';
import { useI18n } from './localization';

import { strings } from '@/lib/ui-strings';
import { useEffect, useState } from 'react';
import { api } from '@/lib/api';

export const ArtifactImage = ({ id, label }: { id?: string | null; label: string }) => {
  const { strings, copy, t, locale } = useI18n();

  const [url, setUrl] = useState('');
  const [error, setError] = useState('');
  useEffect(() => {
    if (!id) return;
    let active = true; let objectUrl = '';
    api<{ url: string }>(`/artifacts/${id}/access`, {}).then(async ticket => { const response = await fetch(ticket.url); if (!response.ok) throw new Error(strings.s001); objectUrl = URL.createObjectURL(await response.blob()); if (active) setUrl(objectUrl); else URL.revokeObjectURL(objectUrl); }).catch(exc => { if (active) setError(exc.message); });
    return () => { active = false; if (objectUrl) URL.revokeObjectURL(objectUrl); };
  }, [id]);
  return url ? <img src={url} alt={label} className="evidence-image" /> : <p>{error || strings.s002}</p>;
};
