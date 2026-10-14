import type { Metadata } from 'next';
import { copy } from '@/lib/i18n';
import './globals.css';
import './cinematic.css';
import './assistant.css';
import './indic-fonts.css';
import { LocaleProvider } from '@/components/localization';
import { Assistant } from '@/components/assistant';

export const metadata: Metadata = {
  title: copy.metadata.title,
  description: copy.metadata.description,
  icons: { icon: '/favicon.ico' },
};

export default function RootLayout({ children }: Readonly<{ children: React.ReactNode }>) {
  return <html lang="en"><body><LocaleProvider>{children}<Assistant /></LocaleProvider></body></html>;
}
