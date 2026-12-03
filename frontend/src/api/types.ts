export type Severity = 'critical' | 'high' | 'medium' | 'low' | 'info';
export interface Identity {
  authenticated: boolean;
  simulated: boolean;
  name?: string;
  user_id?: string;
  organization_id?: string;
  permissions: string[];
  csrf_token: string | null;
  configured?: boolean;
}
export interface Finding {
  id: number;
  audit_id: number;
  agent_type: string;
  severity: Severity;
  rule_id: string;
  title: string;
  explanation: string;
  evidence: Record<string, unknown>;
  affected_count: number;
  recommendation: string;
  risk_contribution: number;
  blocking: boolean;
}
export interface Contact {
  id: number;
  name: string;
  email: string | null;
  preferred_language: string;
  marketing_email_consent: boolean | null;
  consent_source: string;
  consent_timestamp: string | null;
  external_id: string | null;
}
export interface Correction {
  id: string;
  title: string;
  selected: boolean;
  description: string;
  original_subject?: string;
  proposed_subject?: string;
}
export interface Remediation {
  id: number;
  audit_id: number;
  original_content: string;
  proposed_content: string;
  excluded_recipients: number[];
  proposed_language_variants: Record<string, string>;
  corrections: Correction[];
  status: string;
  applied_version: number | null;
}
export interface Audit {
  id: number;
  campaign_id: number;
  campaign_version: number;
  status: string;
  risk_score: number;
  created_at: string;
  completed_at: string | null;
  findings: Finding[];
  agent_states: Record<string, string>;
  remediation: Remediation | null;
}
export interface Campaign {
  id: number;
  name: string;
  description: string;
  channel: string;
  subject: string;
  marketing_content: string;
  target_audience: string;
  language: string;
  language_variants: Record<string, string>;
  supporting_evidence: { claim: string; reference: string; verified: boolean }[];
  status: string;
  version: number;
  external_id: string | null;
  recipient_count: number;
  eligible_count: number;
  recipients: Contact[];
  latest_audit: Audit | null;
  salesforce_mapping: Mapping | null;
}
export interface Mapping {
  id: number;
  campaign_id: number;
  external_id: string;
  organization_id: string;
  sync_status: string;
  last_synced_at: string | null;
  content_version: number;
}
export interface Event {
  id: number;
  campaign_id: number | null;
  audit_id: number | null;
  event_type: string;
  details: Record<string, unknown>;
  timestamp: string;
}
export interface IntegrationEvent {
  id: number;
  operation: string;
  status: string;
  campaign_id: number | null;
  actor: string;
  timestamp: string;
  details: Record<string, unknown>;
}
export interface Dashboard {
  campaign_count: number;
  audits_completed: number;
  requiring_attention: number;
  blocked_campaigns: number;
  approval_queue: number;
  risk_distribution: { name: string; value: number }[];
  recent_campaigns: Campaign[];
  recent_audits: Audit[];
  activity: Event[];
  governance_trends: { date: string; risk: number; campaign_id: number; audit_id: number }[];
}
export interface Approval {
  id: number;
  campaign_id: number;
  audit_id: number;
  campaign_version: number;
  decision: string;
  reviewer: string;
  comments: string;
  timestamp: string;
}
export interface Settings {
  mode: 'demo' | 'connected';
  delivery_enabled: false;
  authentication: string;
  salesforce_configured: boolean;
  agentforce_configured: boolean;
  single_worker_required: boolean;
  write_enabled: boolean;
  policy: Record<string, number>;
}
export interface IntegrationStatus {
  mode: string;
  salesforce: {
    connected: boolean;
    configured: boolean;
    state: string;
    status: string;
    write_enabled: boolean;
    identity?: string;
    organization_id?: string;
  };
  agentforce: { configured: boolean; connected: boolean; status: string };
  settings: Settings;
}
export interface CrmCampaign {
  Id: string;
  Name: string;
  Description: string | null;
  Status: string;
  LastModifiedDate: string;
}
export interface Conversation {
  id: string;
  campaign_id: number | null;
  status: string;
  sequence: number;
  messages: {
    id: number;
    role: string;
    text: string;
    response_payload: Record<string, unknown>;
    timestamp: string;
  }[];
}
