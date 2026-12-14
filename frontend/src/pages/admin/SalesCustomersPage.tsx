import { useMemo, useState } from 'react';
import { Link as RouterLink } from 'react-router-dom';
import {
  Autocomplete,
  Box,
  Checkbox,
  Chip,
  Drawer,
  FormControlLabel,
  Link,
  Menu,
  MenuItem,
  Stack,
  Table,
  TableBody,
  TableCell,
  TableHead,
  TableRow,
  TextField,
  Typography,
} from '@mui/material';
import { useQuery, useQueryClient } from '@tanstack/react-query';
import { PageContainer } from '../../components/common/PageContainer';
import { PageHeader } from '../../components/common/PageHeader';
import { LoadingState } from '../../components/common/LoadingState';
import { ProsohmButton } from '../../components/ui/ProsohmButton';
import { useAuth } from '../../context/AuthContext';
import { getErrorMessage } from '../../api/client';
import { salesCustomersApi, type DirectoryCustomer, type OwnerOption } from '../../api/salesCustomers';
import { accessContextFromUser } from '../../utils/permissions';
import { canAddSalesNote, canAssignSalesOwner, canCreateCustomer } from '../../utils/permissions';

const COLUMNS = [
  { id: 'company', label: 'Company' },
  { id: 'contact', label: 'Primary Contact' },
  { id: 'title', label: 'Designation' },
  { id: 'email', label: 'Email' },
  { id: 'phone', label: 'Phone' },
  { id: 'website', label: 'Website' },
  { id: 'linkedin', label: 'LinkedIn' },
  { id: 'location', label: 'Location' },
  { id: 'owner', label: 'Customer Owner' },
  { id: 'since', label: 'Customer Since' },
  { id: 'activity', label: 'Last Activity' },
] as const;

type ColumnId = (typeof COLUMNS)[number]['id'];
const DEFAULT_COLUMNS: ColumnId[] = ['company', 'contact', 'title', 'email', 'phone', 'website', 'location', 'owner', 'since', 'activity'];
const STORAGE_KEY = 'protrack.sales.customerColumns';

function loadColumns(): ColumnId[] {
  try {
    const saved = JSON.parse(localStorage.getItem(STORAGE_KEY) || 'null') as ColumnId[] | null;
    if (!saved?.length || !saved.includes('company')) return DEFAULT_COLUMNS;
    return ['company', ...saved.filter((id) => id !== 'company' && COLUMNS.some((column) => column.id === id))];
  } catch {
    return DEFAULT_COLUMNS;
  }
}

function safeHref(value?: string | null) {
  if (!value) return null;
  try {
    const url = new URL(value);
    return url.protocol === 'http:' || url.protocol === 'https:' ? url.href : null;
  } catch {
    return null;
  }
}

function locationOf(row: DirectoryCustomer) {
  return [row.city, row.state, row.country].filter(Boolean).join(', ');
}

function CustomerCell({ column, row }: { column: ColumnId; row: DirectoryCustomer }) {
  if (column === 'company') return <TableCell sx={{ position: 'sticky', left: 0, bgcolor: 'background.paper', fontWeight: 600 }}>{row.name}</TableCell>;
  if (column === 'contact') return <TableCell>{row.primary_contact_name || 'No primary contact'}</TableCell>;
  if (column === 'title') return <TableCell>{row.primary_contact_title || '—'}</TableCell>;
  if (column === 'email') return <TableCell>{row.primary_contact_email ? <Link href={`mailto:${row.primary_contact_email}`} onClick={(event) => event.stopPropagation()}>{row.primary_contact_email}</Link> : '—'}</TableCell>;
  if (column === 'phone') return <TableCell>{row.primary_contact_phone ? <Link href={`tel:${row.primary_contact_phone}`} onClick={(event) => event.stopPropagation()}>{row.primary_contact_phone}</Link> : '—'}</TableCell>;
  if (column === 'website') return <TableCell onClick={(event) => event.stopPropagation()}><ExternalLink href={row.website} label="Website" /></TableCell>;
  if (column === 'linkedin') return <TableCell onClick={(event) => event.stopPropagation()}><ExternalLink href={row.linkedin_url} label="LinkedIn" /></TableCell>;
  if (column === 'location') return <TableCell>{locationOf(row) || '—'}</TableCell>;
  if (column === 'owner') return <TableCell>{row.owner_name || '—'}</TableCell>;
  if (column === 'since') return <TableCell>{row.customer_since || '—'}</TableCell>;
  return <TableCell>{row.last_activity_on || '—'}</TableCell>;
}

function OwnerSelect({ label, value, onChange }: { label: string; value: OwnerOption | null; onChange: (next: OwnerOption | null) => void }) {
  const [text, setText] = useState('');
  const owners = useQuery({ queryKey: ['sales-owners', text], queryFn: () => salesCustomersApi.owners(text) });
  return (
    <Autocomplete
      size="small"
      options={owners.data?.items ?? []}
      value={value}
      onChange={(_, next) => onChange(next)}
      inputValue={text}
      onInputChange={(_, next) => setText(next)}
      getOptionLabel={(option) => option.label || option.email}
      isOptionEqualToValue={(left, right) => left.id === right.id}
      renderInput={(params) => <TextField {...params} label={label} />}
      sx={{ minWidth: 220 }}
    />
  );
}

function ExternalLink({ href, label }: { href?: string | null; label: string }) {
  const safe = safeHref(href);
  if (!safe) return <Typography variant="body2" color="text.secondary">—</Typography>;
  return <Link href={safe} target="_blank" rel="noopener noreferrer">{label}</Link>;
}

const emptyForm = {
  name: '', website: '', linkedin_url: '', address: '', country: '', state: '', city: '',
  industry: '', notes: '', customer_since: '', contact_name: '', contact_title: '',
  contact_email: '', contact_phone: '', contact_linkedin: '',
};

export default function SalesCustomersPage() {
  const { user } = useAuth();
  const access = accessContextFromUser(user);
  const canEdit = canCreateCustomer(access);
  const canOwn = canAssignSalesOwner(access);
  const canNote = canAddSalesNote(access);
  const queryClient = useQueryClient();
  const [search, setSearch] = useState('');
  const [status, setStatus] = useState('active');
  const [country, setCountry] = useState('');
  const [region, setRegion] = useState('');
  const [activity, setActivity] = useState('');
  const [missingWebsite, setMissingWebsite] = useState(false);
  const [missingLinkedin, setMissingLinkedin] = useState(false);
  const [missingContact, setMissingContact] = useState(false);
  const [sinceFrom, setSinceFrom] = useState('');
  const [sinceTo, setSinceTo] = useState('');
  const [owner, setOwner] = useState<OwnerOption | null>(null);
  const [page, setPage] = useState(1);
  const [sort, setSort] = useState('name');
  const [columns, setColumns] = useState<ColumnId[]>(loadColumns);
  const [menu, setMenu] = useState<HTMLElement | null>(null);
  const [selectedId, setSelectedId] = useState<string | null>(null);
  const [formOpen, setFormOpen] = useState(false);
  const [form, setForm] = useState(emptyForm);
  const [editing, setEditing] = useState<string | null>(null);
  const [note, setNote] = useState('');
  const [contactName, setContactName] = useState('');
  const [contactTitle, setContactTitle] = useState('');
  const [contactEmail, setContactEmail] = useState('');
  const [contactPhone, setContactPhone] = useState('');
  const [contactLinkedin, setContactLinkedin] = useState('');
  const [editingContactId, setEditingContactId] = useState<string | null>(null);
  const [newContact, setNewContact] = useState({ name: '', job_title: '', email: '', phone: '', linkedin_url: '' });
  const [error, setError] = useState('');

  const filters = useMemo(() => ({
    page, page_size: 25, sort, search: search || undefined, status,
    country: country || undefined, state: region || undefined, activity: activity || undefined, missing_website: missingWebsite || undefined,
    missing_linkedin: missingLinkedin || undefined, missing_primary_contact: missingContact || undefined,
    since_from: sinceFrom || undefined, since_to: sinceTo || undefined, owner_user_id: owner?.id,
  }), [page, sort, search, status, country, region, activity, missingWebsite, missingLinkedin, missingContact, sinceFrom, sinceTo, owner]);
  const list = useQuery({ queryKey: ['sales-customers', filters], queryFn: () => salesCustomersApi.list(filters) });
  const detail = useQuery({
    queryKey: ['sales-customer', selectedId],
    queryFn: () => salesCustomersApi.get(selectedId!),
    enabled: Boolean(selectedId),
  });

  function persist(next: ColumnId[]) {
    const ordered = ['company' as ColumnId, ...next.filter((id) => id !== 'company')];
    setColumns(ordered);
    localStorage.setItem(STORAGE_KEY, JSON.stringify(ordered));
  }

  async function saveCustomer() {
    setError('');
    try {
      const body = Object.fromEntries(Object.entries(form).filter(([, value]) => value !== ''));
      if (editing) await salesCustomersApi.update(editing, body);
      else await salesCustomersApi.create(body);
      setFormOpen(false);
      setForm(emptyForm);
      setEditing(null);
      await queryClient.invalidateQueries({ queryKey: ['sales-customers'] });
      if (selectedId) await queryClient.invalidateQueries({ queryKey: ['sales-customer', selectedId] });
    } catch (err) {
      setError(getErrorMessage(err));
    }
  }

  function openEdit(row: DirectoryCustomer) {
    setEditing(row.id);
    setForm({
      ...emptyForm,
      name: row.name,
      website: row.website || '',
      linkedin_url: row.linkedin_url || '',
      address: row.address || '',
      country: row.country || '',
      state: row.state || '',
      city: row.city || '',
      industry: row.industry || '',
      notes: row.notes || '',
      customer_since: row.customer_since || '',
    });
    setFormOpen(true);
  }

  const chips = [
    status !== 'active' ? `Status: ${status}` : '',
    country ? `Country: ${country}` : '',
    region ? `State: ${region}` : '',
    activity ? `Activity: ${activity}` : '',
    sinceFrom ? `Since ${sinceFrom}` : '',
    sinceTo ? `Until ${sinceTo}` : '',
    owner ? `Owner: ${owner.label}` : '',
    missingWebsite ? 'Missing website' : '',
    missingLinkedin ? 'Missing LinkedIn' : '',
    missingContact ? 'Missing primary contact' : '',
  ].filter(Boolean);

  return (
    <PageContainer>
      <PageHeader
        title="Customers"
        subtitle="Manage Prosohm's existing customers and company relationships."
        action={canEdit ? <ProsohmButton buttonVariant="primary" onClick={() => { setEditing(null); setForm(emptyForm); setFormOpen(true); }}>Add Customer</ProsohmButton> : undefined}
      />
      <Stack direction="row" spacing={1} useFlexGap sx={{ flexWrap: 'wrap', mb: 1 }}>
        <TextField size="small" label="Search" value={search} onChange={(event) => { setSearch(event.target.value); setPage(1); }} />
        <TextField size="small" select label="Status" value={status} onChange={(event) => { setStatus(event.target.value); setPage(1); }} sx={{ minWidth: 140 }}>
          <MenuItem value="active">Active</MenuItem>
          <MenuItem value="inactive">Inactive</MenuItem>
          <MenuItem value="all">All</MenuItem>
        </TextField>
        <TextField size="small" label="Country" value={country} onChange={(event) => { setCountry(event.target.value); setPage(1); }} />
        <TextField size="small" label="State" value={region} onChange={(event) => { setRegion(event.target.value); setPage(1); }} />
        <OwnerSelect label="Customer owner" value={owner} onChange={(next) => { setOwner(next); setPage(1); }} />
        <TextField size="small" label="Customer since from" type="date" value={sinceFrom} onChange={(event) => { setSinceFrom(event.target.value); setPage(1); }} slotProps={{ inputLabel: { shrink: true } }} />
        <TextField size="small" label="Customer since to" type="date" value={sinceTo} onChange={(event) => { setSinceTo(event.target.value); setPage(1); }} slotProps={{ inputLabel: { shrink: true } }} />
        <TextField size="small" select label="Activity" value={activity} onChange={(event) => { setActivity(event.target.value); setPage(1); }} sx={{ minWidth: 150 }}>
          <MenuItem value="">Any activity</MenuItem>
          <MenuItem value="30">Last 30 days</MenuItem>
          <MenuItem value="90">Last 90 days</MenuItem>
          <MenuItem value="none">No activity</MenuItem>
        </TextField>
        <FormControlLabel control={<Checkbox checked={missingWebsite} onChange={(event) => setMissingWebsite(event.target.checked)} />} label="Missing website" />
        <FormControlLabel control={<Checkbox checked={missingLinkedin} onChange={(event) => setMissingLinkedin(event.target.checked)} />} label="Missing LinkedIn" />
        <FormControlLabel control={<Checkbox checked={missingContact} onChange={(event) => setMissingContact(event.target.checked)} />} label="Missing contact" />
        <ProsohmButton buttonVariant="outlined" onClick={(event) => setMenu(event.currentTarget)}>Columns</ProsohmButton>
      </Stack>
      <Stack direction="row" spacing={1} sx={{ mb: 1, alignItems: 'center' }}>
        <Typography variant="body2">{list.data ? `${list.data.total} customers` : ''}</Typography>
        {chips.map((chip) => <Chip key={chip} size="small" label={chip} />)}
        {chips.length ? <ProsohmButton buttonVariant="outlined" onClick={() => { setStatus('active'); setCountry(''); setRegion(''); setActivity(''); setSinceFrom(''); setSinceTo(''); setOwner(null); setMissingWebsite(false); setMissingLinkedin(false); setMissingContact(false); }}>Clear filters</ProsohmButton> : null}
      </Stack>
      <Menu anchorEl={menu} open={Boolean(menu)} onClose={() => setMenu(null)}>
        {COLUMNS.filter((column) => column.id !== 'company').map((column) => (
          <MenuItem key={column.id} onClick={() => persist(columns.includes(column.id) ? columns.filter((id) => id !== column.id) : [...columns, column.id])}>
            <Checkbox checked={columns.includes(column.id)} size="small" /> {column.label}
            <ProsohmButton buttonVariant="outlined" onClick={(event) => { event.stopPropagation(); const index = columns.indexOf(column.id); if (index > 1) { const next = [...columns]; const [item] = next.splice(index, 1); next.splice(index - 1, 0, item); persist(next); } }}>Earlier</ProsohmButton>
            <ProsohmButton buttonVariant="outlined" onClick={(event) => { event.stopPropagation(); const index = columns.indexOf(column.id); if (index > 0 && index < columns.length - 1) { const next = [...columns]; const [item] = next.splice(index, 1); next.splice(index + 1, 0, item); persist(next); } }}>Later</ProsohmButton>
          </MenuItem>
        ))}
        <MenuItem onClick={() => persist(DEFAULT_COLUMNS)}>Reset columns</MenuItem>
      </Menu>
      {list.isLoading ? <LoadingState message="Loading customers…" /> : null}
      {list.isError ? <Typography color="error">{getErrorMessage(list.error)}</Typography> : null}
      {list.data && list.data.items.length === 0 ? <Typography>No customers match these filters.</Typography> : null}
      {list.data && list.data.items.length > 0 ? (
        <Box sx={{ overflowX: 'auto' }}>
          <Table size="small" sx={{ minWidth: 960 }}>
            <TableHead>
              <TableRow>
                {columns.map((id) => {
                  const column = COLUMNS.find((item) => item.id === id);
                  if (!column) return null;
                  return (
                    <TableCell
                      key={column.id}
                      sx={column.id === 'company' ? { position: 'sticky', left: 0, bgcolor: 'background.paper', zIndex: 1 } : undefined}
                      onClick={() => { if (column.id === 'company' || column.id === 'since') { setSort(sort === 'name' && column.id === 'company' ? '-name' : column.id === 'since' ? 'customer_since' : 'name'); } }}
                    >
                      {column.label}
                    </TableCell>
                  );
                })}
              </TableRow>
            </TableHead>
            <TableBody>
              {list.data.items.map((row) => (
                <TableRow key={row.id} hover onClick={() => setSelectedId(row.id)} sx={{ cursor: 'pointer' }}>
                  {columns.map((id) => <CustomerCell key={id} column={id} row={row} />)}
                </TableRow>
              ))}
            </TableBody>
          </Table>
        </Box>
      ) : null}
      {list.data && list.data.total > 25 ? (
        <Stack direction="row" spacing={1} sx={{ mt: 1 }}>
          <ProsohmButton buttonVariant="outlined" disabled={page <= 1} onClick={() => setPage(page - 1)}>Previous</ProsohmButton>
          <Typography variant="body2" sx={{ alignSelf: 'center' }}>Page {page}</Typography>
          <ProsohmButton buttonVariant="outlined" disabled={page * 25 >= list.data.total} onClick={() => setPage(page + 1)}>Next</ProsohmButton>
        </Stack>
      ) : null}

      <Drawer anchor="right" open={Boolean(selectedId)} onClose={() => setSelectedId(null)} slotProps={{ paper: { sx: { top: 64, height: 'calc(100% - 64px)' } } }}>
        <Box sx={{ width: { xs: '100vw', sm: 440 }, p: 2 }}>
          {detail.isLoading ? <LoadingState message="Loading customer…" /> : null}
          {detail.data ? (
            <Stack spacing={1.5}>
              <Typography variant="h6">{detail.data.name}</Typography>
              <Typography variant="body2">Existing customer · {detail.data.is_active ? 'Active' : 'Inactive'}</Typography>
              <ExternalLink href={detail.data.website} label={detail.data.website || 'Website'} />
              <ExternalLink href={detail.data.linkedin_url} label={detail.data.linkedin_url || 'LinkedIn'} />
              <Typography variant="body2">{[detail.data.address, locationOf(detail.data)].filter(Boolean).join(' · ') || '—'}</Typography>
              <Typography variant="body2">Industry: {detail.data.industry || '—'}</Typography>
              <Typography variant="body2">Owner: {detail.data.owner_name || '—'}</Typography>
              <Typography variant="body2">Customer since: {detail.data.customer_since || '—'}</Typography>
              <Typography variant="body2">Notes: {detail.data.notes || '—'}</Typography>
              <Typography variant="subtitle2">Primary contact</Typography>
              <Typography variant="body2">{detail.data.primary_contact_name || 'No primary contact has been assigned.'}</Typography>
              <Typography variant="body2">{detail.data.primary_contact_title || '—'}</Typography>
              {detail.data.primary_contact_email ? <Link href={`mailto:${detail.data.primary_contact_email}`}>{detail.data.primary_contact_email}</Link> : null}
              {detail.data.primary_contact_phone ? <Link href={`tel:${detail.data.primary_contact_phone}`}>{detail.data.primary_contact_phone}</Link> : null}
              <Typography variant="subtitle2">Other contacts</Typography>
              {(detail.data.contacts || []).map((contact) => (
                <Stack key={contact.id} spacing={0.5}>
                  <Typography variant="body2">{contact.name}{contact.is_primary ? ' · Primary' : ''} · {contact.job_title || '—'}</Typography>
                  <Typography variant="body2">{contact.email || '—'} · {contact.phone || '—'}</Typography>
                  {contact.linkedin_url ? <ExternalLink href={contact.linkedin_url} label="Contact LinkedIn" /> : null}
                  {canEdit && editingContactId === contact.id ? (
                    <Stack spacing={1}>
                      <TextField size="small" label="Name" value={contactName} onChange={(event) => setContactName(event.target.value)} />
                      <TextField size="small" label="Designation" value={contactTitle} onChange={(event) => setContactTitle(event.target.value)} />
                      <TextField size="small" label="Email" value={contactEmail} onChange={(event) => setContactEmail(event.target.value)} />
                      <TextField size="small" label="Phone" value={contactPhone} onChange={(event) => setContactPhone(event.target.value)} />
                      <TextField size="small" label="Contact LinkedIn" value={contactLinkedin} onChange={(event) => setContactLinkedin(event.target.value)} />
                      <ProsohmButton buttonVariant="primary" onClick={() => salesCustomersApi.updateContact(detail.data!.id, contact.id, { name: contactName, job_title: contactTitle, email: contactEmail, phone: contactPhone, linkedin_url: contactLinkedin }).then(() => { setEditingContactId(null); queryClient.invalidateQueries({ queryKey: ['sales-customer', detail.data!.id] }); queryClient.invalidateQueries({ queryKey: ['sales-customers'] }); })}>Save contact</ProsohmButton>
                    </Stack>
                  ) : null}
                  {canEdit ? (
                    <Stack direction="row" spacing={1}>
                      <ProsohmButton buttonVariant="outlined" onClick={() => { setEditingContactId(contact.id); setContactName(contact.name); setContactTitle(contact.job_title || ''); setContactEmail(contact.email || ''); setContactPhone(contact.phone || ''); setContactLinkedin(contact.linkedin_url || ''); }}>Edit</ProsohmButton>
                      {!contact.is_primary ? <ProsohmButton buttonVariant="outlined" onClick={() => salesCustomersApi.updateContact(detail.data!.id, contact.id, { is_primary: true }).then(() => { queryClient.invalidateQueries({ queryKey: ['sales-customer', detail.data!.id] }); queryClient.invalidateQueries({ queryKey: ['sales-customers'] }); })}>Make primary</ProsohmButton> : null}
                      <ProsohmButton buttonVariant="outlined" onClick={() => salesCustomersApi.deactivateContact(detail.data!.id, contact.id).then(() => { queryClient.invalidateQueries({ queryKey: ['sales-customer', detail.data!.id] }); queryClient.invalidateQueries({ queryKey: ['sales-customers'] }); })}>Remove</ProsohmButton>
                    </Stack>
                  ) : null}
                </Stack>
              ))}
              {canEdit ? (
                <Stack spacing={1}>
                  <TextField size="small" label="New contact" value={newContact.name} onChange={(event) => setNewContact({ ...newContact, name: event.target.value })} />
                  <TextField size="small" label="Designation" value={newContact.job_title} onChange={(event) => setNewContact({ ...newContact, job_title: event.target.value })} />
                  <TextField size="small" label="Email" value={newContact.email} onChange={(event) => setNewContact({ ...newContact, email: event.target.value })} />
                  <TextField size="small" label="Phone" value={newContact.phone} onChange={(event) => setNewContact({ ...newContact, phone: event.target.value })} />
                  <TextField size="small" label="Contact LinkedIn" value={newContact.linkedin_url} onChange={(event) => setNewContact({ ...newContact, linkedin_url: event.target.value })} />
                  <ProsohmButton buttonVariant="outlined" onClick={() => salesCustomersApi.addContact(detail.data!.id, newContact).then(() => { setNewContact({ name: '', job_title: '', email: '', phone: '', linkedin_url: '' }); queryClient.invalidateQueries({ queryKey: ['sales-customer', detail.data!.id] }); queryClient.invalidateQueries({ queryKey: ['sales-customers'] }); })}>Add</ProsohmButton>
                </Stack>
              ) : null}
              <Typography variant="subtitle2">Related projects</Typography>
              {(detail.data.projects || []).length === 0 ? <Typography variant="body2">No related projects.</Typography> : detail.data.projects!.map((project) => (
                <Link key={project.id} component={RouterLink} to={`/projects/${project.id}`}>{project.tool_number} · {project.part_description}</Link>
              ))}
              <Typography variant="subtitle2">Recent activity</Typography>
              {(detail.data.activities || []).length === 0 ? <Typography variant="body2">No recorded activity.</Typography> : detail.data.activities!.map((item) => (
                <Typography key={item.id} variant="body2">{item.activity_on}: {item.summary}</Typography>
              ))}
              <Typography variant="subtitle2">Notes</Typography>
              {(detail.data.account_notes || []).map((item) => <Typography key={item.id} variant="body2">{item.body}</Typography>)}
              {canNote ? (
                <Stack direction="row" spacing={1}>
                  <TextField size="small" label="Internal note" value={note} onChange={(event) => setNote(event.target.value)} />
                  <ProsohmButton buttonVariant="outlined" onClick={() => salesCustomersApi.addNote(detail.data!.id, note).then((next) => { setNote(''); queryClient.setQueryData(['sales-customer', next.id], next); })}>Add note</ProsohmButton>
                </Stack>
              ) : null}
              {canOwn ? (
                <OwnerSelect
                  label="Assign owner"
                  value={detail.data.owner_user_id && detail.data.owner_name ? { id: detail.data.owner_user_id, label: detail.data.owner_name, email: '' } : null}
                  onChange={(next) => salesCustomersApi.update(detail.data!.id, { owner_user_id: next?.id ?? null }).then(() => { queryClient.invalidateQueries({ queryKey: ['sales-customer', detail.data!.id] }); queryClient.invalidateQueries({ queryKey: ['sales-customers'] }); })}
                />
              ) : null}
              {canEdit ? <ProsohmButton buttonVariant="primary" onClick={() => openEdit(detail.data!)}>Update customer</ProsohmButton> : null}
            </Stack>
          ) : null}
        </Box>
      </Drawer>

      <Drawer anchor="right" open={formOpen} onClose={() => setFormOpen(false)} slotProps={{ paper: { sx: { top: 64, height: 'calc(100% - 64px)' } } }}>
        <Box sx={{ width: { xs: '100vw', sm: 420 }, p: 2 }}>
          <Typography variant="h6">{editing ? 'Edit customer' : 'Add customer'}</Typography>
          <Stack spacing={1} sx={{ mt: 1 }}>
            {([
              ['name', 'Company name'], ['website', 'Website'], ['linkedin_url', 'LinkedIn'],
              ['address', 'Address'], ['city', 'City'], ['state', 'State'], ['country', 'Country'],
              ['industry', 'Industry'], ['customer_since', 'Customer since'], ['notes', 'Internal notes'],
              ['contact_name', 'Primary contact'], ['contact_title', 'Designation'],
              ['contact_email', 'Email'], ['contact_phone', 'Phone'], ['contact_linkedin', 'Contact LinkedIn'],
            ] as const).map(([key, label]) => (
              <TextField key={key} size="small" label={label} type={key === 'customer_since' ? 'date' : 'text'} slotProps={{ inputLabel: { shrink: true } }} value={form[key]} onChange={(event) => setForm({ ...form, [key]: event.target.value })} />
            ))}
            {error ? <Typography color="error">{error}</Typography> : null}
            <ProsohmButton buttonVariant="primary" onClick={saveCustomer}>Save</ProsohmButton>
          </Stack>
        </Box>
      </Drawer>
    </PageContainer>
  );
}
