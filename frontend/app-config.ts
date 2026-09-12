export interface AppConfig {
  pageTitle: string;
  pageDescription: string;
  companyName: string;

  supportsChatInput: boolean;
  supportsVideoInput: boolean;
  supportsScreenShare: boolean;
  isPreConnectBufferEnabled: boolean;

  logo: string;
  startButtonText: string;
  accent?: string;
  logoDark?: string;
  accentDark?: string;

  // for LiveKit Cloud Sandbox
  sandboxId?: string;
  agentName?: string;
}

export const APP_CONFIG_DEFAULTS: AppConfig = {
  companyName: 'VoxPilot',
  pageTitle: 'VoxPilot — Real-Time AI Voice Agent',
  pageDescription:
    'Real-time, low-latency AI voice conversations in the browser. Deepgram STT → Groq GPT-OSS 120B → Murf Falcon TTS, streamed over WebRTC.',

  supportsChatInput: true,
  supportsVideoInput: false,
  supportsScreenShare: false,
  isPreConnectBufferEnabled: true,

  logo: '/voxpilot-logo.svg',
  accent: '#6366f1',        // indigo-500 — distinct from LiveKit blue, readable on both themes
  logoDark: '/voxpilot-logo.svg',
  accentDark: '#818cf8',    // indigo-400 — slightly lighter for dark backgrounds
  startButtonText: 'Start conversation',

  sandboxId: undefined,
  agentName: undefined,
};
