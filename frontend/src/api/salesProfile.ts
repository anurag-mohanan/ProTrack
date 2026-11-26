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
};
