import { apiClient } from './client';

export interface WorkQueueItem {
  id: string;
  summary: string;
  outcome: string | null;
  activity_type_label: string;
  follow_up_on: string;
  priority: string;
  completed_at: string | null;
  customer_id: string;
  account_name: string;
  account_code: string;
  contact_id: string | null;
  contact_name: string | null;
  contact_title: string | null;
  contact_roles: string[];
  contact_influence: string | null;
  qualification_name: string;
  potential_name: string;
  account_owner_name: string;
  contact_owner_name: string | null;
  owner_user_id: string | null;
  owner_name: string;
  last_interaction_on: string | null;
}

export interface WorkQueueList {
  items: WorkQueueItem[];
  total: number;
  page: number;
  page_size: number;
}

export interface WorkQueueSummary {
  open: number;
  overdue: number;
  due_today: number;
  upcoming_7_days: number;
  unassigned: number;
  completed_this_week: number;
  my_open: number;
  completion_rate: number | null;
  completion_rate_basis: string;
  owners: { user_id: string; name: string; open: number; overdue: number; due_today: number; upcoming: number; completed_this_week: number }[];
}

export const salesWorkQueueApi = {
  list: async (params: Record<string, string | number | undefined>) =>
    (await apiClient.get<WorkQueueList>('/sales/work-queue', { params })).data,
  summary: async () => (await apiClient.get<WorkQueueSummary>('/sales/work-queue/summary')).data,
  gaps: async () => (await apiClient.get<Record<string, { count: number; items: { id: string; name?: string; code?: string; customer_id?: string; account_name?: string }[] }>>('/sales/work-queue/gaps')).data,
};
