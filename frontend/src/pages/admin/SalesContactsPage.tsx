import { useMemo, useState } from 'react';
import { useMutation, useQuery, useQueryClient } from '@tanstack/react-query';
import {
  Button,
  Chip,
  Dialog,
  DialogActions,
  DialogContent,
  DialogTitle,
  Drawer,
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
import { Link as RouterLink, useSearchParams } from 'react-router-dom';
import { PageContainer } from '../../components/common/PageContainer';
import { PageHeader } from '../../components/common/PageHeader';
import { SalesWorkspaceHeader } from '../../components/sales/SalesWorkspaceHeader';
import { ContentCard } from '../../components/ui/cards';
import { getErrorMessage } from '../../api/client';
import { salesContactsApi, type SalesContactDetail } from '../../api/salesContacts';
import { salesProfileApi } from '../../api/salesProfile';
import { customersApi } from '../../api/resources';
import { useAuth } from '../../context/AuthContext';
import {
  accessContextFromUser,
  canAssignSalesContactOwner,
  canCreateSalesContact,
  canEditSalesContact,
} from '../../utils/permissions';

const EMPTY_FORM = {
  first_name: '',
  last_name: '',
  job_title: '',
  department: '',
  work_email: '',
  work_phone: '',
  country: '',
  location: '',
  influence_id: '',
  relationship_status_id: '',
  owner_user_id: '',
  role_ids: [] as string[],
  source_type: '',
  verification_status: 'not_verified',
};

export default function SalesContactsPage() {
  const { user } = useAuth();
  const access = accessContextFromUser(user);
  const canCreate = canCreateSalesContact(access);
  const canEdit = canEditSalesContact(access);
  const canAssign = canAssignSalesContactOwner(access);
  const [params, setParams] = useSearchParams();
  const [search, setSearch] = useState(params.get('search') ?? '');
  const [page, setPage] = useState(1);
  const [selected, setSelected] = useState<string[]>([]);
  const [open, setOpen] = useState(false);
  const [form, setForm] = useState(EMPTY_FORM);
  const [accountId, setAccountId] = useState(params.get('customer_id') ?? '');
  const [accountQuery, setAccountQuery] = useState('');
  const [editing, setEditing] = useState<string | null>(null);
  const [warnings, setWarnings] = useState<{ contact_id: string; full_name: string; reasons: string[] }[]>([]);
  const [detailId, setDetailId] = useState<string | null>(params.get('contact') || null);
  const [note, setNote] = useState('');
  const [activity, setActivity] = useState({ activity_type: 'phone_call', activity_on: new Date().toISOString().slice(0, 10), summary: '', follow_up_on: '' });
  const [bulk, setBulk] = useState({ action: 'relationship', value: '' });
  const [error, setError] = useState<string | null>(null);
  const queryClient = useQueryClient();

  const filters = useMemo(() => ({
    search,
    page,
    page_size: 25,
    sort: params.get('sort') || 'name',
    relationship: params.get('relationship') || undefined,
    influence: params.get('influence') || undefined,
    owner_scope: params.get('owner_scope') || undefined,
    owner_user_id: params.get('owner_user_id') || undefined,
    account_owner_user_id: params.get('account_owner_user_id') || undefined,
    follow_up: params.get('follow_up') || undefined,
    country: params.get('country') || undefined,
    role_id: params.get('role_id') || undefined,
    customer_id: params.get('customer_id') || undefined,
  }), [params, page, search]);

  const lookups = useQuery({ queryKey: ['sales-contact-lookups'], queryFn: salesContactsApi.lookups });
  const dashboard = useQuery({ queryKey: ['sales-contact-summary'], queryFn: salesContactsApi.summary });
  const owners = useQuery({ queryKey: ['sales-owner-candidates'], queryFn: salesProfileApi.owners });
  const list = useQuery({ queryKey: ['sales-contacts', filters], queryFn: () => salesContactsApi.list(filters) });
  const detail = useQuery({ queryKey: ['sales-contact', detailId], queryFn: () => salesContactsApi.get(detailId!), enabled: Boolean(detailId) });
  const accountMatches = useQuery({
    queryKey: ['contact-account-search', accountQuery],
    queryFn: () => customersApi.listPaginated({ search: accountQuery, page: 1, page_size: 8 }),
    enabled: accountQuery.trim().length >= 2,
  });

  const save = useMutation({
    mutationFn: async (force: boolean) => {
      if (!editing && !accountId) throw new Error('Choose an account before saving the contact');
      const payload = { ...form, customer_id: accountId, role_ids: form.role_ids };
      if (!editing && !force) {
        const found = await salesContactsApi.duplicates(payload);
        if (found.matches.length) {
          setWarnings(found.matches);
          throw new Error('duplicates');
        }
      }
      return editing ? salesContactsApi.update(editing, payload) : salesContactsApi.create(payload);
    },
    onSuccess: async () => {
      setOpen(false);
      setWarnings([]);
      setForm(EMPTY_FORM);
      setEditing(null);
      await queryClient.invalidateQueries({ queryKey: ['sales-contacts'] });
      await queryClient.invalidateQueries({ queryKey: ['sales-contact-summary'] });
    },
    onError: (err) => {
      if (err instanceof Error && err.message === 'duplicates') return;
      setError(getErrorMessage(err));
    },
  });

  const writeNote = useMutation({
    mutationFn: () => salesContactsApi.note(detailId!, note),
    onSuccess: async () => {
      setNote('');
      await queryClient.invalidateQueries({ queryKey: ['sales-contact', detailId] });
    },
  });
  const writeActivity = useMutation({
    mutationFn: () => salesContactsApi.activity(detailId!, { ...activity, follow_up_on: activity.follow_up_on || null }),
    onSuccess: async () => {
      setActivity({ activity_type: 'phone_call', activity_on: new Date().toISOString().slice(0, 10), summary: '', follow_up_on: '' });
      await queryClient.invalidateQueries({ queryKey: ['sales-contact', detailId] });
    },
  });
  const applyBulk = useMutation({
    mutationFn: () => salesContactsApi.bulk({ action: bulk.action, value: bulk.value, contact_ids: selected }),
    onSuccess: async () => {
      setSelected([]);
      await queryClient.invalidateQueries({ queryKey: ['sales-contacts'] });
    },
    onError: (err) => setError(getErrorMessage(err)),
  });

  function setFilter(key: string, value?: string) {
    const next = new URLSearchParams(params);
    if (value) next.set(key, value);
    else next.delete(key);
    setParams(next);
    setPage(1);
  }

  function editRow(row: SalesContactDetail) {
    setEditing(row.id);
    setAccountId(row.customer_id);
    setForm({
      ...EMPTY_FORM,
      first_name: row.first_name,
      last_name: row.last_name,
      job_title: row.job_title ?? '',
      department: row.department ?? '',
      work_email: row.work_email ?? '',
      work_phone: row.work_phone ?? '',
      country: row.country ?? '',
      location: row.location ?? '',
      influence_id: row.influence_id ?? '',
      relationship_status_id: row.relationship_status_id ?? '',
      owner_user_id: row.owner_user_id ?? '',
      source_type: row.source_type ?? '',
      verification_status: row.verification_status ?? 'not_verified',
      role_ids: row.roles.map((role) => role.id).filter((id): id is string => Boolean(id)),
    });
    setOpen(true);
  }

  const cards = [
    ['Total', dashboard.data?.total, undefined, undefined],
    ['Decision makers', dashboard.data?.decision_makers, 'influence', 'decision_maker'],
    ['Influencers', dashboard.data?.influencers, 'influence', 'influencer'],
    ['Unassigned', dashboard.data?.unassigned, 'owner_scope', 'unassigned'],
    ['Not contacted', dashboard.data?.not_contacted, 'relationship', 'not_contacted'],
    ['Contacted', dashboard.data?.contacted, 'relationship', 'contacted'],
    ['Follow-ups due', dashboard.data?.upcoming_follow_ups, 'follow_up', 'upcoming'],
    ['Overdue', dashboard.data?.overdue_follow_ups, 'follow_up', 'overdue'],
  ] as const;

  return (
    <PageContainer>
      <SalesWorkspaceHeader />
      <PageHeader title="Sales contacts" subtitle="People at target accounts. Recording a contact does not contact them or change the account." />
      <Stack direction="row" spacing={1} useFlexGap sx={{ mb: 2, flexWrap: 'wrap' }}>
        {cards.map(([label, count, key, value]) => (
          <Chip key={label} label={`${label}: ${count ?? 0}`} onClick={() => key ? setFilter(key, value) : setFilter('relationship')} />
        ))}
        <Chip label={`Added recently: ${dashboard.data?.added_recently ?? 0}`} />
      </Stack>
      <Stack direction="row" spacing={3} sx={{ mb: 2, flexWrap: 'wrap' }}>
        <Typography variant="body2">Relationship: {(dashboard.data?.relationships ?? []).map((row) => `${row.name} ${row.count}`).join(' · ') || 'None recorded'}</Typography>
        <Typography variant="body2">Roles: {(dashboard.data?.roles ?? []).filter((row) => row.count).map((row) => `${row.name} ${row.count}`).join(' · ') || 'None recorded'}</Typography>
        <Typography variant="body2">Owners: {(dashboard.data?.owners ?? []).map((row) => `${row.name} ${row.count}`).join(' · ') || 'No assigned contacts'}</Typography>
      </Stack>
      <ContentCard>
        <Stack direction="row" spacing={1} sx={{ mb: 2, flexWrap: 'wrap' }}>
          <TextField size="small" label="Search" value={search} onChange={(event) => { setSearch(event.target.value); setPage(1); }} />
          <TextField select size="small" label="Relationship" value={params.get('relationship') ?? ''} onChange={(event) => setFilter('relationship', event.target.value)} sx={{ minWidth: 160 }}>
            <MenuItem value="">Any</MenuItem>
            {(lookups.data?.relationships ?? []).map((row) => <MenuItem key={row.id} value={row.code}>{row.name}</MenuItem>)}
          </TextField>
          <TextField select size="small" label="Owner" value={params.get('owner_scope') === 'unassigned' ? 'unassigned' : params.get('owner_user_id') ?? ''} onChange={(event) => {
            if (event.target.value === 'unassigned') { setFilter('owner_user_id'); setFilter('owner_scope', 'unassigned'); }
            else { setFilter('owner_scope'); setFilter('owner_user_id', event.target.value); }
          }} sx={{ minWidth: 180 }}>
            <MenuItem value="">Any owner</MenuItem>
            <MenuItem value="unassigned">Unassigned</MenuItem>
            {(owners.data ?? []).map((person) => <MenuItem key={person.id} value={person.id}>{person.name}</MenuItem>)}
          </TextField>
          <TextField select size="small" label="Follow-up" value={params.get('follow_up') ?? ''} onChange={(event) => setFilter('follow_up', event.target.value)} sx={{ minWidth: 140 }}>
            <MenuItem value="">Any</MenuItem>
            <MenuItem value="upcoming">Upcoming</MenuItem>
            <MenuItem value="today">Due today</MenuItem>
            <MenuItem value="overdue">Overdue</MenuItem>
            <MenuItem value="completed">Completed</MenuItem>
          </TextField>
          {canCreate ? <Button variant="contained" onClick={() => { setEditing(null); setForm(EMPTY_FORM); setOpen(true); }}>Add contact</Button> : null}
        </Stack>
        {error ? <Typography color="error" sx={{ mb: 1 }}>{error}</Typography> : null}
        <Table size="small">
          <TableHead>
            <TableRow>
              <TableCell />
              <TableCell>Name</TableCell>
              <TableCell>Account</TableCell>
              <TableCell>Title</TableCell>
              <TableCell>Roles</TableCell>
              <TableCell>Influence</TableCell>
              <TableCell>Relationship</TableCell>
              <TableCell>Owner</TableCell>
              <TableCell>Email</TableCell>
              <TableCell>Phone</TableCell>
              <TableCell>Location</TableCell>
              <TableCell>Last contact</TableCell>
              <TableCell>Next follow-up</TableCell>
            </TableRow>
          </TableHead>
          <TableBody>
            {(list.data?.items ?? []).map((row) => (
              <TableRow key={row.id} hover>
                <TableCell><input type="checkbox" checked={selected.includes(row.id)} onChange={() => setSelected((current) => current.includes(row.id) ? current.filter((id) => id !== row.id) : [...current, row.id])} /></TableCell>
                <TableCell><Button size="small" onClick={() => setDetailId(row.id)}>{row.full_name}</Button></TableCell>
                <TableCell><Button component={RouterLink} to={`/customers?customer=${row.customer_id}`} size="small">{row.account_code} {row.account_name}</Button></TableCell>
                <TableCell>{row.job_title}</TableCell>
                <TableCell>{row.roles.map((role) => role.name).join(', ')}</TableCell>
                <TableCell>{row.influence_name}</TableCell>
                <TableCell>{row.relationship_name}</TableCell>
                <TableCell>{row.owner_name || 'Unassigned'}</TableCell>
                <TableCell>{row.work_email}</TableCell>
                <TableCell>{row.work_phone}</TableCell>
                <TableCell>{[row.location, row.country].filter(Boolean).join(', ')}</TableCell>
                <TableCell>{row.last_contact_on}</TableCell>
                <TableCell>{row.next_follow_up_on}</TableCell>
              </TableRow>
            ))}
          </TableBody>
        </Table>
        <Stack direction="row" spacing={1} sx={{ mt: 2, alignItems: 'center' }}>
          <Button disabled={page <= 1} onClick={() => setPage((current) => current - 1)}>Previous</Button>
          <Typography>Page {list.data?.page ?? page} of {Math.max(1, Math.ceil((list.data?.total ?? 0) / 25))} · {list.data?.total ?? 0} contacts</Typography>
          <Button disabled={(list.data?.page ?? 1) * 25 >= (list.data?.total ?? 0)} onClick={() => setPage((current) => current + 1)}>Next</Button>
        </Stack>
        {selected.length && canEdit ? (
          <Stack direction="row" spacing={1} sx={{ mt: 2 }}>
            <TextField select size="small" label="Bulk action" value={bulk.action} onChange={(event) => setBulk({ action: event.target.value, value: '' })}>
              <MenuItem value="owner">Assign owner</MenuItem>
              <MenuItem value="relationship">Relationship</MenuItem>
              <MenuItem value="verification">Verification</MenuItem>
            </TextField>
            <TextField select size="small" label="Value" value={bulk.value} onChange={(event) => setBulk({ ...bulk, value: event.target.value })} sx={{ minWidth: 180 }}>
              {bulk.action === 'owner' ? (owners.data ?? []).map((person) => <MenuItem key={person.id} value={person.id}>{person.name}</MenuItem>) : null}
              {bulk.action === 'relationship' ? (lookups.data?.relationships ?? []).map((row) => <MenuItem key={row.id} value={row.id}>{row.name}</MenuItem>) : null}
              {bulk.action === 'verification' ? (lookups.data?.verification_statuses ?? []).map((row) => <MenuItem key={row} value={row}>{row}</MenuItem>) : null}
            </TextField>
            <Button variant="contained" disabled={!bulk.value || (bulk.action === 'owner' && !canAssign)} onClick={() => { if (window.confirm(`Update ${selected.length} contacts?`)) applyBulk.mutate(); }}>Apply</Button>
          </Stack>
        ) : null}
      </ContentCard>

      <Dialog open={open} onClose={() => setOpen(false)} fullWidth>
        <DialogTitle>{editing ? 'Edit contact' : 'Add contact'}</DialogTitle>
        <DialogContent>
          <Stack spacing={1.5} sx={{ mt: 1 }}>
            <TextField label="Find account" value={accountQuery} onChange={(event) => setAccountQuery(event.target.value)} helperText={accountId ? 'Account selected' : 'Search by account name or ID'} />
            {(accountMatches.data?.items ?? []).map((account) => (
              <Button key={account.id} onClick={() => { setAccountId(account.id); setAccountQuery(`${account.code} ${account.name}`); }}>{account.code} {account.name}</Button>
            ))}
            <TextField select label="Roles" value={form.role_ids} slotProps={{ select: { multiple: true } }} onChange={(event) => setForm({ ...form, role_ids: typeof event.target.value === 'string' ? event.target.value.split(',') : event.target.value })}>
              {(lookups.data?.roles ?? []).map((row) => <MenuItem key={row.id} value={row.id}>{row.name}</MenuItem>)}
            </TextField>
            <TextField label="First name" value={form.first_name} onChange={(event) => setForm({ ...form, first_name: event.target.value })} />
            <TextField label="Last name" value={form.last_name} onChange={(event) => setForm({ ...form, last_name: event.target.value })} />
            <TextField label="Job title" value={form.job_title} onChange={(event) => setForm({ ...form, job_title: event.target.value })} />
            <TextField label="Work email" value={form.work_email} onChange={(event) => setForm({ ...form, work_email: event.target.value })} />
            <TextField label="Work phone" value={form.work_phone} onChange={(event) => setForm({ ...form, work_phone: event.target.value })} />
            <TextField select label="Influence" value={form.influence_id} onChange={(event) => setForm({ ...form, influence_id: event.target.value })}>
              <MenuItem value="">Unknown</MenuItem>
              {(lookups.data?.influences ?? []).map((row) => <MenuItem key={row.id} value={row.id}>{row.name}</MenuItem>)}
            </TextField>
            <TextField select label="Relationship" value={form.relationship_status_id} onChange={(event) => setForm({ ...form, relationship_status_id: event.target.value })}>
              <MenuItem value="">Not contacted</MenuItem>
              {(lookups.data?.relationships ?? []).map((row) => <MenuItem key={row.id} value={row.id}>{row.name}</MenuItem>)}
            </TextField>
            <TextField select label="Source" value={form.source_type} onChange={(event) => setForm({ ...form, source_type: event.target.value })}>
              <MenuItem value="">Not recorded</MenuItem>
              {(lookups.data?.sources ?? []).map((row) => <MenuItem key={row} value={row}>{row}</MenuItem>)}
            </TextField>
          </Stack>
          {warnings.length ? (
            <Stack sx={{ mt: 2 }}>
              <Typography>Possible existing contacts. You can still save this record.</Typography>
              {warnings.map((row) => <Button key={row.contact_id} onClick={() => setDetailId(row.contact_id)}>{row.full_name}: {row.reasons.join(', ')}</Button>)}
            </Stack>
          ) : null}
        </DialogContent>
        <DialogActions>
          <Button onClick={() => setOpen(false)}>Cancel</Button>
          <Button variant="contained" onClick={() => save.mutate(Boolean(warnings.length))}>{warnings.length ? 'Save anyway' : 'Save'}</Button>
        </DialogActions>
      </Dialog>

      <Drawer anchor="right" open={Boolean(detailId)} onClose={() => setDetailId(null)}>
        <Stack spacing={1.5} sx={{ width: 420, p: 2 }}>
          {detail.data ? (
            <>
              <Typography variant="h6">{detail.data.full_name}</Typography>
              <Typography>{detail.data.job_title} · {detail.data.account_name}</Typography>
              <Typography>Influence: {detail.data.influence_name || 'Unknown'}</Typography>
              <Typography>Relationship: {detail.data.relationship_name || 'Not contacted'}</Typography>
              <Typography>Owner: {detail.data.owner_name || 'Unassigned'}</Typography>
              <Typography>Account qualification: {detail.data.account_qualification || 'Not reviewed'}</Typography>
              <Typography>Account potential: {detail.data.account_potential || 'Not assessed'}</Typography>
              <Typography>Account owner: {detail.data.account_owner_name || 'Unassigned'}</Typography>
              <Button component={RouterLink} to={`/customers?customer=${detail.data.customer_id}`}>Open account</Button>
              {canEdit ? <Button onClick={() => editRow(detail.data!)}>Edit</Button> : null}
              <Typography variant="subtitle2">Notes</Typography>
              {detail.data.notes.map((item) => <Typography key={item.id}>{item.author_name}: {item.body}</Typography>)}
              <TextField label="Add note" value={note} onChange={(event) => setNote(event.target.value)} />
              <Button onClick={() => writeNote.mutate()} disabled={!note.trim()}>Save note</Button>
              <Typography variant="subtitle2">Activities</Typography>
              {detail.data.activities.map((item) => <Typography key={item.id}>{item.activity_on} {item.activity_type_label}: {item.summary}</Typography>)}
              <TextField label="Summary" value={activity.summary} onChange={(event) => setActivity({ ...activity, summary: event.target.value })} />
              <TextField type="date" label="Follow-up" value={activity.follow_up_on} onChange={(event) => setActivity({ ...activity, follow_up_on: event.target.value })} slotProps={{ inputLabel: { shrink: true } }} />
              <Button onClick={() => writeActivity.mutate()} disabled={!activity.summary.trim()}>Record activity</Button>
            </>
          ) : null}
        </Stack>
      </Drawer>
    </PageContainer>
  );
}
