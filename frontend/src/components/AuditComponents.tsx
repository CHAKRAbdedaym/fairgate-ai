import React from 'react';
import {
  ShieldCheck,
  LayoutDashboard,
  Megaphone,
  ScanLine,
  WandSparkles,
  Scale,
  History,
  Plug,
  Play,
  ArrowUpRight,
  ArrowRight,
  Plus,
  Search,
  ChevronDown,
  Check,
  CheckCircle2,
  Circle,
  Loader2,
  AlertTriangle,
  X,
  Mail,
  Users,
  Globe2,
  LockKeyhole,
  RotateCcw,
  FileCheck2,
  Sparkles,
  Activity,
  PanelLeftClose,
  ExternalLink,
  Send,
  Eye,
  Pencil,
  GitCompareArrows,
  Ban,
  Info,
  CheckCheck,
  Fingerprint,
} from 'lucide-react';
import { Badge } from './UI';
type Row = Record<string, any>;
const human = (s: string = '') => s.replaceAll('_', ' ');
const date = (s: string) => new Date(s).toLocaleString();
const agentInfo = [
  ['Consent Guardian', 'Audience permissions', Users],
  ['Claim Verifier', 'Evidence & accuracy', ShieldCheck],
  ['Inclusion Auditor', 'Language & access', Globe2],
  ['Remediation Coordinator', 'Safer campaign drafts', WandSparkles],
  ['Governance Gate', 'Human accountability', LockKeyhole],
];

export function risk(a: Row | undefined, large = false) {
  const score = a?.status === 'completed' ? a.risk_score : null;
  return (
    <div
      className={'risk-ring ' + (large ? 'large' : '')}
      style={
        {
          '--score': score || 0,
          '--risk':
            score === null
              ? '#3b465e'
              : score >= 60
                ? '#fb8768'
                : score >= 25
                  ? '#f2c663'
                  : '#6de1bd',
        } as React.CSSProperties
      }
    >
      <div>
        <strong>{score ?? '—'}</strong>
        <span>{score === null ? 'NOT AUDITED' : '/ 100'}</span>
      </div>
    </div>
  );
}

export function findings(a: Row | undefined, expanded = false) {
  return (
    <div className="findings-list">
      {a?.findings?.map((f: Row) => (
        <details className="finding" key={f.id} open={expanded || undefined}>
          <summary>
            <span className={'severity-dot ' + f.severity} />
            <div>
              <strong>{f.title}</strong>
              <span>
                {f.agent_type} <i>·</i> {f.affected_count} affected <i>·</i> {f.rule_id}
              </span>
            </div>
            <Badge value={f.severity} />
            <ChevronDown size={15} />
          </summary>
          <div className="finding-body">
            <p>{f.explanation}</p>
            <div className="evidence">
              <Fingerprint size={15} />
              <code>
                {f.evidence.quote
                  ? `“${f.evidence.quote}” · ${f.evidence.locale}`
                  : f.evidence.preferred_language
                    ? `${f.affected_count} contacts prefer ${f.evidence.preferred_language.toUpperCase()} · Available: ${f.evidence.available_languages.join(', ').toUpperCase()}`
                    : f.evidence.recipient_ids
                      ? `Stored recipient IDs: ${f.evidence.recipient_ids.join(', ')}`
                      : JSON.stringify(f.evidence)}
              </code>
            </div>
            <p className="recommendation">
              <WandSparkles size={14} />
              {f.recommendation}
            </p>
            <small>
              Risk contribution: +{f.risk_contribution} points{' '}
              {f.blocking ? '· Blocks approval' : ''}
              {f.evidence.reference ? ` · Supplied evidence: ${f.evidence.reference}` : ''}
            </small>
          </div>
        </details>
      ))}
      {!a?.findings?.length && (
        <div className="empty">
          <CheckCircle2 size={25} />
          <p>
            {a?.status === 'completed'
              ? 'No policy findings in this audited version.'
              : 'Run an audit to inspect campaign policy risks.'}
          </p>
        </div>
      )}
    </div>
  );
}

export function agentsPanel(a: Row | undefined) {
  return (
    <div className="agent-pipeline">
      {agentInfo.map(([name, desc, Icon], i) => {
        const state = a?.agent_states?.[name as string] || 'waiting';
        const Comp = Icon as typeof Users;
        return (
          <React.Fragment key={name as string}>
            <div className={'agent ' + state}>
              <div className="agent-symbol">
                <Comp size={23} />
                <span>
                  {state === 'completed' ? (
                    <Check size={10} />
                  ) : state === 'running' ? (
                    <Loader2 className="spin" size={10} />
                  ) : (
                    <Circle size={8} />
                  )}
                </span>
              </div>
              <strong>{name as string}</strong>
              <small>{desc as string}</small>
              <div className="agent-state">
                {state === 'completed' ? (
                  <CheckCircle2 size={11} />
                ) : state === 'running' ? (
                  <Loader2 className="spin" size={11} />
                ) : (
                  <Circle size={9} />
                )}{' '}
                {human(state)}
              </div>
            </div>
            {i < 4 && <div className="agent-connector" />}
          </React.Fragment>
        );
      })}
    </div>
  );
}

export function trail(events: Row[], limit = 10) {
  return (
    <div className="timeline">
      {events.slice(0, limit).map((e) => (
        <div className="timeline-item" key={e.id}>
          <span className={'timeline-node ' + (e.event_type === 'human_approved' ? 'mint' : '')} />
          <div>
            <strong>{human(e.event_type)}</strong>
            <p>
              {e.details.agent ||
                e.details.reviewer ||
                e.details.message ||
                (e.details.version
                  ? `Campaign version ${e.details.version}`
                  : 'Persistent backend event')}
              {e.details.risk_score !== undefined ? ` · Risk ${e.details.risk_score}/100` : ''}
            </p>
          </div>
          <time>{date(e.timestamp)}</time>
        </div>
      ))}
      {!events.length && <p className="empty">No events recorded.</p>}
    </div>
  );
}
