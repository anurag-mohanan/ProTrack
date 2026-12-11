import { useQuery } from '@tanstack/react-query';
import { Stack, Typography } from '@mui/material';
import { Link as RouterLink } from 'react-router-dom';
import { salesOpportunityApi } from '../../api/salesOpportunities';

export function OpportunityAccountSummary({ customerId }: { customerId: string }) {
  const summary = useQuery({
    queryKey: ['opportunity-account', customerId],
    queryFn: () => salesOpportunityApi.account(customerId) as Promise<{
      open: { id: string; name: string; currency_code: string; estimated_value: string }[];
      on_hold: { id: string; name: string }[];
      awarded: { id: string; name: string }[];
      lost: { id: string; name: string }[];
      open_pipeline: { currency: string; amount: string | null }[];
      weighted_pipeline: { currency: string; amount: string | null }[];
      latest_activity_on: string | null;
      next_follow_up_on: string | null;
    }>,
  });
  const data = summary.data;
  if (!data) return null;
  const money = (rows: { currency: string; amount: string | null }[]) =>
    rows.length ? rows.map((row) => `${row.currency} ${row.amount ?? 'unavailable'}`).join(', ') : '—';
  return (
    <Stack spacing={0.5} sx={{ mb: 2 }}>
      <Typography variant="subtitle2">Opportunities</Typography>
      <Typography variant="body2">Open {data.open.length} · On hold {data.on_hold.length} · Awarded {data.awarded.length} · Lost {data.lost.length}</Typography>
      <Typography variant="body2">Open pipeline {money(data.open_pipeline)} · Weighted {money(data.weighted_pipeline)}</Typography>
      <Typography variant="body2">Latest activity {data.latest_activity_on || '—'} · Next follow-up {data.next_follow_up_on || '—'}</Typography>
      <Typography variant="body2" component={RouterLink} to="/sales/customers">Open customers</Typography>
    </Stack>
  );
}
