import * as React from 'react';
import { cn } from '@/lib/utils';

export interface ChatEntryProps extends React.HTMLAttributes<HTMLLIElement> {
  locale: string;
  timestamp: number;
  message: string;
  messageOrigin: 'local' | 'remote';
  name?: string;
  hasBeenEdited?: boolean;
}

export const ChatEntry = ({
  name,
  locale,
  timestamp,
  message,
  messageOrigin,
  hasBeenEdited = false,
  className,
  ...props
}: ChatEntryProps) => {
  const time = new Date(timestamp);
  const title = time.toLocaleTimeString(locale, { timeStyle: 'full' });
  // Fall back to sensible display names when none is provided
  const displayName = name ?? (messageOrigin === 'remote' ? 'VoxPilot' : 'You');

  return (
    <li
      title={title}
      data-lk-message-origin={messageOrigin}
      className={cn('group flex w-full flex-col gap-0.5', className)}
      {...props}
    >
      <header
        className={cn(
          'flex items-center gap-2 text-xs',
          messageOrigin === 'local' ? 'flex-row-reverse' : 'flex-row'
        )}
        style={{ color: 'var(--color-muted-foreground)' }}
      >
        <strong className="font-medium">{displayName}</strong>
        <span className="opacity-0 transition-opacity ease-linear group-hover:opacity-100 font-mono">
          {hasBeenEdited && '(edited) '}
          {time.toLocaleTimeString(locale, { timeStyle: 'short' })}
        </span>
      </header>

      <span
        className={cn(
          'max-w-4/5 rounded-2xl px-3 py-2 text-sm leading-relaxed',
          messageOrigin === 'local'
            ? 'ml-auto'
            : 'mr-auto'
        )}
        style={
          messageOrigin === 'local'
            ? {
                backgroundColor: 'color-mix(in srgb, var(--color-primary) 12%, transparent)',
                color: 'var(--color-foreground)',
              }
            : {
                color: 'var(--color-foreground)',
              }
        }
      >
        {message}
      </span>
    </li>
  );
};
