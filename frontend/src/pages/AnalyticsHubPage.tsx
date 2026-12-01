import { useMemo, useState } from 'react';
import {
  Box,
  InputAdornment,
  Stack,
  TextField,
  Typography,
} from '@mui/material';
import { useQuery } from '@tanstack/react-query';
import { Link as RouterLink } from 'react-router-dom';
import SearchRoundedIcon from '@mui/icons-material/SearchRounded';
import { WorkforceViewSwitch } from '../components/workforce/WorkforceViewSwitch';
import { apiClient } from '../api/client';
import { PageContainer } from '../components/common/PageContainer';
import { LoadingState } from '../components/common/LoadingState';
import { ErrorState } from '../components/common/ErrorState';

type CatalogItem = {
  title: string;
  path: string;
};

type CatalogCategory = {
  category: string;
  module?: string;
  items: CatalogItem[];
};

type HubRow = {
  key: string;
  title: string;
  description: string;
  path: string | null;
};

/** Existing engineering report tabs. Labels match ReportsPage. */
const ENGINEERING_ROWS: HubRow[] = [
  {
    key: 'engineering-performance',
    title: 'Engineering Performance',
    description: 'Delivery and hours performance for the selected period.',
    path: '/reports?tab=engineering-performance',
  },
  {
    key: 'quote-to-delivery',
    title: 'Quote-to-Delivery',
    description: 'Quoted work through delivery.',
    path: '/reports?tab=quote-to-delivery',
  },
  {
    key: 'control-tower',
    title: 'Control Tower',
    description: 'Operational exceptions and follow-up.',
    path: '/reports?tab=control-tower',
  },
  {
    key: 'forecasts',
    title: 'Forecasts',
    description: 'Existing engineering forecast views.',
    path: '/reports?tab=forecasts',
  },
  {
    key: 'timesheet-reports',
    title: 'Timesheet Reports',
    description: 'Designer and team timesheet hours.',
    path: '/reports?tab=timesheet-reports',
  },
  {
    key: 'engineering-suite',
    title: 'Operational Overview',
    description: 'Engineering suite and data-quality summary.',
    path: '/reports?tab=engineering-suite',
  },
  {
    key: 'project-hours',
    title: 'Project Hours',
    description: 'Project classification and hours.',
    path: '/reports?tab=project-hours',
  },
  {
    key: 'team-reports',
    title: 'Team Reports',
    description: 'Team utilization and hours.',
    path: '/reports?tab=team-reports',
  },
  {
    key: 'customer-timesheet-pack',
    title: 'Customer Timesheet Pack',
    description: 'Customer-facing timesheet pack.',
    path: '/reports?tab=customer-timesheet-pack',
  },
];

const ROW_COPY: Record<string, string> = {
  'Profit & Loss': 'Company and team P&L with period comparison.',
  'Project Profitability': 'Margin and cost recovery by project and customer.',
  'Budget vs Actual': 'Spend against approved budgets.',
  'Revenue Trend': 'Quoted, invoiced, and collected revenue over time.',
  'AI Insights': 'Heuristic narrative insights from the Finance workspace.',
  'Team Productivity': 'Team hours and utilization on the HR dashboard.',
  'Timesheet Completion': 'Missing and late timesheet entries.',
  'Leave (future)': 'Planned after HRIS integration. Not available yet.',
  'Attendance (future)': 'Planned after HRIS integration. Not available yet.',
};

function isFuture(title: string): boolean {
  const lower = title.toLowerCase();
  return lower.includes('future') || lower.includes('placeholder');
}

function catalogRows(category: CatalogCategory): HubRow[] {
  if (category.category === 'Engineering Reports') return ENGINEERING_ROWS;
  return category.items.map((item) => ({
    key: `${category.category}-${item.title}`,
    title: item.title.replace(/\s*\((future|placeholders?)\)$/i, ''),
    description: ROW_COPY[item.title] ?? 'Open this report in its current workspace.',
    path: isFuture(item.title) ? null : item.path,
  }));
}

function ReportRow({ row }: { row: HubRow }) {
  const body = (
    <>
      <Typography variant="body2" sx={{ fontWeight: 700, lineHeight: 1.3 }}>
        {row.title}
      </Typography>
      <Typography variant="caption" color="text.secondary" sx={{ display: 'block', lineHeight: 1.35 }}>
        {row.description}
      </Typography>
    </>
  );
  const sx = {
    display: 'block',
    px: 1.25,
    py: 0.85,
    textDecoration: 'none',
    color: 'inherit',
    borderTop: '1px solid',
    borderColor: 'divider',
    '&:hover': row.path ? { bgcolor: 'action.hover' } : undefined,
  };
  if (!row.path) {
    return (
      <Box sx={{ ...sx, opacity: 0.65 }}>
        {body}
        <Typography variant="caption" color="text.secondary">
          Not available yet
        </Typography>
      </Box>
    );
  }
  return (
    <Box component={RouterLink} to={row.path} sx={sx}>
      {body}
    </Box>
  );
}

export function AnalyticsHubPage() {
  const [search, setSearch] = useState('');
  const [category, setCategory] = useState('all');
  const query = useQuery({
    queryKey: ['analytics-catalog'],
    queryFn: async () =>
      (await apiClient.get<{ categories: CatalogCategory[] }>('/analytics/catalog')).data,
  });

  const categories = query.data?.categories ?? [];

  const sections = useMemo(() => {
    const q = search.trim().toLowerCase();
    return categories
      .filter((item) => category === 'all' || item.category === category)
      .map((item) => ({
        category: item.category,
        rows: catalogRows(item).filter((row) => {
          if (!q) return true;
          return (
            row.title.toLowerCase().includes(q) ||
            row.description.toLowerCase().includes(q) ||
            item.category.toLowerCase().includes(q)
          );
        }),
      }))
      .filter((item) => item.rows.length > 0);
  }, [categories, category, search]);

  if (query.isLoading) return <LoadingState message="Loading analytics catalog…" />;
  if (query.isError) {
    return (
      <ErrorState
        error={query.error}
        title="Could not load the reports catalog"
        onRetry={() => void query.refetch()}
      />
    );
  }

  return (
    <PageContainer>
      <Stack
        direction={{ xs: 'column', sm: 'row' }}
        spacing={1}
        useFlexGap
        sx={{ alignItems: { sm: 'center' }, justifyContent: 'space-between', mb: 1.5, flexWrap: 'wrap' }}
      >
        <Box sx={{ minWidth: 0 }}>
          <Typography variant="h5" sx={{ fontWeight: 700, letterSpacing: '-0.02em', lineHeight: 1.2 }}>
            Analytics
          </Typography>
          <Typography variant="body2" color="text.secondary">
            Existing reports, grouped by the access you already have.
          </Typography>
        </Box>
        <TextField
          size="small"
          placeholder="Search reports…"
          value={search}
          onChange={(event) => setSearch(event.target.value)}
          sx={{ width: { xs: '100%', sm: 240 } }}
          slotProps={{
            input: {
              startAdornment: (
                <InputAdornment position="start">
                  <SearchRoundedIcon fontSize="small" color="action" />
                </InputAdornment>
              ),
            },
          }}
        />
      </Stack>

      {categories.length > 1 ? (
        <Box sx={{ mb: 1.5 }}>
          <WorkforceViewSwitch
            ariaLabel="Report category"
            value={category}
            views={[
              { id: 'all', label: 'All' },
              ...categories.map((item) => ({
                id: item.category,
                label: item.category.replace(' Reports', ''),
              })),
            ]}
            onChange={setCategory}
          />
        </Box>
      ) : null}

      <Stack spacing={1.5}>
        {sections.map((section) => (
          <Box
            key={section.category}
            sx={{
              border: '1px solid',
              borderColor: 'divider',
              borderRadius: 1,
              overflow: 'hidden',
              bgcolor: 'background.paper',
            }}
          >
            <Typography variant="subtitle2" sx={{ px: 1.25, py: 0.75, fontWeight: 700 }}>
              {section.category}
            </Typography>
            {section.rows.map((row) => (
              <ReportRow key={row.key} row={row} />
            ))}
          </Box>
        ))}
        {!sections.length ? (
          <Typography variant="body2" color="text.secondary">
            {search.trim() ? 'No reports match that search.' : 'No reports are available for this role.'}
          </Typography>
        ) : null}
      </Stack>
    </PageContainer>
  );
}

export default AnalyticsHubPage;
