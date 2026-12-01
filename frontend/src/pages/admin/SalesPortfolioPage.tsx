import { useEffect, useMemo, useState } from 'react';
import {
  Box,
  Button,
  Checkbox,
  Dialog,
  DialogActions,
  DialogContent,
  DialogTitle,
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
import { Link as RouterLink } from 'react-router-dom';
import { PageContainer } from '../../components/common/PageContainer';
import { PageHeader } from '../../components/common/PageHeader';
import { SalesWorkspaceHeader } from '../../components/sales/SalesWorkspaceHeader';
import { ContentCard } from '../../components/ui/cards';
import { getErrorMessage } from '../../api/client';
import {
  salesProfileApi,
  type SalesAllocationPreview,
  type SalesLookups,
  type SalesPortfolio,
  type SalesViewList,
} from '../../api/salesProfile';
import { useToast } from '../../context/ToastContext';
import { useAuth } from '../../context/AuthContext';
import { accessContextFromUser, canExecuteSalesAllocation, canPreviewSalesAllocation, canSetSalesAllocationTarget } from '../../utils/permissions';

function listHref(query: Record<string, string>) {
  const params = new URLSearchParams();
  Object.entries(query).forEach(([key, value]) => {
    if (value) params.set(key, value);
  });
  return `/customers?${params.toString()}`;
}

export default function SalesPortfolioPage() {
  const { user } = useAuth();
  const access = accessContextFromUser(user);
  const { showError, showSuccess } = useToast();
  const [portfolio, setPortfolio] = useState<SalesPortfolio | null>(null);
  const [lookups, setLookups] = useState<SalesLookups | null>(null);
  const [views, setViews] = useState<SalesViewList | null>(null);
  const [owners, setOwners] = useState<Array<{ id: string; name: string }>>([]);
  const [history, setHistory] = useState<Array<{ id: string; batch_name?: string | null; accounts: number; method?: string | null; owners: string[]; previous_owners: string[]; created_at?: string | null }>>([]);
  const [method, setMethod] = useState('balanced');
  const [criteria, setCriteria] = useState('country');
  const [selectedOwners, setSelectedOwners] = useState<string[]>([]);
  const [country, setCountry] = useState('');
  const [accountType, setAccountType] = useState('');
  const [qualification, setQualification] = useState('');
  const [potential, setPotential] = useState('');
  const [research, setResearch] = useState('');
  const [ownerScope, setOwnerScope] = useState('unassigned');
  const [viewId, setViewId] = useState('');
  const [batchName, setBatchName] = useState('');
  const [preview, setPreview] = useState<SalesAllocationPreview | null>(null);
  const [confirmOpen, setConfirmOpen] = useState(false);
  const [page, setPage] = useState(0);
  const canPreview = canPreviewSalesAllocation(access);
  const canExecute = canExecuteSalesAllocation(access);
  const canTarget = canSetSalesAllocationTarget(access);

  const load = () => {
    void salesProfileApi.portfolio().then(setPortfolio).catch((error) => showError(getErrorMessage(error)));
    void salesProfileApi.lookups().then(setLookups).catch(() => setLookups(null));
    void salesProfileApi.views().then(setViews).catch(() => setViews(null));
    void salesProfileApi.owners().then(setOwners).catch(() => setOwners([]));
    void salesProfileApi.allocationHistory().then(setHistory).catch(() => setHistory([]));
  };

  useEffect(() => {
    load();
  }, []);

  const filters = useMemo(() => {
    const saved = views?.views.find((row) => row.id === viewId)?.filters ?? views?.presets.find((row) => row.key === viewId)?.filters ?? {};
    const next: Record<string, string> = { ...saved };
    if (country.trim()) next.country = country.trim();
    if (accountType) next.sales_account_type_id = accountType;
    if (qualification) next.sales_qualification = qualification;
    if (potential) next.sales_potential = potential;
    if (research) next.sales_research = research;
    if (ownerScope === 'unassigned' || ownerScope === 'assigned' || ownerScope === 'inactive_owner') next.sales_owner_scope = ownerScope;
    else if (ownerScope) next.sales_owner_user_id = ownerScope;
    return next;
  }, [accountType, country, ownerScope, potential, qualification, research, viewId, views]);

  const buildPreview = async (assignments?: SalesAllocationPreview['assignments']) => {
    const body: Record<string, unknown> = { method, criteria_field: criteria, owner_ids: selectedOwners, filters };
    if (assignments) {
      body.assignments = assignments.map((row) => ({ customer_id: row.customer_id, owner_id: row.owner_id }));
      delete body.filters;
      delete body.owner_ids;
    }
    const result = await salesProfileApi.previewAllocation(body);
    setPreview(result);
    setPage(0);
  };

  const updateRowOwner = (customerId: string, ownerId: string) => {
    if (!preview) return;
    const owner = owners.find((row) => row.id === ownerId);
    const next = preview.assignments.map((row) => row.customer_id === customerId ? { ...row, owner_id: ownerId, owner_name: owner?.name ?? row.owner_name } : row);
    void buildPreview(next).catch((error) => showError(getErrorMessage(error)));
  };

  const removeRow = (customerId: string) => {
    if (!preview) return;
    void buildPreview(preview.assignments.filter((row) => row.customer_id !== customerId)).catch((error) => showError(getErrorMessage(error)));
  };

  const execute = async () => {
    if (!preview) return;
    try {
      await salesProfileApi.executeAllocation({
        method,
        confirm: true,
        batch_name: batchName,
        assignments: preview.assignments.map((row) => ({ customer_id: row.customer_id, owner_id: row.owner_id })),
      });
      setConfirmOpen(false);
      setPreview(null);
      showSuccess('Allocation applied.');
      load();
    } catch (error) {
      showError(getErrorMessage(error));
    }
  };

  const visible = preview?.assignments.slice(page * 25, page * 25 + 25) ?? [];

  return (
    <PageContainer>
      <SalesWorkspaceHeader />
      <PageHeader title="Sales portfolios" subtitle="Review ownership and confirm an allocation before any account changes owner." />
      {portfolio ? (
        <Stack spacing={1}>
          <Stack direction="row" spacing={2} useFlexGap sx={{ flexWrap: 'wrap' }}>
            <Button component={RouterLink} to={listHref({})}>{portfolio.total} accounts</Button>
            <Button component={RouterLink} to={listHref({ sales_owner_scope: 'assigned' })}>{portfolio.assigned} assigned</Button>
            <Button component={RouterLink} to={listHref({ sales_owner_scope: 'unassigned' })}>{portfolio.unassigned} unassigned</Button>
            <Typography variant="body2">Follow-ups due today: {portfolio.follow_ups_due}. Overdue: {portfolio.overdue_follow_ups}.</Typography>
          </Stack>
          <Typography variant="body2">Countries: {portfolio.by_country.slice(0, 6).map((row) => `${row.name} ${row.count}`).join(', ') || 'none recorded'}.</Typography>
          <Typography variant="body2">Account types: {portfolio.by_account_type.slice(0, 6).map((row) => `${row.name} ${row.count}`).join(', ') || 'none recorded'}.</Typography>
          <Typography variant="body2">Qualification: {portfolio.by_qualification.map((row) => `${row.name} ${row.count}`).join(', ')}.</Typography>
          <Typography variant="body2">Potential: {portfolio.by_potential.map((row) => `${row.name} ${row.count}`).join(', ')}.</Typography>
          <Typography variant="body2">Research: {portfolio.by_research.map((row) => `${row.name} ${row.count}`).join(', ')}.</Typography>
        </Stack>
      ) : null}
      <ContentCard>
        <Table size="small">
          <TableHead>
            <TableRow>
              <TableCell>Sales owner</TableCell>
              <TableCell>Assigned</TableCell>
              <TableCell>Not reviewed</TableCell>
              <TableCell>Researching</TableCell>
              <TableCell>Qualified</TableCell>
              <TableCell>High potential</TableCell>
              <TableCell>Potential</TableCell>
              <TableCell>Research completed</TableCell>
              <TableCell>Due</TableCell>
              <TableCell>Overdue</TableCell>
              <TableCell>Geography</TableCell>
              <TableCell>Target</TableCell>
              <TableCell>Initial review target</TableCell>
            </TableRow>
          </TableHead>
          <TableBody>
            {(portfolio?.owners ?? []).map((owner) => (
              <TableRow key={owner.user_id}>
                <TableCell>{owner.name}{owner.active ? '' : ' (inactive)'}</TableCell>
                <TableCell><Button component={RouterLink} to={listHref({ sales_owner_user_id: owner.user_id })}>{owner.total}</Button></TableCell>
                <TableCell><Button component={RouterLink} to={listHref({ sales_owner_user_id: owner.user_id, sales_qualification: 'unreviewed' })}>{owner.not_reviewed}</Button></TableCell>
                <TableCell><Button component={RouterLink} to={listHref({ sales_owner_user_id: owner.user_id, sales_qualification: 'researching' })}>{owner.researching}</Button></TableCell>
                <TableCell><Button component={RouterLink} to={listHref({ sales_owner_user_id: owner.user_id, sales_qualification: 'qualified' })}>{owner.qualified}</Button></TableCell>
                <TableCell><Button component={RouterLink} to={listHref({ sales_owner_user_id: owner.user_id, sales_potential: 'high' })}>{owner.high_potential}</Button></TableCell>
                <TableCell><Button component={RouterLink} to={listHref({ sales_owner_user_id: owner.user_id, sales_qualification: 'potential' })}>{owner.potential}</Button></TableCell>
                <TableCell><Button component={RouterLink} to={listHref({ sales_owner_user_id: owner.user_id, sales_research: 'completed' })}>{owner.research_completed}</Button></TableCell>
                <TableCell><Button component={RouterLink} to={listHref({ sales_owner_user_id: owner.user_id, follow_up: 'today' })}>{owner.follow_ups_due}</Button></TableCell>
                <TableCell><Button component={RouterLink} to={listHref({ sales_owner_user_id: owner.user_id, follow_up: 'overdue' })}>{owner.overdue_follow_ups}</Button></TableCell>
                <TableCell>{owner.countries.map((row) => `${row.name} ${row.count}`).join(', ') || '—'}</TableCell>
                <TableCell>
                  {canTarget && owner.active ? (
                    <TextField
                      key={`${owner.user_id}-accounts-${owner.target_account_count ?? 'unset'}`}
                      size="small"
                      placeholder="Unset"
                      defaultValue={owner.target_account_count ?? ''}
                      onBlur={(event) => {
                        const value = event.target.value;
                        void salesProfileApi.saveAllocationTarget(owner.user_id, {
                          target_account_count: value === '' ? null : Number(value),
                          target_initial_review: owner.target_initial_review,
                        }).then(() => load()).catch((error) => showError(getErrorMessage(error)));
                      }}
                      sx={{ width: 90 }}
                    />
                  ) : owner.target_account_count ?? 'Unset'}
                </TableCell>
                <TableCell>
                  {canTarget && owner.active ? (
                    <TextField
                      key={`${owner.user_id}-review-${owner.target_initial_review ?? 'unset'}`}
                      size="small"
                      placeholder="Unset"
                      defaultValue={owner.target_initial_review ?? ''}
                      onBlur={(event) => {
                        const value = event.target.value;
                        void salesProfileApi.saveAllocationTarget(owner.user_id, {
                          target_account_count: owner.target_account_count,
                          target_initial_review: value === '' ? null : Number(value),
                        }).then(() => load()).catch((error) => showError(getErrorMessage(error)));
                      }}
                      sx={{ width: 90 }}
                    />
                  ) : owner.target_initial_review ?? 'Unset'}
                </TableCell>
              </TableRow>
            ))}
          </TableBody>
        </Table>
      </ContentCard>
      {canPreview ? (
        <ContentCard>
          <Stack spacing={1}>
            <Typography variant="subtitle1">Allocate accounts</Typography>
            <Stack direction="row" spacing={1} useFlexGap sx={{ flexWrap: 'wrap' }}>
              <TextField select size="small" label="Saved view" value={viewId} onChange={(event) => setViewId(event.target.value)} sx={{ minWidth: 180 }}>
                <MenuItem value="">No saved view</MenuItem>
                {(views?.presets ?? []).map((row) => <MenuItem key={row.key} value={row.key}>{row.name}</MenuItem>)}
                {(views?.views ?? []).map((row) => <MenuItem key={row.id} value={row.id}>{row.name}</MenuItem>)}
              </TextField>
              <TextField size="small" label="Country" value={country} onChange={(event) => setCountry(event.target.value)} />
              <TextField select size="small" label="Account type" value={accountType} onChange={(event) => setAccountType(event.target.value)} sx={{ minWidth: 160 }}>
                <MenuItem value="">Any</MenuItem>
                {(lookups?.account_types ?? []).map((row) => <MenuItem key={row.id} value={row.id}>{row.name}</MenuItem>)}
              </TextField>
              <TextField select size="small" label="Qualification" value={qualification} onChange={(event) => setQualification(event.target.value)} sx={{ minWidth: 160 }}>
                <MenuItem value="">Any</MenuItem>
                <MenuItem value="unreviewed">Not Reviewed</MenuItem>
                {(lookups?.qualification_statuses ?? []).map((row) => <MenuItem key={row.id} value={row.code}>{row.name}</MenuItem>)}
              </TextField>
              <TextField select size="small" label="Potential" value={potential} onChange={(event) => setPotential(event.target.value)} sx={{ minWidth: 140 }}>
                <MenuItem value="">Any</MenuItem>
                <MenuItem value="not_assessed">Not Assessed</MenuItem>
                <MenuItem value="high">High</MenuItem>
                <MenuItem value="medium">Medium</MenuItem>
                <MenuItem value="low">Low</MenuItem>
              </TextField>
              <TextField select size="small" label="Research" value={research} onChange={(event) => setResearch(event.target.value)} sx={{ minWidth: 160 }}>
                <MenuItem value="">Any</MenuItem>
                <MenuItem value="not_started">Not Started</MenuItem>
                {(lookups?.research_statuses ?? []).map((row) => <MenuItem key={row.id} value={row.code}>{row.name}</MenuItem>)}
              </TextField>
              <TextField select size="small" label="Current owner" value={ownerScope} onChange={(event) => setOwnerScope(event.target.value)} sx={{ minWidth: 180 }}>
                <MenuItem value="">Any owner</MenuItem>
                <MenuItem value="unassigned">Unassigned</MenuItem>
                <MenuItem value="assigned">Assigned</MenuItem>
                <MenuItem value="inactive_owner">Inactive owner</MenuItem>
                {owners.map((row) => <MenuItem key={row.id} value={row.id}>{row.name}</MenuItem>)}
              </TextField>
            </Stack>
            <TextField select size="small" label="Method" value={method} onChange={(event) => setMethod(event.target.value)} sx={{ maxWidth: 280 }}>
              <MenuItem value="balanced">Distribute evenly</MenuItem>
              <MenuItem value="workload">Use current portfolios and targets</MenuItem>
              <MenuItem value="criteria">Keep matching accounts together</MenuItem>
              <MenuItem value="manual">Choose an owner for each account</MenuItem>
            </TextField>
            {method === 'criteria' ? (
              <TextField select size="small" label="Group by" value={criteria} onChange={(event) => setCriteria(event.target.value)} sx={{ maxWidth: 280 }}>
                <MenuItem value="country">Country</MenuItem>
                <MenuItem value="account_type">Account type</MenuItem>
                <MenuItem value="relationship">Relationship</MenuItem>
              </TextField>
            ) : null}
            <Box>
              {owners.map((owner) => (
                <label key={owner.id}>
                  <Checkbox
                    size="small"
                    checked={selectedOwners.includes(owner.id)}
                    onChange={(event) => setSelectedOwners((current) => event.target.checked ? [...current, owner.id] : current.filter((id) => id !== owner.id))}
                  />
                  {owner.name}
                </label>
              ))}
            </Box>
            <TextField size="small" label="Allocation name" value={batchName} onChange={(event) => setBatchName(event.target.value)} sx={{ maxWidth: 320 }} />
            <Stack direction="row" spacing={1}>
              <Button variant="contained" onClick={() => void buildPreview().catch((error) => showError(getErrorMessage(error)))}>Preview allocation</Button>
              {preview ? <Button onClick={() => setPreview(null)}>Cancel</Button> : null}
            </Stack>
            {preview ? (
              <Stack spacing={1}>
                <Typography>{preview.rule}</Typography>
                <Typography>{preview.total} selected, {preview.unassigned} unassigned, {preview.already_assigned} already assigned, {preview.reassigned} would change owner.</Typography>
                <Typography>Countries: {preview.by_country.map((row) => `${row.name} ${row.count}`).join(', ') || 'none'}.</Typography>
                <Typography>Account types: {preview.by_account_type.map((row) => `${row.name} ${row.count}`).join(', ') || 'none'}.</Typography>
                {preview.owners.map((owner) => (
                  <Typography key={owner.user_id} variant="body2">
                    {owner.name}: {owner.proposed} proposed, {owner.current} now, {owner.resulting} after. Target: {owner.target_account_count ?? 'unset'}.
                  </Typography>
                ))}
                <Table size="small">
                  <TableHead>
                    <TableRow>
                      <TableCell>Account</TableCell>
                      <TableCell>Current owner</TableCell>
                      <TableCell>Proposed owner</TableCell>
                      <TableCell />
                    </TableRow>
                  </TableHead>
                  <TableBody>
                    {visible.map((row) => (
                      <TableRow key={row.customer_id}>
                        <TableCell>{row.code} {row.name}</TableCell>
                        <TableCell>{row.current_owner}</TableCell>
                        <TableCell>
                          <TextField select size="small" value={row.owner_id} onChange={(event) => updateRowOwner(row.customer_id, event.target.value)}>
                            {owners.map((owner) => <MenuItem key={owner.id} value={owner.id}>{owner.name}</MenuItem>)}
                          </TextField>
                        </TableCell>
                        <TableCell><Button size="small" onClick={() => removeRow(row.customer_id)}>Remove</Button></TableCell>
                      </TableRow>
                    ))}
                  </TableBody>
                </Table>
                <Stack direction="row" spacing={1}>
                  <Button disabled={page === 0} onClick={() => setPage((current) => current - 1)}>Previous</Button>
                  <Button disabled={(page + 1) * 25 >= preview.assignments.length} onClick={() => setPage((current) => current + 1)}>Next</Button>
                  {canExecute ? <Button variant="contained" onClick={() => setConfirmOpen(true)}>Review and confirm</Button> : null}
                </Stack>
              </Stack>
            ) : null}
          </Stack>
        </ContentCard>
      ) : null}
      <ContentCard>
        <Typography variant="subtitle1">Allocation history</Typography>
        {(history.length ? history : [{ id: 'none', accounts: 0, owners: [], previous_owners: [], method: null, batch_name: 'No allocations yet' }]).map((row) => (
          <Typography key={row.id} variant="body2">
            {row.batch_name || 'Untitled'} · {row.method || '—'} · {row.accounts} accounts · owners {row.owners.join(', ') || '—'} · previous {row.previous_owners.join(', ') || '—'}
          </Typography>
        ))}
      </ContentCard>
      <Dialog open={confirmOpen} onClose={() => setConfirmOpen(false)}>
        <DialogTitle>Confirm allocation</DialogTitle>
        <DialogContent>
          {preview ? (
            <Stack spacing={1}>
              <Typography>{preview.total} accounts will be assigned. {preview.reassigned} already have an owner and will be reassigned.</Typography>
              {preview.owners.map((owner) => (
                <Typography key={owner.user_id} variant="body2">{owner.name}: {owner.proposed} accounts, portfolio {owner.current} to {owner.resulting}.</Typography>
              ))}
              <Typography variant="body2">Account IDs, qualification, research, and potential stay unchanged.</Typography>
            </Stack>
          ) : null}
        </DialogContent>
        <DialogActions>
          <Button onClick={() => setConfirmOpen(false)}>Cancel</Button>
          <Button variant="contained" onClick={() => void execute()}>Apply allocation</Button>
        </DialogActions>
      </Dialog>
    </PageContainer>
  );
}
