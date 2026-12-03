import React from 'react';
import { useWorkspace } from '../context/WorkspaceContext';
import { PageHeader, Panel, Badge } from '../components/UI';
export default function Settings() {
  const { settings, identity } = useWorkspace();
  return (
    <>
      <PageHeader
        title="Settings & Diagnostics"
        description="Server policy, identity boundaries and integration configuration without exposing secrets."
      />
      <div className="enterprise-two">
        <Panel title="Environment">
          <dl className="details-grid">
            <dt>Mode</dt>
            <dd>
              <Badge value={settings?.mode || 'loading'} />
            </dd>
            <dt>Authentication</dt>
            <dd>{settings?.authentication}</dd>
            <dt>Current identity</dt>
            <dd>
              {identity.name || 'Not signed in'} {identity.simulated ? '(simulated)' : ''}
            </dd>
            <dt>Authorized permissions</dt>
            <dd>{identity.permissions.join(', ') || 'None'}</dd>
            <dt>Salesforce configured</dt>
            <dd>{String(settings?.salesforce_configured || false)}</dd>
            <dt>Agent ID configured</dt>
            <dd>{String(settings?.agentforce_configured || false)}</dd>
            <dt>External writes</dt>
            <dd>{settings?.write_enabled ? 'Approved evidence only' : 'Disabled'}</dd>
            <dt>Message delivery</dt>
            <dd>Not implemented; always disabled</dd>
          </dl>
        </Panel>
        <Panel title="Deterministic policy">
          <div className="info-content">
            <p>
              Consent, version validity, reviewer authorization and hard blocking policies cannot be
              overridden by an agent response.
            </p>
            <div className="risk-breakdown">
              {Object.entries(settings?.policy || {}).map(([key, value]) => (
                <div key={key}>
                  <span>{key}</span>
                  <strong>{value}</strong>
                </div>
              ))}
            </div>
            <p>
              These settings are read-only in the browser. Changes require a reviewed server
              configuration or policy code change and regression tests.
            </p>
          </div>
        </Panel>
      </div>
      <Panel title="Configuration workflow">
        <div className="info-content">
          <p>
            Run <code>.venv/bin/python scripts/configure.py</code> locally to configure your ECA
            client, org identifier, secure cookie behavior, and encrypted session storage. Enter
            secrets in that terminal only.
          </p>
          <p>
            Use Salesforce Setup to authorize permissions and Named Credentials. Never paste
            passwords, private keys, refresh tokens or verification codes into chat.
          </p>
          <p>
            Development uses one backend worker. Demo and connected databases remain isolated.
            Review <code>docs/security.md</code> and <code>docs/salesforce.md</code> before exposing
            any HTTPS bridge.
          </p>
          <a href="/api/health" className="text-button">
            API health diagnostics
          </a>
        </div>
      </Panel>
    </>
  );
}
