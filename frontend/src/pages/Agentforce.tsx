import React, { useEffect, useState } from 'react';
import { Bot, MessageSquare, Send, Plus, ExternalLink } from 'lucide-react';
import { api, client } from '../api/client';
import type { Campaign, Conversation, IntegrationEvent } from '../api/types';
import { useWorkspace } from '../context/WorkspaceContext';
import { PageHeader, Panel, Alert, Badge } from '../components/UI';
import { Link } from 'react-router-dom';
export default function Agentforce() {
  const { identity, settings, selected, setSelected } = useWorkspace();
  const [campaigns, setCampaigns] = useState<Campaign[]>([]);
  const [conversation, setConversation] = useState<Conversation | null>(null);
  const [text, setText] = useState('');
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState('');
  const [events, setEvents] = useState<IntegrationEvent[]>([]);
  useEffect(() => {
    client
      .campaigns()
      .then(setCampaigns)
      .catch((e) => setError(e.message));
  }, []);
  async function perform(fn: () => Promise<Conversation>) {
    setBusy(true);
    setError('');
    try {
      setConversation(await fn());
      const e = await api<{ events: IntegrationEvent[] }>('/integrations/events');
      setEvents(
        e.events.filter((x) => x.operation === 'agent_action' || x.operation === 'agent_message'),
      );
    } catch (e) {
      setError((e as Error).message);
    } finally {
      setBusy(false);
    }
  }
  const available =
    identity.authenticated &&
    identity.permissions.includes('chat') &&
    settings?.agentforce_configured;
  return (
    <>
      <PageHeader
        title="Agentforce Workspace"
        description="Real Salesforce conversations grounded in persisted campaign actions."
      />
      <Alert error={error} />
      <div className="agentforce-layout">
        <Panel
          title="FAIRGATE Governance Agent"
          description="Salesforce Agent API · no scripted or synthetic responses"
          actions={<Badge value={conversation?.status || 'not_connected'} />}
        >
          <div className="chat-context">
            <select
              aria-label="Agent campaign context"
              value={selected}
              disabled={!!conversation && conversation.status === 'active'}
              onChange={(e) => setSelected(Number(e.target.value))}
            >
              {campaigns.map((c) => (
                <option key={c.id} value={c.id}>
                  {c.name} · v{c.version}
                </option>
              ))}
            </select>
            <button
              className="btn secondary"
              disabled={!available || busy || conversation?.status === 'active'}
              onClick={() =>
                perform(() =>
                  api<Conversation>('/agentforce/sessions', 'POST', { campaign_id: selected }),
                )
              }
            >
              <Plus size={16} />
              Start session
            </button>
            {conversation?.status === 'active' && (
              <button
                className="btn secondary"
                disabled={busy}
                onClick={async () => {
                  try {
                    await api('/agentforce/sessions/' + conversation.id, 'DELETE');
                    setConversation({ ...conversation, status: 'ended' });
                  } catch (e) {
                    setError((e as Error).message);
                  }
                }}
              >
                End session
              </button>
            )}
          </div>
          <div className="chat-messages" aria-live="polite">
            {!conversation?.messages.length && (
              <div className="empty">
                <Bot size={38} />
                <h3>
                  {available
                    ? 'Start an authorized Agentforce conversation'
                    : 'Agentforce is unavailable'}
                </h3>
                <p>
                  {available
                    ? 'Once connected, replies come from the actual activated Salesforce agent.'
                    : 'An authorized Salesforce session, activated agent, Agent API access, and server configuration are required. No substitute assistant is running.'}
                </p>
              </div>
            )}
            {conversation?.messages.map((m) => (
              <div className={'chat-message ' + m.role} key={m.id}>
                <span className="message-author">
                  {m.role === 'user' ? identity.name : 'FAIRGATE Governance Agent'}
                </span>
                <p>{m.text}</p>
                <small>{new Date(m.timestamp).toLocaleTimeString()}</small>
              </div>
            ))}
          </div>
          <form
            className="chat-composer"
            onSubmit={(e) => {
              e.preventDefault();
              const prompt = text;
              setText('');
              perform(() =>
                api<Conversation>(
                  '/agentforce/sessions/' + conversation!.id + '/messages',
                  'POST',
                  { text: prompt },
                ),
              );
            }}
          >
            <textarea
              aria-label="Message Agentforce"
              placeholder="Ask about a campaign, finding, or approval policy…"
              value={text}
              maxLength={5000}
              rows={2}
              onChange={(e) => setText(e.target.value)}
              disabled={!conversation || conversation.status !== 'active' || busy}
            />
            <button
              className="btn"
              disabled={!text.trim() || busy || conversation?.status !== 'active'}
            >
              <Send size={17} />
              {busy ? 'Waiting for Salesforce…' : 'Send'}
            </button>
          </form>
        </Panel>
        <div>
          <Panel title="Authorized capabilities">
            <div className="info-content">
              <ul>
                {[
                  'Retrieve campaign context',
                  'Run a governance audit',
                  'Check persisted audit status',
                  'Explain actual findings',
                  'Recommend corrections',
                  'Compare campaign versions',
                  'Check human review eligibility',
                ].map((x) => (
                  <li key={x}>{x}</li>
                ))}
              </ul>
              <p>The agent cannot approve, apply changes, forge consent, or send communications.</p>
              <Link className="text-button" to={'/campaigns/' + selected}>
                Open campaign review
              </Link>
            </div>
          </Panel>
          <Panel
            title="Recorded action activity"
            description="Only backend integration events are shown."
          >
            <div className="event-list">
              {events.map((e) => (
                <div key={e.id}>
                  <span>
                    <strong>{e.operation}</strong>
                    <small>{String(e.details.action || e.status)}</small>
                  </span>
                </div>
              ))}
              {!events.length && <div className="empty">No tool execution recorded.</div>}
            </div>
          </Panel>
        </div>
      </div>
    </>
  );
}
