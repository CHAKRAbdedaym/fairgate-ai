import CampaignSource from '../components/CampaignSource';
import { risk, agentsPanel, trail, findings } from '../components/AuditComponents';
import React, { useEffect, useState } from 'react';
import { useNavigate, useParams } from 'react-router-dom';
import { useWorkspace } from '../context/WorkspaceContext';
import { useDialogFocus } from '../components/UI';
import { api } from '../api/client';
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
import { ResponsiveContainer, BarChart, Bar, XAxis, Tooltip, Cell } from 'recharts';

type Row = Record<string, any>;
const paths = [
  '/',
  '/campaigns',
  '/audit',
  '/remediation',
  '/governance',
  '/history',
  '/integrations',
  '/demo',
];
const labels = [
  'Overview',
  'Campaigns',
  'AI Audit Center',
  'Remediation',
  'Governance',
  'Audit History',
  'Integrations',
  'Live Demo',
];
const icons = [LayoutDashboard, Megaphone, ScanLine, WandSparkles, Scale, History, Plug, Play];
const agentInfo = [
  ['Consent Guardian', 'Audience permissions', Users],
  ['Claim Verifier', 'Evidence & accuracy', ShieldCheck],
  ['Inclusion Auditor', 'Language & access', Globe2],
  ['Remediation Coordinator', 'Safer campaign drafts', WandSparkles],
  ['Governance Gate', 'Human accountability', LockKeyhole],
];
const human = (s: string = '') => s.replaceAll('_', ' ');
const date = (s: string) =>
  new Date(s).toLocaleString(undefined, {
    month: 'short',
    day: 'numeric',
    hour: '2-digit',
    minute: '2-digit',
  });
function Badge({ value }: { value: string }) {
  return (
    <span className={'badge ' + value}>
      {value === 'approved_for_activation' ? 'Approved for activation' : human(value)}
    </span>
  );
}
function CopyDiff({
  original,
  proposed,
  side,
}: {
  original: string;
  proposed: string;
  side: 'original' | 'proposed';
}) {
  const left = original.split(/(\s+)/),
    right = proposed.split(/(\s+)/);
  let start = 0,
    end = 0;
  while (start < left.length && start < right.length && left[start] === right[start]) start++;
  while (
    end < left.length - start &&
    end < right.length - start &&
    left[left.length - 1 - end] === right[right.length - 1 - end]
  )
    end++;
  const tokens = side === 'original' ? left : right;
  const middle = tokens.slice(start, tokens.length - end).join('');
  return (
    <pre>
      {tokens.slice(0, start).join('')}
      {side === 'original' ? <del>{middle}</del> : <ins>{middle}</ins>}
      {end ? tokens.slice(-end).join('') : ''}
    </pre>
  );
}
export default function GovernanceWorkspace({ view }: { view: string }) {
  const route = view;
  const navigate = useNavigate();
  const params = useParams();
  const { selected, setSelected, identity, settings } = useWorkspace();
  const [campaigns, setCampaigns] = useState<Row[]>([]);

  const [dash, setDash] = useState<Row | null>(null);
  const [history, setHistory] = useState<Row>({ audits: [], events: [], approvals: [] });
  const [integration, setIntegration] = useState<Row | null>(null);
  const [contacts, setContacts] = useState<Row[]>([]);
  const [busy, setBusy] = useState('');
  const [error, setError] = useState('');
  const [toast, setToast] = useState('');
  const [search, setSearch] = useState('');
  const [eventSearch, setEventSearch] = useState('');
  const [filter, setFilter] = useState('all');
  const [form, setForm] = useState<Row | null>(null);
  const [review, setReview] = useState<Row | null>(null);
  const [reviewer, setReviewer] = useState(identity.name || 'Local demo reviewer');
  const [comments, setComments] = useState('');
  const [languageReviewed, setLanguageReviewed] = useState(false);
  const [confirm, setConfirm] = useState(false);
  const [mobile, setMobile] = useState(false);
  const [revisions, setRevisions] = useState<Row[] | null>(null);
  const [sfResult, setSfResult] = useState<Row | null>(null);
  const [focusAudit, setFocusAudit] = useState<Row | null>(null);
  const campaign = campaigns.find((c) => c.id === selected) || campaigns[0];
  const audit = campaign?.latest_audit;
  const proposal = audit?.remediation;
  const running = audit && ['waiting', 'running'].includes(audit.status);
  const pending = history.approvals.find(
    (p: Row) => p.campaign_id === campaign?.id && p.decision === 'pending',
  );
  const oldAudits = history.audits
    .filter((a: Row) => a.campaign_id === campaign?.id && a.status === 'completed')
    .sort((a: Row, b: Row) => a.id - b.id);
  const before = oldAudits[0];
  const load = async () => {
    const [cs, d, h, i, ct] = await Promise.all([
      api('/campaigns'),
      api('/dashboard'),
      api('/audit-history'),
      api('/integrations/status'),
      api('/contacts'),
    ]);
    setCampaigns(cs);
    setDash(d);
    setHistory(h);
    setIntegration(i);
    setContacts(ct);
    setError('');
  };
  useEffect(() => {
    load().catch((e) => setError(e.message));
  }, []);
  useEffect(() => {
    const reload = () => load().catch((e) => setError(e.message));
    window.addEventListener('fairgate:campaigns', reload);
    return () => window.removeEventListener('fairgate:campaigns', reload);
  }, []);
  useEffect(() => {
    if (!running) return;
    const timer = setInterval(() => load().catch((e) => setError(e.message)), 600);
    return () => clearInterval(timer);
  }, [running]);
  useEffect(() => {
    if (!toast) return;
    const timer = setTimeout(() => setToast(''), 4500);
    return () => clearTimeout(timer);
  }, [toast]);
  useEffect(() => {
    if (params.id) setSelected(Number(params.id));
  }, [params.id]);
  useDialogFocus(!!(form || review || confirm || revisions));
  function nav(path: string) {
    navigate(path);
    window.scrollTo(0, 0);
  }
  async function action(label: string, fn: () => Promise<any>, message = 'Saved successfully') {
    if (busy) return;
    setBusy(label);
    try {
      await fn();
      await load();
      if (message) setToast(message);
    } catch (e) {
      setError((e as Error).message);
    } finally {
      setBusy('');
    }
  }
  function runAudit() {
    if (campaign)
      action(
        'audit',
        () => api(`/campaigns/${campaign.id}/audits`, 'POST'),
        'Audit requested. Agent states come from backend execution.',
      );
  }
  function generate() {
    action(
      'generate',
      () => api(`/audits/${audit.id}/remediation`, 'POST'),
      'Corrections are ready for review.',
    );
  }
  function chooseCorrection(item: Row) {
    if (busy) return;
    const previous = campaigns;
    const selected = !item.selected;
    setCampaigns((rows) =>
      rows.map((c) =>
        c.id !== campaign.id
          ? c
          : {
              ...c,
              latest_audit: {
                ...c.latest_audit,
                remediation: {
                  ...proposal,
                  corrections: proposal.corrections.map((x: Row) =>
                    x.id === item.id ? { ...x, selected } : x,
                  ),
                },
              },
            },
      ),
    );
    action(
      'selection',
      async () => {
        try {
          await api(`/remediations/${proposal.id}`, 'PATCH', {
            selections: { [item.id]: selected },
          });
        } catch (error) {
          setCampaigns(previous);
          throw error;
        }
      },
      'Correction selection saved.',
    );
  }
  function apply() {
    action(
      'apply',
      () =>
        api(`/remediations/${proposal.id}/apply`, 'POST', { expected_version: campaign.version }),
      'Selected corrections saved as a new draft version.',
    );
  }
  function requestApproval() {
    action(
      'request',
      () =>
        api('/approvals', 'POST', {
          campaign_id: campaign.id,
          audit_id: audit.id,
          reviewer,
          comments: '',
        }),
      'Human review requested.',
    );
  }
  function reviewDecision(decision: string) {
    action(
      decision,
      async () => {
        await api(`/approvals/${review!.id}/${decision}`, 'POST', {
          reviewer,
          comments,
          language_reviewed: languageReviewed,
        });
        setReview(null);
      },
      decision === 'approve'
        ? 'Campaign approved for activation. No messages have been sent.'
        : 'Campaign rejected. Decision saved.',
    );
  }
  function editor(c?: Row) {
    if (!identity.permissions.includes('edit')) {
      setError('You do not have campaign edit permission.');
      return;
    }
    setForm(
      c
        ? {
            ...c,
            recipient_ids: c.recipients.map((r: Row) => r.id),
            evidence_json: JSON.stringify(c.supporting_evidence, null, 2),
          }
        : {
            name: '',
            description: 'Synthetic campaign',
            channel: 'email',
            subject: '',
            marketing_content: '',
            target_audience: 'Synthetic learning community',
            language: 'fr',
            language_variants: {},
            supporting_evidence: [],
            recipient_ids: [],
            evidence_json: '[]',
          },
    );
  }
  function saveForm() {
    action(
      'save',
      async () => {
        const keys = [
          'name',
          'description',
          'channel',
          'subject',
          'marketing_content',
          'target_audience',
          'language',
          'language_variants',
          'recipient_ids',
        ];
        const body: Row = Object.fromEntries(keys.map((k) => [k, form![k]]));
        body.supporting_evidence = JSON.parse(form!.evidence_json);
        if (form!.id) body.expected_version = form!.version;
        const saved = await api(
          form!.id ? `/campaigns/${form!.id}` : '/campaigns',
          form!.id ? 'PATCH' : 'POST',
          body,
        );
        setSelected(saved.id);
        setForm(null);
      },
      'Campaign saved. A new audit is required after edits.',
    );
  }
  const blocking = audit?.findings.filter((f: Row) => f.blocking) || [];
  const current = audit?.status === 'completed' && audit.campaign_version === campaign?.version;
  const cleared = current && blocking.length === 0;
  const button = (
    label: string,
    onClick: () => void,
    disabled = false,
    secondary = false,
    Icon = ArrowRight,
  ) => (
    <button
      className={secondary ? 'btn secondary' : 'btn'}
      onClick={onClick}
      disabled={
        disabled ||
        !!busy ||
        (['Approve', 'Reject', 'Review decision'].includes(label) &&
          !identity.permissions.includes('review')) ||
        ([
          'Run Audit',
          'Auditing…',
          'Re-Audit Draft',
          'Run / Re-run Audit',
          'Request Approval',
        ].includes(label) &&
          !identity.permissions.includes('audit')) ||
        ([
          'Create Campaign',
          'Generate Corrections',
          'Apply Selected Corrections',
          'Restore This Version',
        ].includes(label) &&
          !identity.permissions.includes('edit'))
      }
    >
      {busy && label.toLowerCase().includes(busy) ? (
        <Loader2 size={16} className="spin" />
      ) : Icon === ArrowRight ? null : (
        <Icon size={16} />
      )}{' '}
      {label}
    </button>
  );
  function campaignSelect() {
    return (
      <select
        aria-label="Selected campaign"
        className="campaign-select"
        value={campaign?.id || ''}
        onChange={(e) => {
          setSelected(Number(e.target.value));
          setFocusAudit(null);
        }}
      >
        {campaigns.map((c) => (
          <option key={c.id} value={c.id}>
            {c.name}
          </option>
        ))}
      </select>
    );
  }

  function table(rows: Row[]) {
    return (
      <div className="table-scroll">
        <table>
          <thead>
            <tr>
              <th>CAMPAIGN NAME</th>
              <th>CHANNEL</th>
              <th>AUDIENCE</th>
              <th>RISK</th>
              <th>STATUS</th>
              <th aria-label="Actions" />
            </tr>
          </thead>
          <tbody>
            {rows.map((c) => (
              <tr key={c.id}>
                <td>
                  <button
                    className="campaign-link"
                    onClick={() => {
                      setSelected(c.id);
                      nav('/campaigns/' + c.id);
                    }}
                  >
                    <span className={'table-icon t' + c.id}>
                      <Megaphone size={17} />
                    </span>
                    <span>
                      {c.name}
                      <small>
                        {c.external_id ? 'Salesforce campaign' : 'Synthetic campaign'} · Version{' '}
                        {c.version}
                        {c.salesforce_mapping ? ' · ' + c.salesforce_mapping.sync_status : ''}
                      </small>
                    </span>
                  </button>
                </td>
                <td>
                  <span className="muted inline">
                    <Mail size={14} />
                    {human(c.channel)}
                  </span>
                </td>
                <td>
                  {c.recipient_count}
                  <span className="muted"> contacts</span>
                </td>
                <td>
                  <span
                    className={
                      'score-text ' + (c.latest_audit?.risk_score >= 60 ? 'coral' : 'mint')
                    }
                  >
                    {c.latest_audit?.status === 'completed' ? c.latest_audit.risk_score : '—'}
                  </span>
                </td>
                <td>
                  <Badge value={c.status} />
                </td>
                <td>
                  <button
                    className="icon-btn"
                    aria-label={'Edit ' + c.name}
                    onClick={() => editor(c)}
                  >
                    <Pencil size={15} />
                  </button>
                  <button
                    className="icon-btn"
                    aria-label={'Open ' + c.name}
                    onClick={() => {
                      setSelected(c.id);
                      nav('/campaigns/' + c.id);
                    }}
                  >
                    <ArrowUpRight size={16} />
                  </button>
                </td>
              </tr>
            ))}
          </tbody>
        </table>
        {!rows.length && <div className="empty">No campaigns match your selection.</div>}
      </div>
    );
  }

  function remediationPanel() {
    return !proposal ? (
      <div className="panel empty">
        <WandSparkles size={34} />
        <h3>Every correction starts with evidence.</h3>
        <p>Run an audit, then prepare a reviewable remediation proposal.</p>
        {button('Generate Corrections', generate, !current, false, WandSparkles)}
      </div>
    ) : (
      <>
        <div className="section-heading">
          <div>
            <span className="eyebrow">REMEDIATION WORKSPACE</span>
            <h2>Better copy. A safer audience.</h2>
          </div>
          <Badge value={proposal.status} />
        </div>
        <div className="copy-grid">
          <div className="panel copy-panel">
            <div className="panel-label">
              <span className="severity-dot high" />
              Original · Audited v{audit.campaign_version}
            </div>
            <small className="copy-subject-label">SUBJECT</small>
            <CopyDiff
              original={audit.snapshot.subject}
              proposed={
                proposal.corrections.find((x: Row) => x.id === 'copy')?.proposed_subject ??
                audit.snapshot.subject
              }
              side="original"
            />
            <small className="copy-subject-label">MESSAGE</small>
            <CopyDiff
              original={proposal.original_content}
              proposed={proposal.proposed_content}
              side="original"
            />
          </div>
          <div className="panel copy-panel proposed">
            <div className="panel-label">
              <Sparkles size={15} />
              Proposed draft · Deterministic editorial correction
            </div>
            <small className="copy-subject-label">SUBJECT</small>
            <CopyDiff
              original={audit.snapshot.subject}
              proposed={
                proposal.corrections.find((x: Row) => x.id === 'copy')?.proposed_subject ??
                audit.snapshot.subject
              }
              side="proposed"
            />
            <small className="copy-subject-label">MESSAGE</small>
            <CopyDiff
              original={proposal.original_content}
              proposed={proposal.proposed_content}
              side="proposed"
            />
          </div>
        </div>
        <div className="panel correction-list">
          {proposal.corrections.map((item: Row) => (
            <label key={item.id} className="correction">
              <input
                type="checkbox"
                checked={item.selected}
                disabled={
                  proposal.status === 'applied' || !!busy || !identity.permissions.includes('edit')
                }
                onChange={() => chooseCorrection(item)}
              />
              <span>
                <strong>{item.title}</strong>
                <small>{item.description}</small>
              </span>
              <Badge value={item.selected ? 'accepted' : 'rejected'} />
            </label>
          ))}
          {!proposal.corrections.length && (
            <p>No automatic corrections are necessary. Review findings manually.</p>
          )}
        </div>
        {proposal.excluded_recipients.length > 0 && (
          <div className="notice">
            <Users size={18} />
            <span>
              <strong>{proposal.excluded_recipients.length} recipient exclusions</strong> ·{' '}
              {audit.snapshot.recipients.length} →{' '}
              {audit.snapshot.recipients.length - proposal.excluded_recipients.length} contacts if
              selected. Stored consent preferences remain intact.
              <details>
                <summary>Inspect recipient IDs</summary>
                {proposal.excluded_recipients.join(', ')}
              </details>
            </span>
          </div>
        )}
        {Object.entries(proposal.proposed_language_variants).map(([lang, text]) => (
          <div className="panel language-copy" key={lang}>
            <span className="eyebrow">
              {lang.toUpperCase()} LANGUAGE VARIANT · HUMAN REVIEW REQUIRED
            </span>
            <p lang={lang} dir={lang === 'ar' ? 'rtl' : 'ltr'}>
              {text as string}
            </p>
          </div>
        ))}
        <div className="action-row">
          {button(
            proposal.status === 'applied' ? 'Corrections Applied' : 'Apply Selected Corrections',
            apply,
            proposal.status === 'applied' || !proposal.corrections.some((x: Row) => x.selected),
            false,
            CheckCheck,
          )}
          {button(
            'Re-Audit Draft',
            runAudit,
            proposal.status !== 'applied' || running,
            true,
            ScanLine,
          )}
          {button(
            'Inspect / Restore Versions',
            () =>
              action(
                'versions',
                async () => setRevisions(await api(`/campaigns/${campaign.id}/revisions`)),
                '',
              ),
            false,
            true,
            History,
          )}
        </div>
      </>
    );
  }
  const globalDisabled = !!busy || !!running;
  const canEdit = identity.permissions.includes('edit');

  return (
    <div className="workspace-content">
      {campaign && <CampaignSource campaign={campaign as any} />}
      {error && (
        <div className="error-banner" role="alert">
          <AlertTriangle size={18} />
          <span>{error}</span>
          <button onClick={() => setError('')} aria-label="Dismiss error">
            <X size={17} />
          </button>
        </div>
      )}
      {!dash ? (
        <div className="loading">
          <Loader2 className="spin" size={30} />
          <p>Connecting to FAIRGATE…</p>
          {button('Retry Connection', () => load().catch((e) => setError(e.message)), false, true)}
        </div>
      ) : (
        <>
          <div className="page-heading">
            <div>
              <div className="eyebrow">
                <span className="live-dot" /> INDEPENDENT AI GOVERNANCE
              </div>
              <h1>
                {route === '/demo'
                  ? 'When AI Audits AI.'
                  : route === '/'
                    ? 'Campaign confidence starts here.'
                    : labels[paths.indexOf(route)] || 'Overview'}
              </h1>
              <p>
                {route === '/demo'
                  ? 'FAIRGATE AI · A complete, live preflight journey. Every decision leaves a trace.'
                  : route === '/'
                    ? 'A clear view of campaign risk. A human in control of every decision.'
                    : route === '/audit'
                      ? 'Five specialized agents. One transparent path to responsible marketing.'
                      : route === '/remediation'
                        ? 'Inspect every correction, preserve every version, verify every change.'
                        : route === '/governance'
                          ? 'Explicit policy gates. Traceable decisions. Accountable human review.'
                          : route === '/integrations'
                            ? 'A credible CRM boundary. Honest connection states. No message delivery.'
                            : 'Independent oversight across your campaign lifecycle.'}
              </p>
            </div>
            <div className="heading-actions">
              {route === '/' ? (
                button('Launch Live Demo', () => nav('/demo'), false, false, Play)
              ) : route === '/campaigns' ? (
                button(
                  'Create Campaign',
                  () => editor(),
                  settings?.mode === 'connected',
                  false,
                  Plus,
                )
              ) : route === '/demo' ? (
                <div className="action-row">
                  {button(
                    'Open Main Campaign',
                    () =>
                      setSelected(
                        campaigns.find((c) => c.name === 'Digital Future Morocco 2027')?.id ||
                          campaigns[0]?.id,
                      ),
                    false,
                    true,
                    Megaphone,
                  )}
                  {button('Reset Demo', () => setConfirm(true), false, true, RotateCcw)}
                </div>
              ) : (
                campaignSelect()
              )}
            </div>
          </div>

          {route === '/campaigns' && (
            <>
              <div className="toolbar">
                <div className="search-field">
                  <Search size={17} />
                  <input
                    placeholder="Search campaigns…"
                    aria-label="Search campaigns"
                    value={search}
                    onChange={(e) => setSearch(e.target.value)}
                  />
                </div>
                <select
                  aria-label="Filter campaign status"
                  value={filter}
                  onChange={(e) => setFilter(e.target.value)}
                >
                  <option value="all">All statuses</option>
                  {[...new Set(campaigns.map((c) => c.status))].map((s) => (
                    <option key={s} value={s}>
                      {human(s)}
                    </option>
                  ))}
                </select>
                <span className="muted">
                  {campaigns.length} campaigns ·{' '}
                  {settings?.mode === 'connected' ? 'authorized CRM data' : 'synthetic data'}
                </span>
              </div>
              <div className="panel">
                {table(
                  campaigns.filter(
                    (c) =>
                      c.name.toLowerCase().includes(search.toLowerCase()) &&
                      (filter === 'all' || c.status === filter),
                  ),
                )}
              </div>
            </>
          )}
          {(route === '/audit' || route === '/demo') && campaign && (
            <>
              <div className="campaign-banner panel">
                <div className="campaign-banner-icon">
                  <Megaphone size={25} />
                </div>
                <div className="campaign-banner-text">
                  <span className="eyebrow">
                    {route === '/demo' ? 'LIVE DEMO · SYNTHETIC CAMPAIGN' : 'CAMPAIGN PREFLIGHT'} ·
                    VERSION {campaign.version}
                  </span>
                  <h2>{campaign.name}</h2>
                  <div className="meta">
                    <span>
                      <Mail size={13} />
                      {human(campaign.channel)}
                    </span>
                    <span>
                      <Users size={13} />
                      {campaign.recipient_count}{' '}
                      {settings?.mode === 'connected' ? 'CRM contacts' : 'synthetic contacts'}
                    </span>
                    <span>
                      <Globe2 size={13} />
                      {[campaign.language, ...Object.keys(campaign.language_variants)]
                        .join(' + ')
                        .toUpperCase()}
                    </span>
                    <Badge value={campaign.status} />
                  </div>
                </div>
                {route === '/demo' &&
                  button(
                    'Review Findings',
                    () =>
                      document
                        .getElementById('campaign-findings')
                        ?.scrollIntoView({ behavior: 'smooth' }),
                    !current,
                    true,
                    Eye,
                  )}
                {button(
                  running ? 'Auditing…' : 'Run Audit',
                  runAudit,
                  globalDisabled,
                  false,
                  ScanLine,
                )}
                <button className="icon-btn" title="Edit campaign" onClick={() => editor(campaign)}>
                  <Pencil size={17} />
                </button>
              </div>
              {route === '/demo' && (
                <div className="demo-steps">
                  {['Campaign', 'Audit', 'Corrections', 'Re-audit', 'Human review', 'Ready'].map(
                    (s, i) => (
                      <div
                        className={
                          i === 0 ||
                          (i === 1 && audit) ||
                          (i === 2 && (proposal || campaign.version > 1)) ||
                          (i === 3 && cleared) ||
                          (i === 4 && (pending || campaign.status === 'approved_for_activation')) ||
                          (i === 5 && campaign.status === 'approved_for_activation')
                            ? 'done'
                            : ''
                        }
                        key={s}
                      >
                        <span>{i + 1}</span>
                        {s}
                      </div>
                    ),
                  )}
                </div>
              )}
              <section className="panel orchestration">
                <div className="panel-heading">
                  <div>
                    <h2>
                      <span className="inline">
                        <ScanLine size={18} /> Agent orchestration
                      </span>
                    </h2>
                    <p>Real execution states · modular deterministic policy engine</p>
                  </div>
                  <Badge value={audit?.status || 'waiting'} />
                </div>
                {agentsPanel(audit)}
                <div className="orchestration-footer">
                  <span>
                    <span className="live-dot" />{' '}
                    {running
                      ? 'Polling backend execution…'
                      : audit?.completed_at
                        ? `Completed ${date(audit.completed_at)}`
                        : 'Ready to evaluate campaign data'}
                  </span>
                  <span>
                    Deterministic baseline <span className="muted">/</span> No LLM required
                  </span>
                </div>
              </section>
              <div className="audit-grid">
                <section id="campaign-findings" className="panel findings-panel">
                  <div className="panel-heading">
                    <div>
                      <h2>
                        Findings & evidence{' '}
                        <span className="count">{audit?.findings?.length || 0}</span>
                      </h2>
                      <p>
                        {current
                          ? 'Results for the current draft.'
                          : audit
                            ? 'Campaign changed or audit is in progress. Re-audit before approval.'
                            : 'Evidence will appear after the first audit.'}
                      </p>
                    </div>
                    {button(
                      'Generate Corrections',
                      generate,
                      !current || !!proposal,
                      true,
                      WandSparkles,
                    )}
                  </div>
                  {findings(audit, route === '/demo')}
                </section>
                <aside className="panel risk-panel">
                  <span className="eyebrow">INTERNAL RISK INDICATOR</span>
                  {risk(audit, true)}
                  <h3>
                    {!audit
                      ? 'Awaiting evaluation'
                      : running
                        ? 'Audit in progress'
                        : audit.risk_score >= 60
                          ? 'Review required'
                          : audit.risk_score
                            ? 'Improvements recommended'
                            : 'Policy checks passed'}
                  </h3>
                  <p>
                    Transparent findings. Explicit policy gates.
                    <br />
                    Human judgment stays essential.
                  </p>
                  <div className="risk-breakdown">
                    {['critical', 'high', 'medium', 'low'].map((s) => (
                      <div key={s}>
                        <span>
                          <i className={'severity-dot ' + s} />
                          {human(s)}
                        </span>
                        <strong>
                          {audit?.findings.filter((f: Row) => f.severity === s).length || 0}
                        </strong>
                      </div>
                    ))}
                  </div>
                  {before && audit?.id !== before.id && (
                    <div className="before-after">
                      <span>
                        Before <strong>{before.risk_score}</strong>
                      </span>
                      <ArrowRight size={17} />
                      <span>
                        After <strong className="mint">{audit.risk_score}</strong>
                      </span>
                    </div>
                  )}
                  <small>
                    Score = min(100, 35 × critical + 25 × high + 10 × medium + 5 × low). Policy
                    gates apply independently of score.
                  </small>
                </aside>
              </div>
              {route === '/demo' && (
                <>
                  <section className="demo-copy panel">
                    <div className="panel-label">
                      <Mail size={16} /> ACTUAL CAMPAIGN COPY · V{campaign.version}
                    </div>
                    <pre>{campaign.marketing_content}</pre>
                    <div className="meta">
                      <span>
                        {campaign.eligible_count} eligible of {campaign.recipient_count} selected
                        contacts
                      </span>
                      <span>Original copy preserved in version history</span>
                    </div>
                  </section>
                  <div className="demo-section">{remediationPanel()}</div>
                  <section className="panel demo-governance">
                    <div>
                      <span className="eyebrow">HUMAN ACCOUNTABILITY</span>
                      <h2>
                        {campaign.status === 'approved_for_activation'
                          ? 'Campaign Approved for Activation'
                          : 'Final decision. Human by design.'}
                      </h2>
                      <p>
                        {campaign.status === 'approved_for_activation'
                          ? 'No messages have been sent.'
                          : blocking.length
                            ? `${blocking.length} blocking findings must be resolved before approval.`
                            : 'Review the audited draft and language variants before making a decision.'}
                      </p>
                    </div>
                    <div className="action-row">
                      {button(
                        'Request Approval',
                        requestApproval,
                        !cleared || !!pending || campaign.status === 'approved_for_activation',
                        true,
                        FileCheck2,
                      )}
                      {button(
                        'Approve',
                        () => {
                          setReview(pending);
                          setLanguageReviewed(false);
                        },
                        !pending,
                        false,
                        Check,
                      )}
                      {button(
                        'View Audit Trail',
                        () =>
                          document
                            .getElementById('demo-trail')
                            ?.scrollIntoView({ behavior: 'smooth' }),
                        false,
                        true,
                        History,
                      )}
                    </div>
                  </section>
                  <section id="demo-trail" className="panel">
                    <div className="panel-heading">
                      <div>
                        <h2>Persistent audit trail</h2>
                        <p>Every finding, correction, version and human decision.</p>
                      </div>
                      <Fingerprint size={20} />
                    </div>
                    {trail(
                      history.events.filter((e: Row) => e.campaign_id === campaign.id),
                      30,
                    )}
                  </section>
                </>
              )}
            </>
          )}
          {route === '/remediation' && campaign && (
            <>
              <div className="context-line">
                <h2>{campaign.name}</h2>
                <Badge value={'v' + campaign.version} />
                {button('Run / Re-run Audit', runAudit, running, true, ScanLine)}
              </div>
              {remediationPanel()}
              <section className="panel comparison">
                <div className="panel-heading">
                  <div>
                    <h2>Before / after verification</h2>
                    <p>Only actual completed audit results are compared.</p>
                  </div>
                  <GitCompareArrows size={20} />
                </div>
                {before && audit?.status === 'completed' ? (
                  <>
                    <div className="comparison-values">
                      <div>
                        {risk(before)}
                        <span>First audit · v{before.campaign_version}</span>
                      </div>
                      <ArrowRight size={28} />
                      <div>
                        {risk(audit)}
                        <span>Latest audit · v{audit.campaign_version}</span>
                      </div>
                      <div>
                        <strong className="mint">
                          {
                            before.findings.filter(
                              (f: Row) => !audit.findings.some((x: Row) => x.rule_id === f.rule_id),
                            ).length
                          }
                        </strong>
                        <span>Resolved findings</span>
                      </div>
                      <div>
                        <strong>{audit.findings.length}</strong>
                        <span>Remaining findings</span>
                      </div>
                    </div>
                    <div className="resolved-rules">
                      {before.findings
                        .filter(
                          (f: Row) => !audit.findings.some((x: Row) => x.rule_id === f.rule_id),
                        )
                        .map((f: Row) => (
                          <span key={f.id}>
                            <CheckCircle2 size={14} />
                            {f.title}
                          </span>
                        ))}
                    </div>
                  </>
                ) : (
                  <div className="empty">
                    Complete an audit and re-audit to compare the saved results.
                  </div>
                )}
              </section>
            </>
          )}
          {route === '/governance' && campaign && (
            <>
              <section className={'panel governance-gate ' + (cleared ? 'clear' : '')}>
                <div className="gate-icon">
                  {cleared ? <ShieldCheck size={32} /> : <LockKeyhole size={32} />}
                </div>
                <div>
                  <span className="eyebrow">
                    GOVERNANCE GATE · {campaign.name} · V{campaign.version}
                  </span>
                  <h2>
                    {campaign.status === 'approved_for_activation'
                      ? 'Campaign Approved for Activation'
                      : cleared
                        ? 'Ready for human review'
                        : 'Approval is blocked'}
                  </h2>
                  <p>
                    {!current
                      ? 'A completed audit of the current version is required.'
                      : blocking.length
                        ? blocking.map((f: Row) => f.title).join(' · ')
                        : 'No blocking policy violations remain. A human decision is still required.'}
                  </p>
                  <small>
                    No messages have been sent.{' '}
                    {identity.simulated
                      ? 'Local reviewer identity is simulated.'
                      : 'Decisions use the authenticated Salesforce reviewer identity.'}
                  </small>
                </div>
                {button(
                  'Request Approval',
                  requestApproval,
                  !cleared || !!pending || campaign.status === 'approved_for_activation',
                  false,
                  FileCheck2,
                )}
              </section>
              <section className="panel">
                <div className="panel-heading">
                  <div>
                    <h2>Decision queue & history</h2>
                    <p>Approval always references a specific campaign version and audit.</p>
                  </div>
                  <Scale size={20} />
                </div>
                <div className="table-scroll">
                  <table>
                    <thead>
                      <tr>
                        <th>CAMPAIGN / AUDIT</th>
                        <th>VERSION</th>
                        <th>REVIEWER</th>
                        <th>DECISION</th>
                        <th>REVIEW</th>
                      </tr>
                    </thead>
                    <tbody>
                      {history.approvals.map((p: Row) => (
                        <tr key={p.id}>
                          <td>
                            {campaigns.find((c) => c.id === p.campaign_id)?.name}
                            <small>
                              Audit #{p.audit_id} · {date(p.timestamp)}
                            </small>
                            {p.comments && <small>{p.comments}</small>}
                          </td>
                          <td>v{p.campaign_version}</td>
                          <td>
                            {p.reviewer}
                            <small>
                              {identity.simulated
                                ? 'Local demo identity'
                                : 'Salesforce reviewer identity'}
                            </small>
                          </td>
                          <td>
                            <Badge value={p.decision} />
                          </td>
                          <td>
                            {p.decision === 'pending' ? (
                              <button
                                className="btn secondary compact"
                                onClick={() => {
                                  setReview(p);
                                  setComments('');
                                  setLanguageReviewed(false);
                                }}
                              >
                                Review decision <ArrowRight size={14} />
                              </button>
                            ) : (
                              <CheckCircle2 size={17} className="muted" />
                            )}
                          </td>
                        </tr>
                      ))}
                    </tbody>
                  </table>
                  {!history.approvals.length && (
                    <div className="empty">
                      <Scale size={26} />
                      <p>
                        No approval requests yet. Resolve blocking findings, re-audit, then request
                        human review.
                      </p>
                    </div>
                  )}
                </div>
              </section>
              <div className="notice">
                <Info size={18} />
                <span>
                  Approvals are invalidated when the campaign changes or a new audit is requested.
                  No numerical risk threshold can bypass an explicit blocking policy rule.
                </span>
              </div>
            </>
          )}
          {route === '/history' && (
            <>
              <div className="toolbar">
                <input
                  aria-label="Filter governance timeline"
                  placeholder="Filter timeline events…"
                  value={eventSearch}
                  onChange={(e) => setEventSearch(e.target.value)}
                />
              </div>
              <div className="history-grid">
                <section className="panel">
                  <div className="panel-heading">
                    <div>
                      <h2>Versioned audit records</h2>
                      <p>Immutable snapshots and persisted findings.</p>
                    </div>
                    <span className="count">{history.audits.length}</span>
                  </div>
                  {history.audits.map((a: Row) => (
                    <button
                      className={'audit-record ' + (focusAudit?.id === a.id ? 'selected' : '')}
                      key={a.id}
                      onClick={() => setFocusAudit(a)}
                    >
                      {risk(a)}
                      <span>
                        <strong>{campaigns.find((c) => c.id === a.campaign_id)?.name}</strong>
                        <small>
                          Audit #{a.id} · Version {a.campaign_version} · {date(a.created_at)}
                        </small>
                      </span>
                      <Badge value={a.status} />
                      <ChevronDown size={16} />
                    </button>
                  ))}
                  {!history.audits.length && <div className="empty">No audits yet.</div>}
                </section>
                <section className="panel">
                  <div className="panel-heading">
                    <div>
                      <h2>
                        {focusAudit ? `Audit #${focusAudit.id} evidence` : 'Recorded activity'}
                      </h2>
                      <p>
                        {focusAudit
                          ? `Version ${focusAudit.campaign_version} · ${focusAudit.findings.length} findings`
                          : 'Live from SQLite persistence'}
                      </p>
                    </div>
                  </div>
                  {focusAudit
                    ? findings(focusAudit)
                    : trail(
                        history.events.filter((e: Row) =>
                          e.event_type.toLowerCase().includes(eventSearch.toLowerCase()),
                        ),
                        30,
                      )}
                </section>
              </div>
            </>
          )}
        </>
      )}
      {toast && (
        <div className="toast" role="status">
          <CheckCircle2 size={18} />
          {toast}
          <button aria-label="Dismiss notification" onClick={() => setToast('')}>
            <X size={14} />
          </button>
        </div>
      )}
      {busy && (
        <div className="working-indicator" role="status">
          <Loader2 className="spin" size={14} /> Saving backend state…
        </div>
      )}
      {confirm && (
        <div className="modal-backdrop">
          <section
            className="modal small-modal"
            role="dialog"
            aria-modal="true"
            aria-labelledby="reset-title"
          >
            <RotateCcw size={29} className="mint" />
            <h2 id="reset-title">Restore the synthetic demo?</h2>
            <p>
              This removes local campaign changes, audits, and decisions, then restores the original
              four synthetic campaigns.
            </p>
            <div className="action-row">
              {button('Cancel', () => setConfirm(false), false, true, X)}
              {button(
                'Reset Demo',
                () =>
                  action(
                    'reset',
                    async () => {
                      const r = await api('/demo/reset', 'POST');
                      setSelected(r.main_campaign_id);
                      setConfirm(false);
                      setFocusAudit(null);
                    },
                    'Original synthetic demonstration restored.',
                  ),
                false,
                false,
                RotateCcw,
              )}
            </div>
          </section>
        </div>
      )}
      {form && (
        <div className="modal-backdrop">
          <section
            className="modal editor"
            role="dialog"
            aria-modal="true"
            aria-labelledby="editor-title"
          >
            <div className="modal-heading">
              <div>
                <span className="eyebrow">PERSISTENT CAMPAIGN DRAFT</span>
                <h2 id="editor-title">{form.id ? 'Edit Campaign' : 'Create Campaign'}</h2>
              </div>
              <button className="icon-btn" aria-label="Close editor" onClick={() => setForm(null)}>
                <X size={20} />
              </button>
            </div>
            <form
              onSubmit={(e) => {
                e.preventDefault();
                saveForm();
              }}
            >
              <div className="form-grid">
                {[
                  ['name', 'Campaign name'],
                  ['subject', 'Email subject'],
                  ['description', 'Description'],
                  ['target_audience', 'Audience description'],
                ].map(([key, label]) => (
                  <label key={key}>
                    {label}
                    <input
                      required={key === 'name'}
                      maxLength={
                        key === 'name'
                          ? 160
                          : key === 'subject'
                            ? 250
                            : key === 'description'
                              ? 4000
                              : 500
                      }
                      value={form[key]}
                      onChange={(e) => setForm({ ...form, [key]: e.target.value })}
                    />
                  </label>
                ))}
                <label>
                  Channel
                  <select
                    value={form.channel}
                    onChange={(e) => setForm({ ...form, channel: e.target.value })}
                  >
                    <option value="email">Email</option>
                    <option value="sms">SMS · requires channel permission</option>
                  </select>
                </label>
                <label>
                  Primary language
                  <select
                    value={form.language}
                    onChange={(e) => setForm({ ...form, language: e.target.value })}
                  >
                    {['fr', 'en', 'ar'].map((l) => (
                      <option key={l} value={l}>
                        {l.toUpperCase()}
                      </option>
                    ))}
                  </select>
                </label>
              </div>
              <label>
                Campaign content
                <textarea
                  required
                  rows={5}
                  maxLength={20000}
                  value={form.marketing_content}
                  onChange={(e) => setForm({ ...form, marketing_content: e.target.value })}
                />
              </label>
              <details className="editor-details">
                <summary>Language variants & supplied claim evidence</summary>
                {['ar', 'fr', 'en']
                  .filter((l) => l !== form.language)
                  .map((l) => (
                    <label key={l}>
                      {l.toUpperCase()} variant
                      <textarea
                        rows={2}
                        maxLength={20000}
                        value={form.language_variants[l] || ''}
                        onChange={(e) => {
                          const variants = { ...form.language_variants };
                          if (e.target.value.trim()) variants[l] = e.target.value;
                          else delete variants[l];
                          setForm({ ...form, language_variants: variants });
                        }}
                      />
                    </label>
                  ))}
                <label>
                  Evidence JSON · claim, reference, verified
                  <textarea
                    rows={3}
                    value={form.evidence_json}
                    onChange={(e) => setForm({ ...form, evidence_json: e.target.value })}
                  />
                </label>
                <small>
                  Supplied evidence is user-attested. Unverified references require manual
                  verification.
                </small>
              </details>
              <div className="recipient-heading">
                <label>Target audience · {form.recipient_ids.length} selected</label>
                <button
                  type="button"
                  className="text-button"
                  onClick={() =>
                    setForm({
                      ...form,
                      recipient_ids: contacts
                        .filter((r) => r.marketing_email_consent === true)
                        .map((r) => r.id),
                    })
                  }
                >
                  Select eligible
                </button>
                <button
                  type="button"
                  className="text-button"
                  onClick={() =>
                    setForm({
                      ...form,
                      recipient_ids:
                        form.recipient_ids.length === contacts.length
                          ? []
                          : contacts.map((r) => r.id),
                    })
                  }
                >
                  Toggle all
                </button>
              </div>
              <div className="recipient-list">
                {contacts.map((r) => (
                  <label key={r.id}>
                    <input
                      type="checkbox"
                      checked={form.recipient_ids.includes(r.id)}
                      onChange={() =>
                        setForm({
                          ...form,
                          recipient_ids: form.recipient_ids.includes(r.id)
                            ? form.recipient_ids.filter((id: number) => id !== r.id)
                            : [...form.recipient_ids, r.id],
                        })
                      }
                    />
                    <span>
                      {r.name}
                      <small>{r.preferred_language.toUpperCase()}</small>
                    </span>
                    <Badge
                      value={
                        r.marketing_email_consent === true
                          ? 'eligible'
                          : r.marketing_email_consent === false
                            ? 'opted_out'
                            : 'unknown'
                      }
                    />
                  </label>
                ))}
              </div>
              <div className="notice">
                <Info size={15} />
                <small>
                  Saving creates a new version and invalidates previous audit approval. All selected
                  contacts are evaluated by the consent agent.
                </small>
              </div>
              <button
                type="submit"
                className="btn"
                disabled={!!busy || !identity.permissions.includes('edit')}
              >
                <Check size={17} />
                Save Campaign
              </button>
            </form>
          </section>
        </div>
      )}
      {review && (
        <div className="modal-backdrop">
          <section
            className="modal small-modal"
            role="dialog"
            aria-modal="true"
            aria-labelledby="review-title"
          >
            <div className="modal-heading">
              <Scale size={27} className="mint" />
              <button
                className="icon-btn"
                aria-label="Close review"
                onClick={() => setReview(null)}
              >
                <X size={19} />
              </button>
            </div>
            <h2 id="review-title">Human approval</h2>
            <p>
              {campaigns.find((c) => c.id === review.campaign_id)?.name}
              <br />
              Audit #{review.audit_id} · Campaign version {review.campaign_version}
            </p>
            <label>
              {identity.simulated
                ? 'Reviewer · simulated local identity'
                : 'Authenticated Salesforce reviewer'}
              <input
                disabled={!identity.simulated}
                value={
                  identity.simulated ? reviewer : identity.name || identity.user_id || reviewer
                }
                required
                maxLength={120}
                onChange={(e) => setReviewer(e.target.value)}
              />
            </label>
            <label>
              Decision comments
              <textarea
                rows={3}
                maxLength={4000}
                value={comments}
                onChange={(e) => setComments(e.target.value)}
              />
            </label>
            <label className="check-label">
              <input
                type="checkbox"
                checked={languageReviewed}
                onChange={(e) => setLanguageReviewed(e.target.checked)}
              />
              <span>I have reviewed the campaign, recipient changes, and language variants.</span>
            </label>
            <div className="notice">
              <Info size={16} />
              <small>Approval marks this version ready for activation. No messages are sent.</small>
            </div>
            <div className="action-row">
              {button('Reject', () => reviewDecision('reject'), !reviewer.trim(), true, Ban)}
              {button(
                'Approve',
                () => reviewDecision('approve'),
                !languageReviewed || !reviewer.trim(),
                false,
                Check,
              )}
            </div>
          </section>
        </div>
      )}
      {revisions && (
        <div className="modal-backdrop">
          <section
            className="modal"
            role="dialog"
            aria-modal="true"
            aria-labelledby="revisions-title"
          >
            <div className="modal-heading">
              <h2 id="revisions-title">Campaign version history</h2>
              <button
                className="icon-btn"
                aria-label="Close version history"
                onClick={() => setRevisions(null)}
              >
                <X size={20} />
              </button>
            </div>
            <p>
              Restore any earlier state into a new draft version. Audits and original data remain
              traceable.
            </p>
            {revisions.map((r) => (
              <details className="revision" key={r.id}>
                <summary>
                  Version {r.version} · {date(r.created_at)} · {r.snapshot.recipients.length}{' '}
                  contacts
                </summary>
                <pre>{r.snapshot.marketing_content}</pre>
                {button(
                  'Restore This Version',
                  () =>
                    action(
                      'restore',
                      async () => {
                        await api(
                          `/campaigns/${campaign.id}/revisions/${r.version}/restore`,
                          'POST',
                          { expected_version: campaign.version },
                        );
                        setRevisions(null);
                      },
                      'Version restored into a new draft.',
                    ),
                  r.version === campaign.version,
                  true,
                  RotateCcw,
                )}
              </details>
            ))}
          </section>
        </div>
      )}
    </div>
  );
}
