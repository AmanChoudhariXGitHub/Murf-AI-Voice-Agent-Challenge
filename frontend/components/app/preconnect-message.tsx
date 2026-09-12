'use client';

import { AnimatePresence, motion } from 'motion/react';
import { type ReceivedChatMessage } from '@livekit/components-react';
import { ShimmerText } from '@/components/livekit/shimmer-text';
import { cn } from '@/lib/utils';

const MotionMessage = motion.create('p');

const VIEW_MOTION_PROPS = {
  variants: {
    visible: { opacity: 1, translateY: 0 },
    hidden: { opacity: 0, translateY: 6 },
  },
  initial: 'hidden',
  animate: 'visible',
  exit: 'hidden',
  transition: { duration: 0.35, ease: 'easeOut' as const },
};

interface PreConnectMessageProps {
  messages?: ReceivedChatMessage[];
  className?: string;
}

const HINTS = [
  'Speak naturally — no push-to-talk needed.',
  'Ask anything. VoxPilot is listening.',
  'Try asking what the time is.',
  'Questions, calculations, conversation — just talk.',
];

export function PreConnectMessage({ className, messages = [] }: PreConnectMessageProps) {
  // Cycle through hint texts so it doesn't feel static
  const hint = HINTS[0]; // could rotate on interval; keeping simple for now

  return (
    <AnimatePresence>
      {messages.length === 0 && (
        <MotionMessage
          {...VIEW_MOTION_PROPS}
          aria-hidden={messages.length > 0}
          className={cn('pointer-events-none text-center', className)}
        >
          <ShimmerText className="text-sm font-medium">{hint}</ShimmerText>
        </MotionMessage>
      )}
    </AnimatePresence>
  );
}
