import { apiClient } from './client';

export interface SalesLookupOption {
  id: string;
  code: string;
  name: string;
  description?: string | null;
  sort_order: number;
  is_active: boolean;
}

export interface SalesLookups {
  account_types: SalesLookupOption[];
  relationship_statuses: SalesLookupOption[];
  priorities: SalesLookupOption[];
  qualification_statuses?: SalesLookupOption[];
  research_statuses?: SalesLookupOption[];
}

export interface SalesProfile {
  customer_id: string;
  account_type_id: string | null;
  account_type_name: string | null;
  relationship_status_id: string | null;
  relationship_status_name: string | null;
  priority_id: string | null;
  priority_name: string | null;
  owner_user_id: string | null;
  owner_name: string | null;
  notes: string | null;
  qualification_status_id?: string | null;
  qualification_name?: string | null;
  research_status_id?: string | null;
  research_name?: string | null;
  potential_name?: string | null;
  target_market?: string | null;
  capabilities?: string | null;
  areas_of_interest?: string | null;
  competitor_notes?: string | null;
  last_researched_on?: string | null;
  next_review_on?: string | null;
  profile_status: string;
  created_at?: string | null;
  updated_at?: string | null;
}

export interface SalesProfileState {
  customer_id: string;
  customer_name: string;
  customer_code: string | null;
  profile: SalesProfile | null;
}

export interface SalesProfileSummary {
  customer_id: string;
  has_profile: boolean;
  account_type_name?: string | null;
  relationship_status_name?: string | null;
  priority_name?: string | null;
  owner_name?: string | null;
  qualification_name?: string | null;
  research_name?: string | null;
  potential_name?: string | null;
  last_activity_on?: string | null;
  next_follow_up_on?: string | null;
  profile_status: string;
}

export interface SalesOwnerCandidate {
  id: string;
  name: string;
}

export interface SalesProfileWrite {
  account_type_id?: string | null;
  relationship_status_id?: string | null;
  priority_id?: string | null;
  owner_user_id?: string | null;
  notes?: string | null;
  qualification_status_id?: string | null;
  research_status_id?: string | null;
  target_market?: string | null;
  capabilities?: string | null;
  areas_of_interest?: string | null;
  competitor_notes?: string | null;
  last_researched_on?: string | null;
  next_review_on?: string | null;
}

export interface SalesNote {
  id: string;
  customer_id: string;
  author_name: string;
  body: string;
  created_at?: string | null;
}

export interface SalesActivity {
  id: string;
  activity_type: string;
  activity_type_label: string;
  activity_on: string;
  owner_name?: string | null;
  summary: string;
  follow_up_on?: string | null;
  outcome?: string | null;
  completed_at?: string | null;
}

export interface SalesWorkCard {
  key: string;
  label: string;
  count: number;
  filter: Record<string, string>;
}

export interface SalesWorkSummary {
  cards: SalesWorkCard[];
  owners: Array<{
    user_id: string | null;
    name: string;
    count: number;
    not_reviewed?: number;
    researching?: number;
    qualified?: number;
    high_potential?: number;
    follow_ups_due?: number;
  }>;
}

export interface SalesSavedView {
  id: string;
  name: string;
  description?: string | null;
  filters: Record<string, string>;
  sort: string;
  visibility: string;
  owner_user_id: string;
}

export interface SalesViewList {
  presets: Array<{ key: string; name: string; filters: Record<string, string>; sort: string }>;
  views: SalesSavedView[];
}

export interface SalesPortfolioOwner {
  user_id: string;
  name: string;
  active: boolean;
  total: number;
  not_reviewed: number;
  researching: number;
  qualified: number;
  high_potential: number;
  potential: number;
  research_completed: number;
  follow_ups_due: number;
  overdue_follow_ups: number;
  countries: Array<{ name: string; count: number }>;
  target_account_count: number | null;
  target_initial_review: number | null;
}

export interface SalesPortfolio {
  total: number;
  assigned: number;
  unassigned: number;
  follow_ups_due: number;
  overdue_follow_ups: number;
  by_country: Array<{ name: string; count: number }>;
  by_account_type: Array<{ name: string; count: number }>;
  by_qualification: Array<{ name: string; count: number }>;
  by_potential: Array<{ name: string; count: number }>;
  by_research: Array<{ name: string; count: number }>;
  owners: SalesPortfolioOwner[];
}

export interface SalesAllocationPreview {
  method: string;
  rule: string;
  total: number;
  unassigned: number;
  already_assigned: number;
  reassigned: number;
  owners: Array<{ user_id: string; name: string; proposed: number; current: number; resulting: number; target_account_count: number | null }>;
  by_country: Array<{ name: string; count: number }>;
  by_account_type: Array<{ name: string; count: number }>;
  assignments: Array<{ customer_id: string; code: string; name: string; country: string; account_type: string; current_owner: string; owner_id: string; owner_name: string }>;
}

export interface SalesAllocationHistory {
  id: string;
  batch_name?: string | null;
  created_at?: string | null;
  accounts: number;
  affected: number;
  method?: string | null;
  status: string;
  owners: string[];
  previous_owners: string[];
}

export interface SalesBulkPreview {
  count: number;
  action: string;
  new_value: string;
  owners: Array<{ name: string; count: number }>;
  replaces_existing: number;
}

export const salesProfileApi = {
  lookups: async (includeInactive = false) => {
    const { data } = await apiClient.get<SalesLookups>('/sales/lookups', {
      params: { include_inactive: includeInactive },
    });
    return data;
  },
  owners: async () => {
    const { data } = await apiClient.get<SalesOwnerCandidate[]>('/sales/owner-candidates');
    return data;
  },
  summaries: async (customerIds: string[]) => {
    const { data } = await apiClient.post<SalesProfileSummary[]>('/sales/profile-summaries', {
      customer_ids: customerIds,
    });
    return data;
  },
  get: async (customerId: string) => {
    const { data } = await apiClient.get<SalesProfileState>(`/sales/profiles/${customerId}`);
    return data;
  },
  create: async (customerId: string, body: SalesProfileWrite) => {
    const { data } = await apiClient.post<SalesProfileState>(`/sales/profiles/${customerId}`, body);
    return data;
  },
  update: async (customerId: string, body: SalesProfileWrite) => {
    const { data } = await apiClient.patch<SalesProfileState>(`/sales/profiles/${customerId}`, body);
    return data;
  },
  createLookup: async (kind: string, name: string) => {
    const { data } = await apiClient.post<SalesLookupOption>(`/sales/lookups/${kind}`, { name });
    return data;
  },
  workSummary: async () => {
    const { data } = await apiClient.get<SalesWorkSummary>('/sales/work-summary');
    return data;
  },
  notes: async (customerId: string) => {
    const { data } = await apiClient.get<SalesNote[]>(`/sales/profiles/${customerId}/notes`);
    return data;
  },
  addNote: async (customerId: string, body: string) => {
    const { data } = await apiClient.post<SalesNote>(`/sales/profiles/${customerId}/notes`, { body });
    return data;
  },
  activities: async (customerId: string) => {
    const { data } = await apiClient.get<SalesActivity[]>(`/sales/profiles/${customerId}/activities`);
    return data;
  },
  addActivity: async (customerId: string, body: Record<string, string | null>) => {
    const { data } = await apiClient.post<SalesActivity>(`/sales/profiles/${customerId}/activities`, body);
    return data;
  },
  updateActivity: async (activityId: string, body: Record<string, string | boolean | null>) => {
    const { data } = await apiClient.patch<SalesActivity>(`/sales/activities/${activityId}`, body);
    return data;
  },
  views: async () => {
    const { data } = await apiClient.get<SalesViewList>('/sales/views');
    return data;
  },
  createView: async (body: { name: string; description?: string; filters: Record<string, string>; sort: string; shared: boolean; surface?: string }) => {
    const { data } = await apiClient.post<SalesSavedView>('/sales/views', body);
    return data;
  },
  updateView: async (viewId: string, body: { name?: string; description?: string; filters?: Record<string, string>; sort?: string; shared?: boolean }) => {
    const { data } = await apiClient.patch<SalesSavedView>(`/sales/views/${viewId}`, body);
    return data;
  },
  deleteView: async (viewId: string) => {
    await apiClient.delete(`/sales/views/${viewId}`);
  },
  duplicateView: async (viewId: string) => {
    const { data } = await apiClient.post<SalesSavedView>(`/sales/views/${viewId}/duplicate`);
    return data;
  },
  previewBulk: async (body: { action: string; value: string; customer_ids?: string[]; filters?: Record<string, string>; sort?: string }) => {
    const { data } = await apiClient.post<SalesBulkPreview>('/sales/bulk/preview', body);
    return data;
  },
  applyBulk: async (body: { action: string; value: string; customer_ids?: string[]; filters?: Record<string, string>; sort?: string }) => {
    const { data } = await apiClient.post('/sales/bulk', body);
    return data;
  },
  portfolio: async () => {
    const { data } = await apiClient.get<SalesPortfolio>('/sales/portfolio');
    return data;
  },
  saveAllocationTarget: async (userId: string, body: { target_account_count: number | null; target_initial_review: number | null }) => {
    const { data } = await apiClient.put(`/sales/allocation-targets/${userId}`, body);
    return data;
  },
  previewAllocation: async (body: Record<string, unknown>) => {
    const { data } = await apiClient.post<SalesAllocationPreview>('/sales/allocations/preview', body);
    return data;
  },
  executeAllocation: async (body: Record<string, unknown>) => {
    const { data } = await apiClient.post('/sales/allocations', body);
    return data;
  },
  allocationHistory: async () => {
    const { data } = await apiClient.get<SalesAllocationHistory[]>('/sales/allocations/history');
    return data;
  },
  bulkHistory: async () => {
    const { data } = await apiClient.get<Array<{ id: string; operation: string; target_value: string; selected_count: number; affected_count: number; status: string; created_at?: string }>>('/sales/bulk/history');
    return data;
  },
};
