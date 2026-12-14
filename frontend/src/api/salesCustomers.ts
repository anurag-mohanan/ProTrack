import { apiClient } from './client';

export type DirectoryCustomer = {
  id: string;
  name: string;
  code?: string | null;
  classification: string;
  is_active: boolean;
  website?: string | null;
  linkedin_url?: string | null;
  city?: string | null;
  state?: string | null;
  country?: string | null;
  industry?: string | null;
  customer_since?: string | null;
  owner_user_id?: string | null;
  owner_name?: string | null;
  primary_contact_id?: string | null;
  primary_contact_name?: string | null;
  primary_contact_title?: string | null;
  primary_contact_email?: string | null;
  primary_contact_phone?: string | null;
  primary_contact_linkedin?: string | null;
  last_activity_on?: string | null;
  missing_primary_contact: boolean;
  address?: string | null;
  notes?: string | null;
  contacts?: DirectoryContact[];
  account_notes?: { id: string; body: string; at?: string | null }[];
  activities?: { id: string; summary: string; activity_on?: string | null }[];
  projects?: { id: string; tool_number?: string | null; part_description?: string | null }[];
};

export type DirectoryContact = {
  id: string;
  name: string;
  job_title?: string | null;
  email?: string | null;
  phone?: string | null;
  linkedin_url?: string | null;
  is_primary: boolean;
};

export type DirectoryPage = {
  items: DirectoryCustomer[];
  total: number;
  page: number;
  page_size: number;
  classification: string;
};

export type DirectoryFilters = {
  page?: number;
  page_size?: number;
  sort?: string;
  search?: string;
  status?: string;
  country?: string;
  state?: string;
  owner_user_id?: string;
  since_from?: string;
  since_to?: string;
  missing_website?: boolean;
  missing_linkedin?: boolean;
  missing_primary_contact?: boolean;
  activity?: string;
};

export type OwnerOption = { id: string; label: string; email: string };

export const salesCustomersApi = {
  list: (params: DirectoryFilters) => apiClient.get<DirectoryPage>('/sales/customers', { params }).then((r) => r.data),
  owners: (search?: string) => apiClient.get<{ items: OwnerOption[] }>('/sales/customers/owners', { params: { search: search || undefined } }).then((r) => r.data),
  get: (id: string) => apiClient.get<DirectoryCustomer>(`/sales/customers/${id}`).then((r) => r.data),
  create: (body: Record<string, unknown>) => apiClient.post<DirectoryCustomer>('/sales/customers', body).then((r) => r.data),
  update: (id: string, body: Record<string, unknown>) => apiClient.patch<DirectoryCustomer>(`/sales/customers/${id}`, body).then((r) => r.data),
  addContact: (id: string, body: Record<string, unknown>) => apiClient.post<DirectoryCustomer>(`/sales/customers/${id}/contacts`, body).then((r) => r.data),
  updateContact: (id: string, contactId: string, body: Record<string, unknown>) =>
    apiClient.patch<DirectoryCustomer>(`/sales/customers/${id}/contacts/${contactId}`, body).then((r) => r.data),
  deactivateContact: (id: string, contactId: string) =>
    apiClient.post<DirectoryCustomer>(`/sales/customers/${id}/contacts/${contactId}/deactivate`).then((r) => r.data),
  addNote: (id: string, body: string) => apiClient.post<DirectoryCustomer>(`/sales/customers/${id}/notes`, { body }).then((r) => r.data),
};
