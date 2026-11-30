import { useState } from 'react';
import { useMutation, useQuery, useQueryClient } from '@tanstack/react-query';
import {
  Chip,
  Stack,
  Table,
  TableBody,
  TableCell,
  TableHead,
  TableRow,
  Typography,
} from '@mui/material';
import { apiClient, getErrorMessage } from '../../api/client';
import { PageHeader } from '../../components/common/PageHeader';
import { LoadingState } from '../../components/common/LoadingState';
import { ContentCard } from '../../components/ui/cards';
import { ProsohmButton } from '../../components/ui/ProsohmButton';
import { useToast } from '../../context/ToastContext';

type Summary = {
  source_records: number;
  valid_records: number;
  invalid_records: number;
  warnings: number;
  new_record_candidates: number;
  existing_record_matches: number;
  duplicate_candidates: number;
  records_requiring_review: number;
};

type RecordRow = {
  row_number: number;
  account_id: string;
  company_name: string;
  classification: string;
  validation_status: string;
  errors: string[];
  warnings: string[];
  proposed_outcome: string;
};

type Gate = {
  decision: string;
  blockers: string[];
  scope: string | null;
  eligible_inserts: number;
  existing_skipped: number;
  rejected: number;
  review: number;
};

type Execution = {
  status: string;
  reconciliation_status: string | null;
  inserted: number;
  skipped: number;
  updated: number;
  review: number;
  rejected: number;
  failed: number;
  rollback_result: string | null;
  import_executed: boolean;
};

type Report = {
  pre_import: boolean;
  live_write: boolean;
  records_truncated?: boolean;
  gate: Gate;
  source: { filename: string; sha256: string; version: string; worksheet: string; worksheets: string[] };
  summary: Summary;
  id_integrity: {
    unique_ids: number;
    duplicate_ids: string[];
    missing_ids: number;
    invalid_ids: string[];
  };
  relationships: {
    valid_parent_references: number;
    invalid_parent_references: number;
    circular_references: string[];
  };
  mapping: Array<{ source_field: string; destination_field: string; mapping_status: string }>;
  records: RecordRow[];
};

type Batch = {
  id: string;
  source_filename: string;
  source_version: string;
  validation_status: string;
  dry_run_status: string;
  import_executed: boolean;
  source_rows: number;
  error_count: number;
  warning_count: number;
};

export default function SalesImportPrepPage() {
  const { showError } = useToast();
  const queryClient = useQueryClient();
  const [file, setFile] = useState<File | null>(null);
  const [report, setReport] = useState<Report | null>(null);
  const [batchId, setBatchId] = useState<string | null>(null);
  const [execution, setExecution] = useState<Execution | null>(null);

  const batches = useQuery({
    queryKey: ['sales-import-batches'],
    queryFn: async () => (await apiClient.get<{ batches: Batch[] }>('/sales/import-prep/batches')).data,
  });

  const dryRun = useMutation({
    mutationFn: async () => {
      if (!file) throw new Error('Choose a workbook.');
      const body = new FormData();
      body.append('workbook', file);
      return (await apiClient.post<{ report: Report; batch: { id: string } }>('/sales/import-prep/dry-run', body)).data;
    },
    onSuccess: (data) => {
      setReport(data.report);
      setBatchId(data.batch?.id ?? null);
      setExecution(null);
      void queryClient.invalidateQueries({ queryKey: ['sales-import-batches'] });
    },
    onError: (error) => showError(getErrorMessage(error) || 'Dry run failed'),
  });

  const authorize = useMutation({
    mutationFn: async () => {
      if (!batchId || !report) throw new Error('Run a dry run first.');
      return (
        await apiClient.post<Execution>(`/sales/import-prep/batches/${batchId}/authorize`, {
          scope: 'new-records-only',
          expected_inserts: report.gate.eligible_inserts,
          statement: 'Authorize new records only. Existing customers stay unchanged.',
        })
      ).data;
    },
    onSuccess: (data) => {
      setExecution(data);
      void queryClient.invalidateQueries({ queryKey: ['sales-import-batches'] });
    },
    onError: (error) => showError(getErrorMessage(error) || 'Authorization failed'),
  });

  const execute = useMutation({
    mutationFn: async () => {
      if (!batchId) throw new Error('Authorize the batch first.');
      return (await apiClient.post<Execution>(`/sales/import-prep/batches/${batchId}/execute`, { confirm: true })).data;
    },
    onSuccess: (data) => {
      setExecution(data);
      void queryClient.invalidateQueries({ queryKey: ['sales-import-batches'] });
    },
    onError: (error) => showError(getErrorMessage(error) || 'Import failed'),
  });

  return (
    <Stack spacing={2}>
      <PageHeader
        title="Sales import"
        subtitle="Dry run first. An authorized import writes only new Account IDs. Existing customers stay unchanged."
      />
      <ContentCard>
        <Typography variant="body2" sx={{ mb: 1 }}>
          Upload the Prosohm Global Sales Database workbook. The account sheet is Company Discovery.
          Account IDs stay in their source form.
        </Typography>
        <input
          type="file"
          accept=".xlsx"
          onChange={(event) => setFile(event.target.files?.[0] ?? null)}
        />
        <ProsohmButton sx={{ ml: 1 }} disabled={!file || dryRun.isPending} onClick={() => dryRun.mutate()}>
          Run dry run
        </ProsohmButton>
      </ContentCard>

      {report ? (
        <ContentCard>
          <Stack direction="row" spacing={1} sx={{ flexWrap: 'wrap', gap: 1, mb: 1 }}>
            <Chip label={`Source ${report.source.version}`} />
            <Chip label={report.source.worksheet} />
            <Chip label={`${report.summary.source_records} source rows`} />
            <Chip label={`${report.summary.valid_records} valid`} />
            <Chip label={`${report.summary.invalid_records} invalid`} color="error" />
            <Chip label={`${report.summary.warnings} warnings`} color="warning" />
            <Chip label={`${report.summary.new_record_candidates} new candidates`} />
            <Chip label={`${report.summary.existing_record_matches} existing`} />
            <Chip label={`${report.summary.duplicate_candidates} duplicate candidates`} />
            <Chip label={report.gate.decision} color={report.gate.decision === 'BLOCKED' ? 'error' : 'warning'} />
            <Chip label={`${report.gate.eligible_inserts} eligible new records`} />
          </Stack>
          {report.gate.blockers.length > 0 ? (
            <Typography variant="body2" color="error">
              {report.gate.blockers.join(' ')}
            </Typography>
          ) : (
            <Typography variant="body2">
              Scope: new records only. {report.gate.review} rows stay in review. {report.gate.rejected} rows are rejected.
              {report.gate.existing_skipped} existing matches are left unchanged. Parent references are not imported.
            </Typography>
          )}
          <Stack direction="row" spacing={1} sx={{ mt: 1 }}>
            <ProsohmButton
              disabled={!batchId || report.gate.decision === 'BLOCKED' || authorize.isPending}
              onClick={() => authorize.mutate()}
            >
              Authorize new records only
            </ProsohmButton>
            <ProsohmButton
              disabled={execution?.status !== 'AUTHORIZED' || execute.isPending}
              onClick={() => execute.mutate()}
            >
              Execute authorized import
            </ProsohmButton>
          </Stack>
          {execution ? (
            <Typography variant="body2" sx={{ mt: 1 }}>
              {execution.status}. Reconciliation {execution.reconciliation_status || 'pending'}. Inserted {execution.inserted}.
              Skipped {execution.skipped}. Updated {execution.updated}. Review {execution.review}. Rejected {execution.rejected}.
              Failed {execution.failed}.
              {execution.rollback_result ? ` ${execution.rollback_result}` : ''}
            </Typography>
          ) : null}
          <Typography variant="body2">
            Unique IDs {report.id_integrity.unique_ids}. Duplicate IDs {report.id_integrity.duplicate_ids.length}.
            Missing IDs {report.id_integrity.missing_ids}. Invalid parent references {report.relationships.invalid_parent_references}.
            Circular references {report.relationships.circular_references.length}.
          </Typography>
          <Typography variant="body2" sx={{ mt: 1 }}>
            File hash {report.source.sha256}. {report.records_truncated ? 'The screen shows the first 100 rows. The saved batch keeps the full report.' : ''}
          </Typography>
          <Table size="small">
            <TableHead>
              <TableRow>
                <TableCell>Account ID</TableCell>
                <TableCell>Company</TableCell>
                <TableCell>Classification</TableCell>
                <TableCell>Findings</TableCell>
              </TableRow>
            </TableHead>
            <TableBody>
              {report.records.slice(0, 100).map((row) => (
                <TableRow key={`${row.row_number}-${row.account_id}`}>
                  <TableCell>{row.account_id}</TableCell>
                  <TableCell>{row.company_name}</TableCell>
                  <TableCell>{row.classification}</TableCell>
                  <TableCell>{[...row.errors, ...row.warnings].join(' ')}</TableCell>
                </TableRow>
              ))}
            </TableBody>
          </Table>
          <Typography variant="subtitle1" sx={{ fontWeight: 700, mt: 2 }}>
            Field mapping
          </Typography>
          {report.mapping.map((field) => (
            <Typography key={field.source_field} variant="body2">
              {field.source_field} → {field.destination_field || 'not stored'} ({field.mapping_status})
            </Typography>
          ))}
        </ContentCard>
      ) : null}

      <ContentCard>
        <Typography variant="subtitle1" sx={{ fontWeight: 700, mb: 1 }}>
          Preparation batches
        </Typography>
        {batches.isLoading ? <LoadingState message="Loading batches…" /> : null}
        {(batches.data?.batches ?? []).length === 0 ? (
          <Typography variant="body2">No dry run has been saved.</Typography>
        ) : (
          batches.data?.batches.map((batch) => (
            <Typography key={batch.id} variant="body2">
              {batch.source_filename} {batch.source_version}: {batch.dry_run_status}, {batch.validation_status}, {batch.source_rows} rows, {batch.error_count} errors. Import executed: {batch.import_executed ? 'yes' : 'no'}.
            </Typography>
          ))
        )}
      </ContentCard>
    </Stack>
  );
}
