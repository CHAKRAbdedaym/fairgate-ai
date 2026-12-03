import React, { useEffect, useState } from 'react';
import { api, client } from '../api/client';
import type {
  CrmCampaign,
  IntegrationStatus,
  IntegrationEvent,
  Mapping,
  Approval,
} from '../api/types';
import { useWorkspace } from '../context/WorkspaceContext';
import { PageHeader, Panel, Alert, Badge } from '../components/UI';
import { Plug, CheckCircle2, RefreshCw, Download, LogOut, LockKeyhole } from 'lucide-react';
interface Check {
  connected: boolean;
  state: string;
  message?: string;
  identity?: string;
  organization?: { Name: string; Id: string; OrganizationType: string };
  permissions?: { object: string; read: boolean; create: boolean; update: boolean }[];
  checked_at?: string;
  limits?: Record<string, { Max: number; Remaining: number }>;
}
export default function Integrations() {
  const { identity, settings } = useWorkspace();
  const [status, setStatus] = useState<IntegrationStatus | null>(null);
  const [check, setCheck] = useState<Check | null>(null);
  const [crm, setCrm] = useState<CrmCampaign[]>([]);
  const [events, setEvents] = useState<IntegrationEvent[]>([]);
  const [mappings, setMappings] = useState<Mapping[]>([]);
  const [approvals, setApprovals] = useState<Approval[]>([]);
  const [error, setError] = useState('');
  const [notice, setNotice] = useState('');
  const [busy, setBusy] = useState(false);
  const [search, setSearch] = useState('');
  async function load() {
    setStatus(await client.integrations());
    if (settings?.mode === 'demo' || identity.authenticated) {
      const [e, p] = await Promise.all([
        api<{ events: IntegrationEvent[]; mappings: Mapping[] }>('/integrations/events'),
        client.approvals(),
      ]);
      setEvents(e.events);
      setMappings(e.mappings);
      setApprovals(p);
    }
  }
  useEffect(() => {
    load().catch((e) => setError(e.message));
  }, [identity.authenticated, settings?.mode]);
  async function run(fn: () => Promise<void>) {
    setBusy(true);
    setError('');
    setNotice('');
    try {
      await fn();
      await load();
    } catch (e) {
      setError((e as Error).message);
    } finally {
      setBusy(false);
    }
  }
  const real = identity.authenticated && settings?.mode === 'connected';
  const can = (p: string) => real && identity.permissions.includes(p);
  return (
    <>
      <PageHeader
        title="Salesforce Integration Center"
        description="Authenticated CRM access, explicit imports, and approved governance evidence synchronization."
        actions={
          real ? (
            <button
              className="btn secondary"
              onClick={() =>
                run(async () => {
                  await api('/auth/logout', 'POST');
                  window.location.assign('/');
                })
              }
            >
              <LogOut size={17} />
              Disconnect
            </button>
          ) : (
            <button
              className="btn"
              disabled={!status?.settings.salesforce_configured || settings?.mode !== 'connected'}
              title="Salesforce sign-in requires the isolated connected environment."
              onClick={() => window.location.assign('/api/auth/login')}
            >
              Sign in with Salesforce
            </button>
          )
        }
      />
      <Alert error={error} />
      {notice && (
        <div className="success-notice" role="status">
          {notice}
        </div>
      )}
      <div className="enterprise-two">
        <Panel
          title="Connection health"
          description="Connected is displayed only after a successful authenticated API check."
        >
          <div className="integration-summary">
            <Plug size={30} />
            <div>
              <h3>{check?.connected ? check.organization?.Name : 'Salesforce Not Connected'}</h3>
              <p>{check?.message || status?.salesforce.status || 'Checking configuration…'}</p>
              <Badge value={check?.state || status?.salesforce.state || 'not_configured'} />
              {check?.checked_at && (
                <small>Verified at {new Date(check.checked_at).toLocaleString()}</small>
              )}
            </div>
          </div>
          <div className="panel-actions">
            <button
              className="btn"
              disabled={!real || busy}
              onClick={() =>
                run(async () => setCheck(await api<Check>('/integrations/salesforce/test', 'POST')))
              }
            >
              <RefreshCw size={16} />
              Test Connection
            </button>
          </div>
          {real && (
            <dl className="details-grid">
              <dt>Authenticated user</dt>
              <dd>{identity.name}</dd>
              <dt>Organization ID</dt>
              <dd>{identity.organization_id}</dd>
              <dt>Permissions</dt>
              <dd>{identity.permissions.join(', ')}</dd>
              <dt>Writeback policy</dt>
              <dd>
                {settings?.write_enabled
                  ? 'Explicit approved-only sync enabled'
                  : 'Disabled on server'}
              </dd>
            </dl>
          )}
        </Panel>
        <Panel
          title="Operational boundaries"
          description="Local and connected environments are deliberately isolated."
        >
          <div className="info-content">
            <p>
              <strong>
                {settings?.mode === 'demo'
                  ? 'Demo Mode — Synthetic Data'
                  : 'Connected mode — Salesforce identities'}
              </strong>
            </p>
            <p>
              Standard CRM Campaigns are not Marketing Cloud Journeys. Versioned copy is mapped from{' '}
              <code>Fairgate_Content__c</code>; affirmative consent comes from{' '}
              <code>Fairgate_Consent__c</code>.
            </p>
            <p>
              Agentforce is {status?.agentforce.status}. No fallback chat replies are generated.
            </p>
            <p>
              Authentication and permission assignments must succeed before import, review, or
              writeback. No marketing messages are sent.
            </p>
          </div>
        </Panel>
      </div>
      {check?.permissions && (
        <Panel
          title="Observed object permissions"
          description="From the real Salesforce describe API for the authenticated user."
        >
          <div className="table-scroll">
            <table>
              <thead>
                <tr>
                  <th>Object</th>
                  <th>Query</th>
                  <th>Create</th>
                  <th>Update</th>
                </tr>
              </thead>
              <tbody>
                {check.permissions.map((p) => (
                  <tr key={p.object}>
                    <td>{p.object}</td>
                    <td>{String(p.read)}</td>
                    <td>{String(p.create)}</td>
                    <td>{String(p.update)}</td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        </Panel>
      )}
      <Panel
        title="Import Salesforce campaigns"
        description="Imports and refreshes are explicit. A refresh preserves the previous state in version history."
        actions={
          <button
            className="btn secondary"
            disabled={!can('import') || busy}
            onClick={() => run(async () => setCrm(await client.crmCampaigns()))}
          >
            Load authorized campaigns
          </button>
        }
      >
        <div className="toolbar">
          <input
            aria-label="Search Salesforce campaigns"
            placeholder="Search Salesforce campaigns"
            value={search}
            onChange={(e) => setSearch(e.target.value)}
          />
        </div>
        <div className="table-scroll">
          <table>
            <thead>
              <tr>
                <th>Campaign</th>
                <th>Salesforce ID</th>
                <th>Status</th>
                <th>Import</th>
              </tr>
            </thead>
            <tbody>
              {crm
                .filter((c) => c.Name.toLowerCase().includes(search.toLowerCase()))
                .map((c) => {
                  const mapped = mappings.find((m) => m.external_id === c.Id);
                  return (
                    <tr key={c.Id}>
                      <td>{c.Name}</td>
                      <td>
                        <code>{c.Id}</code>
                      </td>
                      <td>
                        <Badge value={mapped ? 'imported' : c.Status} />
                      </td>
                      <td>
                        <button
                          className="btn secondary"
                          disabled={!!mapped || busy || !can('import')}
                          onClick={() =>
                            run(async () => {
                              await api('/integrations/salesforce/import/' + c.Id, 'POST');
                              setNotice(
                                'Authorized CRM campaign imported with actual content and consent evidence.',
                              );
                            })
                          }
                        >
                          <Download size={15} />
                          Import
                        </button>
                      </td>
                    </tr>
                  );
                })}
            </tbody>
          </table>
          {!crm.length && (
            <div className="empty">
              {real
                ? 'Load campaigns available to your Salesforce user.'
                : 'Sign in to an authorized Developer Edition. Local synthetic data is not presented as Salesforce records.'}
            </div>
          )}
        </div>
      </Panel>
      <Panel
        title="Approved evidence writeback"
        description="Requires current human approval, current Salesforce source, and reviewer sync permission."
      >
        <div className="table-scroll">
          <table>
            <thead>
              <tr>
                <th>Approval</th>
                <th>Version</th>
                <th>Reviewer</th>
                <th>Decision</th>
                <th>Sync</th>
              </tr>
            </thead>
            <tbody>
              {approvals.map((p) => (
                <tr key={p.id}>
                  <td>
                    Campaign #{p.campaign_id} · Audit #{p.audit_id}
                  </td>
                  <td>{p.campaign_version}</td>
                  <td>{p.reviewer}</td>
                  <td>
                    <Badge value={p.decision} />
                  </td>
                  <td>
                    <button
                      className="btn secondary"
                      disabled={
                        !can('sync') ||
                        p.decision !== 'approved' ||
                        !settings?.write_enabled ||
                        busy
                      }
                      onClick={() =>
                        run(async () => {
                          await api('/integrations/salesforce/export/' + p.id, 'POST');
                          setNotice(
                            'Salesforce accepted the governance transaction. No campaign activation or messages occurred.',
                          );
                        })
                      }
                    >
                      Synchronize evidence
                    </button>
                  </td>
                </tr>
              ))}
            </tbody>
          </table>
          {!approvals.length && <div className="empty">No human decisions recorded yet.</div>}
        </div>
      </Panel>
      <Panel title="Synchronization activity">
        <div className="event-list">
          {events.map((e) => (
            <div key={e.id}>
              <RefreshCw size={16} />
              <span>
                <strong>{e.operation}</strong>
                <small>
                  {e.actor} · Campaign {e.campaign_id || '—'}
                </small>
              </span>
              <Badge value={e.status} />
              <time>{new Date(e.timestamp).toLocaleString()}</time>
            </div>
          ))}
          {!events.length && <div className="empty">No external operation has been recorded.</div>}
        </div>
      </Panel>
    </>
  );
}
