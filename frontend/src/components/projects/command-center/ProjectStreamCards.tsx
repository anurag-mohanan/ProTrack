import { Box, ButtonBase, Typography } from '@mui/material';
import { designTokens } from '../../../theme/designTokens';

export interface ProjectStreamCardOption {
  id: string;
  label: string;
  activeCount: number;
  pastCount: number;
}

interface ProjectStreamCardsProps {
  options: ProjectStreamCardOption[];
  /** Empty selection = all streams. */
  selectedIds: string[];
  onChange: (nextIds: string[]) => void;
}

const ACCENTS = [
  designTokens.semantic.primary,
  '#0d9488',
  '#7c3aed',
  '#c2410c',
  '#0369a1',
] as const;

function accentFor(label: string): string {
  let hash = 0;
  for (let i = 0; i < label.length; i += 1) {
    hash = (hash + label.charCodeAt(i) * (i + 1)) % ACCENTS.length;
  }
  return ACCENTS[hash] ?? ACCENTS[0];
}

export function ProjectStreamCards({
  options,
  selectedIds,
  onChange,
}: ProjectStreamCardsProps) {
  if (!options.length) return null;

  const allSelected = selectedIds.length === 0;
  const selectedSet = new Set(selectedIds);

  const selectAll = () => onChange([]);

  const toggleStream = (streamId: string) => {
    if (allSelected) {
      onChange([streamId]);
      return;
    }
    if (selectedSet.has(streamId)) {
      const next = selectedIds.filter((id) => id !== streamId);
      onChange(next.length === 0 || next.length === options.length ? [] : next);
      return;
    }
    const next = [...selectedIds, streamId];
    onChange(next.length >= options.length ? [] : next);
  };

  return (
    <Box sx={{ display: 'flex', flexWrap: 'wrap', gap: 0.5, mb: 0.75, alignItems: 'center' }}>
      <Typography
        variant="caption"
        sx={{ fontWeight: 700, color: 'text.secondary', letterSpacing: '0.04em', textTransform: 'uppercase', mr: 0.5 }}
      >
        Streams
      </Typography>
      <ButtonBase
        aria-pressed={allSelected}
        onClick={selectAll}
        sx={{
          px: 1,
          py: 0.25,
          borderRadius: `${designTokens.radius.pill}px`,
          border: '1px solid',
          borderColor: allSelected ? designTokens.semantic.primary : 'divider',
          bgcolor: allSelected ? designTokens.semantic.primarySoft : designTokens.semantic.card,
          fontSize: '0.75rem',
          fontWeight: 700,
        }}
      >
        All streams
        {' · '}
        {options.reduce((sum, option) => sum + option.activeCount, 0)}
      </ButtonBase>
      {options.map((option) => {
        const selected = !allSelected && selectedSet.has(option.id);
        const accent = accentFor(option.label);
        return (
          <ButtonBase
            key={option.id}
            aria-pressed={selected}
            onClick={() => toggleStream(option.id)}
            sx={{
              px: 1,
              py: 0.25,
              borderRadius: `${designTokens.radius.pill}px`,
              border: '1px solid',
              borderColor: selected ? accent : 'divider',
              bgcolor: selected ? `${accent}14` : designTokens.semantic.card,
              fontSize: '0.75rem',
              fontWeight: 700,
              color: selected ? accent : 'text.primary',
            }}
          >
            {option.label}
            {' · '}
            {option.activeCount}
          </ButtonBase>
        );
      })}
    </Box>
  );
}

