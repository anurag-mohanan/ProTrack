import { Box, Stack, Typography } from '@mui/material';
import { useLocation, useNavigate } from 'react-router-dom';
import { useAuth } from '../../context/AuthContext';
import { accessContextFromUser, listSalesWorkspaceViews } from '../../utils/permissions';
import { WorkforceViewSwitch } from '../workforce/WorkforceViewSwitch';

export function SalesWorkspaceHeader() {
  const navigate = useNavigate();
  const { pathname } = useLocation();
  const { user } = useAuth();
  if (pathname !== '/customers' && !pathname.startsWith('/sales/')) return null;
  const views = listSalesWorkspaceViews(accessContextFromUser(user));
  const current = views.find((view) => view.path === pathname)?.id ?? views[0]?.id ?? 'accounts';

  return (
    <Stack
      direction="row"
      spacing={1}
      useFlexGap
      sx={{ alignItems: 'center', justifyContent: 'space-between', flexWrap: 'wrap', mb: 1.5 }}
    >
      <Box sx={{ minWidth: 0 }}>
        <Typography variant="h5" sx={{ fontWeight: 700, letterSpacing: '-0.02em', lineHeight: 1.2 }}>
          Sales
        </Typography>
        <Typography variant="body2" color="text.secondary">
          Existing customers and company relationships. Quotations stay in Zoho.
        </Typography>
      </Box>
      <WorkforceViewSwitch
        ariaLabel="Sales view"
        value={current}
        views={views}
        onChange={(next) => {
          const target = views.find((view) => view.id === next);
          if (target) navigate(target.path);
        }}
      />
    </Stack>
  );
}
