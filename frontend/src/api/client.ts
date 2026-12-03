import type {
  Identity,
  Campaign,
  Dashboard,
  IntegrationStatus,
  Settings,
  CrmCampaign,
  Conversation,
  Approval,
} from './types';
let csrf: string | null = null;
export function setCsrf(value: string | null) {
  csrf = value;
}
export class ApiError extends Error {
  constructor(
    public status: number,
    message: string,
  ) {
    super(message);
  }
}
export async function api<T = any>(path: string, method = 'GET', body?: unknown): Promise<T> {
  const controller = new AbortController();
  const timer = setTimeout(() => controller.abort(), path.includes('/agentforce/') ? 70000 : path.includes('/integrations/') ? 90000 : 25000);
  try {
    const response = await fetch('/api' + path, {
      method,
      credentials: 'same-origin',
      headers: { 'Content-Type': 'application/json', ...(csrf ? { 'X-CSRF-Token': csrf } : {}) },
      body: body === undefined ? undefined : JSON.stringify(body),
      signal: controller.signal,
    });
    const data = await response.json();
    if (!response.ok)
      throw new ApiError(
        response.status,
        typeof data.detail === 'string' ? data.detail : JSON.stringify(data.detail),
      );
    return data;
  } catch (error) {
    if (error instanceof DOMException && error.name === 'AbortError')
      throw new Error('The request timed out. Check execution status before retrying a mutation.');
    throw error;
  } finally {
    clearTimeout(timer);
  }
}
export const client = {
  identity: () => api<Identity>('/auth/session'),
  settings: () => api<Settings>('/settings'),
  campaigns: () => api<Campaign[]>('/campaigns'),
  campaign: (id: number) => api<Campaign>('/campaigns/' + id),
  dashboard: () => api<Dashboard>('/dashboard'),
  integrations: () => api<IntegrationStatus>('/integrations/status'),
  crmCampaigns: () => api<CrmCampaign[]>('/integrations/salesforce/campaigns'),
  approvals: () => api<Approval[]>('/approvals'),
  conversation: (id: string) => api<Conversation>('/agentforce/sessions/' + id),
};
