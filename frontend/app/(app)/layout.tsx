import { headers } from 'next/headers';
import { getAppConfig } from '@/lib/utils';

interface LayoutProps {
  children: React.ReactNode;
}

export default async function Layout({ children }: LayoutProps) {
  const hdrs = await headers();
  const { companyName } = await getAppConfig(hdrs);

  return (
    <>
      {/* Top-left wordmark */}
      <header className="fixed top-0 left-0 z-50 hidden w-full flex-row items-center justify-between px-6 py-5 md:flex">
        <span
          className="font-semibold tracking-tight text-sm"
          style={{ color: 'var(--color-foreground)' }}
        >
          {companyName}
        </span>
        <span
          className="font-mono text-xs"
          style={{ color: 'var(--color-muted-foreground)' }}
        >
          Deepgram · Gemini · Murf Falcon
        </span>
      </header>

      {children}
    </>
  );
}
