import { useState } from 'react';
import { useMutation, useQuery, useQueryClient } from '@tanstack/react-query';
import {
  Chip,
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
import { apiClient, getErrorMessage } from '../../api/client';
import { PageHeader } from '../../components/common/PageHeader';
import { LoadingState } from '../../components/common/LoadingState';
import { ContentCard } from '../../components/ui/cards';
import { ProsohmButton } from '../../components/ui/ProsohmButton';
import { useToast } from '../../context/ToastContext';
import { useAuth } from '../../context/AuthContext';

type Reviewer = { id: string; name: string; role: string } | null;

type ReviewItem = {
  prerequisite_id: string;
  requirement: string;
  evidence_ref: string;
  factual_status: string;
  evidence_complete: boolean;
  critical: boolean;
  review_result: string;
  review_comment: string | null;
};

type DecisionRow = {
  id: string;
  decision: string;
  rationale: string;
  stale: boolean;
  created_at: string;
};

type Collection = {
  requirements_total: number;
  submitted: number;
  verified: number;
  pending_review: number;
  rejected: number;
  overdue: number;
  blocked: number;
  unassigned: number;
  approvals_total: number;
  approvals_pending: number;
  approvals_approved: number;
  approvals_rejected: number;
  approvals_deferred: number;
  approvals_unassigned: number;
  collection_status: string;
  critical_open: string[];
};

type EvidenceRow = {
  evidence_code: string;
  category: string;
  requirement: string;
  prerequisite_id: string;
  status: string;
  assignment_status: string;
  owner_role: string | null;
  due_at: string | null;
  latest_version: number;
  verification_status: string;
};

type ApprovalRow = {
  approval_code: string;
  category: string;
  requirement: string;
  status: string;
  approver_role: string | null;
  decision: string | null;
};

type EvidencePackage = {
  collection: Collection;
  requirements: EvidenceRow[];
  approvals: ApprovalRow[];
  cutover_execution: string;
};

type ReviewPackage = {
  version_label: string;
  revision: number;
  package_ref: string;
  status: string;
  reviewer: Reviewer;
  critical_total: number;
  critical_verified: number;
  reviewed_count: number;
  item_count: number;
  go_allowed: boolean;
  blockers: string[];
  cutover_execution: string;
  items: ReviewItem[];
  decisions: DecisionRow[];
  history: DecisionRow[];
};

export default function CutoverReviewPage() {
  const { user } = useAuth();
  const { showSuccess, showError } = useToast();
  const queryClient = useQueryClient();
  const [rationale, setRationale] = useState('');
  const [comment, setComment] = useState('');

  const reviewQuery = useQuery({
    queryKey: ['cutover-review'],
    queryFn: async () => (await apiClient.get<ReviewPackage>('/cutover-review')).data,
  });
  const evidenceQuery = useQuery({
    queryKey: ['cutover-evidence'],
    queryFn: async () => (await apiClient.get<EvidencePackage>('/cutover-review/evidence')).data,
  });

  const refresh = () => {
    void queryClient.invalidateQueries({ queryKey: ['cutover-review'] });
  };

  const act = useMutation({
    mutationFn: async (run: () => Promise<unknown>) => run(),
    onSuccess: () => {
      showSuccess('Review updated');
      refresh();
      void queryClient.invalidateQueries({ queryKey: ['cutover-evidence'] });
    },
    onError: (error) => showError(getErrorMessage(error) || 'Review update failed'),
  });

  if (reviewQuery.isLoading) {
    return <LoadingState message="Loading cutover review…" />;
  }
  if (reviewQuery.isError || !reviewQuery.data) {
    return <Typography>This review is available to administrators only.</Typography>;
  }

  const review = reviewQuery.data;
  const percent = review.item_count
    ? Math.round((review.reviewed_count / review.item_count) * 100)
    : 0;

  return (
    <Stack spacing={2}>
      <PageHeader
        title="Cutover review"
        subtitle="Human review of the Phase 12 package. This page does not execute a cutover."
      />
      <ContentCard>
        <Stack direction="row" spacing={1} sx={{ flexWrap: 'wrap', gap: 1 }}>
          <Chip label={`Package ${review.version_label} revision ${review.revision}`} />
          <Chip label={review.status.replace(/_/g, ' ')} color="warning" />
          <Chip label={`Review ${percent}%`} />
          <Chip label={`Critical verified ${review.critical_verified}/${review.critical_total}`} />
          <Chip label={review.go_allowed ? 'GO available' : 'GO blocked'} color="error" />
          <Chip label="Cutover execution is not available" />
        </Stack>
        <Typography variant="body2" sx={{ mt: 1 }}>
          Evidence: {review.package_ref}. Reviewer:{' '}
          {review.reviewer ? `${review.reviewer.name} (${review.reviewer.role})` : 'not assigned'}.
          Outstanding critical items: {review.blockers.length}.
        </Typography>
        {review.status === 'NOT_ASSIGNED' || review.status === 'ASSIGNED' ? (
          <ProsohmButton
            sx={{ mt: 1 }}
            disabled={!user || act.isPending}
            onClick={() =>
              act.mutate(() =>
                apiClient.post('/cutover-review/assign', { user_id: user?.id }),
              )
            }
          >
            Assign me as reviewer
          </ProsohmButton>
        ) : null}
        {review.status === 'ASSIGNED' ? (
          <ProsohmButton
            sx={{ mt: 1, ml: 1 }}
            disabled={act.isPending}
            onClick={() =>
              act.mutate(() => apiClient.post('/cutover-review/status', { status: 'IN_REVIEW' }))
            }
          >
            Start review
          </ProsohmButton>
        ) : null}
      </ContentCard>

      <ContentCard>
        <Typography variant="subtitle1" sx={{ fontWeight: 700, mb: 1 }}>
          Prerequisites
        </Typography>
        <Table size="small">
          <TableHead>
            <TableRow>
              <TableCell>ID</TableCell>
              <TableCell>Requirement</TableCell>
              <TableCell>Phase 12 status</TableCell>
              <TableCell>Review</TableCell>
              <TableCell />
            </TableRow>
          </TableHead>
          <TableBody>
            {review.items.map((item) => (
              <TableRow key={item.prerequisite_id}>
                <TableCell>{item.prerequisite_id}</TableCell>
                <TableCell>{item.requirement}</TableCell>
                <TableCell>{item.factual_status}</TableCell>
                <TableCell>{item.review_result.replace(/_/g, ' ')}</TableCell>
                <TableCell>
                  {review.status === 'IN_REVIEW' ? (
                    <TextField
                      select
                      size="small"
                      value=""
                      onChange={(event) =>
                        act.mutate(() =>
                          apiClient.post(`/cutover-review/items/${item.prerequisite_id}`, {
                            result: event.target.value,
                            comment: comment || null,
                          }),
                        )
                      }
                    >
                      <MenuItem value="INSUFFICIENT">Insufficient</MenuItem>
                      <MenuItem value="REJECTED">Rejected</MenuItem>
                      <MenuItem value="NOT_APPLICABLE">Not applicable</MenuItem>
                    </TextField>
                  ) : null}
                </TableCell>
              </TableRow>
            ))}
          </TableBody>
        </Table>
        <TextField
          sx={{ mt: 1 }}
          fullWidth
          size="small"
          label="Review comment"
          value={comment}
          onChange={(event) => setComment(event.target.value)}
        />
      </ContentCard>

      <ContentCard>
        <Typography variant="subtitle1" sx={{ fontWeight: 700, mb: 1 }}>
          Decision
        </Typography>
        <Typography variant="body2" sx={{ mb: 1 }}>
          GO stays unavailable because the Phase 12 critical prerequisites are not verified.
          A recorded decision is not cutover authorization.
        </Typography>
        <TextField
          fullWidth
          size="small"
          label="Rationale"
          value={rationale}
          onChange={(event) => setRationale(event.target.value)}
        />
        <Stack direction="row" spacing={1} sx={{ mt: 1 }}>
          {['NO-GO', 'DEFERRED', 'REJECTED'].map((decision) => (
            <ProsohmButton
              key={decision}
              disabled={act.isPending || review.status === 'NOT_ASSIGNED' || review.status === 'DECISION_RECORDED'}
              onClick={() =>
                act.mutate(() =>
                  apiClient.post('/cutover-review/decision', { decision, rationale }),
                )
              }
            >
              Record {decision}
            </ProsohmButton>
          ))}
          <ProsohmButton disabled>Record GO</ProsohmButton>
        </Stack>
      </ContentCard>

      {evidenceQuery.data ? (
        <ContentCard>
          <Typography variant="subtitle1" sx={{ fontWeight: 700, mb: 1 }}>
            Operational evidence
          </Typography>
          <Stack direction="row" spacing={1} sx={{ flexWrap: 'wrap', gap: 1, mb: 1 }}>
            <Chip label={evidenceQuery.data.collection.collection_status.replace(/_/g, ' ')} color="warning" />
            <Chip label={`${evidenceQuery.data.collection.requirements_total} requirements`} />
            <Chip label={`${evidenceQuery.data.collection.submitted} submitted`} />
            <Chip label={`${evidenceQuery.data.collection.verified} verified`} />
            <Chip label={`${evidenceQuery.data.collection.pending_review} pending review`} />
            <Chip label={`${evidenceQuery.data.collection.rejected} rejected`} />
            <Chip label={`${evidenceQuery.data.collection.overdue} overdue`} />
            <Chip label={`${evidenceQuery.data.collection.blocked} blocked`} />
            <Chip label={`${evidenceQuery.data.collection.unassigned} unassigned`} />
            <Chip label={`${evidenceQuery.data.collection.critical_open.length} critical open`} />
          </Stack>
          <Typography variant="body2" sx={{ mb: 1 }}>
            Ready for human review is an evidence status. It does not approve a cutover.
            Cutover execution is {evidenceQuery.data.cutover_execution.replace(/_/g, ' ')}.
          </Typography>
          <Table size="small">
            <TableHead>
              <TableRow>
                <TableCell>Evidence</TableCell>
                <TableCell>Category</TableCell>
                <TableCell>Prerequisite</TableCell>
                <TableCell>Owner</TableCell>
                <TableCell>Status</TableCell>
                <TableCell>Version</TableCell>
              </TableRow>
            </TableHead>
            <TableBody>
              {evidenceQuery.data.requirements.map((item) => (
                <TableRow key={item.evidence_code}>
                  <TableCell>{item.evidence_code}</TableCell>
                  <TableCell>{item.category.replace(/_/g, ' ')}</TableCell>
                  <TableCell>{item.prerequisite_id}</TableCell>
                  <TableCell>{item.assignment_status === 'UNASSIGNED' ? 'UNASSIGNED' : item.owner_role}</TableCell>
                  <TableCell>{item.status.replace(/_/g, ' ')}</TableCell>
                  <TableCell>{item.latest_version}</TableCell>
                </TableRow>
              ))}
            </TableBody>
          </Table>
          <Typography variant="subtitle1" sx={{ fontWeight: 700, mt: 2, mb: 1 }}>
            Named approvals
          </Typography>
          <Stack direction="row" spacing={1} sx={{ flexWrap: 'wrap', gap: 1, mb: 1 }}>
            <Chip label={`${evidenceQuery.data.collection.approvals_total} required`} />
            <Chip label={`${evidenceQuery.data.collection.approvals_unassigned} unassigned`} />
            <Chip label={`${evidenceQuery.data.collection.approvals_pending} pending`} />
            <Chip label={`${evidenceQuery.data.collection.approvals_approved} approved`} />
            <Chip label={`${evidenceQuery.data.collection.approvals_rejected} rejected`} />
            <Chip label={`${evidenceQuery.data.collection.approvals_deferred} deferred`} />
          </Stack>
          <Table size="small">
            <TableHead>
              <TableRow>
                <TableCell>Approval</TableCell>
                <TableCell>Category</TableCell>
                <TableCell>Approver</TableCell>
                <TableCell>Status</TableCell>
              </TableRow>
            </TableHead>
            <TableBody>
              {evidenceQuery.data.approvals.map((item) => (
                <TableRow key={item.approval_code}>
                  <TableCell>{item.approval_code}</TableCell>
                  <TableCell>{item.category.replace(/_/g, ' ')}</TableCell>
                  <TableCell>{item.approver_role ?? 'UNASSIGNED'}</TableCell>
                  <TableCell>{item.status.replace(/_/g, ' ')}</TableCell>
                </TableRow>
              ))}
            </TableBody>
          </Table>
        </ContentCard>
      ) : null}

      <ContentCard>
        <Typography variant="subtitle1" sx={{ fontWeight: 700, mb: 1 }}>
          Decision history
        </Typography>
        {review.history.length === 0 ? (
          <Typography variant="body2">No decision has been recorded.</Typography>
        ) : (
          review.history.map((row) => (
            <Typography key={row.id} variant="body2">
              {row.decision}
              {row.stale ? ' (stale)' : ''}: {row.rationale}
            </Typography>
          ))
        )}
      </ContentCard>
    </Stack>
  );
}
