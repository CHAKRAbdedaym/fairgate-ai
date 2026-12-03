import React, { useEffect, useState } from 'react';
import { Link } from 'react-router-dom';
import {
  Megaphone,
  ShieldAlert,
  Scale,
  ScanLine,
  Activity,
  Plug,
  Bot,
  ShieldCheck,
} from 'lucide-react';
import {
  ResponsiveContainer,
  BarChart,
  Bar,
  XAxis,
  YAxis,
  Tooltip,
  Cell,
  LineChart,
  Line,
  CartesianGrid,
} from 'recharts';
import { client } from '../api/client';
import type { Dashboard, IntegrationStatus } from '../api/types';
import { PageHeader, Panel, Badge, Alert, Loading } from '../components/UI';
export default function Overview() {
  const [data, setData] = useState<Dashboard | null>(null);
  const [integration, setIntegration] = useState<IntegrationStatus | null>(null);
  const [error, setError] = useState('');
  useEffect(() => {
    Promise.all([client.dashboard(), client.integrations()])
      .then(([d, i]) => {
        setData(d);
        setIntegration(i);
      })
      .catch((e) => setError(e.message));
  }, []);
  return (
    <>
      <PageHeader
        title="Governance overview"
        description="Campaign risk, review decisions, and integration readiness in one workspace."
        actions={
          <Link className="btn" to="/demo">
            Open Live Demo
          </Link>
        }
      />
      <Alert error={error} />
      {!data ? (
        <Loading />
      ) : (
        <>
          <div className="enterprise-metrics">
            {[
              [Megaphone, 'Total campaigns', data.campaign_count],
              [ShieldAlert, 'Requiring attention', data.requiring_attention],
              [ShieldAlert, 'Blocked campaigns', data.blocked_campaigns],
              [Scale, 'Pending approvals', data.approval_queue],
            ].map(([Icon, label, value]) => {
              const I = Icon as typeof Activity;
              return (
                <div className="metric panel" key={String(label)}>
                  <div>
                    <span>{String(label)}</span>
                    <I size={20} />
                  </div>
                  <strong>{Number(value)}</strong>
                  <small>From persisted campaign state</small>
                </div>
              );
            })}
          </div>
          <div className="enterprise-two">
            <Panel
              title="Campaign watchlist"
              description="Open a campaign to inspect its current audited version."
              actions={
                <Link to="/campaigns" className="text-button">
                  Manage campaigns
                </Link>
              }
            >
              <div className="table-scroll">
                <table>
                  <thead>
                    <tr>
                      <th>Campaign</th>
                      <th>Audience</th>
                      <th>Risk</th>
                      <th>Status</th>
                    </tr>
                  </thead>
                  <tbody>
                    {data.recent_campaigns.map((c) => (
                      <tr key={c.id}>
                        <td>
                          <Link to={'/campaigns/' + c.id} className="record-link">
                            {c.name}
                          </Link>
                          <small>
                            Version {c.version} · {c.external_id ? 'Salesforce' : 'Synthetic demo'}
                          </small>
                        </td>
                        <td>{c.recipient_count}</td>
                        <td>
                          {c.latest_audit?.status === 'completed' ? c.latest_audit.risk_score : '—'}
                        </td>
                        <td>
                          <Badge value={c.status} />
                        </td>
                      </tr>
                    ))}
                  </tbody>
                </table>
              </div>
            </Panel>
            <Panel
              title="Risk distribution"
              description="Latest completed campaign audits; internal policy indicator."
            >
              <div className="enterprise-chart">
                <ResponsiveContainer width="100%" height={235}>
                  <BarChart data={data.risk_distribution}>
                    <CartesianGrid strokeDasharray="3 3" vertical={false} stroke="#e2e8f0" />
                    <XAxis dataKey="name" />
                    <YAxis allowDecimals={false} />
                    <Tooltip />
                    <Bar dataKey="value" isAnimationActive={false} radius={[4, 4, 0, 0]}>
                      {['#13866c', '#c68a1a', '#c74545'].map((c) => (
                        <Cell key={c} fill={c} />
                      ))}
                    </Bar>
                  </BarChart>
                </ResponsiveContainer>
              </div>
            </Panel>
          </div>
          <div className="enterprise-two">
            <Panel
              title="Audit risk trend"
              description="Actual completed executions, including re-audits."
            >
              {data.governance_trends.length ? (
                <div className="enterprise-chart">
                  <ResponsiveContainer width="100%" height={230}>
                    <LineChart data={data.governance_trends}>
                      <CartesianGrid stroke="#e2e8f0" strokeDasharray="3 3" />
                      <XAxis dataKey="audit_id" />
                      <YAxis domain={[0, 100]} />
                      <Tooltip />
                      <Line
                        type="linear"
                        dataKey="risk"
                        stroke="#2463a8"
                        strokeWidth={2}
                        isAnimationActive={false}
                      />
                    </LineChart>
                  </ResponsiveContainer>
                </div>
              ) : (
                <div className="empty">Run an audit to build a trend.</div>
              )}
            </Panel>
            <Panel
              title="Integration readiness"
              description="Configuration and live verification are separate states."
            >
              <div className="health-list">
                <div>
                  <Plug />
                  <span>
                    <strong>Salesforce CRM</strong>
                    <p>{integration?.salesforce.status}</p>
                  </span>
                  <Badge value={integration?.salesforce.state || 'not_configured'} />
                </div>
                <div>
                  <Bot />
                  <span>
                    <strong>Agentforce</strong>
                    <p>{integration?.agentforce.status}</p>
                  </span>
                  <Link className="text-button" to="/agentforce">
                    Workspace
                  </Link>
                </div>
                <div>
                  <ShieldCheck />
                  <span>
                    <strong>Human governance</strong>
                    <p>Approval never sends marketing communications.</p>
                  </span>
                </div>
              </div>
            </Panel>
          </div>
          <Panel
            title="Recent activity"
            description="Stored application history; not a cryptographically immutable log."
          >
            <div className="event-list">
              {data.activity.map((e) => (
                <div key={e.id}>
                  <Activity size={16} />
                  <span>
                    <strong>{e.event_type.replaceAll('_', ' ')}</strong>
                    <small>
                      Campaign {e.campaign_id} ·{' '}
                      {String(e.details.agent || e.details.reviewer || 'Backend event')}
                    </small>
                  </span>
                  <time>{new Date(e.timestamp).toLocaleString()}</time>
                </div>
              ))}
            </div>
          </Panel>
        </>
      )}
    </>
  );
}
