'use client';

import { useEffect, useRef, useState } from 'react';
import { AnimatePresence, motion } from 'motion/react';
import { Button } from '@/components/livekit/button';

// ── Animated soundwave illustration ──────────────────────────────────────────

function SoundwaveIllustration({ active }: { active: boolean }) {
  const bars = [
    { height: 24, delay: 0 },
    { height: 40, delay: 0.08 },
    { height: 56, delay: 0.16 },
    { height: 48, delay: 0.24 },
    { height: 64, delay: 0.1 },
    { height: 48, delay: 0.32 },
    { height: 56, delay: 0.04 },
    { height: 40, delay: 0.2 },
    { height: 24, delay: 0.28 },
  ];

  return (
    <div className="flex items-center justify-center gap-[5px]" style={{ height: 80 }}>
      {bars.map((bar, i) => (
        <motion.div
          key={i}
          className="w-[5px] rounded-full"
          style={{ backgroundColor: 'var(--color-primary)' }}
          animate={
            active
              ? {
                  height: [
                    bar.height * 0.4,
                    bar.height,
                    bar.height * 0.6,
                    bar.height * 0.9,
                    bar.height * 0.4,
                  ],
                  opacity: [0.5, 1, 0.7, 1, 0.5],
                }
              : { height: bar.height * 0.25, opacity: 0.3 }
          }
          transition={
            active
              ? {
                  duration: 1.2,
                  repeat: Infinity,
                  delay: bar.delay,
                  ease: 'easeInOut',
                }
              : { duration: 0.4, ease: 'easeOut' }
          }
        />
      ))}
    </div>
  );
}

// ── Pipeline badge ────────────────────────────────────────────────────────────

function PipelineBadge() {
  const steps = ['Deepgram STT', 'Groq GPT-OSS 120B', 'Murf Falcon TTS'];
  return (
    <div className="flex flex-wrap items-center justify-center gap-1.5">
      {steps.map((step, i) => (
        <span key={step} className="flex items-center gap-1.5">
          <span
            className="rounded-full border px-2.5 py-0.5 font-mono text-[10px] font-semibold tracking-wide"
            style={{
              borderColor: 'var(--color-border)',
              color: 'var(--color-muted-foreground)',
              backgroundColor: 'var(--color-muted)',
            }}
          >
            {step}
          </span>
          {i < steps.length - 1 && (
            <span style={{ color: 'var(--color-muted-foreground)', fontSize: 10 }}>→</span>
          )}
        </span>
      ))}
    </div>
  );
}

// ── Capability chips ──────────────────────────────────────────────────────────

function CapabilityChips() {
  const chips = [
    { label: 'No push-to-talk' },
    { label: 'Multilingual' },
    { label: 'Sub-500ms latency' },
    { label: 'Context-aware turns' },
  ];

  return (
    <div className="flex flex-wrap justify-center gap-2">
      {chips.map(({ label }) => (
        <span
          key={label}
          className="rounded-full px-3 py-1 text-xs font-medium"
          style={{
            backgroundColor: 'color-mix(in srgb, var(--color-primary) 10%, transparent)',
            color: 'var(--color-primary)',
          }}
        >
          {label}
        </span>
      ))}
    </div>
  );
}

// ── Main welcome view ─────────────────────────────────────────────────────────

interface WelcomeViewProps {
  startButtonText: string;
  onStartCall: () => void;
}

export const WelcomeView = ({
  startButtonText,
  onStartCall,
  ref,
}: React.ComponentProps<'div'> & WelcomeViewProps) => {
  const [hovered, setHovered] = useState(false);
  const [pulsing, setPulsing] = useState(false);

  // Auto-pulse the waveform every few seconds to hint at interactivity
  useEffect(() => {
    const pulse = () => {
      setPulsing(true);
      setTimeout(() => setPulsing(false), 2000);
    };
    pulse();
    const id = setInterval(pulse, 5000);
    return () => clearInterval(id);
  }, []);

  return (
    <div ref={ref} className="w-full">
      <section className="flex flex-col items-center justify-center gap-8 px-6 text-center">
        {/* Waveform */}
        <div
          className="cursor-pointer select-none"
          onMouseEnter={() => setHovered(true)}
          onMouseLeave={() => setHovered(false)}
          onClick={onStartCall}
          role="button"
          tabIndex={0}
          aria-label="Start a voice conversation"
          onKeyDown={(e) => e.key === 'Enter' && onStartCall()}
        >
          <SoundwaveIllustration active={hovered || pulsing} />
        </div>

        {/* Headline */}
        <div className="max-w-sm space-y-3">
          <h1
            className="text-3xl leading-tight font-semibold tracking-tight"
            style={{ color: 'var(--color-foreground)' }}
          >
            VoxPilot
          </h1>
          <p
            className="text-base leading-relaxed"
            style={{ color: 'var(--color-muted-foreground)' }}
          >
            Real-time AI voice conversations — no typing required.
          </p>
        </div>

        {/* Capability chips */}
        <CapabilityChips />

        {/* CTA */}
        <div className="flex flex-col items-center gap-3">
          <Button
            variant="primary"
            size="lg"
            onClick={onStartCall}
            onMouseEnter={() => setHovered(true)}
            onMouseLeave={() => setHovered(false)}
            className="w-56 font-semibold tracking-wide"
          >
            {startButtonText}
          </Button>
          <p className="text-xs" style={{ color: 'var(--color-muted-foreground)' }}>
            Microphone access required
          </p>
        </div>

        {/* Tech pipeline */}
        <PipelineBadge />
      </section>
    </div>
  );
};
