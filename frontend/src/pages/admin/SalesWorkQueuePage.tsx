import { useMemo, useState } from 'react';
import { useMutation, useQuery, useQueryClient } from '@tanstack/react-query';
import { Button, Chip, Drawer, MenuItem, Stack, Table, TableBody, TableCell, TableHead, TableRow, TextField, Typography } from '@mui/material';
import { Link as RouterLink, useSearchParams } from 'react-router-dom';
import { PageContainer } from '../../components/common/PageContainer';
import { PageHeader } from '../../components/common/PageHeader';
import { SalesWorkspaceHeader } from '../../components/sales/SalesWorkspaceHeader';
import { ContentCard } from '../../components/ui/cards';
import { getErrorMessage } from '../../api/client';
import { salesProfileApi } from '../../api/salesProfile';
import { salesWorkQueueApi, type WorkQueueItem } from '../../api/salesWorkQueue';
import { useAuth } from '../../context/AuthContext';
import { accessContextFromUser, canCreateSalesActivity, canUpdateSalesActivity } from '../../utils/permissions';

const QUEUES = [
  ['my_work', 'My work'],
  ['overdue', 'Overdue'],
  ['due_today', 'Due today'],
  ['upcoming', 'Upcoming'],
  ['open', 'All open'],
  ['unassigned', 'Unassigned'],
  ['completed', 'Completed'],
] as const;

export default function SalesWorkQueuePage() {
  const { user } = useAuth();
  const access = accessContextFromUser(user);
  const canUpdate = canUpdateSalesActivity(access);
  const canCreate = canCreateSalesActivity(access);
  const [params, setParams] = useSearchParams();
  const [page, setPage] = useState(1);
  const [selected, setSelected] = useState<WorkQueueItem | null>(null);
  const [outcome, setOutcome] = useState('');
  const [followUp, setFollowUp] = useState('');
  const [priority, setPriority] = useState('normal');
  const [ownerId, setOwnerId] = useState('');
  const [logType, setLogType] = useState('phone_call');
  const [logSummary, setLogSummary] = useState('');
  const [error, setError] = useState<string | null>(null);
  const [viewName, setViewName] = useState('');
  const queryClient = useQueryClient();
  const queue = params.get('queue') || 'open';
  const filters = useMemo(() => ({
    queue,
    page,
    page_size: 25,
    sort: params.get('sort') || 'follow_up',
    owner_user_id: params.get('owner_user_id') || undefined,
    priority: params.get('priority') || undefined,
    country: params.get('country') || undefined,
    qualification: params.get('qualification') || undefined,
    potential: params.get('potential') || undefined,
  }), [page, params, queue]);
  const summary = useQuery({ queryKey: ['work-queue-summary'], queryFn: salesWorkQueueApi.summary });
  const gaps = useQuery({ queryKey: ['work-queue-gaps'], queryFn: salesWorkQueueApi.gaps });
  const list = useQuery({ queryKey: ['work-queue', filters], queryFn: () => salesWorkQueueApi.list(filters) });
  const owners = useQuery({ queryKey: ['sales-owner-candidates'], queryFn: salesProfileApi.owners });

  const refresh = async () => {
    await queryClient.invalidateQueries({ queryKey: ['work-queue'] });
    await queryClient.invalidateQueries({ queryKey: ['work-queue-summary'] });
    await queryClient.invalidateQueries({ queryKey: ['work-queue-gaps'] });
  };
  const update = useMutation({
    mutationFn: (body: Record<string, string | boolean | null>) => salesProfileApi.updateActivity(selected!.id, body),
    onSuccess: async () => {
      setSelected(null);
      await refresh();
    },
    onError: (err) => setError(getErrorMessage(err)),
  });
  const logInteraction = useMutation({
    mutationFn: () => salesProfileApi.addActivity(selected!.customer_id, {
      activity_type: logType,
      activity_on: new Date().toISOString().slice(0, 10),
      summary: logSummary,
      contact_id: selected?.contact_id ?? null,
      follow_up_on: null,
    }),
    onSuccess: async () => {
      setLogSummary('');
      await refresh();
    },
    onError: (err) => setError(getErrorMessage(err)),
  });

  function setQueue(value: string) {
    const next = new URLSearchParams(params);
    next.set('queue', value);
    setParams(next);
    setPage(1);
  }

  const cards = [
    ['Open', summary.data?.open, 'open'],
    ['Overdue', summary.data?.overdue, 'overdue'],
    ['Due today', summary.data?.due_today, 'due_today'],
    ['Next 7 days', summary.data?.upcoming_7_days, 'upcoming'],
    ['Unassigned', summary.data?.unassigned, 'unassigned'],
    ['Completed this week', summary.data?.completed_this_week, 'completed'],
    ['My work', summary.data?.my_open, 'my_work'],
  ] as const;

  return (
    <PageContainer>
      <SalesWorkspaceHeader />
      <PageHeader title="Sales work queue" subtitle="Open follow-ups on accounts and contacts. Recording an action does not send a message." />
      <Stack direction="row" spacing={1} useFlexGap sx={{ mb: 1, flexWrap: 'wrap' }}>
        {cards.map(([label, count, key]) => (
          <Chip key={key} label={`${label}: ${count ?? 0}`} onClick={() => setQueue(key)} />
        ))}
      </Stack>
      <Typography variant="body2" sx={{ mb: 2 }}>
        Completion rate this week: {summary.data?.completion_rate == null ? 'Not enough due or completed follow-ups' : `${Math.round(summary.data.completion_rate * 100)}%`}. {summary.data?.completion_rate_basis}
      </Typography>
      <ContentCard>
        <Stack direction="row" spacing={1} sx={{ mb: 2, flexWrap: 'wrap' }}>
          {QUEUES.map(([key, label]) => (
            <Button key={key} variant={queue === key ? 'contained' : 'text'} onClick={() => setQueue(key)}>{label}</Button>
          ))}
          <TextField select size="small" label="Employee" value={params.get('owner_user_id') ?? ''} onChange={(event) => {
            const next = new URLSearchParams(params);
            if (event.target.value) next.set('owner_user_id', event.target.value);
            else next.delete('owner_user_id');
            if (queue === 'my_work') next.set('queue', 'open');
            setParams(next);
          }} sx={{ minWidth: 180 }}>
            <MenuItem value="">Any employee</MenuItem>
            {(owners.data ?? []).map((person) => <MenuItem key={person.id} value={person.id}>{person.name}</MenuItem>)}
          </TextField>
          <TextField size="small" label="Save view" value={viewName} onChange={(event) => setViewName(event.target.value)} />
          <Button disabled={!viewName.trim()} onClick={() => salesProfileApi.createView({ name: viewName.trim(), filters: { queue }, sort: params.get('sort') || 'follow_up', shared: false, surface: 'work_queue' }).then(() => setViewName('')).catch((err) => setError(getErrorMessage(err)))}>Save</Button>
          <TextField select size="small" label="Sort" value={params.get('sort') || 'follow_up'} onChange={(event) => {
            const next = new URLSearchParams(params);
            next.set('sort', event.target.value);
            setParams(next);
          }}>
            <MenuItem value="follow_up">Follow-up date</MenuItem>
            <MenuItem value="priority">Priority</MenuItem>
            <MenuItem value="account">Account</MenuItem>
            <MenuItem value="contact">Contact</MenuItem>
            <MenuItem value="owner">Owner</MenuItem>
          </TextField>
        </Stack>
        {error ? <Typography color="error">{error}</Typography> : null}
        <Table size="small">
          <TableHead>
            <TableRow>
              <TableCell>Follow-up</TableCell>
              <TableCell>When</TableCell>
              <TableCell>Priority</TableCell>
              <TableCell>Account</TableCell>
              <TableCell>Contact</TableCell>
              <TableCell>Owner</TableCell>
            </TableRow>
          </TableHead>
          <TableBody>
            {(list.data?.items ?? []).map((row) => (
              <TableRow key={row.id} hover onClick={() => { setSelected(row); setOutcome(row.outcome ?? ''); setFollowUp(row.follow_up_on); setPriority(row.priority); setOwnerId(row.owner_user_id ?? ''); }}>
                <TableCell>{row.activity_type_label}: {row.summary}</TableCell>
                <TableCell>{row.follow_up_on}</TableCell>
                <TableCell>{row.priority}</TableCell>
                <TableCell>{row.account_code} {row.account_name}<br />{row.qualification_name} · {row.potential_name}</TableCell>
                <TableCell>{row.contact_name || 'Account only'}{row.contact_title ? ` · ${row.contact_title}` : ''}{row.contact_influence ? ` · ${row.contact_influence}` : ''}</TableCell>
                <TableCell>{row.owner_name}</TableCell>
              </TableRow>
            ))}
          </TableBody>
        </Table>
        <Stack direction="row" spacing={1} sx={{ mt: 2, alignItems: 'center' }}>
          <Button disabled={page <= 1} onClick={() => setPage((current) => current - 1)}>Previous</Button>
          <Typography>Page {list.data?.page ?? page} of {Math.max(1, Math.ceil((list.data?.total ?? 0) / 25))} · {list.data?.total ?? 0} follow-ups</Typography>
          <Button disabled={(list.data?.page ?? 1) * 25 >= (list.data?.total ?? 0)} onClick={() => setPage((current) => current + 1)}>Next</Button>
        </Stack>
        <Typography variant="body2" sx={{ mt: 2 }}>
          Qualified with no open follow-up: {gaps.data?.qualified_accounts?.count ?? 0}. High potential with no open follow-up: {gaps.data?.high_potential_accounts?.count ?? 0}. Decision makers with no open follow-up: {gaps.data?.decision_makers?.count ?? 0}. Strong influencers with no open follow-up: {gaps.data?.strong_influencers?.count ?? 0}.
        </Typography>
        {(summary.data?.owners ?? []).map((owner) => (
          <Typography key={owner.user_id} variant="body2">{owner.name}: {owner.open} open, {owner.overdue} overdue, {owner.due_today} due today, {owner.upcoming} upcoming, {owner.completed_this_week} completed this week</Typography>
        ))}
      </ContentCard>
      <Drawer anchor="right" open={Boolean(selected)} onClose={() => setSelected(null)}>
        {selected ? (
          <Stack spacing={1.5} sx={{ width: 420, p: 2 }}>
            <Typography variant="h6">{selected.summary || selected.activity_type_label}</Typography>
            <Typography>{selected.account_code} {selected.account_name}</Typography>
            <Typography>{selected.contact_name || 'No contact'} {selected.contact_roles.join(', ')}</Typography>
            <Typography>Account owner: {selected.account_owner_name}. Contact owner: {selected.contact_owner_name || 'None'}.</Typography>
            <Typography>Last other interaction: {selected.last_interaction_on || 'None recorded'}</Typography>
            <Button component={RouterLink} to={`/customers?customer=${selected.customer_id}`}>Open account</Button>
            {selected.contact_id ? <Button component={RouterLink} to={`/sales/contacts?contact=${selected.contact_id}`}>Open contact</Button> : null}
            {canUpdate ? (
              <>
                <TextField select label="Priority" value={priority} onChange={(event) => setPriority(event.target.value)}>
                  {['urgent', 'high', 'normal', 'low'].map((value) => <MenuItem key={value} value={value}>{value}</MenuItem>)}
                </TextField>
                <Button onClick={() => update.mutate({ priority })}>Save priority</Button>
                <TextField type="date" label="Reschedule" value={followUp} onChange={(event) => setFollowUp(event.target.value)} slotProps={{ inputLabel: { shrink: true } }} />
                <Button onClick={() => update.mutate({ follow_up_on: followUp })}>Save date</Button>
                <TextField select label="Follow-up owner" value={ownerId} onChange={(event) => setOwnerId(event.target.value)}>
                  <MenuItem value="">Unassigned</MenuItem>
                  {(owners.data ?? []).map((person) => <MenuItem key={person.id} value={person.id}>{person.name}</MenuItem>)}
                </TextField>
                <Button onClick={() => update.mutate({ owner_user_id: ownerId || null })}>Save owner</Button>
                <TextField label="Outcome" value={outcome} onChange={(event) => setOutcome(event.target.value)} />
                <Button onClick={() => update.mutate({ completed: true, outcome })}>Complete follow-up</Button>
              </>
            ) : null}
            {canCreate ? (
              <>
                <TextField select label="Log interaction" value={logType} onChange={(event) => setLogType(event.target.value)}>
                  {['email', 'phone_call', 'linkedin', 'meeting', 'visit', 'research', 'other'].map((value) => <MenuItem key={value} value={value}>{value}</MenuItem>)}
                </TextField>
                <TextField label="What happened" value={logSummary} onChange={(event) => setLogSummary(event.target.value)} />
                <Button disabled={!logSummary.trim()} onClick={() => logInteraction.mutate()}>Save interaction</Button>
              </>
            ) : null}
          </Stack>
        ) : null}
      </Drawer>
    </PageContainer>
  );
}
