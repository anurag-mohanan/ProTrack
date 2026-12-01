import { ToggleButton, ToggleButtonGroup } from '@mui/material';
import type { WorkforceViewId } from '../../utils/permissions';

export function WorkforceViewSwitch({
  value,
  views,
  onChange,
}: {
  value: WorkforceViewId;
  views: Array<{ id: WorkforceViewId; label: string }>;
  onChange: (next: WorkforceViewId) => void;
}) {
  if (views.length < 2) return null;
  return (
    <ToggleButtonGroup
      exclusive
      size="small"
      value={value}
      aria-label="Workforce view"
      onChange={(_event, next: WorkforceViewId | null) => {
        if (next) onChange(next);
      }}
      sx={{
        '& .MuiToggleButton-root': {
          px: 1.1,
          py: 0.2,
          textTransform: 'none',
          fontWeight: 700,
          fontSize: '0.75rem',
          lineHeight: 1.4,
        },
      }}
    >
      {views.map((view) => (
        <ToggleButton key={view.id} value={view.id} aria-label={`${view.label} view`}>
          {view.label}
        </ToggleButton>
      ))}
    </ToggleButtonGroup>
  );
}
