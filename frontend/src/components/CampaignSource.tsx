import React, { useState } from 'react';
import { RefreshCw, ExternalLink } from 'lucide-react';
import { api } from '../api/client';
import { useWorkspace } from '../context/WorkspaceContext';
import { Alert, Badge } from './UI';
import type { Campaign } from '../api/types';
export default function CampaignSource({ campaign }: { campaign: Campaign }) {
  const { identity, settings } = useWorkspace();
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState('');
  if (!campaign.external_id) return null;
  const mapping = campaign.salesforce_mapping;
  async function refresh() {
    if (
      !window.confirm(
        'Refresh this draft from the current Salesforce source? The old version stays in history and existing approval will be invalidated.',
      )
    )
      return;
    setBusy(true);
    setError('');
    try {
      await api(
        '/integrations/salesforce/refresh/' +
          campaign.external_id +
          '?expected_version=' +
          campaign.version,
        'POST',
      );
      window.dispatchEvent(new Event('fairgate:campaigns'));
    } catch (e) {
      setError((e as Error).message);
    } finally {
      setBusy(false);
    }
  }
  return (
    <>
      <div className="source-bar">
        <span>
          <strong>Salesforce source</strong>
          <code>{campaign.external_id}</code>
        </span>
        <span>Content v{mapping?.content_version || '—'}</span>
        <Badge value={mapping?.sync_status || 'imported'} />
        <span>
          Last evidence sync:{' '}
          {mapping?.last_synced_at
            ? new Date(mapping.last_synced_at).toLocaleString()
            : 'not synced'}
        </span>
        <button
          className="btn secondary"
          disabled={
            busy || !identity.permissions.includes('import') || settings?.mode !== 'connected'
          }
          onClick={refresh}
        >
          <RefreshCw size={16} />
          {busy ? 'Refreshing…' : 'Refresh source'}
        </button>
      </div>
      <Alert error={error} />
    </>
  );
}
