import React from 'react';
import { cn } from '@/lib/utils';

interface ShimmerTextProps {
  children: React.ReactNode;
  className?: string;
}

/**
 * Animates text with a sweeping shimmer highlight.
 * Falls back to muted text colour when prefers-reduced-motion is set.
 */
export function ShimmerText({
  children,
  className,
  ref,
}: ShimmerTextProps & React.RefAttributes<HTMLSpanElement>) {
  return (
    <span
      ref={ref}
      className={cn('animate-text-shimmer inline-block', className)}
    >
      {children}
    </span>
  );
}

export default ShimmerText;
