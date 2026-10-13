import type { Metadata } from 'next';
import { copy } from '@/lib/i18n';
import './globals.css';
import './cinematic.css';

export const metadata: Metadata = {
  title: copy.metadata.title,
  description: copy.metadata.description,
  icons: { icon: '/favicon.ico' },
};

export default function RootLayout({ children }: Readonly<{ children: React.ReactNode }>) {
  return <html lang="en"><body>{children}</body></html>;
}
