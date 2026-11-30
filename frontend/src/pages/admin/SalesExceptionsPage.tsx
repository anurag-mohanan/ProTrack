import { useState } from 'react';
import { useMutation, useQuery, useQueryClient } from '@tanstack/react-query';
import { Chip, Stack, Table, TableBody, TableCell, TableHead, TableRow, Typography } from '@mui/material';
import { apiClient, getErrorMessage } from '../../api/client';
import { PageHeader } from '../../components/common/PageHeader';
import { LoadingState } from '../../components/common/LoadingState';
import { ContentCard } from '../../components/ui/cards';
import { FormField, FormSelect } from '../../components/ui/design-system';
import { ProsohmButton } from '../../components/ui/ProsohmButton';
import { useToast } from '../../context/ToastContext';

type Summary = {
  total: number;
  by_category: Record<string, number>;
  by_status: Record<string, number>;
  by_readiness: Record<string, number>;
  unassigned: number;
  requiring_review: number;
  resolved: number;
  outstanding: number;
};

type ExceptionRow = {
  id: string;
  source_account_id: string;
  company_name: string;
  category: string;
  application_status: string;
  resolution_status: string;
  readiness_status: string;
  severity: string;
  relationship_status: string;
  account_type: string;
  owner_name: string;
  recommended_action: string;
};

type MappingRow = {
  id: string;
  category: string;
  source_value: string;
  occurrence_count: number;
  confidence: string;
  suggested_value: string | null;
  decision: string;
  approval_status: string;
};

function MappingDecision({ row, onSaved }: { row: MappingRow; onSaved: () => void }) {
  const { showError } = useToast();
  const [decision, setDecision] = useState('KEEP UNMAPPED');
  const [target, setTarget] = useState('');
  const [notes, setNotes] = useState('');
  const save = useMutation({
    mutationFn: async () =>
      apiClient.post(`/sales/import-prep/mappings/${row.id}/decide`, {
        decision,
        target_label: target,
        notes,
      }),
    onSuccess: () => onSaved(),
    onError: (error) => showError(getErrorMessage(error)),
  });
  return (
    <Stack spacing={1} sx={{ mb: 2 }}>
      <Typography variant="body2">
        {row.category}: {row.source_value} ({row.occurrence_count}). Confidence {row.confidence}.
        Suggested {row.suggested_value || 'none'}. Current decision {row.decision}.
      </Typography>
      <FormSelect
        label="Decision"
        value={decision}
        onChange={(event) => setDecision(String(event.target.value))}
        options={[
          'KEEP UNMAPPED',
          'MAP TO EXISTING VALUE',
          'MAP TO USER — REQUIRES VALIDATION',
          'CREATE NEW LOOKUP VALUE — REQUIRES AUTHORIZATION',
          'REQUIRES REVIEW',
        ].map((item) => ({ value: item, label: item }))}
        sx={{ maxWidth: 480 }}
      />
      <FormField label="Existing value or exact user name" value={target} onChange={(event) => setTarget(event.target.value)} />
      <FormField label="Mapping note" value={notes} onChange={(event) => setNotes(event.target.value)} />
      <ProsohmButton disabled={save.isPending} onClick={() => save.mutate()}>Save mapping decision</ProsohmButton>
    </Stack>
  );
}

const CLASSIFICATIONS = [
  'READY FOR FUTURE IMPORT',
  'REQUIRES DATA CORRECTION',
  'DUPLICATE REVIEW',
  'EXISTING ACCOUNT',
  'KEEP OUT OF IMPORT',
  'REQUIRES ADDITIONAL RESEARCH',
];

export default function SalesExceptionsPage() {
  const { showError, showSuccess } = useToast();
  const queryClient = useQueryClient();
  const [category, setCategory] = useState('');
  const [accountId, setAccountId] = useState('');
  const [selected, setSelected] = useState<ExceptionRow | null>(null);
  const [notes, setNotes] = useState('');
  const [approval, setApproval] = useState('');
  const [classification, setClassification] = useState(CLASSIFICATIONS[0]);
  const [supplemental, setSupplemental] = useState<string>('');

  const batches = useQuery({
    queryKey: ['sales-import-batches'],
    queryFn: async () =>
      (await apiClient.get<{ batches: Array<{ id: string; import_executed: boolean; source_filename: string }> }>(
        '/sales/import-prep/batches',
      )).data,
  });
  const executed = (batches.data?.batches ?? []).find((batch) => batch.import_executed);

  const board = useQuery({
    queryKey: ['sales-exceptions', executed?.id, category, accountId],
    enabled: Boolean(executed),
    queryFn: async () => {
      const params: Record<string, string> = { batch_id: executed!.id };
      if (category) params.category = category;
      if (accountId.trim()) params.account_id = accountId.trim();
      const [summary, rows] = await Promise.all([
        apiClient.get<Summary>('/sales/import-prep/exceptions/summary', { params: { batch_id: executed!.id } }),
        apiClient.get<{ exceptions: ExceptionRow[] }>('/sales/import-prep/exceptions', { params }),
      ]);
      return { summary: summary.data, exceptions: rows.data.exceptions };
    },
  });

  const mappings = useQuery({
    queryKey: ['sales-mappings', executed?.id],
    enabled: Boolean(executed),
    queryFn: async () =>
      (await apiClient.get<{ mappings: MappingRow[] }>('/sales/import-prep/mappings', { params: { batch_id: executed!.id } })).data,
  });

  const openReview = useMutation({
    mutationFn: async () => (await apiClient.post(`/sales/import-prep/batches/${executed!.id}/exceptions`)).data,
    onSuccess: () => {
      showSuccess('Exception review opened. No customer was imported.');
      void queryClient.invalidateQueries({ queryKey: ['sales-exceptions'] });
      void queryClient.invalidateQueries({ queryKey: ['sales-mappings'] });
    },
    onError: (error) => showError(getErrorMessage(error)),
  });

  const classify = useMutation({
    mutationFn: async () => {
      if (!selected) throw new Error('Choose an exception.');
      return (
        await apiClient.post(`/sales/import-prep/exceptions/${selected.id}/classify`, { classification, notes })
      ).data;
    },
    onSuccess: (data: ExceptionRow) => {
      setSelected(data);
      showSuccess('Review recorded. The account was not imported.');
      void queryClient.invalidateQueries({ queryKey: ['sales-exceptions'] });
    },
    onError: (error) => showError(getErrorMessage(error)),
  });

  const approve = useMutation({
    mutationFn: async () => {
      if (!selected) throw new Error('Choose an exception.');
      return (
        await apiClient.post<ExceptionRow>(`/sales/import-prep/exceptions/${selected.id}/approve-future`, {
          statement: approval,
        })
      ).data;
    },
    onSuccess: (data) => {
      setSelected(data);
      showSuccess('Approved for a future import. The account was not imported.');
      void queryClient.invalidateQueries({ queryKey: ['sales-exceptions'] });
    },
    onError: (error) => showError(getErrorMessage(error)),
  });

  const prepare = useMutation({
    mutationFn: async () =>
      (await apiClient.post<{
        batch_id?: string;
        eligible_accounts: number;
        excluded_accounts: number;
        approved_accounts: number;
      }>(`/sales/import-prep/batches/${executed!.id}/supplemental`)).data,
    onSuccess: (data) => {
      setSupplemental(
        data.batch_id
          ? `Supplemental batch ${data.batch_id}. Approved ${data.approved_accounts}. Eligible ${data.eligible_accounts}. Excluded ${data.excluded_accounts}. No customer was written.`
          : 'No supplemental batch was created.',
      );
      void queryClient.invalidateQueries({ queryKey: ['sales-import-batches'] });
    },
    onError: (error) => setSupplemental(getErrorMessage(error)),
  });

  const summary = board.data?.summary;

  return (
    <Stack spacing={2}>
      <PageHeader
        title="Sales account exceptions"
        subtitle="Review accounts held out of the working dataset. This page does not import, merge, or delete customers."
      />
      <ContentCard>
        <Typography variant="body2">
          {executed
            ? `Batch ${executed.source_filename}. Opening the review reads the saved import report.`
            : 'No executed sales import batch is available.'}
        </Typography>
        <Stack direction="row" spacing={1} sx={{ mt: 1 }}>
          <ProsohmButton disabled={!executed || openReview.isPending} onClick={() => openReview.mutate()}>
            Open exception review
          </ProsohmButton>
          <ProsohmButton disabled={!executed || prepare.isPending} onClick={() => prepare.mutate()}>
            Prepare supplemental batch
          </ProsohmButton>
        </Stack>
        {supplemental ? <Typography variant="body2" sx={{ mt: 1 }}>{supplemental}</Typography> : null}
      </ContentCard>
      {summary ? (
        <ContentCard>
          <Stack direction="row" spacing={1} sx={{ flexWrap: 'wrap', gap: 1 }}>
            <Chip label={`${summary.total} exceptions`} />
            <Chip label={`${summary.outstanding} outstanding`} color="warning" />
            <Chip label={`${summary.requiring_review} not reviewed`} />
            <Chip label={`${summary.unassigned} unassigned`} />
            <Chip label={`${summary.resolved} resolved`} />
          </Stack>
          <Typography variant="body2" sx={{ mt: 1 }}>
            {Object.entries(summary.by_category).map(([name, count]) => `${name}: ${count}`).join(' · ')}
          </Typography>
        </ContentCard>
      ) : null}
      <ContentCard>
        <Stack direction="row" spacing={1} sx={{ mb: 1 }}>
          <FormField label="Account ID" value={accountId} onChange={(event) => setAccountId(event.target.value)} />
          <FormField label="Category" value={category} onChange={(event) => setCategory(event.target.value)} />
        </Stack>
        {board.isLoading ? <LoadingState message="Loading exceptions…" /> : null}
        <Table size="small">
          <TableHead>
            <TableRow>
              <TableCell>Account ID</TableCell>
              <TableCell>Company</TableCell>
              <TableCell>Category</TableCell>
              <TableCell>Readiness</TableCell>
              <TableCell>In application</TableCell>
            </TableRow>
          </TableHead>
          <TableBody>
            {(board.data?.exceptions ?? []).map((row) => (
              <TableRow key={row.id} hover selected={selected?.id === row.id} onClick={() => setSelected(row)}>
                <TableCell>{row.source_account_id}</TableCell>
                <TableCell>{row.company_name}</TableCell>
                <TableCell>{row.category}</TableCell>
                <TableCell>{row.readiness_status}</TableCell>
                <TableCell>{row.application_status}</TableCell>
              </TableRow>
            ))}
          </TableBody>
        </Table>
      </ContentCard>
      {selected ? (
        <ContentCard>
          <Typography variant="subtitle1" sx={{ fontWeight: 700 }}>{selected.source_account_id} · {selected.company_name}</Typography>
          <Typography variant="body2">
            Status {selected.relationship_status || '—'} · Type {selected.account_type || '—'} · Owner {selected.owner_name || '—'}
          </Typography>
          <Typography variant="body2" sx={{ mt: 1 }}>{selected.recommended_action}</Typography>
          <FormSelect
            label="Classification"
            value={classification}
            onChange={(event) => setClassification(String(event.target.value))}
            options={CLASSIFICATIONS.map((item) => ({ value: item, label: item }))}
            sx={{ mt: 1, maxWidth: 420 }}
          />
          <FormField label="Review note" value={notes} onChange={(event) => setNotes(event.target.value)} sx={{ mt: 1 }} />
          <ProsohmButton sx={{ mt: 1 }} disabled={classify.isPending} onClick={() => classify.mutate()}>
            Save review
          </ProsohmButton>
          {selected.readiness_status === 'READY FOR FUTURE IMPORT' ? (
            <>
              <FormField
                label="Future-import approval"
                value={approval}
                onChange={(event) => setApproval(event.target.value)}
                sx={{ mt: 1 }}
              />
              <ProsohmButton sx={{ mt: 1 }} disabled={approve.isPending} onClick={() => approve.mutate()}>
                Approve for future import
              </ProsohmButton>
            </>
          ) : null}
        </ContentCard>
      ) : null}
      <ContentCard>
        <Typography variant="subtitle1" sx={{ fontWeight: 700, mb: 1 }}>Lookup values awaiting a decision</Typography>
        {(mappings.data?.mappings ?? []).map((row) => (
          <MappingDecision key={row.id} row={row} onSaved={() => void queryClient.invalidateQueries({ queryKey: ['sales-mappings'] })} />
        ))}
      </ContentCard>
    </Stack>
  );
}
