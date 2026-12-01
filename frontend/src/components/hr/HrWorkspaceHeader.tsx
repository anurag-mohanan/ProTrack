import { Box, Stack, Typography } from '@mui/material';
import { useLocation, useNavigate } from 'react-router-dom';
import { WorkforceViewSwitch } from '../workforce/WorkforceViewSwitch';

const HR_VIEWS = [
  { id: 'dashboard', label: 'Dashboard', path: '/hr' },
  { id: 'onboarding', label: 'Onboarding', path: '/hr/onboarding' },
  { id: 'training', label: 'Training', path: '/hr/training' },
  { id: 'exit', label: 'Exit', path: '/hr/exit-process' },
  { id: 'past', label: 'Past employees', path: '/hr/past-employees' },
  { id: 'audit', label: 'Process audit', path: '/hr/process-audit' },
] as const;

export function HrWorkspaceHeader() {
  const navigate = useNavigate();
  const { pathname } = useLocation();
  const current = HR_VIEWS.find((view) => view.path === pathname)?.id ?? 'dashboard';

  return (
    <Stack
      direction="row"
      spacing={1}
      useFlexGap
      sx={{ alignItems: 'center', justifyContent: 'space-between', flexWrap: 'wrap', mb: 1.5 }}
    >
      <Box sx={{ minWidth: 0 }}>
        <Typography variant="h5" sx={{ fontWeight: 700, letterSpacing: '-0.02em', lineHeight: 1.2 }}>
          HR
        </Typography>
        <Typography variant="body2" color="text.secondary">
          Employees, onboarding, training, and exit.
        </Typography>
      </Box>
      <WorkforceViewSwitch
        ariaLabel="HR view"
        value={current}
        views={HR_VIEWS.map((view) => ({ id: view.id, label: view.label }))}
        onChange={(next) => {
          const target = HR_VIEWS.find((view) => view.id === next);
          if (target) navigate(target.path);
        }}
      />
    </Stack>
  );
}
