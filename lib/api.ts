import { copy } from './i18n';
import { translateCurrent } from '@/components/localization';

export class ApiError extends Error {
  constructor(message: string, public status: number) { super(message); }
}

export const api = async <T,>(path: string, body?: unknown): Promise<T> => {
  const isForm = body instanceof FormData;
  const response = await fetch(`/api${path}`, {
    method: body === undefined ? 'GET' : 'POST',
    headers: isForm || body === undefined ? {} : { 'Content-Type': 'application/json' },
    body: body === undefined ? undefined : isForm ? body : JSON.stringify(body),
    credentials: 'same-origin',
  });
  if (!response.ok) {
    const result = await response.json().catch(() => ({ detail: copy.api.unavailable }));
    const message = typeof result.detail === 'string' ? result.detail : Array.isArray(result.detail) ? result.detail.map((item: { loc?: string[]; msg: string }) => `${item.loc?.slice(1).join('.')}: ${item.msg}`).join('; ') : copy.api.failed;
    if (response.status === 401 && path !== '/auth/login') window.dispatchEvent(new Event('topper:session-expired'));
    throw new ApiError(translateCurrent(message), response.status);
  }
  return response.json();
};

export const downloadJson = (filename: string, value: unknown) => {
  const url = URL.createObjectURL(new Blob([JSON.stringify(value, null, 2)], { type: 'application/json' }));
  const anchor = document.createElement('a');
  anchor.href = url;
  anchor.download = filename;
  anchor.click();
  URL.revokeObjectURL(url);
};

export const date = (value: string) => new Date(value).toLocaleDateString(undefined, { month: 'short', day: 'numeric' });
export const score = (value: number | undefined, digits = 3) => value === undefined ? '—' : value.toFixed(digits);
export const delta = (value: number | undefined, digits = 3) => value === undefined ? '—' : `${value > 0 ? '+' : ''}${value.toFixed(digits)}`;
