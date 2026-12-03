import { useCallback, useEffect, useMemo, useRef, useState } from 'react';
import { Link as RouterLink, useSearchParams } from 'react-router-dom';
import {
  Box,
  Chip,
  FormControlLabel,
  Grid,
  Link,
  Stack,
  Switch,
  Typography,
} from '@mui/material';
import AccountBalanceOutlinedIcon from '@mui/icons-material/AccountBalanceOutlined';
import AddIcon from '@mui/icons-material/Add';
import BusinessOutlinedIcon from '@mui/icons-material/BusinessOutlined';
import NotesOutlinedIcon from '@mui/icons-material/NotesOutlined';
import BarChartOutlinedIcon from '@mui/icons-material/BarChartOutlined';
import type { GridColDef, GridRowSelectionModel, GridSortModel } from '@mui/x-data-grid';
import { useQueryClient } from '@tanstack/react-query';
import { PageHeader } from '../../components/common/PageHeader';
import { PageContainer } from '../../components/common/PageContainer';
import { ServerPaginatedDataGrid } from '../../components/common/ServerPaginatedDataGrid';
import { LoadingState } from '../../components/common/LoadingState';
import { AdminDeleteButton } from '../../components/admin/AdminDeleteButton';
import { useToast } from '../../context/ToastContext';
import { getErrorMessage } from '../../api/client';
import { contactsApi, customersApi } from '../../api/resources';
import { salesProfileApi, type SalesLookups, type SalesProfileSummary, type SalesWorkSummary } from '../../api/salesProfile';
import { CustomerSalesSection } from '../../components/customers/CustomerSalesSection';
import { SalesAccountWork } from '../../components/customers/SalesAccountWork';
import { SalesAccountContacts } from '../../components/customers/SalesAccountContacts';
import { SalesQueueTools } from '../../components/customers/SalesQueueTools';
import { AccountSourcePanel } from '../../components/customers/AccountSourcePanel';
import { fetchTeams, fetchWorkingModels } from '../../api/lookups';
import { fetchProjectTemplates, fetchProjectTypes } from '../../api/projectTemplates';
import { ensureArray } from '../../types/pagination';
import type { Contact, Customer, CustomerPaymentMilestone, WorkingModel } from '../../types';
import {
  fetchCustomerPaymentMilestones,
  replaceCustomerPaymentMilestones,
} from '../../api/paymentSchedule';
import type { ProjectTemplate, ProjectType } from '../../types/ProjectTemplate';
import type { Team } from '../../types/Team';
import { ContentCard } from '../../components/ui/cards';
import { ProsohmButton } from '../../components/ui/ProsohmButton';
import {
  DrawerQuickActions,
  CollapsibleFormSection,
  FormDrawer,
  FormField,
  FormSection,
  FormSelect,
  RecordDetailDrawer,
  SearchToolbar,
  StickyRecordHeader,
  TableRowActions,
} from '../../components/ui/design-system';
import { useDebouncedValue } from '../../hooks/useDebouncedValue';
import { useOpenCreateFromQuery } from '../../hooks/useOpenCreateFromQuery';
import { formatCellValue, formatDateTime } from '../../utils/format';
import { optionalString, optionalUuid, validateRequiredFields } from '../../utils/formValues';
import { accessContextFromUser, canDeleteRecords, canViewSalesProfile, canCreateSalesProfile, canEditSalesProfile, canAssignSalesOwner, canChangeSalesAccountType, canChangeSalesRelationshipStatus, canChangeSalesPriority, canChangeSalesQualification, canChangeSalesResearch, canEditSalesIntelligence, canAddSalesNote, canCreateSalesActivity, canUpdateSalesActivity, canConfigureSalesLookups, canSaveSalesView, canManageSharedSalesViews, canViewSalesPortfolio, canCreateSalesContact, canViewSalesContacts } from '../../utils/permissions';
import { useAuth } from '../../context/AuthContext';
import { DATA_GRID_ACTIONS_COLUMN_WIDTH } from '../../theme/componentStyles';

interface CustomerFormState {
  name: string;
  code: string;
  notes: string;
  address: string;
  is_active: boolean;
  default_project_template_id: string;
  default_team_id: string;
  default_project_type_id: string;
  default_working_model_id: string;
  default_folder_structure: string;
  due_date_calculation: string;
  project_number_format: string;
  project_number_prefix: string;
  default_currency_code: string;
  default_payment_model: string;
  default_payment_terms: string;
  default_payment_terms_days: string;
  default_payment_terms_description: string;
  country: string;
  state: string;
  city: string;
  website: string;
  tax_registration_number: string;
}

const emptyForm: CustomerFormState = {
  name: '',
  code: '',
  notes: '',
  address: '',
  is_active: true,
  default_project_template_id: '',
  default_team_id: '',
  default_project_type_id: '',
  default_working_model_id: '',
  default_folder_structure: '',
  due_date_calculation: 'from_start',
  project_number_format: '',
  project_number_prefix: '',
  default_currency_code: 'INR',
  default_payment_model: '',
  default_payment_terms: '',
  default_payment_terms_days: '',
  default_payment_terms_description: '',
  country: '',
  state: '',
  city: '',
  website: '',
  tax_registration_number: '',
};

const CUSTOMER_SECTION_STORAGE_KEY = 'protrack:sections:customer-form';

function lookupId(options: Array<{ id: string; code?: string }> | undefined, value?: string) {
  if (!value) return '';
  return options?.find((row) => row.id === value || row.code === value)?.id ?? value;
}

const SORT_FIELDS: Record<string, string> = {
  name: 'name',
  code: 'code',
  created_at: 'created_at',
  is_active: 'is_active',
  sales_qualification: 'qualification',
  sales_potential: 'potential',
  sales_owner: 'owner',
  sales_research: 'research',
  sales_account_type: 'account_type',
  next_follow_up: 'follow_up',
  last_activity: 'last_activity',
};

export default function CustomersPage() {
  const { user } = useAuth();
  const access = accessContextFromUser(user);
  const isAdmin = canDeleteRecords(user?.role_name ?? '');
  const showSales = canViewSalesProfile(access);
  const [searchParams] = useSearchParams();
  const { showSuccess, showError } = useToast();
  const queryClient = useQueryClient();
  const [contacts, setContacts] = useState<Contact[]>([]);
  const [teams, setTeams] = useState<Team[]>([]);
  const [projectTypes, setProjectTypes] = useState<ProjectType[]>([]);
  const [projectTemplates, setProjectTemplates] = useState<ProjectTemplate[]>([]);
  const [workingModels, setWorkingModels] = useState<WorkingModel[]>([]);
  const [loading, setLoading] = useState(true);
  const [saving, setSaving] = useState(false);
  const [search, setSearch] = useState('');
  const [accountState, setAccountState] = useState<'active' | 'archived'>('active');
  const [country, setCountry] = useState('');
  const [dataQuality, setDataQuality] = useState('');
  const [salesType, setSalesType] = useState('');
  const [salesStatus, setSalesStatus] = useState('');
  const [salesOwner, setSalesOwner] = useState('');
  const [salesPriority, setSalesPriority] = useState('');
  const [salesQualification, setSalesQualification] = useState('');
  const [salesResearch, setSalesResearch] = useState('');
  const [followUp, setFollowUp] = useState('');
  const [salesSort, setSalesSort] = useState('');
  const [sortModel, setSortModel] = useState<GridSortModel>([]);
  const [selectedIds, setSelectedIds] = useState<Set<string>>(new Set());
  const [allMatching, setAllMatching] = useState(false);
  const [pageIds, setPageIds] = useState<string[]>([]);
  const [matchingTotal, setMatchingTotal] = useState(0);
  const [workSummary, setWorkSummary] = useState<SalesWorkSummary | null>(null);
  const [salesLookups, setSalesLookups] = useState<SalesLookups | null>(null);
  const [salesOwners, setSalesOwners] = useState<Array<{ id: string; name: string }>>([]);
  const [salesSummaries, setSalesSummaries] = useState<Record<string, SalesProfileSummary>>({});
  const debouncedSearch = useDebouncedValue(search);
  const [formOpen, setFormOpen] = useState(false);
  const [selectedCustomer, setSelectedCustomer] = useState<Customer | null>(null);
  const [editingCustomer, setEditingCustomer] = useState<Customer | null>(null);
  const [form, setForm] = useState<CustomerFormState>(emptyForm);
  const [milestones, setMilestones] = useState<CustomerPaymentMilestone[]>([]);
  const baselineRef = useRef('');

  const serializeForm = (values: CustomerFormState) => JSON.stringify(values);

  const isFormDirty = useMemo(
    () => serializeForm(form) !== baselineRef.current,
    [form],
  );

  const handleDiscardForm = () => {
    setForm(JSON.parse(baselineRef.current) as CustomerFormState);
  };

  const contactCounts = useMemo(() => {
    const counts = new Map<string, number>();
    contacts.forEach((contact) => {
      counts.set(contact.customer_id, (counts.get(contact.customer_id) ?? 0) + 1);
    });
    return counts;
  }, [contacts]);

  const handleCustomerPage = useCallback(
    ({ items, total }: { items: Customer[]; total: number }) => {
      const ids = items.map((item) => item.id);
      setPageIds(ids);
      setMatchingTotal(total);
      if (!showSales) return;
      if (ids.length === 0) {
        setSalesSummaries({});
        return;
      }
      void salesProfileApi
        .summaries(ids)
        .then((rows) => {
          const next: Record<string, SalesProfileSummary> = {};
          rows.forEach((row) => {
            next[row.customer_id] = row;
          });
          setSalesSummaries(next);
        })
        .catch(() => setSalesSummaries({}));
    },
    [showSales],
  );
  const listFilters = useMemo(() => {
    const params: Record<string, string> = {};
    if (accountState === 'archived') params.is_active = 'false';
    if (debouncedSearch.trim()) params.search = debouncedSearch.trim();
    if (country.trim()) params.country = country.trim();
    if (dataQuality) params.data_quality = dataQuality;
    if (showSales && salesType) params.sales_account_type_id = salesType;
    if (showSales && salesStatus) params.sales_relationship_status_id = salesStatus;
    if (showSales && ['unassigned', 'assigned', 'inactive_owner'].includes(salesOwner)) params.sales_owner_scope = salesOwner;
    else if (showSales && salesOwner) params.sales_owner_user_id = salesOwner;
    if (showSales && ['not_assessed', 'high', 'medium', 'low', 'normal', 'strategic'].includes(salesPriority)) params.sales_potential = salesPriority;
    else if (showSales && salesPriority) params.sales_priority_id = salesPriority;
    if (showSales && salesQualification) params.sales_qualification = salesQualification;
    if (showSales && salesResearch) params.sales_research = salesResearch;
    if (showSales && followUp) params.follow_up = followUp;
    const headerSort = sortModel[0];
    const sortKey = headerSort ? SORT_FIELDS[headerSort.field] : '';
    if (sortKey) params.sort = `${headerSort?.sort === 'desc' ? '-' : ''}${sortKey}`;
    else if (showSales && salesSort) params.sales_sort = salesSort;
    return params;
  }, [accountState, country, dataQuality, debouncedSearch, followUp, salesOwner, salesPriority, salesQualification, salesResearch, salesSort, salesStatus, salesType, showSales, sortModel]);

  const selectionKey = useMemo(() => {
    const { sort: _sort, sales_sort: _salesSort, ...filters } = listFilters;
    return JSON.stringify(filters);
  }, [listFilters]);

  useEffect(() => {
    setSelectedIds(new Set());
    setAllMatching(false);
  }, [selectionKey]);

  const applyQueueFilters = (filters: Record<string, string>, nextSort = '') => {
    setSearch(filters.search ?? '');
    setCountry(filters.country ?? '');
    setDataQuality(filters.data_quality ?? '');
    setSalesType(filters.sales_account_type_id ?? '');
    setSalesStatus(filters.sales_relationship_status_id ?? '');
    setSalesOwner(filters.sales_owner_scope === 'unassigned' ? 'unassigned' : filters.sales_owner_user_id === 'me' ? user?.id ?? '' : filters.sales_owner_user_id ?? '');
    setSalesPriority(lookupId(salesLookups?.priorities, filters.sales_potential ?? filters.sales_priority_id));
    setSalesQualification(filters.sales_qualification === 'unreviewed' ? 'unreviewed' : lookupId(salesLookups?.qualification_statuses, filters.sales_qualification));
    setSalesResearch(filters.sales_research === 'not_started' ? 'not_started' : lookupId(salesLookups?.research_statuses, filters.sales_research));
    setFollowUp(filters.follow_up ?? '');
    setSalesSort(nextSort);
    setSortModel([]);
  };

  const refreshCustomers = useCallback(() => {
    void queryClient.invalidateQueries({ queryKey: ['customers'] });
  }, [queryClient]);

  const loadData = useCallback(async () => {
    setLoading(true);
    try {
      const [contactsData, teamsData, typesData, templatesData, modelsData] =
        await Promise.all([
          contactsApi.list({ limit: 500 }),
          fetchTeams(),
          fetchProjectTypes(),
          fetchProjectTemplates(),
          fetchWorkingModels(),
        ]);
      const safeContacts = ensureArray<Contact>(contactsData);
      const safeTeams = ensureArray<Team>(teamsData);
      const safeTypes = ensureArray<ProjectType>(typesData);
      const safeTemplates = ensureArray<ProjectTemplate>(templatesData);
      setContacts(safeContacts);
      setTeams(safeTeams.filter((team) => team.is_active));
      setProjectTypes(safeTypes.filter((type) => type.is_active));
      setProjectTemplates(safeTemplates.filter((template) => template.is_active));
      setWorkingModels(modelsData.filter((model) => model.is_active && !model.is_archived));
      refreshCustomers();
    } catch (error) {
      showError(getErrorMessage(error));
    } finally {
      setLoading(false);
    }
  }, [refreshCustomers, showError]);

  useEffect(() => {
    void loadData();
  }, [loadData]);

  useEffect(() => {
    const customerId = searchParams.get('customer');
    if (!customerId) return;
    void customersApi.get(customerId).then(setSelectedCustomer).catch(() => undefined);
  }, [searchParams]);

  useEffect(() => {
    if (!showSales) return;
    const owner = searchParams.get('sales_owner_user_id');
    const scope = searchParams.get('sales_owner_scope');
    if (owner) setSalesOwner(owner);
    else if (scope) setSalesOwner(scope);
    const qualification = searchParams.get('sales_qualification');
    const research = searchParams.get('sales_research');
    const potential = searchParams.get('sales_potential');
    const countryParam = searchParams.get('country');
    const accountType = searchParams.get('sales_account_type_id');
    const follow = searchParams.get('follow_up');
    if (qualification) setSalesQualification(qualification === 'unreviewed' ? 'unreviewed' : lookupId(salesLookups?.qualification_statuses, qualification));
    if (research) setSalesResearch(research === 'not_started' ? 'not_started' : lookupId(salesLookups?.research_statuses, research));
    if (potential) setSalesPriority(potential === 'not_assessed' ? 'not_assessed' : lookupId(salesLookups?.priorities, potential));
    if (countryParam) setCountry(countryParam);
    if (accountType) setSalesType(accountType);
    if (follow) setFollowUp(follow);
  }, [salesLookups, searchParams, showSales]);

  useEffect(() => {
    if (!showSales) return;
    void salesProfileApi.lookups().then(setSalesLookups).catch(() => setSalesLookups(null));
    void salesProfileApi.owners().then(setSalesOwners).catch(() => setSalesOwners([]));
    void salesProfileApi.workSummary().then(setWorkSummary).catch(() => setWorkSummary(null));
  }, [showSales]);

  const openCreate = () => {
    setEditingCustomer(null);
    setForm(emptyForm);
    setMilestones([]);
    baselineRef.current = serializeForm(emptyForm);
    setFormOpen(true);
  };

  useOpenCreateFromQuery(openCreate);

  const openEdit = (customer: Customer) => {
    setEditingCustomer(customer);
    const nextForm: CustomerFormState = {
      name: customer.name,
      code: customer.code ?? '',
      notes: customer.notes ?? '',
      address: customer.address ?? '',
      is_active: customer.is_active,
      default_project_template_id: customer.default_project_template_id ?? '',
      default_team_id: customer.default_team_id ?? '',
      default_project_type_id: customer.default_project_type_id ?? '',
      default_working_model_id: customer.default_working_model_id ?? '',
      default_folder_structure: customer.default_folder_structure ?? '',
      due_date_calculation: customer.due_date_calculation ?? 'from_start',
      project_number_format: customer.project_number_format ?? '',
      project_number_prefix: customer.project_number_prefix ?? '',
      default_currency_code: customer.default_currency_code ?? 'INR',
      default_payment_model: customer.default_payment_model ?? '',
      default_payment_terms: customer.default_payment_terms ?? '',
      default_payment_terms_days:
        customer.default_payment_terms_days != null
          ? String(customer.default_payment_terms_days)
          : '',
      default_payment_terms_description: customer.default_payment_terms_description ?? '',
      country: customer.country ?? '',
      state: customer.state ?? '',
      city: customer.city ?? '',
      website: customer.website ?? '',
      tax_registration_number: customer.tax_registration_number ?? '',
    };
    setForm(nextForm);
    baselineRef.current = serializeForm(nextForm);
    setFormOpen(true);
    void (async () => {
      try {
        const rows = await fetchCustomerPaymentMilestones(customer.id);
        setMilestones(
          rows.map((m) => ({
            sequence: m.sequence,
            name: m.name,
            percentage: m.percentage ?? null,
            fixed_amount: m.fixed_amount ?? null,
            trigger_type: m.trigger_type,
            trigger_description: m.trigger_description ?? null,
            invoice_timing: m.invoice_timing ?? 'ON_TRIGGER',
            payment_timing: m.payment_timing ?? 'NET_DAYS',
            payment_terms_days: m.payment_terms_days ?? null,
            due_date_rule: m.due_date_rule ?? null,
            is_active: m.is_active ?? true,
          })),
        );
      } catch {
        setMilestones([]);
      }
    })();
  };

  const handleSave = async () => {
    const validationError = validateRequiredFields(
      { name: form.name },
      [{ key: 'name', label: 'Name' }],
    );
    if (validationError) {
      showError(validationError);
      return;
    }

    setSaving(true);
    try {
      const payload = {
        name: form.name,
        code: optionalString(form.code),
        notes: optionalString(form.notes),
        address: optionalString(form.address),
        is_active: form.is_active,
        default_project_template_id: optionalUuid(form.default_project_template_id),
        default_team_id: optionalUuid(form.default_team_id),
        default_project_type_id: optionalUuid(form.default_project_type_id),
        default_working_model_id: optionalUuid(form.default_working_model_id),
        default_folder_structure: optionalString(form.default_folder_structure),
        due_date_calculation: form.due_date_calculation as Customer['due_date_calculation'],
        project_number_format: optionalString(form.project_number_format),
        project_number_prefix: optionalString(form.project_number_prefix),
        default_currency_code: form.default_currency_code || 'INR',
        default_payment_model: optionalString(form.default_payment_model),
        default_payment_terms: optionalString(form.default_payment_terms),
        default_payment_terms_days: form.default_payment_terms_days
          ? Number(form.default_payment_terms_days)
          : null,
        default_payment_terms_description: optionalString(
          form.default_payment_terms_description,
        ),
        country: optionalString(form.country),
        state: optionalString(form.state),
        city: optionalString(form.city),
        website: optionalString(form.website),
        tax_registration_number: optionalString(form.tax_registration_number),
      };
      let savedId = editingCustomer?.id;
      if (editingCustomer) {
        await customersApi.update(editingCustomer.id, payload);
        showSuccess('Customer updated successfully.');
      } else {
        const created = await customersApi.create(payload);
        savedId = (created as Customer).id;
        showSuccess('Customer created successfully.');
      }
      if (savedId) {
        await replaceCustomerPaymentMilestones(savedId, milestones);
      }
      setFormOpen(false);
      await loadData();
    } catch (error) {
      showError(getErrorMessage(error));
    } finally {
      setSaving(false);
    }
  };

  const columns: GridColDef<Customer>[] = [
    { field: 'name', headerName: 'Name', flex: 1.5, minWidth: 160 },
    { field: 'code', headerName: 'Account ID', flex: 1, minWidth: 120 },
    {
      field: 'location',
      headerName: 'Location',
      width: 160,
      sortable: false,
      valueGetter: (_value, row: Customer) =>
        [row.city, row.state, row.country].filter(Boolean).join(', ') || '—',
    },
    {
      field: 'notes',
      headerName: 'Notes',
      flex: 1.5,
      minWidth: 160,
      valueFormatter: (value) => formatCellValue(value as string | null),
    },
    {
      field: 'is_active',
      headerName: 'Active',
      width: 100,
      renderCell: (params) => (
        <Chip
          label={params.value ? 'Active' : 'Inactive'}
          size="small"
          color={params.value ? 'success' : 'default'}
        />
      ),
    },
    {
      field: 'contacts',
      headerName: 'Contacts',
      width: 110,
      sortable: false,
      renderCell: (params) => {
        const count = contactCounts.get(params.row.id) ?? 0;
        return (
          <Link
            component={RouterLink}
            to={`/admin/contacts?customer_id=${params.row.id}`}
            underline="hover"
            onClick={(event) => event.stopPropagation()}
          >
            {count}
          </Link>
        );
      },
    },
    {
      field: 'created_at',
      headerName: 'Created Date',
      width: 130,
      valueFormatter: (value) => formatDateTime(value as string | undefined),
    },
    ...(showSales
      ? [
          {
            field: 'sales_qualification',
            headerName: 'Qualification',
            width: 150,
            valueGetter: (_value: unknown, row: Customer) => salesSummaries[row.id]?.qualification_name || 'Not Reviewed',
          },
          {
            field: 'sales_potential',
            headerName: 'Potential',
            width: 130,
            valueGetter: (_value: unknown, row: Customer) => salesSummaries[row.id]?.potential_name || 'Not Assessed',
          },
          {
            field: 'sales_owner',
            headerName: 'Sales owner',
            width: 150,
            valueGetter: (_value: unknown, row: Customer) => salesSummaries[row.id]?.owner_name || 'Unassigned',
          },
          {
            field: 'sales_research',
            headerName: 'Research',
            width: 150,
            valueGetter: (_value: unknown, row: Customer) => salesSummaries[row.id]?.research_name || 'Not Started',
          },
          {
            field: 'sales_account_type',
            headerName: 'Account type',
            width: 150,
            valueGetter: (_value: unknown, row: Customer) =>
              salesSummaries[row.id]?.account_type_name || '—',
          },
          {
            field: 'next_follow_up',
            headerName: 'Next follow-up',
            width: 140,
            valueGetter: (_value: unknown, row: Customer) => salesSummaries[row.id]?.next_follow_up_on || '—',
          },
          {
            field: 'last_activity',
            headerName: 'Last activity',
            width: 140,
            valueGetter: (_value: unknown, row: Customer) => salesSummaries[row.id]?.last_activity_on || '—',
          },
        ]
      : []),
    ...(isAdmin
      ? [
          {
            field: 'actions',
            headerName: '',
            width: DATA_GRID_ACTIONS_COLUMN_WIDTH + 40,
            sortable: false,
            filterable: false,
            renderCell: (params) => (
              <TableRowActions
                onEdit={() => openEdit(params.row)}
                deleteAction={
                  <AdminDeleteButton
                    resource="customers"
                    recordId={params.row.id}
                    recordName={params.row.name}
                    onDeleted={() => void loadData()}
                    showArchive
                    showDeactivate={false}
                    onArchive={async () => {
                      await customersApi.update(params.row.id, { is_active: false });
                      showSuccess('Customer archived.');
                      await loadData();
                    }}
                  />
                }
              />
            ),
          } satisfies GridColDef<Customer>,
        ]
      : []),
  ];

  if (loading) return <LoadingState message="Loading customers…" />;

  return (
    <PageContainer>
      <PageHeader
        title="Customers"
        subtitle="Manage customer records and relationships"
        action={
          isAdmin ? (
            <ProsohmButton buttonVariant="primary" startIcon={<AddIcon />} onClick={openCreate}>
              Create Customer
            </ProsohmButton>
          ) : undefined
        }
      />
      {canConfigureSalesLookups(access) ? (
        <Typography variant="body2">
          <Link component={RouterLink} to="/admin/sales-import">
            Open the sales import
          </Link>
          {' · '}
          <Link component={RouterLink} to="/admin/sales-exceptions">
            Review held accounts
          </Link>
          {canViewSalesPortfolio(access) ? (
            <>
              {' · '}
              <Link component={RouterLink} to="/sales/portfolio">
                Open portfolio allocation
              </Link>
            </>
          ) : null}
          {canViewSalesContacts(access) ? (
            <>
              {' · '}
              <Link component={RouterLink} to="/sales/contacts">
                Open sales contacts
              </Link>
              {' · '}
              <Link component={RouterLink} to="/sales/work-queue">
                Open the work queue
              </Link>
            </>
          ) : null}
          . A dry run writes nothing. Exception review does not import the held accounts.
        </Typography>
      ) : null}
      {showSales && workSummary ? (
        <Stack direction="row" spacing={1} useFlexGap sx={{ flexWrap: 'wrap' }}>
          {workSummary.cards.map((card) => (
            <Chip
              key={card.key}
              label={`${card.label}: ${card.count}`}
              clickable
              color={card.key === 'not_reviewed' || card.key === 'overdue' ? 'warning' : 'default'}
              onClick={() => {
                setSalesQualification(card.filter.sales_qualification === 'unreviewed' ? 'unreviewed' : lookupId(salesLookups?.qualification_statuses, card.filter.sales_qualification));
                setSalesResearch(card.filter.sales_research === 'not_started' ? 'not_started' : lookupId(salesLookups?.research_statuses, card.filter.sales_research));
                setSalesPriority(card.filter.sales_potential === 'not_assessed' ? 'not_assessed' : lookupId(salesLookups?.priorities, card.filter.sales_potential));
                setSalesOwner(card.filter.sales_owner_scope ?? '');
                setFollowUp(card.filter.follow_up ?? '');
                setSalesType('');
                setSalesStatus('');
              }}
            />
          ))}
          {workSummary.owners.map((owner) => (
            <Chip
              key={owner.user_id ?? owner.name}
              label={`${owner.name}: ${owner.count} assigned, ${owner.not_reviewed ?? 0} not reviewed, ${owner.researching ?? 0} researching, ${owner.qualified ?? 0} qualified, ${owner.high_potential ?? 0} high potential, ${owner.follow_ups_due ?? 0} follow-ups due`}
              clickable
              onClick={() => {
                if (owner.user_id) setSalesOwner(owner.user_id);
              }}
            />
          ))}
        </Stack>
      ) : null}
      {showSales ? (
        <SalesQueueTools
          filters={Object.fromEntries(Object.entries(listFilters).filter(([key]) => key !== 'sort' && key !== 'sales_sort'))}
          sort={String(listFilters.sort ?? listFilters.sales_sort ?? '')}
          selectedIds={[...selectedIds]}
          selectedCount={allMatching ? matchingTotal : selectedIds.size}
          matchingTotal={matchingTotal}
          allMatching={allMatching}
          lookups={salesLookups}
          owners={salesOwners}
          canSave={canSaveSalesView(access)}
          canShare={canManageSharedSalesViews(access)}
          canAssign={canAssignSalesOwner(access)}
          canQualification={canChangeSalesQualification(access)}
          canResearch={canChangeSalesResearch(access)}
          canPotential={canChangeSalesPriority(access)}
          onApplyView={applyQueueFilters}
          onReset={() => applyQueueFilters({}, '')}
          onSelectMatching={() => setAllMatching(true)}
          onClearSelection={() => { setSelectedIds(new Set()); setAllMatching(false); }}
          onCompleted={() => {
            refreshCustomers();
            void salesProfileApi.workSummary().then(setWorkSummary).catch(() => setWorkSummary(null));
          }}
          onError={showError}
          onSuccess={showSuccess}
        />
      ) : null}

      <SearchToolbar sticky>
        <FormSelect
          label="Accounts"
          value={accountState}
          onChange={(event) => setAccountState(event.target.value === 'archived' ? 'archived' : 'active')}
          options={[
            { value: 'active', label: 'Active' },
            { value: 'archived', label: 'Archived' },
          ]}
          sx={{ minWidth: 160 }}
        />
        <FormField
          label="Search by name, account ID, website, or location"
          value={search}
          onChange={(event) => setSearch(event.target.value)}
          sx={{ minWidth: 280, flex: 1, maxWidth: 480 }}
        />
        <FormField
          label="Country"
          value={country}
          onChange={(event) => setCountry(event.target.value)}
          sx={{ minWidth: 160 }}
        />
        <FormSelect
          label="Data quality"
          value={dataQuality}
          onChange={(event) => setDataQuality(String(event.target.value))}
          options={[
            { value: '', label: 'All records' },
            { value: 'open_exception', label: 'Open exception' },
          ]}
          sx={{ minWidth: 180 }}
        />
        {showSales && salesLookups ? (
          <>
            <FormSelect
              label="Account type"
              value={salesType}
              onChange={(event) => setSalesType(String(event.target.value))}
              options={[{ value: '', label: 'All types' }, ...salesLookups.account_types.map((row) => ({ value: row.id, label: row.name }))]}
              sx={{ minWidth: 180 }}
            />
            <FormSelect
              label="Relationship"
              value={salesStatus}
              onChange={(event) => setSalesStatus(String(event.target.value))}
              options={[{ value: '', label: 'All statuses' }, ...salesLookups.relationship_statuses.map((row) => ({ value: row.id, label: row.name }))]}
              sx={{ minWidth: 180 }}
            />
            <FormSelect
              label="Sales owner"
              value={salesOwner}
              onChange={(event) => setSalesOwner(String(event.target.value))}
              options={[{ value: '', label: 'All owners' }, { value: 'unassigned', label: 'Unassigned' }, { value: 'assigned', label: 'Assigned' }, { value: 'inactive_owner', label: 'Inactive owner' }, ...salesOwners.map((row) => ({ value: row.id, label: row.name }))]}
              sx={{ minWidth: 180 }}
            />
            <FormSelect
              label="Potential"
              value={salesPriority}
              onChange={(event) => setSalesPriority(String(event.target.value))}
              options={[{ value: '', label: 'All potential' }, { value: 'not_assessed', label: 'Not Assessed' }, ...salesLookups.priorities.map((row) => ({ value: row.id, label: row.name }))]}
              sx={{ minWidth: 160 }}
            />
            <FormSelect
              label="Qualification"
              value={salesQualification}
              onChange={(event) => setSalesQualification(String(event.target.value))}
              options={[{ value: '', label: 'All qualification' }, { value: 'unreviewed', label: 'Not Reviewed' }, ...(salesLookups.qualification_statuses ?? []).map((row) => ({ value: row.id, label: row.name }))]}
              sx={{ minWidth: 180 }}
            />
            <FormSelect
              label="Research"
              value={salesResearch}
              onChange={(event) => setSalesResearch(String(event.target.value))}
              options={[{ value: '', label: 'All research' }, { value: 'not_started', label: 'Not Started' }, ...(salesLookups.research_statuses ?? []).map((row) => ({ value: row.id, label: row.name }))]}
              sx={{ minWidth: 180 }}
            />
            <FormSelect
              label="Follow-up"
              value={followUp}
              onChange={(event) => setFollowUp(String(event.target.value))}
              options={[
                { value: '', label: 'All follow-ups' },
                { value: 'overdue', label: 'Overdue' },
                { value: 'today', label: 'Due today' },
                { value: 'upcoming', label: 'Upcoming' },
              ]}
              sx={{ minWidth: 160 }}
            />
            <FormSelect
              label="Sort"
              value={salesSort}
              onChange={(event) => setSalesSort(String(event.target.value))}
              options={[
                { value: '', label: 'Default order' },
                { value: 'qualification', label: 'Qualification' },
                { value: 'potential', label: 'Potential' },
                { value: 'owner', label: 'Owner' },
              ]}
              sx={{ minWidth: 160 }}
            />
          </>
        ) : null}
      </SearchToolbar>

      <ContentCard noPadding>
        <ServerPaginatedDataGrid<Customer, Customer>
          queryKey={['customers']}
          fetcher={customersApi.listPaginated}
          filters={listFilters}
          enabled={!loading}
          columns={columns}
          pinLeftFields={['name']}
          autoHeight
          onPageDataChange={handleCustomerPage}
          checkboxSelection={showSales}
          disableRowSelectionOnClick
          keepNonExistentRowsSelected
          sortingMode="server"
          sortModel={sortModel}
          onSortModelChange={(model) => {
            setSortModel(model);
            setSalesSort('');
          }}
          rowSelectionModel={{ type: 'include', ids: new Set(allMatching ? pageIds : pageIds.filter((id) => selectedIds.has(id))) } satisfies GridRowSelectionModel}
          onRowSelectionModelChange={(model) => {
            const included = model.type === 'exclude'
              ? pageIds.filter((id) => !model.ids.has(id))
              : pageIds.filter((id) => model.ids.has(String(id)));
            setAllMatching(false);
            setSelectedIds((current) => {
              const next = new Set(current);
              pageIds.forEach((id) => next.delete(id));
              included.forEach((id) => next.add(id));
              return next;
            });
          }}
          onRowOpen={(rowId) => {
            setSelectedCustomer((current) =>
              current?.id === rowId ? current : ({ id: rowId } as Customer),
            );
            void customersApi.get(String(rowId)).then(setSelectedCustomer).catch((error) => {
              showError(getErrorMessage(error));
            });
          }}
        />
      </ContentCard>

      <FormDrawer
        open={formOpen}
        onClose={() => setFormOpen(false)}
        title={editingCustomer ? 'Edit Customer' : 'Create Customer'}
        subtitle="Manage customer profile and account status."
        icon={BusinessOutlinedIcon}
        formId="customer-form"
        width={560}
        submitLabel={editingCustomer ? 'Save Changes' : 'Create Customer'}
        loading={saving}
        dirty={isFormDirty}
        onDiscard={handleDiscardForm}
      >
        <Box
          component="form"
          id="customer-form"
          onSubmit={(event) => {
            event.preventDefault();
            void handleSave();
          }}
          sx={{ display: 'flex', flexDirection: 'column', gap: 2.5 }}
        >
          <StickyRecordHeader
            compact
            mode={editingCustomer ? 'full' : 'draft'}
            primaryLabel={form.name || 'New Customer'}
            secondaryLabel={form.code ? `Code ${form.code}` : 'Customer profile'}
            customerName={form.name || null}
            stickyTop={0}
          />

          <CollapsibleFormSection
            sectionId="general-information"
            storageKey={CUSTOMER_SECTION_STORAGE_KEY}
            title="General Information"
            icon={BusinessOutlinedIcon}
          >
            <Grid size={{ xs: 12 }}>
              <FormField
                label="Name"
                required
                value={form.name}
                onChange={(event) =>
                  setForm((current) => ({ ...current, name: event.target.value }))
                }
              />
            </Grid>
            <Grid size={{ xs: 12, sm: 6 }}>
              <FormField
                label="Code"
                value={form.code}
                onChange={(event) =>
                  setForm((current) => ({ ...current, code: event.target.value }))
                }
              />
            </Grid>
            <Grid size={{ xs: 12, sm: 6 }}>
              <FormControlLabel
                control={
                  <Switch
                    checked={form.is_active}
                    onChange={(event) =>
                      setForm((current) => ({
                        ...current,
                        is_active: event.target.checked,
                      }))
                    }
                  />
                }
                label="Active customer"
              />
            </Grid>
            <Grid size={{ xs: 12, sm: 6 }}>
              <FormSelect
                label="Default currency"
                value={form.default_currency_code}
                helper="Used as the default for quotes and multi-country customers. Changing this does not rewrite historical INR postings."
                options={[
                  { value: 'INR', label: 'INR — Indian Rupee' },
                  { value: 'USD', label: 'USD — US Dollar' },
                  { value: 'EUR', label: 'EUR — Euro' },
                  { value: 'GBP', label: 'GBP — British Pound' },
                  { value: 'AED', label: 'AED — UAE Dirham' },
                  { value: 'SGD', label: 'SGD — Singapore Dollar' },
                ]}
                onChange={(event) =>
                  setForm((current) => ({
                    ...current,
                    default_currency_code: String(event.target.value),
                  }))
                }
              />
            </Grid>
          </CollapsibleFormSection>

          <CollapsibleFormSection
            sectionId="commercial-payment"
            storageKey={CUSTOMER_SECTION_STORAGE_KEY}
            title="Commercial / Payment Profile"
            icon={AccountBalanceOutlinedIcon}
          >
            <Grid size={{ xs: 12, sm: 6 }}>
              <FormSelect
                label="Default payment model"
                value={form.default_payment_model}
                options={[
                  { value: '', label: 'Not set' },
                  { value: 'NET_TERMS', label: 'Net terms' },
                  { value: 'MILESTONE_BASED', label: 'Milestone based' },
                  { value: 'MIXED', label: 'Mixed' },
                  { value: 'DUE_ON_RECEIPT', label: 'Due on receipt' },
                  { value: 'CUSTOM', label: 'Custom' },
                ]}
                onChange={(event) =>
                  setForm((current) => ({
                    ...current,
                    default_payment_model: String(event.target.value),
                  }))
                }
              />
            </Grid>
            <Grid size={{ xs: 12, sm: 6 }}>
              <FormSelect
                label="Default payment terms"
                value={form.default_payment_terms}
                options={[
                  { value: '', label: 'No terms' },
                  { value: 'Due on Receipt', label: 'Due on Receipt' },
                  { value: 'Net 15', label: 'Net 15' },
                  { value: 'Net 30', label: 'Net 30' },
                  { value: 'Net 45', label: 'Net 45' },
                  { value: 'Net 60', label: 'Net 60' },
                  { value: 'Net 90', label: 'Net 90' },
                  { value: 'Net 120', label: 'Net 120' },
                ]}
                onChange={(event) => {
                  const label = String(event.target.value);
                  const daysMatch = label.match(/Net\s+(\d+)/i);
                  setForm((current) => ({
                    ...current,
                    default_payment_terms: label,
                    default_payment_terms_days: daysMatch
                      ? daysMatch[1]
                      : label === 'Due on Receipt'
                        ? '0'
                        : current.default_payment_terms_days,
                  }));
                }}
              />
            </Grid>
            <Grid size={{ xs: 12, sm: 4 }}>
              <FormField
                label="Payment terms days"
                value={form.default_payment_terms_days}
                onChange={(event) =>
                  setForm((current) => ({
                    ...current,
                    default_payment_terms_days: event.target.value,
                  }))
                }
              />
            </Grid>
            <Grid size={{ xs: 12, sm: 8 }}>
              <FormField
                label="Payment terms description"
                value={form.default_payment_terms_description}
                onChange={(event) =>
                  setForm((current) => ({
                    ...current,
                    default_payment_terms_description: event.target.value,
                  }))
                }
              />
            </Grid>
            <Grid size={{ xs: 12 }}>
              <FormField
                label="Address"
                value={form.address}
                multiline
                minRows={2}
                onChange={(event) =>
                  setForm((current) => ({ ...current, address: event.target.value }))
                }
              />
            </Grid>
            <Grid size={{ xs: 12, sm: 4 }}>
              <FormField
                label="Country"
                value={form.country}
                onChange={(event) =>
                  setForm((current) => ({ ...current, country: event.target.value }))
                }
              />
            </Grid>
            <Grid size={{ xs: 12, sm: 4 }}>
              <FormField
                label="State"
                value={form.state}
                onChange={(event) =>
                  setForm((current) => ({ ...current, state: event.target.value }))
                }
              />
            </Grid>
            <Grid size={{ xs: 12, sm: 4 }}>
              <FormField
                label="City"
                value={form.city}
                onChange={(event) =>
                  setForm((current) => ({ ...current, city: event.target.value }))
                }
              />
            </Grid>
            <Grid size={{ xs: 12, sm: 6 }}>
              <FormField
                label="Website"
                value={form.website}
                onChange={(event) =>
                  setForm((current) => ({ ...current, website: event.target.value }))
                }
              />
            </Grid>
            <Grid size={{ xs: 12, sm: 6 }}>
              <FormField
                label="Tax / GST / VAT #"
                value={form.tax_registration_number}
                onChange={(event) =>
                  setForm((current) => ({
                    ...current,
                    tax_registration_number: event.target.value,
                  }))
                }
              />
            </Grid>
            <Grid size={{ xs: 12 }}>
              <Box sx={{ display: 'flex', justifyContent: 'space-between', mb: 1 }}>
                <Typography variant="subtitle2">Default payment schedule</Typography>
                <ProsohmButton
                  size="small"
                  onClick={() =>
                    setMilestones((current) => [
                      ...current,
                      {
                        sequence: current.length + 1,
                        name: '',
                        percentage: null,
                        trigger_type: 'PROJECT_COMPLETION',
                        invoice_timing: 'ON_TRIGGER',
                        payment_timing: 'NET_DAYS',
                        payment_terms_days: form.default_payment_terms_days
                          ? Number(form.default_payment_terms_days)
                          : null,
                        is_active: true,
                      },
                    ])
                  }
                >
                  Add milestone
                </ProsohmButton>
              </Box>
              <Stack spacing={1}>
                {milestones.length === 0 ? (
                  <Typography variant="caption" color="text.secondary">
                    No milestone template. Net-terms customers can leave this empty.
                  </Typography>
                ) : null}
                {milestones.map((m, index) => (
                  <Stack
                    key={`ms-${index}`}
                    direction={{ xs: 'column', sm: 'row' }}
                    spacing={1}
                    useFlexGap
                    sx={{ flexWrap: 'wrap' }}
                  >
                    <FormField
                      label="Name"
                      value={m.name}
                      sx={{ minWidth: 140, flex: 1 }}
                      onChange={(event) =>
                        setMilestones((rows) =>
                          rows.map((row, i) =>
                            i === index ? { ...row, name: event.target.value } : row,
                          ),
                        )
                      }
                    />
                    <FormField
                      label="%"
                      value={m.percentage != null ? String(m.percentage) : ''}
                      sx={{ width: 90 }}
                      onChange={(event) =>
                        setMilestones((rows) =>
                          rows.map((row, i) =>
                            i === index
                              ? {
                                  ...row,
                                  percentage: event.target.value
                                    ? Number(event.target.value)
                                    : null,
                                }
                              : row,
                          ),
                        )
                      }
                    />
                    <FormSelect
                      label="Trigger"
                      value={m.trigger_type}
                      sx={{ minWidth: 180 }}
                      options={[
                        { value: 'PROJECT_KICKOFF', label: 'Project kickoff' },
                        { value: 'PROJECT_START', label: 'Project start' },
                        { value: 'OKTT_PART_DATA_RECEIVED', label: 'OKTT part data' },
                        { value: 'OKTT_DATA_RECEIVED', label: 'OKTT data' },
                        { value: 'PROJECT_COMPLETION', label: 'Project completion' },
                        { value: 'CUSTOM_EVENT', label: 'Custom event' },
                      ]}
                      onChange={(event) =>
                        setMilestones((rows) =>
                          rows.map((row, i) =>
                            i === index
                              ? { ...row, trigger_type: String(event.target.value) }
                              : row,
                          ),
                        )
                      }
                    />
                    <FormSelect
                      label="Payment timing"
                      value={m.payment_timing || 'NET_DAYS'}
                      sx={{ minWidth: 150 }}
                      options={[
                        { value: 'DUE_ON_RECEIPT', label: 'Due on receipt' },
                        { value: 'NET_DAYS', label: 'Net days' },
                        { value: 'CUSTOM_DATE', label: 'Custom date' },
                      ]}
                      onChange={(event) =>
                        setMilestones((rows) =>
                          rows.map((row, i) =>
                            i === index
                              ? {
                                  ...row,
                                  payment_timing: String(event.target.value),
                                  payment_terms_days:
                                    String(event.target.value) === 'DUE_ON_RECEIPT'
                                      ? 0
                                      : row.payment_terms_days,
                                }
                              : row,
                          ),
                        )
                      }
                    />
                    <FormField
                      label="Net days"
                      value={
                        m.payment_terms_days != null ? String(m.payment_terms_days) : ''
                      }
                      sx={{ width: 90 }}
                      onChange={(event) =>
                        setMilestones((rows) =>
                          rows.map((row, i) =>
                            i === index
                              ? {
                                  ...row,
                                  payment_terms_days: event.target.value
                                    ? Number(event.target.value)
                                    : null,
                                }
                              : row,
                          ),
                        )
                      }
                    />
                    <ProsohmButton
                      size="small"
                      onClick={() =>
                        setMilestones((rows) => rows.filter((_, i) => i !== index))
                      }
                    >
                      Remove
                    </ProsohmButton>
                  </Stack>
                ))}
              </Stack>
            </Grid>
          </CollapsibleFormSection>

          <CollapsibleFormSection
            sectionId="project-defaults"
            storageKey={CUSTOMER_SECTION_STORAGE_KEY}
            title="Project Defaults"
            icon={BarChartOutlinedIcon}
          >
            <Grid size={{ xs: 12, sm: 6 }}>
              <FormSelect
                label="Default Project Type"
                value={form.default_project_type_id}
                options={[
                  { value: '', label: 'None' },
                  ...projectTypes.map((type) => ({ value: type.id, label: type.name })),
                ]}
                onChange={(event) =>
                  setForm((current) => ({
                    ...current,
                    default_project_type_id: String(event.target.value),
                  }))
                }
              />
            </Grid>
            <Grid size={{ xs: 12, sm: 6 }}>
              <FormSelect
                label="Default Team"
                searchable
                value={form.default_team_id}
                options={[
                  { value: '', label: 'None' },
                  ...teams.map((team) => ({ value: team.id, label: team.name })),
                ]}
                onChange={(event) =>
                  setForm((current) => ({
                    ...current,
                    default_team_id: String(event.target.value),
                  }))
                }
              />
            </Grid>
            <Grid size={{ xs: 12, sm: 6 }}>
              <FormSelect
                label="Default Working Model"
                value={form.default_working_model_id}
                options={[
                  { value: '', label: 'None' },
                  ...workingModels.map((model) => ({ value: model.id, label: model.name })),
                ]}
                onChange={(event) =>
                  setForm((current) => ({
                    ...current,
                    default_working_model_id: String(event.target.value),
                  }))
                }
              />
            </Grid>
            <Grid size={{ xs: 12 }}>
              <FormSelect
                label="Default Project Template"
                searchable
                value={form.default_project_template_id}
                options={[
                  { value: '', label: 'None' },
                  ...projectTemplates.map((template) => ({
                    value: template.id,
                    label: [
                      template.name,
                      template.project_type_name ? `· ${template.project_type_name}` : null,
                      template.customer_name ? `· ${template.customer_name}` : '· General',
                      `· ${template.milestone_count ?? 0} milestones`,
                    ]
                      .filter(Boolean)
                      .join(' '),
                  })),
                ]}
                onChange={(event) =>
                  setForm((current) => ({
                    ...current,
                    default_project_template_id: String(event.target.value),
                  }))
                }
              />
            </Grid>
            <Grid size={{ xs: 12 }}>
              <FormField
                label="Default Folder Structure"
                value={form.default_folder_structure}
                onChange={(event) =>
                  setForm((current) => ({
                    ...current,
                    default_folder_structure: event.target.value,
                  }))
                }
              />
            </Grid>
          </CollapsibleFormSection>

          <CollapsibleFormSection
            sectionId="project-numbering"
            storageKey={CUSTOMER_SECTION_STORAGE_KEY}
            title="Project Numbering"
            icon={BusinessOutlinedIcon}
          >
            <Grid size={{ xs: 12, sm: 6 }}>
              <FormField
                label="Number Prefix"
                value={form.project_number_prefix}
                helper="Example: SYBRIDGE, TI, ABC"
                onChange={(event) =>
                  setForm((current) => ({
                    ...current,
                    project_number_prefix: event.target.value,
                  }))
                }
              />
            </Grid>
            <Grid size={{ xs: 12, sm: 6 }}>
              <FormSelect
                label="Due Date Calculation"
                value={form.due_date_calculation}
                options={[
                  { value: 'from_start', label: 'From project start' },
                  { value: 'from_previous_milestone', label: 'From previous milestone' },
                  { value: 'business_days', label: 'Business days only' },
                ]}
                onChange={(event) =>
                  setForm((current) => ({
                    ...current,
                    due_date_calculation: String(event.target.value),
                  }))
                }
              />
            </Grid>
            <Grid size={{ xs: 12 }}>
              <FormField
                label="Project Number Format"
                value={form.project_number_format}
                helper="Use {tool_number}, {prefix}, {seq}, {customer_code}"
                onChange={(event) =>
                  setForm((current) => ({
                    ...current,
                    project_number_format: event.target.value,
                  }))
                }
              />
            </Grid>
          </CollapsibleFormSection>

          <CollapsibleFormSection
            sectionId="notes"
            storageKey={CUSTOMER_SECTION_STORAGE_KEY}
            title="Notes"
            icon={NotesOutlinedIcon}
          >
            <Grid size={{ xs: 12 }}>
              <FormField
                label="Notes"
                multiline
                rows={4}
                maxLength={2000}
                value={form.notes}
                onChange={(event) =>
                  setForm((current) => ({ ...current, notes: event.target.value }))
                }
              />
            </Grid>
          </CollapsibleFormSection>
        </Box>
      </FormDrawer>

      <RecordDetailDrawer
        open={Boolean(selectedCustomer)}
        onClose={() => setSelectedCustomer(null)}
        title={selectedCustomer?.name ?? 'Customer'}
        subtitle="Customer profile"
        icon={BusinessOutlinedIcon}
        width={560}
        status={
          selectedCustomer ? (
            <Chip
              label={selectedCustomer.is_active ? 'Active' : 'Inactive'}
              size="small"
              color={selectedCustomer.is_active ? 'success' : 'default'}
            />
          ) : null
        }
        quickActions={
          selectedCustomer && isAdmin ? (
            <DrawerQuickActions>
              <ProsohmButton
                buttonVariant="outlined"
                size="small"
                onClick={() => {
                  openEdit(selectedCustomer);
                  setSelectedCustomer(null);
                }}
              >
                Edit
              </ProsohmButton>
              {isAdmin ? (
                <AdminDeleteButton
                  mode="button"
                  resource="customers"
                  recordId={selectedCustomer.id}
                  recordName={selectedCustomer.name}
                  showArchive
                  showDeactivate={false}
                  onDeleted={() => {
                    setSelectedCustomer(null);
                    void loadData();
                  }}
                  onArchive={async () => {
                    await customersApi.update(selectedCustomer.id, { is_active: false });
                    showSuccess('Customer archived.');
                    setSelectedCustomer(null);
                    await loadData();
                  }}
                />
              ) : null}
            </DrawerQuickActions>
          ) : null
        }
      >
        {selectedCustomer ? (
          <>
            <FormSection title="Overview" icon={BusinessOutlinedIcon}>
              <FormField label="Name" value={selectedCustomer.name} slotProps={{ input: { readOnly: true } }} />
              <FormField
                label="Code"
                value={formatCellValue(selectedCustomer.code) || '—'}
                slotProps={{ input: { readOnly: true } }}
              />
            </FormSection>

            <FormSection title="Contacts" icon={BusinessOutlinedIcon}>
              <Link
                component={RouterLink}
                to={`/admin/contacts?customer_id=${selectedCustomer.id}`}
                underline="hover"
              >
                View {contactCounts.get(selectedCustomer.id) ?? 0} contact(s)
              </Link>
            </FormSection>

            <FormSection title="Details" icon={BarChartOutlinedIcon}>
              <FormField
                label="Created Date"
                value={formatDateTime(selectedCustomer.created_at) || '—'}
                slotProps={{ input: { readOnly: true } }}
              />
              <FormField
                label="Notes"
                value={formatCellValue(selectedCustomer.notes) || '—'}
                multiline
                minRows={3}
                slotProps={{ input: { readOnly: true } }}
              />
            </FormSection>
            {canConfigureSalesLookups(access) ? (
              <AccountSourcePanel customerId={selectedCustomer.id} canLinkParent />
            ) : null}
            {showSales && selectedCustomer.name ? (
              <>
              <CustomerSalesSection
                customerId={selectedCustomer.id}
                customerName={selectedCustomer.name}
                customerCode={selectedCustomer.code}
                canCreate={canCreateSalesProfile(access)}
                canEditNotes={canEditSalesProfile(access)}
                canAssignOwner={canAssignSalesOwner(access)}
                canChangeType={canChangeSalesAccountType(access)}
                canChangeStatus={canChangeSalesRelationshipStatus(access)}
                canChangePriority={canChangeSalesPriority(access)}
                canChangeQualification={canChangeSalesQualification(access)}
                canChangeResearch={canChangeSalesResearch(access)}
                canEditIntelligence={canEditSalesIntelligence(access)}
                canConfigure={canConfigureSalesLookups(access)}
                onSaved={() => {
                  void salesProfileApi.summaries([selectedCustomer.id]).then((rows) => {
                    setSalesSummaries((current) => {
                      const next = { ...current };
                      rows.forEach((row) => {
                        next[row.customer_id] = row;
                      });
                      return next;
                    });
                  });
                }}
              />
              {canViewSalesContacts(access) ? (
              <SalesAccountContacts customerId={selectedCustomer.id} canCreate={canCreateSalesContact(access)} />
              ) : null}
              <SalesAccountWork
                customerId={selectedCustomer.id}
                canAddNote={canAddSalesNote(access)}
                canCreateActivity={canCreateSalesActivity(access)}
                canUpdateActivity={canUpdateSalesActivity(access)}
              />
              </>
            ) : null}
          </>
        ) : null}
      </RecordDetailDrawer>
    </PageContainer>
  );
}
