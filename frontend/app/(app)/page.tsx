import { headers } from 'next/headers';
import { App } from '@/components/app/app';
import { getAppConfig } from '@/lib/utils';

export default async function Page() {
  const hdrs = await headers();
  const appConfig = await getAppConfig(hdrs);

  return (
    <>
      <App appConfig={appConfig} />

      <div className="mt-10 text-center text-xs text-muted-foreground/60">
        Built by{' '}
        <a
          href="https://github.com/amanchoudhari09"
          target="_blank"
          rel="noopener noreferrer"
          className="transition-colors hover:text-muted-foreground"
        >
          Aman Choudhari
        </a>
      </div>
    </>
  );
}