import { Box, Stack, Typography } from '@mui/material';
import { useNavigate } from 'react-router-dom';
import { useAuth } from '../../context/AuthContext';
import {
  accessContextFromUser,
  listWorkforceViews,
  type WorkforceViewId,
} from '../../utils/permissions';
import { WorkforceViewSwitch } from './WorkforceViewSwitch';

export function WorkforceWorkspaceHeader({ view }: { view: WorkforceViewId }) {
  const navigate = useNavigate();
  const { user } = useAuth();
  const views = listWorkforceViews(accessContextFromUser(user));

  return (
    <Stack
      direction="row"
      spacing={1}
      useFlexGap
      sx={{
        alignItems: 'center',
        justifyContent: 'space-between',
        flexWrap: 'wrap',
        mb: 1.5,
        gap: 1,
      }}
    >
      <Box sx={{ minWidth: 0 }}>
        <Typography variant="h5" sx={{ fontWeight: 700, letterSpacing: '-0.02em', lineHeight: 1.2 }}>
          Workforce
        </Typography>
        <Typography variant="body2" color="text.secondary" sx={{ mt: 0.25 }}>
          Workload, assignments, and the project calendar
        </Typography>
      </Box>
      <WorkforceViewSwitch
        value={view}
        views={views}
        onChange={(next) => {
          const target = views.find((item) => item.id === next);
          if (target) navigate(target.path);
        }}
      />
    </Stack>
  );
}
