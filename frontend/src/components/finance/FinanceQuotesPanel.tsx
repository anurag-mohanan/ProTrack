import { useEffect, useMemo, useRef, useState } from 'react';
import {
  Box,
  Button,
  Chip,
  Checkbox,
  Dialog,
  DialogActions,
  DialogContent,
  DialogTitle,
  FormControl,
  FormControlLabel,
  Grid,
  InputAdornment,
  InputLabel,
  MenuItem,
  Select,
  Stack,
  TextField,
  Typography,
} from '@mui/material';
import CalendarMonthOutlinedIcon from '@mui/icons-material/CalendarMonthOutlined';
import AccountBalanceWalletOutlinedIcon from '@mui/icons-material/AccountBalanceWalletOutlined';
import PaymentsOutlinedIcon from '@mui/icons-material/PaymentsOutlined';
import ReceiptLongOutlinedIcon from '@mui/icons-material/ReceiptLongOutlined';
import RequestQuoteOutlinedIcon from '@mui/icons-material/RequestQuoteOutlined';
import SearchOutlinedIcon from '@mui/icons-material/SearchOutlined';
import TrendingUpOutlinedIcon from '@mui/icons-material/TrendingUpOutlined';
import PendingActionsOutlinedIcon from '@mui/icons-material/PendingActionsOutlined';
import { keepPreviousData, useMutation, useQuery, useQueryClient } from '@tanstack/react-query';
import { apiClient } from '../../api/client';
import { fetchCustomers, fetchTeams } from '../../api/lookups';
import { ConfirmDialog } from '../common/ConfirmDialog';
import { LoadingState } from '../common/LoadingState';
import { useToast } from '../../context/ToastContext';
import { apiErrorMessage } from '../../utils/apiErrorMessage';
import { toFiniteNumber } from '../../utils/format';
import { KpiMetricCard } from '../ui/design-system/KpiMetricCard';
import { teamQueryParam } from './FinanceTeamFilter';
import {
  FinanceHeroBanner,
  FinanceSection,
  financeListRowSx,
  financeMoney,
} from './FinanceCockpitPrimitives';
import { InvoicePdfImportDialog } from './InvoicePdfImportDialog';
import { QuotePdfImportDialog } from './QuotePdfImportDialog';
import { FinanceQuotesTable } from './FinanceQuotesTable';
import { QuoteCashLedgerPanel } from './QuoteCashLedgerPanel';

type QuoteCashLine = {
  id: string;
  amount: number | string;
  line_date: string;
  notes?: string | null;
  reference?: string | null;
};

type QuoteRow = {
  id: string;
  customer_id: string;
  tool_number: string;
  external_quote_number?: string | null;
  currency_code: string;
  current_revision: string;
  team_id?: string | null;
  team_name?: string | null;
  customer_name?: string | null;
  project_linked?: boolean;
  project_id?: string | null;
  quoted_hours?: number | string | null;
  quoted_revenue?: number | string | null;
  base_quoted_revenue_inr?: number | string | null;
  fx_rate?: number | string | null;
  fx_date?: string | null;
  quoted_date?: string | null;
  invoiced_date?: string | null;
  is_invoiced?: boolean;
  customer_po_number?: string | null;
  is_paid?: boolean;
  paid_date?: string | null;
  payment_follow_up_due?: boolean;
  payment_follow_up_on?: string | null;
  total_invoiced?: number | string | null;
  total_paid?: number | string | null;
  balance_due?: number | string | null;
  remaining_to_invoice?: number | string | null;
  remaining_contract?: number | string | null;
  invoice_status?: string | null;
  payment_status?: string | null;
  is_partially_invoiced?: boolean;
  is_partially_paid?: boolean;
  financial_status?: string | null;
  invoice_percentage?: number | string | null;
  collection_percentage?: number | string | null;
  invoiced_hours?: number | string | null;
  remaining_hours?: number | string | null;
  closed_balance_hours?: number | string | null;
  closed_balance_amount?: number | string | null;
  hours_status?: string | null;
  remaining_hours_value?: number | string | null;
  is_financially_closed?: boolean;
  invoice_lines?: QuoteCashLine[];
  payment_lines?: QuoteCashLine[];
  billing_ready?: boolean;
  billing_gaps?: string[];
};

type QuoteImportItem = {
  quote_id: string;
  tool_number: string;
  external_quote_number?: string | null;
  customer_name?: string | null;
  team_name?: string | null;
  quoted_hours?: number | string | null;
  quoted_revenue?: number | string | null;
  currency_code?: string | null;
  project_linked?: boolean;
  project_created?: boolean;
  warnings?: string[];
};

type QuoteImportResult = {
  imported_count: number;
  items?: QuoteImportItem[];
};

type ManualQuoteForm = {
  customerId: string;
  quoteNumber: string;
  projectNumber: string;
  cost: string;
  currencyCode: string;
  quotedDate: string;
  customerPoNumber: string;
};

type ListFilter =
  | 'all'
  | 'not_invoiced'
  | 'partially_invoiced'
  | 'partially_invoiced_paid'
  | 'partially_invoiced_payment_pending'
  | 'fully_invoiced_payment_pending'
  | 'fully_invoiced_fully_paid'
  | 'over_invoiced'
  | 'missing_date'
  | 'unlinked'
  | 'invoiced'
  | 'awaiting_payment'
  | 'partially_paid'
  | 'follow_up';

const emptyManual: ManualQuoteForm = {
  customerId: '',
  quoteNumber: '',
  projectNumber: '',
  cost: '',
  currencyCode: '',
  quotedDate: new Date().toISOString().slice(0, 10),
  customerPoNumber: '',
};

function reportingInr(
  native: unknown,
  quoted: unknown,
  baseInr: unknown,
  currency: string | null | undefined,
): number | null {
  const code = (currency || 'INR').toUpperCase();
  const amount = toFiniteNumber(native);
  if (code === 'INR') return amount;
  const quotedAmount = toFiniteNumber(quoted);
  const base = toFiniteNumber(baseInr);
  if (quotedAmount > 0 && base > 0 && base !== quotedAmount) {
    return (amount / quotedAmount) * base;
  }
  return null;
}

export function FinanceQuotesPanel({ teamId }: { teamId: string }) {
  const { showSuccess, showError } = useToast();
  const queryClient = useQueryClient();
  const formRef = useRef<HTMLDivElement | null>(null);
  const [importTeamId, setImportTeamId] = useState(teamId);
  const [createProject, setCreateProject] = useState(true);
  const [manual, setManual] = useState<ManualQuoteForm>(emptyManual);
  const [editingId, setEditingId] = useState<string | null>(null);
  const [deleteTarget, setDeleteTarget] = useState<QuoteRow | null>(null);
  const [lastImport, setLastImport] = useState<QuoteImportItem[]>([]);
  const [invoicePdfOpen, setInvoicePdfOpen] = useState(false);
  const [quotePdfOpen, setQuotePdfOpen] = useState(false);
  const [listFilter, setListFilter] = useState<ListFilter>('all');
  const [search, setSearch] = useState('');
  const [debouncedSearch, setDebouncedSearch] = useState('');
  const [customerFilter, setCustomerFilter] = useState('');
  const [lifecycleFilter, setLifecycleFilter] = useState<'all' | 'active' | 'closed'>('all');
  const [pendingExcelFile, setPendingExcelFile] = useState<File | null>(null);
  const [excelTeamId, setExcelTeamId] = useState('');

  useEffect(() => {
    const handle = window.setTimeout(() => setDebouncedSearch(search.trim()), 300);
    return () => window.clearTimeout(handle);
  }, [search]);

  useEffect(() => {
    if (teamId && !editingId) setImportTeamId(teamId);
  }, [teamId, editingId]);

  const teamsQuery = useQuery({
    queryKey: ['lookup-teams'],
    queryFn: fetchTeams,
  });
  const customersQuery = useQuery({
    queryKey: ['lookup-customers'],
    queryFn: fetchCustomers,
  });
  const currenciesQuery = useQuery({
    queryKey: ['finance-currencies'],
    queryFn: async () =>
      (await apiClient.get<Array<{ code: string; name: string }>>('/finance/currencies')).data,
  });
  const listQ = teamQueryParam(teamId);
  const quotesStatsQuery = useQuery({
    queryKey: ['finance-quotes', teamId || 'all', 'stats'],
    queryFn: async () => (await apiClient.get<QuoteRow[]>(`/finance/quotes${listQ}`)).data,
  });
  const quotesQuery = useQuery({
    queryKey: [
      'finance-quotes',
      teamId || 'all',
      listFilter,
      debouncedSearch,
      customerFilter || 'all',
      lifecycleFilter,
    ],
    queryFn: async () => {
      const params = new URLSearchParams();
      if (teamId) params.set('team_id', teamId);
      if (listFilter !== 'all') params.set('list_filter', listFilter);
      if (debouncedSearch) params.set('q', debouncedSearch);
      if (customerFilter) params.set('customer_id', customerFilter);
      if (lifecycleFilter !== 'all') params.set('lifecycle', lifecycleFilter);
      const qs = params.toString();
      return (await apiClient.get<QuoteRow[]>(`/finance/quotes${qs ? `?${qs}` : ''}`)).data;
    },
    placeholderData: keepPreviousData,
  });

  type CustomerFinancialSummary = {
    customer_name?: string;
    totals?: {
      awarded?: number | string;
      invoiced?: number | string;
      to_be_invoiced?: number | string;
      collected?: number | string;
      outstanding?: number | string;
      closed_waived?: number | string;
    };
    projects?: {
      active?: number;
      financially_closed?: number;
      to_be_invoiced?: number;
      payment_pending?: number;
    };
    receivables?: Record<string, number | string>;
    unconverted_quote_count?: number;
  };

  const customerSummaryQuery = useQuery({
    queryKey: ['finance-customer-summary', customerFilter, teamId || 'all', lifecycleFilter],
    enabled: Boolean(customerFilter),
    queryFn: async () => {
      const params = new URLSearchParams();
      if (teamId) params.set('team_id', teamId);
      if (lifecycleFilter !== 'all') params.set('lifecycle', lifecycleFilter);
      const qs = params.toString();
      return (
        await apiClient.get<CustomerFinancialSummary>(
          `/finance/customers/${customerFilter}/financial-summary${qs ? `?${qs}` : ''}`,
        )
      ).data;
    },
  });

  const invalidateFinance = () => {
    void queryClient.invalidateQueries({ queryKey: ['finance-quotes'] });
    void queryClient.invalidateQueries({ queryKey: ['finance-dashboard'] });
    void queryClient.invalidateQueries({ queryKey: ['finance-receivables'] });
    void queryClient.invalidateQueries({ queryKey: ['finance-customer-summary'] });
    void queryClient.invalidateQueries({ queryKey: ['projects'] });
  };

  const applyImportResult = (data: QuoteImportResult, successLabel: string) => {
    setLastImport(data.items ?? []);
    const created = (data.items ?? []).filter((item) => item.project_created).length;
    const linked = (data.items ?? []).filter((item) => item.project_linked).length;
    showSuccess(
      `${successLabel}: ${data.imported_count}` +
        (created ? ` · ${created} project(s) created` : '') +
        (linked && !created ? ` · ${linked} linked` : ''),
    );
    invalidateFinance();
  };

  const buildPayload = () => {
    if (!importTeamId) throw new Error('Select a team.');
    if (!manual.customerId) throw new Error('Select a customer.');
    const projectNumber = manual.projectNumber.trim();
    if (!projectNumber) throw new Error('Project # is required.');
    const costRaw = manual.cost.trim().replace(/,/g, '');
    if (!costRaw) throw new Error('Cost (quoted amount) is required.');
    const cost = Number(costRaw);
    if (!Number.isFinite(cost) || cost < 0) {
      throw new Error('Cost must be a valid number.');
    }
    const currency =
      manual.currencyCode.trim().toUpperCase() ||
      customersQuery.data?.find((c) => c.id === manual.customerId)?.default_currency_code ||
      undefined;
    return {
      team_id: importTeamId,
      customer_id: manual.customerId,
      tool_number: projectNumber,
      quoted_revenue: cost,
      external_quote_number: manual.quoteNumber.trim() || null,
      currency_code: currency || null,
      quoted_date: manual.quotedDate.trim() || null,
      ...(editingId
        ? {
            customer_po_number: manual.customerPoNumber.trim() || null,
          }
        : {}),
      create_project: createProject,
    };
  };

  const cancelEdit = () => {
    setEditingId(null);
    setManual(emptyManual);
    if (teamId) setImportTeamId(teamId);
  };

  const startEdit = (quote: QuoteRow) => {
    setEditingId(quote.id);
    setImportTeamId(quote.team_id || teamId || '');
    setManual({
      customerId: quote.customer_id,
      quoteNumber: quote.external_quote_number ?? '',
      projectNumber: quote.tool_number ?? '',
      cost:
        quote.quoted_revenue === null || quote.quoted_revenue === undefined
          ? ''
          : String(quote.quoted_revenue),
      currencyCode: (quote.currency_code || '').toUpperCase(),
      quotedDate: quote.quoted_date ?? new Date().toISOString().slice(0, 10),
      customerPoNumber: quote.customer_po_number ?? '',
    });
    window.requestAnimationFrame(() => {
      formRef.current?.scrollIntoView({ behavior: 'smooth', block: 'start' });
    });
  };

  const saveMutation = useMutation({
    mutationFn: async () => {
      const payload = buildPayload();
      if (editingId) {
        return (await apiClient.patch<QuoteRow>(`/finance/quotes/${editingId}`, payload)).data;
      }
      return (
        await apiClient.post<QuoteImportResult>('/finance/quotes/manual', payload)
      ).data;
    },
    onSuccess: (data) => {
      if (editingId) {
        showSuccess('Quote updated');
        void queryClient.setQueryData(
          ['finance-quotes', teamId || 'all'],
          (prev: QuoteRow[] | undefined) =>
            (prev ?? []).map((row) =>
              row.id === (data as QuoteRow).id ? { ...row, ...(data as QuoteRow) } : row,
            ),
        );
        invalidateFinance();
        return;
      }
      applyImportResult(data as QuoteImportResult, 'Saved awarded quote');
      setManual((prev) => ({
        ...emptyManual,
        customerId: prev.customerId,
        currencyCode: prev.currencyCode,
      }));
    },
    onError: (error: unknown) => {
      showError(apiErrorMessage(error, editingId ? 'Could not update quote' : 'Could not save quote'));
    },
  });

  const deleteMutation = useMutation({
    mutationFn: async (id: string) => {
      await apiClient.delete(`/finance/quotes/${id}`);
    },
    onSuccess: () => {
      showSuccess('Quote deleted');
      setDeleteTarget(null);
      if (editingId && deleteTarget?.id === editingId) {
        cancelEdit();
      }
      invalidateFinance();
    },
    onError: (error: unknown) => {
      showError(apiErrorMessage(error, 'Could not delete quote'));
    },
  });

  const importMutation = useMutation({
    mutationFn: async ({ file, teamId: uploadTeamId }: { file: File; teamId: string }) => {
      if (!uploadTeamId) {
        throw new Error('Select a specific team before uploading this quote file.');
      }
      const lower = file.name.toLowerCase();
      if (lower.endsWith('.pdf')) {
        throw new Error(
          'Quote PDFs use extract → review → confirm. Use Import Quote PDF instead of batch upload.',
        );
      }
      const form = new FormData();
      form.append('file', file);
      form.append('team_id', uploadTeamId);
      form.append('create_project', createProject ? 'true' : 'false');
      return (await apiClient.post<QuoteImportResult>('/finance/quotes/import', form)).data;
    },
    onSuccess: (data) => {
      applyImportResult(data, 'Imported awarded quote(s)');
    },
    onError: (error: unknown) => {
      showError(apiErrorMessage(error, 'Quote import failed'));
    },
  });

  const teams = teamsQuery.data ?? [];
  const customers = useMemo(
    () => (customersQuery.data ?? []).filter((c) => c.is_active),
    [customersQuery.data],
  );
  const currencyOptions = useMemo(() => {
    const rows = currenciesQuery.data ?? [];
    if (rows.length > 0) return rows;
    return [
      { code: 'INR', name: 'Indian Rupee' },
      { code: 'USD', name: 'US Dollar' },
      { code: 'EUR', name: 'Euro' },
    ];
  }, [currenciesQuery.data]);

  const quotesAll = quotesStatsQuery.data ?? [];
  const filteredQuotes = quotesQuery.data ?? [];
  const quoteStats = useMemo(() => {
    const inrOf = (q: QuoteRow, native: unknown) =>
      reportingInr(native, q.quoted_revenue, q.base_quoted_revenue_inr, q.currency_code);
    const sumInr = (rows: QuoteRow[], pick: (q: QuoteRow) => unknown) =>
      rows.reduce((s, q) => {
        const value = inrOf(q, pick(q));
        return value == null ? s : s + value;
      }, 0);
    const awardedValue = sumInr(quotesAll, (q) => q.quoted_revenue);
    const totalInvoiced = sumInr(quotesAll, (q) => q.total_invoiced);
    const totalPaid = sumInr(quotesAll, (q) => q.total_paid);
    const toInvoice = sumInr(quotesAll, (q) => q.remaining_to_invoice);
    const unpaidReceivable = sumInr(quotesAll, (q) => q.balance_due);
    const byStatus = (status: string) =>
      quotesAll.filter((q) => (q.financial_status || '') === status);
    const sumAwarded = (rows: QuoteRow[]) => sumInr(rows, (q) => q.quoted_revenue);
    const unconvertedCount = quotesAll.filter(
      (q) => inrOf(q, q.quoted_revenue) == null && toFiniteNumber(q.quoted_revenue) > 0,
    ).length;
    const notInvoicedRows = byStatus('not_invoiced');
    const partialPaidRows = byStatus('partially_invoiced_paid');
    const partialPendingRows = byStatus('partially_invoiced_payment_pending');
    const fullPendingRows = byStatus('fully_invoiced_payment_pending');
    const fullPaidRows = byStatus('fully_invoiced_fully_paid');
    const overRows = byStatus('over_invoiced_requires_review');
    const awaitingPaymentCount = quotesAll.filter(
      (q) => toFiniteNumber(q.balance_due) > 0,
    ).length;
    const followUpDue = quotesAll.filter((q) => q.payment_follow_up_due).length;
    const missingDate = quotesAll.filter((q) => !q.quoted_date).length;
    const currencies = new Set(
      quotesAll.map((q) => (q.currency_code || 'INR').toUpperCase()).filter(Boolean),
    );
    return {
      count: quotesAll.length,
      awardedValue,
      totalInvoiced,
      totalPaid,
      toInvoice,
      unpaidReceivable,
      awaitingPaymentCount,
      followUpDue,
      missingDate,
      notInvoiced: notInvoicedRows.length,
      notInvoicedValue: sumAwarded(notInvoicedRows),
      partiallyInvoicedPaid: partialPaidRows.length,
      partiallyInvoicedPaidValue: sumAwarded(partialPaidRows),
      partiallyInvoicedPending: partialPendingRows.length,
      partiallyInvoicedPendingValue: sumAwarded(partialPendingRows),
      fullyInvoicedPending: fullPendingRows.length,
      fullyInvoicedPendingValue: sumAwarded(fullPendingRows),
      fullyPaid: fullPaidRows.length,
      fullyPaidValue: sumAwarded(fullPaidRows),
      overInvoiced: overRows.length,
      mixedFx: currencies.size > 1,
      currencyCount: currencies.size,
      unconvertedCount,
    };
  }, [quotesAll]);

  const canSaveManual =
    Boolean(importTeamId) &&
    Boolean(manual.customerId) &&
    Boolean(manual.projectNumber.trim()) &&
    Boolean(manual.cost.trim()) &&
    !saveMutation.isPending;
  // Start-import must never depend on team / save form validity.
  // Buttons stay enabled unless a batch upload is actively in flight.
  const importBusy = importMutation.isPending;

  const startExcelUpload = (file: File) => {
    if (importTeamId) {
      importMutation.mutate({ file, teamId: importTeamId });
      return;
    }
    setExcelTeamId('');
    setPendingExcelFile(file);
  };

  const confirmExcelUpload = () => {
    if (!pendingExcelFile) return;
    if (!excelTeamId) {
      showError('Select a specific team before uploading this quote file.');
      return;
    }
    const file = pendingExcelFile;
    setPendingExcelFile(null);
    setImportTeamId(excelTeamId);
    importMutation.mutate({ file, teamId: excelTeamId });
  };

  const toggleFilter = (next: ListFilter) => {
    setListFilter((prev) => (prev === next ? 'all' : next));
  };

  // Only block the whole panel on the *initial* load. Refetching after filter/search
  // changes must NOT remount inputs (that steals focus after every keystroke).
  if (quotesStatsQuery.isLoading && !quotesStatsQuery.data) {
    return <LoadingState message="Loading awarded quotes…" />;
  }

  if (quotesStatsQuery.isError && !quotesStatsQuery.data) {
    return (
      <Typography color="error" variant="body2">
        {apiErrorMessage(
          quotesStatsQuery.error,
          "We couldn't load the financial data. Please try again.",
        )}
      </Typography>
    );
  }

  return (
    <Stack spacing={2.5}>
      <FinanceHeroBanner
        title="Awarded Quotes & Revenue"
        subtitle="Commercial lifecycle: Awarded → Invoiced → Paid. Status is derived from invoice and payment lines — never maintained manually. PDF import uses extract → review → confirm."
        chips={
          <>
            <Chip size="small" label={teamId ? 'Team scope' : 'All teams'} sx={{ fontWeight: 700 }} />
            <Chip size="small" variant="outlined" label={`${quoteStats.count} awarded`} />
            {quoteStats.notInvoiced > 0 ? (
              <Chip
                size="small"
                color="warning"
                label={`${quoteStats.notInvoiced} not invoiced`}
                onClick={() => setListFilter('not_invoiced')}
              />
            ) : null}
            {quoteStats.awaitingPaymentCount > 0 ? (
              <Chip
                size="small"
                color="info"
                label={`${quoteStats.awaitingPaymentCount} awaiting payment`}
                onClick={() => setListFilter('awaiting_payment')}
              />
            ) : null}
            {quoteStats.followUpDue > 0 ? (
              <Chip
                size="small"
                color="error"
                label={`${quoteStats.followUpDue} payment follow-up`}
                onClick={() => setListFilter('follow_up')}
              />
            ) : null}
            {quoteStats.mixedFx ? (
              <Chip size="small" color="info" label="Mixed FX → base INR" />
            ) : null}
            {quoteStats.unconvertedCount > 0 ? (
              <Chip
                size="small"
                color="warning"
                label={`${quoteStats.unconvertedCount} excluded — no locked rate`}
              />
            ) : null}
            {quoteStats.missingDate > 0 ? (
              <Chip
                size="small"
                color="warning"
                variant="outlined"
                label={`${quoteStats.missingDate} missing date`}
                onClick={() => setListFilter('missing_date')}
              />
            ) : null}
          </>
        }
      />

      <Grid container spacing={1.5}>
        <Grid size={{ xs: 12, sm: 6, md: 2 }}>
          <KpiMetricCard
            compact
            accent="primary"
            icon={RequestQuoteOutlinedIcon}
            title="Total awarded"
            value={financeMoney(quoteStats.awardedValue, 'INR')}
            subtitle={`${quoteStats.count} quotes · contract value`}
            selected={listFilter === 'all'}
            onClick={() => setListFilter('all')}
          />
        </Grid>
        <Grid size={{ xs: 12, sm: 6, md: 2 }}>
          <KpiMetricCard
            compact
            accent="success"
            icon={TrendingUpOutlinedIcon}
            title="Total invoiced"
            value={financeMoney(quoteStats.totalInvoiced, 'INR')}
            subtitle="Billed via invoice lines"
            selected={listFilter === 'invoiced'}
            onClick={() => toggleFilter('invoiced')}
          />
        </Grid>
        <Grid size={{ xs: 12, sm: 6, md: 2 }}>
          <KpiMetricCard
            compact
            accent="info"
            icon={ReceiptLongOutlinedIcon}
            title="Collected"
            value={financeMoney(quoteStats.totalPaid, 'INR')}
            subtitle="Cash received (payment date)"
          />
        </Grid>
        <Grid size={{ xs: 12, sm: 6, md: 3 }}>
          <KpiMetricCard
            compact
            accent="warning"
            icon={CalendarMonthOutlinedIcon}
            title="To be invoiced"
            value={financeMoney(quoteStats.toInvoice, 'INR')}
            subtitle={`${quoteStats.notInvoiced} not started`}
            selected={listFilter === 'not_invoiced'}
            onClick={() => toggleFilter('not_invoiced')}
          />
        </Grid>
        <Grid size={{ xs: 12, sm: 6, md: 3 }}>
          <KpiMetricCard
            compact
            accent="warning"
            icon={ReceiptLongOutlinedIcon}
            title="Outstanding"
            value={financeMoney(quoteStats.unpaidReceivable, 'INR')}
            subtitle={`${quoteStats.awaitingPaymentCount} with balance due`}
            selected={listFilter === 'awaiting_payment'}
            onClick={() => toggleFilter('awaiting_payment')}
          />
        </Grid>
      </Grid>

      <Grid container spacing={1.5}>
        <Grid size={{ xs: 12, sm: 6, md: 3 }}>
          <KpiMetricCard
            compact
            accent="success"
            icon={TrendingUpOutlinedIcon}
            title="Fully invoiced & paid"
            value={financeMoney(quoteStats.fullyPaidValue, 'INR')}
            subtitle={`${quoteStats.fullyPaid} quotes · awarded value`}
            selected={listFilter === 'fully_invoiced_fully_paid'}
            onClick={() => toggleFilter('fully_invoiced_fully_paid')}
          />
        </Grid>
        <Grid size={{ xs: 12, sm: 6, md: 3 }}>
          <KpiMetricCard
            compact
            accent="info"
            icon={RequestQuoteOutlinedIcon}
            title="Partially invoiced & paid"
            value={financeMoney(quoteStats.partiallyInvoicedPaidValue, 'INR')}
            subtitle={`${quoteStats.partiallyInvoicedPaid} · more to bill`}
            selected={listFilter === 'partially_invoiced_paid'}
            onClick={() => toggleFilter('partially_invoiced_paid')}
          />
        </Grid>
        <Grid size={{ xs: 12, sm: 6, md: 3 }}>
          <KpiMetricCard
            compact
            accent="warning"
            icon={ReceiptLongOutlinedIcon}
            title="Not invoiced"
            value={financeMoney(quoteStats.notInvoicedValue, 'INR')}
            subtitle={`${quoteStats.notInvoiced} awarded · ₹0 billed`}
            selected={listFilter === 'not_invoiced'}
            onClick={() => toggleFilter('not_invoiced')}
          />
        </Grid>
        <Grid size={{ xs: 12, sm: 6, md: 3 }}>
          <KpiMetricCard
            compact
            accent="warning"
            icon={CalendarMonthOutlinedIcon}
            title="Fully invoiced · pending"
            value={financeMoney(quoteStats.fullyInvoicedPendingValue, 'INR')}
            subtitle={`${quoteStats.fullyInvoicedPending} awaiting collection`}
            selected={listFilter === 'fully_invoiced_payment_pending'}
            onClick={() => toggleFilter('fully_invoiced_payment_pending')}
          />
        </Grid>
      </Grid>

      <FinanceSection
        title="Import document"
        subtitle="Start here: import a quote or invoice file. Extraction runs first; Team and other required fields are confirmed before save — not before opening the importer. All teams on the page filter does not block these buttons."
      >
        <Box sx={{ display: 'flex', gap: 1, flexWrap: 'wrap', alignItems: 'center' }}>
          <Button
            variant="contained"
            data-testid="finance-import-quote-pdf"
            disabled={importBusy}
            onClick={() => {
              if (editingId) cancelEdit();
              setQuotePdfOpen(true);
            }}
          >
            Import Quote PDF
          </Button>
          <Button
            variant="contained"
            color="secondary"
            data-testid="finance-import-invoice-pdf"
            disabled={importBusy}
            onClick={() => {
              if (editingId) cancelEdit();
              setInvoicePdfOpen(true);
            }}
          >
            Import Invoice PDF
          </Button>
          <Button
            variant="outlined"
            component="label"
            data-testid="finance-upload-quote-file"
            disabled={importBusy}
          >
            {importBusy ? 'Uploading…' : 'Upload Quote File'}
            <input
              hidden
              type="file"
              accept=".xlsx,.xlsm,.csv,application/vnd.openxmlformats-officedocument.spreadsheetml.sheet,application/vnd.ms-excel.sheet.macroEnabled.12,text/csv"
              onChange={(event) => {
                const file = event.target.files?.[0];
                if (file) {
                  if (editingId) cancelEdit();
                  startExcelUpload(file);
                }
                event.target.value = '';
              }}
            />
          </Button>
        </Box>
        {!importTeamId ? (
          <Typography variant="caption" color="text.secondary" sx={{ display: 'block', mt: 1 }}>
            Page filter is All teams — that is fine for starting an import. A specific team is required
            only when you confirm/save.
          </Typography>
        ) : null}
      </FinanceSection>

      <Box ref={formRef}>
        <FinanceSection
          title={editingId ? 'Edit awarded quote' : 'Add awarded quote'}
          subtitle={
            editingId
              ? 'Update Quote #, Project #, Cost, Customer, Team, Quoted date, and Invoiced status, then Save changes.'
              : 'Enter Quote #, Project # (Customer Project #), Cost, Customer, Team, and Quoted date for Annual Plan sales sync.'
          }
        >
          <Stack spacing={1.5} sx={{ maxWidth: 960 }}>
            <Stack direction={{ xs: 'column', sm: 'row' }} spacing={1.5} sx={{ flexWrap: 'wrap' }}>
              <FormControl size="small" sx={{ minWidth: 220 }} required>
                <InputLabel>Team</InputLabel>
                <Select
                  label="Team"
                  value={importTeamId}
                  displayEmpty
                  onChange={(e) => setImportTeamId(e.target.value)}
                >
                  <MenuItem value="">
                    <em>Select a team…</em>
                  </MenuItem>
                  {teams.map((team) => (
                    <MenuItem key={team.id} value={team.id}>
                      {team.name}
                    </MenuItem>
                  ))}
                </Select>
              </FormControl>
              <FormControl size="small" sx={{ minWidth: 260 }} required>
                <InputLabel>Customer</InputLabel>
                <Select
                  label="Customer"
                  value={manual.customerId}
                  onChange={(e) => {
                    const id = e.target.value;
                    const customer = customers.find((c) => c.id === id);
                    setManual((prev) => ({
                      ...prev,
                      customerId: id,
                      currencyCode:
                        prev.currencyCode ||
                        customer?.default_currency_code?.toUpperCase() ||
                        '',
                    }));
                  }}
                >
                  {customers.map((customer) => (
                    <MenuItem key={customer.id} value={customer.id}>
                      {customer.name}
                    </MenuItem>
                  ))}
                </Select>
              </FormControl>
            </Stack>

            <Stack direction={{ xs: 'column', sm: 'row' }} spacing={1.5} sx={{ flexWrap: 'wrap' }}>
              <TextField
                size="small"
                label="Quote #"
                placeholder="e.g. QT-2026-27-005"
                value={manual.quoteNumber}
                onChange={(e) =>
                  setManual((prev) => ({ ...prev, quoteNumber: e.target.value }))
                }
                sx={{ minWidth: 200, flex: 1 }}
              />
              <TextField
                size="small"
                required
                label="Project #"
                placeholder="Customer Project #"
                value={manual.projectNumber}
                onChange={(e) =>
                  setManual((prev) => ({ ...prev, projectNumber: e.target.value }))
                }
                sx={{ minWidth: 160, flex: 1 }}
              />
              <TextField
                size="small"
                required
                label="Cost"
                placeholder="Quoted amount"
                value={manual.cost}
                onChange={(e) => setManual((prev) => ({ ...prev, cost: e.target.value }))}
                sx={{ minWidth: 140, flex: 1 }}
                helperText="Quoted revenue / Total"
              />
              <TextField
                size="small"
                type="date"
                label="Quoted date"
                value={manual.quotedDate}
                onChange={(e) =>
                  setManual((prev) => ({ ...prev, quotedDate: e.target.value }))
                }
                slotProps={{ inputLabel: { shrink: true } }}
                sx={{ minWidth: 160 }}
                helperText="FY quarter for Annual Plan sales"
              />
              {editingId ? (
                <TextField
                  size="small"
                  label="Customer PO #"
                  placeholder="PO number"
                  value={manual.customerPoNumber}
                  onChange={(e) =>
                    setManual((prev) => ({ ...prev, customerPoNumber: e.target.value }))
                  }
                  sx={{ minWidth: 160, flex: 1 }}
                  helperText="Customer purchase order"
                />
              ) : null}
              <FormControl size="small" sx={{ minWidth: 130 }}>
                <InputLabel>Currency</InputLabel>
                <Select
                  label="Currency"
                  value={manual.currencyCode || ''}
                  onChange={(e) =>
                    setManual((prev) => ({
                      ...prev,
                      currencyCode: String(e.target.value).toUpperCase(),
                    }))
                  }
                >
                  {currencyOptions.map((currency) => (
                    <MenuItem key={currency.code} value={currency.code.toUpperCase()}>
                      {currency.code.toUpperCase()}
                    </MenuItem>
                  ))}
                </Select>
              </FormControl>
            </Stack>

            {editingId ? (
              <QuoteCashLedgerPanel
                quote={
                  (quotesAll.find((q) => q.id === editingId) as QuoteRow | undefined) ?? {
                    id: editingId,
                    currency_code: manual.currencyCode || 'INR',
                    quoted_revenue: manual.cost,
                    total_invoiced: 0,
                    total_paid: 0,
                    balance_due: 0,
                    remaining_to_invoice: 0,
                    invoice_lines: [],
                    payment_lines: [],
                  }
                }
                onChanged={(updated) => {
                  void queryClient.setQueryData(
                    ['finance-quotes', teamId || 'all'],
                    (prev: QuoteRow[] | undefined) =>
                      (prev ?? []).map((row) =>
                        row.id === updated.id ? { ...row, ...updated } : row,
                      ),
                  );
                  invalidateFinance();
                }}
              />
            ) : null}

            <Stack
              direction={{ xs: 'column', sm: 'row' }}
              spacing={1.5}
              sx={{ alignItems: 'center' }}
            >
              <FormControlLabel
                control={
                  <Checkbox
                    checked={createProject}
                    onChange={(e) => setCreateProject(e.target.checked)}
                    size="small"
                  />
                }
                label="Create project if missing"
              />
              <Button
                variant="contained"
                disabled={!canSaveManual}
                onClick={() => saveMutation.mutate()}
              >
                {saveMutation.isPending
                  ? 'Saving…'
                  : editingId
                    ? 'Save changes'
                    : 'Save quote'}
              </Button>
              {editingId ? (
                <Button variant="outlined" onClick={cancelEdit}>
                  Cancel
                </Button>
              ) : null}
            </Stack>
            {!importTeamId ? (
              <Typography variant="caption" color="warning.main">
                Select a specific team before saving. “All teams” is only for filtering the list.
              </Typography>
            ) : !canSaveManual && !saveMutation.isPending ? (
              <Typography variant="caption" color="text.secondary">
                Customer, Project #, and Cost are required before this quote can be saved.
              </Typography>
            ) : null}
          </Stack>
        </FinanceSection>
      </Box>

      <QuotePdfImportDialog
        open={quotePdfOpen}
        onClose={() => setQuotePdfOpen(false)}
        teamId={importTeamId || undefined}
        teams={teams}
        createProject={createProject}
        onImported={(data) => {
          applyImportResult(data as QuoteImportResult, 'Imported quote from PDF');
        }}
        onTeamSelected={(id) => setImportTeamId(id)}
      />

      <InvoicePdfImportDialog
        open={invoicePdfOpen}
        onClose={() => setInvoicePdfOpen(false)}
        teamId={importTeamId || undefined}
        onImported={() => {
          void queryClient.invalidateQueries({ queryKey: ['finance-quotes'] });
          void queryClient.invalidateQueries({ queryKey: ['finance-dashboard'] });
        }}
      />

      <Dialog
        open={Boolean(pendingExcelFile)}
        onClose={() => setPendingExcelFile(null)}
        fullWidth
        maxWidth="xs"
      >
        <DialogTitle>Select team for upload</DialogTitle>
        <DialogContent>
          <Typography variant="body2" color="text.secondary" sx={{ mb: 2 }}>
            {pendingExcelFile
              ? `“${pendingExcelFile.name}” needs a specific team before it can be imported. All teams is not valid for save.`
              : null}
          </Typography>
          <FormControl fullWidth size="small" required>
            <InputLabel>Team</InputLabel>
            <Select
              label="Team"
              value={excelTeamId}
              onChange={(e) => setExcelTeamId(e.target.value)}
            >
              {teams.map((team) => (
                <MenuItem key={team.id} value={team.id}>
                  {team.name}
                </MenuItem>
              ))}
            </Select>
          </FormControl>
        </DialogContent>
        <DialogActions>
          <Button onClick={() => setPendingExcelFile(null)}>Cancel</Button>
          <Button
            variant="contained"
            disabled={!excelTeamId || importMutation.isPending}
            onClick={confirmExcelUpload}
          >
            Upload
          </Button>
        </DialogActions>
      </Dialog>
      {lastImport.length > 0 && !editingId ? (
        <FinanceSection
          title="Last save / import"
          subtitle="Result of the most recent manual save or file upload."
        >
          <Stack spacing={1.25}>
            {lastImport.map((item) => (
              <Box key={item.quote_id} sx={financeListRowSx}>
                <Box>
                  <Typography sx={{ fontWeight: 600 }}>
                    {item.external_quote_number
                      ? `${item.external_quote_number} · ${item.tool_number}`
                      : item.tool_number}
                  </Typography>
                  <Typography variant="body2" color="text.secondary">
                    {item.customer_name ?? 'Customer'} · {item.team_name ?? 'No team'} ·{' '}
                    {item.quoted_hours ?? '—'} hrs ·{' '}
                    {financeMoney(item.quoted_revenue, item.currency_code || 'INR')}
                    {item.project_created
                      ? ' · Created project'
                      : item.project_linked
                        ? ' · Linked project'
                        : ' · Unlinked'}
                  </Typography>
                  {(item.warnings ?? []).map((warning) => (
                    <Typography
                      key={warning}
                      variant="caption"
                      color="warning.main"
                      sx={{ display: 'block' }}
                    >
                      {warning}
                    </Typography>
                  ))}
                </Box>
              </Box>
            ))}
          </Stack>
        </FinanceSection>
      ) : null}

      {customerFilter && customerSummaryQuery.data ? (
        <FinanceSection
          title={`Customer: ${customerSummaryQuery.data.customer_name || 'Selected'}`}
          subtitle={
            lifecycleFilter === 'all'
              ? 'Overall customer totals in INR, converted once at each quote’s locked rate.'
              : `Filtered results (${lifecycleFilter} finance lifecycle), in INR at each quote’s locked rate.`
          }
        >
          <Grid container spacing={1.5}>
            {(
              [
                ['Awarded', customerSummaryQuery.data.totals?.awarded, RequestQuoteOutlinedIcon],
                ['Invoiced', customerSummaryQuery.data.totals?.invoiced, ReceiptLongOutlinedIcon],
                [
                  'To be invoiced',
                  customerSummaryQuery.data.totals?.to_be_invoiced,
                  PendingActionsOutlinedIcon,
                ],
                ['Collected', customerSummaryQuery.data.totals?.collected, PaymentsOutlinedIcon],
                [
                  'Outstanding',
                  customerSummaryQuery.data.totals?.outstanding,
                  AccountBalanceWalletOutlinedIcon,
                ],
              ] as const
            ).map(([label, value, icon]) => (
              <Grid key={label} size={{ xs: 6, sm: 4, md: 2.4 }}>
                <KpiMetricCard
                  compact
                  icon={icon}
                  title={label}
                  value={financeMoney(value, 'INR')}
                />
              </Grid>
            ))}
          </Grid>
          <Typography variant="caption" color="text.secondary" sx={{ mt: 1.5, display: 'block' }}>
            Active projects: {customerSummaryQuery.data.projects?.active ?? 0}
            {' · '}
            Financially closed: {customerSummaryQuery.data.projects?.financially_closed ?? 0}
            {' · '}
            To invoice: {customerSummaryQuery.data.projects?.to_be_invoiced ?? 0}
            {' · '}
            Payment pending: {customerSummaryQuery.data.projects?.payment_pending ?? 0}
            {' · '}
            Not yet due:{' '}
            {financeMoney(customerSummaryQuery.data.receivables?.not_yet_due, 'INR')}
            {' · '}
            Overdue: {financeMoney(customerSummaryQuery.data.receivables?.overdue, 'INR')}
          </Typography>
          {(customerSummaryQuery.data.unconverted_quote_count ?? 0) > 0 ? (
            <Typography variant="caption" color="warning.main" sx={{ mt: 0.5, display: 'block' }}>
              {customerSummaryQuery.data.unconverted_quote_count} quote
              {customerSummaryQuery.data.unconverted_quote_count === 1 ? '' : 's'} excluded from
              these INR totals because no exchange rate is locked. Original amounts are unchanged.
            </Typography>
          ) : null}
        </FinanceSection>
      ) : null}

      <FinanceSection
        title="Awarded quotes"
        subtitle={
          listFilter === 'all' && !search.trim()
            ? 'Status cards above filter by awarded-value classification. Amounts on status cards are Awarded Value (not double-counted with Invoiced/Paid KPIs).'
            : `Showing ${filteredQuotes.length} of ${quoteStats.count} quotes (server filter)`
        }
        action={
          <Stack
            direction={{ xs: 'column', sm: 'row' }}
            spacing={1}
            sx={{ alignItems: { xs: 'stretch', sm: 'center' }, flexWrap: 'wrap' }}
          >
            <TextField
              select
              size="small"
              label="Customer"
              value={customerFilter}
              onChange={(e) => setCustomerFilter(e.target.value)}
              sx={{ minWidth: { xs: '100%', sm: 220 } }}
            >
              <MenuItem value="">All customers</MenuItem>
              {customers.map((c) => (
                <MenuItem key={c.id} value={c.id}>
                  {c.name}
                </MenuItem>
              ))}
            </TextField>
            <TextField
              select
              size="small"
              label="Finance lifecycle"
              value={lifecycleFilter}
              onChange={(e) =>
                setLifecycleFilter(e.target.value as 'all' | 'active' | 'closed')
              }
              sx={{ minWidth: { xs: '100%', sm: 160 } }}
            >
              <MenuItem value="all">All</MenuItem>
              <MenuItem value="active">Active finance</MenuItem>
              <MenuItem value="closed">Financially closed</MenuItem>
            </TextField>
            <TextField
              size="small"
              placeholder="Search quote, project, customer…"
              value={search}
              onChange={(e) => setSearch(e.target.value)}
              sx={{ minWidth: { xs: '100%', sm: 240 } }}
              slotProps={{
                input: {
                  startAdornment: (
                    <InputAdornment position="start">
                      <SearchOutlinedIcon fontSize="small" color="action" />
                    </InputAdornment>
                  ),
                },
              }}
            />
            <Stack direction="row" spacing={0.75} useFlexGap sx={{ flexWrap: 'wrap' }}>
              {(
                [
                  { key: 'not_invoiced' as const, label: 'Not invoiced' },
                  { key: 'partially_invoiced_paid' as const, label: 'Partial & paid' },
                  {
                    key: 'partially_invoiced_payment_pending' as const,
                    label: 'Partial · payment pending',
                  },
                  {
                    key: 'fully_invoiced_payment_pending' as const,
                    label: 'Fully invoiced · pending',
                  },
                  { key: 'fully_invoiced_fully_paid' as const, label: 'Fully paid' },
                  { key: 'over_invoiced' as const, label: 'Over-invoiced' },
                  { key: 'awaiting_payment' as const, label: 'Any balance due' },
                  { key: 'follow_up' as const, label: 'Follow-up due' },
                  { key: 'unlinked' as const, label: 'Unlinked' },
                  { key: 'missing_date' as const, label: 'No date' },
                ] as const
              ).map((chip) => (
                <Chip
                  key={chip.key}
                  size="small"
                  label={chip.label}
                  variant={listFilter === chip.key ? 'filled' : 'outlined'}
                  color={listFilter === chip.key ? 'primary' : 'default'}
                  onClick={() => toggleFilter(chip.key)}
                />
              ))}
              {(listFilter !== 'all' ||
                search.trim() ||
                customerFilter ||
                lifecycleFilter !== 'all') && (
                <Chip
                  size="small"
                  label="Clear"
                  onClick={() => {
                    setListFilter('all');
                    setSearch('');
                    setDebouncedSearch('');
                    setCustomerFilter('');
                    setLifecycleFilter('all');
                  }}
                />
              )}
            </Stack>
          </Stack>
        }
      >
        <FinanceQuotesTable
          rows={filteredQuotes}
          emptyMessage={
            quoteStats.count === 0
              ? 'No awarded quotes yet — save or import the first one above.'
              : 'No quotes match the selected filters.'
          }
          onEdit={startEdit}
          onDelete={setDeleteTarget}
        />
      </FinanceSection>

      <ConfirmDialog
        open={Boolean(deleteTarget)}
        title="Delete quote?"
        message="This removes the quote from Finance lists and Overview team revenue (soft-delete)."
        recordName={
          deleteTarget
            ? `${deleteTarget.external_quote_number ? `${deleteTarget.external_quote_number} · ` : ''}${deleteTarget.tool_number} · ${deleteTarget.customer_name ?? 'Customer'} · ${deleteTarget.currency_code}${deleteTarget.quoted_revenue != null ? ` ${deleteTarget.quoted_revenue}` : ''}`
            : undefined
        }
        confirmLabel="Delete"
        danger
        loading={deleteMutation.isPending}
        onClose={() => setDeleteTarget(null)}
        onConfirm={() => {
          if (deleteTarget) deleteMutation.mutate(deleteTarget.id);
        }}
      />
    </Stack>
  );
}
