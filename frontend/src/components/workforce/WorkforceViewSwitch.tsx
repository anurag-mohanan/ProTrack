import { ToggleButton, ToggleButtonGroup } from '@mui/material';

export function WorkforceViewSwitch<T extends string>({
  value,
  views,
  onChange,
  ariaLabel = 'Workforce view',
  tone = 'light',
}: {
  value: T;
  views: Array<{ id: T; label: string }>;
  onChange: (next: T) => void;
  ariaLabel?: string;
  tone?: 'light' | 'dark';
}) {
  if (views.length < 2) return null;
  const dark = tone === 'dark';
  return (
    <ToggleButtonGroup
      exclusive
      size="small"
      value={value}
      aria-label={ariaLabel}
      onChange={(_event, next: T | null) => {
        if (next) onChange(next);
      }}
      sx={{
        flexWrap: 'wrap',
        '& .MuiToggleButton-root': {
          px: 1.1,
          py: 0.2,
          textTransform: 'none',
          fontWeight: 700,
          fontSize: '0.75rem',
          lineHeight: 1.4,
          color: dark ? '#e2e8f0' : undefined,
          borderColor: dark ? 'rgba(148, 163, 184, 0.45)' : undefined,
          '&.Mui-selected': dark
            ? { color: '#f8fafc', bgcolor: 'rgba(37, 99, 235, 0.35)' }
            : undefined,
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
