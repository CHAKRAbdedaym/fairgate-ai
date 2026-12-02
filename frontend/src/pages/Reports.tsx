import React, { useEffect, useState } from 'react';
import { FileDown, FileJson } from 'lucide-react';
import { client } from '../api/client';
import type { Campaign } from '../api/types';
import { PageHeader, Panel, Alert, Badge } from '../components/UI';
export default function Reports() {
  const [campaigns, setCampaigns] = useState<Campaign[]>([]);
  const [error, setError] = useState('');
  useEffect(() => {
    client
      .campaigns()
      .then(setCampaigns)
      .catch((e) => setError(e.message));
  }, []);
  return (
    <>
      <PageHeader
        title="Reports & Evidence"
        description="Download audit summaries, findings, revisions, remediation and human decision records."
      />
      <Alert error={error} />
      <Panel
        title="Campaign governance reports"
        description="Generated from persisted records. Scores are internal indicators, not compliance certifications."
      >
        <div className="table-scroll">
          <table>
            <thead>
              <tr>
                <th>Campaign</th>
                <th>Version</th>
                <th>Governance state</th>
                <th>Evidence</th>
              </tr>
            </thead>
            <tbody>
              {campaigns.map((c) => (
                <tr key={c.id}>
                  <td>
                    {c.name}
                    <small>{c.external_id || 'Synthetic local campaign'}</small>
                  </td>
                  <td>v{c.version}</td>
                  <td>
                    <Badge value={c.status} />
                  </td>
                  <td>
                    <div className="action-row">
                      <a
                        className="btn secondary"
                        href={'/api/campaigns/' + c.id + '/report.pdf'}
                        download
                      >
                        <FileDown size={17} />
                        PDF report
                      </a>
                      <a
                        className="btn secondary"
                        href={'/api/campaigns/' + c.id + '/evidence.json'}
                        download
                      >
                        <FileJson size={17} />
                        Full JSON
                      </a>
                    </div>
                  </td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      </Panel>
      <div className="notice">
        Reports do not send messages or create external records. Full structured multilingual source
        is retained in the JSON export.
      </div>
    </>
  );
}
