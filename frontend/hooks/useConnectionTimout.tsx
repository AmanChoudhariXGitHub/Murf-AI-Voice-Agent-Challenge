import { useEffect } from 'react';
import { type AgentState, useRoomContext, useVoiceAssistant } from '@livekit/components-react';
import { toastAlert } from '@/components/livekit/alert-toast';

function isAgentAvailable(agentState: AgentState) {
  return agentState === 'listening' || agentState === 'thinking' || agentState === 'speaking';
}

/**
 * Disconnects and shows a toast if the agent hasn't joined within `timeout` ms.
 * Default: 30 s — generous enough for cold starts but fast enough to surface errors.
 */
export function useConnectionTimeout(timeout = 30_000) {
  const room = useRoomContext();
  const { state: agentState } = useVoiceAssistant();

  useEffect(() => {
    const timer = setTimeout(() => {
      if (!isAgentAvailable(agentState)) {
        const reason =
          agentState === 'connecting'
            ? 'The agent didn't join in time. Check that the backend is running.'
            : 'The agent connected but didn't finish starting up.';

        toastAlert({
          title: 'Connection timed out',
          description: (
            <p className="w-full">
              {reason}{' '}
              <a
                target="_blank"
                rel="noopener noreferrer"
                href="https://docs.livekit.io/agents/start/voice-ai/"
                className="whitespace-nowrap underline"
              >
                See the quickstart guide.
              </a>
            </p>
          ),
        });

        room.disconnect();
      }
    }, timeout);

    return () => clearTimeout(timer);
  }, [agentState, room, timeout]);
}
