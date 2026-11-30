import { apiClient } from './client';

export interface SalesContactOption {
  id: string;
  code: string;
  name: string;
}

export interface SalesContactLookups {
  roles: SalesContactOption[];
  influences: SalesContactOption[];
  relationships: SalesContactOption[];
  sources: string[];
  verification_statuses: string[];
}

export interface SalesContactSummary {
  id: string;
  customer_id: string;
  account_code: string | null;
  account_name: string | null;
  full_name: string;
  job_title: string | null;
  roles: { id?: string; code: string; name: string }[];
  account_qualification?: string | null;
  account_potential?: string | null;
  influence_name: string | null;
  relationship_name: string | null;
  owner_name: string | null;
  work_email: string | null;
  work_phone: string | null;
  country: string | null;
  location: string | null;
  last_contact_on: string | null;
  next_follow_up_on: string | null;
  verification_status: string | null;
}

export interface SalesContactDetail extends SalesContactSummary {
  first_name: string;
  last_name: string;
  department: string | null;
  alternate_email: string | null;
  mobile_phone: string | null;
  linkedin_url: string | null;
  other_profile_url: string | null;
  influence_id: string | null;
  relationship_status_id: string | null;
  owner_user_id: string | null;
  preferred_method: string | null;
  source_type: string | null;
  source_reference: string | null;
  recorded_on: string | null;
  account_owner_name: string | null;
  qualification_name: string | null;
  potential_name: string | null;
  notes: { id: string; author_name: string; body: string; created_at: string }[];
  activities: { id: string; activity_type_label: string; activity_on: string; summary: string; follow_up_on: string | null; outcome: string | null }[];
  duplicate_warnings?: { contact_id: string; full_name: string; reasons: string[] }[];
}

export interface SalesContactList {
  items: SalesContactSummary[];
  total: number;
  page: number;
  page_size: number;
}

export interface SalesContactDashboard {
  total: number;
  relationships: { code: string; name: string; count: number }[];
  roles: { code: string; name: string; count: number }[];
  decision_makers: number;
  influencers: number;
  unassigned: number;
  not_contacted: number;
  contacted: number;
  upcoming_follow_ups: number;
  overdue_follow_ups: number;
  added_recently: number;
  owners: { user_id: string; name: string; count: number }[];
}

export const salesContactsApi = {
  lookups: async () => (await apiClient.get<SalesContactLookups>('/sales/contacts/lookups')).data,
  summary: async () => (await apiClient.get<SalesContactDashboard>('/sales/contacts/summary')).data,
  list: async (params: Record<string, string | number | undefined>) =>
    (await apiClient.get<SalesContactList>('/sales/contacts', { params })).data,
  account: async (customerId: string) =>
    (await apiClient.get<SalesContactSummary[]>(`/sales/contacts/account/${customerId}`)).data,
  get: async (id: string) => (await apiClient.get<SalesContactDetail>(`/sales/contacts/${id}`)).data,
  create: async (payload: Record<string, unknown>) =>
    (await apiClient.post<SalesContactDetail>('/sales/contacts', payload)).data,
  update: async (id: string, payload: Record<string, unknown>) =>
    (await apiClient.patch<SalesContactDetail>(`/sales/contacts/${id}`, payload)).data,
  duplicates: async (payload: Record<string, unknown>) =>
    (await apiClient.post<{ matches: { contact_id: string; full_name: string; reasons: string[] }[] }>('/sales/contacts/check-duplicates', payload)).data,
  note: async (id: string, body: string) =>
    (await apiClient.post(`/sales/contacts/${id}/notes`, { body })).data,
  activity: async (id: string, payload: Record<string, unknown>) =>
    (await apiClient.post(`/sales/contacts/${id}/activities`, payload)).data,
  bulk: async (payload: Record<string, unknown>) =>
    (await apiClient.post<{ affected_count: number }>('/sales/contacts/bulk', payload)).data,
};
