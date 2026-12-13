import type { Metadata } from 'next';
import { Archivo, Geist } from 'next/font/google';
import './styles/globals.css';
import { Providers } from './providers';

const archivo = Archivo({ subsets: ['latin'], variable: '--font-archivo' });
const geist = Geist({ subsets: ['latin'], variable: '--font-geist' });

export const metadata: Metadata = {
  title: 'ThemeMath - AI-Powered Mathematics Puzzles',
  description: 'Create themed mathematics competitions with AI-generated questions',
};

export default function RootLayout({
  children,
}: {
  children: React.ReactNode;
}) {
  return (
    <html lang="en" suppressHydrationWarning>
      <body
        className={`${geist.variable} ${archivo.variable} antialiased bg-canvas text-chalk`}
      >
        <Providers>{children}</Providers>
      </body>
    </html>
  );
}
