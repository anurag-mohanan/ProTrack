import { useEffect, useState } from 'react';
import {
  Button,
  Dialog,
  DialogActions,
  DialogContent,
  DialogTitle,
  MenuItem,
  Stack,
  TextField,
  Typography,
} from '@mui/material';
import { getErrorMessage } from '../../api/client';
import { salesProfileApi, type SalesBulkPreview, type SalesLookups, type SalesSavedView, type SalesViewList } from '../../api/salesProfile';

interface SalesQueueToolsProps {
  filters: Record<string, string>;
  sort: string;
  selectedIds: string[];
  selectedCount: number;
  matchingTotal: number;
  allMatching: boolean;
  lookups: SalesLookups | null;
  owners: Array<{ id: string; name: string }>;
  canSave: boolean;
  canShare: boolean;
  canAssign: boolean;
  canQualification: boolean;
  canResearch: boolean;
  canPotential: boolean;
  onApplyView: (filters: Record<string, string>, sort: string) => void;
  onReset: () => void;
  onSelectMatching: () => void;
  onClearSelection: () => void;
  onCompleted: () => void;
  onError: (message: string) => void;
  onSuccess: (message: string) => void;
}

export function SalesQueueTools({
  filters,
  sort,
  selectedIds,
  selectedCount,
  matchingTotal,
  allMatching,
  lookups,
  owners,
  canSave,
  canShare,
  canAssign,
  canQualification,
  canResearch,
  canPotential,
  onApplyView,
  onReset,
  onSelectMatching,
  onClearSelection,
  onCompleted,
  onError,
  onSuccess,
}: SalesQueueToolsProps) {
  const [views, setViews] = useState<SalesViewList | null>(null);
  const [activeView, setActiveView] = useState('');
  const [saveOpen, setSaveOpen] = useState(false);
  const [name, setName] = useState('');
  const [description, setDescription] = useState('');
  const [shared, setShared] = useState(false);
  const [action, setAction] = useState('');
  const [value, setValue] = useState('');
  const [preview, setPreview] = useState<SalesBulkPreview | null>(null);
  const [history, setHistory] = useState<Array<{ id: string; operation: string; target_value: string; affected_count: number; created_at?: string }>>([]);

  const loadViews = () => {
    void salesProfileApi.views().then(setViews).catch(() => setViews(null));
    void salesProfileApi.bulkHistory().then(setHistory).catch(() => setHistory([]));
  };

  useEffect(() => {
    loadViews();
  }, []);

  const currentView = views?.views.find((view) => view.id === activeView);
  const scope = allMatching
    ? { filters, sort }
    : { customer_ids: selectedIds };

  const openPreview = async () => {
    if (!action || !value) {
      onError('Choose an action and a value.');
      return;
    }
    try {
      setPreview(await salesProfileApi.previewBulk({ action, value, ...scope }));
    } catch (error) {
      onError(getErrorMessage(error));
    }
  };

  const apply = async () => {
    try {
      const result = await salesProfileApi.applyBulk({ action, value, ...scope });
      setPreview(null);
      setAction('');
      setValue('');
      onClearSelection();
      onSuccess(`Updated ${result.affected_count} of ${result.selected_count} accounts.`);
      onCompleted();
      loadViews();
    } catch (error) {
      onError(getErrorMessage(error));
    }
  };

  const saveView = async () => {
    try {
      const saved = currentView
        ? await salesProfileApi.updateView(currentView.id, { name, description, filters, sort, shared })
        : await salesProfileApi.createView({ name, description, filters, sort, shared });
      setSaveOpen(false);
      setActiveView(saved.id);
      onSuccess(currentView ? 'View updated.' : 'View saved.');
      loadViews();
    } catch (error) {
      onError(getErrorMessage(error));
    }
  };

  return (
    <Stack spacing={1}>
      <Stack direction="row" spacing={1} useFlexGap sx={{ flexWrap: 'wrap', alignItems: 'center' }}>
        <TextField
          select
          size="small"
          label="Saved view"
          value={activeView}
          onChange={(event) => {
            const next = event.target.value;
            setActiveView(next);
            const preset = views?.presets.find((row) => row.key === next);
            const saved = views?.views.find((row) => row.id === next);
            if (preset) onApplyView(preset.filters, preset.sort);
            if (saved) onApplyView(saved.filters, saved.sort);
          }}
          sx={{ minWidth: 220 }}
        >
          <MenuItem value="">Choose a view</MenuItem>
          {(views?.presets ?? []).map((row) => (
            <MenuItem key={row.key} value={row.key}>{row.name}</MenuItem>
          ))}
          {(views?.views ?? []).map((row) => (
            <MenuItem key={row.id} value={row.id}>{row.visibility === 'shared' ? `${row.name} (shared)` : row.name}</MenuItem>
          ))}
        </TextField>
        <Button size="small" onClick={onReset}>Reset filters</Button>
        {canSave ? <Button size="small" onClick={() => { setName(currentView?.name ?? ''); setDescription(currentView?.description ?? ''); setShared(currentView?.visibility === 'shared'); setSaveOpen(true); }}>Save view</Button> : null}
        {canSave && currentView ? (
          <Button size="small" onClick={() => void salesProfileApi.duplicateView(currentView.id).then(() => { onSuccess('View duplicated.'); loadViews(); }).catch((error) => onError(getErrorMessage(error)))}>Duplicate</Button>
        ) : null}
        {canSave && currentView ? (
          <Button size="small" color="inherit" onClick={() => void salesProfileApi.deleteView(currentView.id).then(() => { setActiveView(''); onSuccess('View deleted.'); loadViews(); }).catch((error) => onError(getErrorMessage(error)))}>Delete</Button>
        ) : null}
      </Stack>
      {selectedCount > 0 ? (
        <Stack direction="row" spacing={1} useFlexGap sx={{ flexWrap: 'wrap', alignItems: 'center' }}>
          <Typography variant="body2">
            {allMatching ? `${matchingTotal} matching accounts selected` : `${selectedCount} selected on loaded pages`}
          </Typography>
          {!allMatching && matchingTotal > selectedCount ? (
            <Button size="small" onClick={onSelectMatching}>Select all {matchingTotal} matching accounts</Button>
          ) : null}
          <Button size="small" onClick={onClearSelection}>Clear selection</Button>
          <TextField select size="small" label="Bulk action" value={action} onChange={(event) => { setAction(event.target.value); setValue(''); }} sx={{ minWidth: 180 }}>
            <MenuItem value="">Choose</MenuItem>
            {canAssign ? <MenuItem value="assign_owner">Assign owner</MenuItem> : null}
            {canQualification ? <MenuItem value="qualification">Qualification</MenuItem> : null}
            {canResearch ? <MenuItem value="research">Research status</MenuItem> : null}
            {canPotential ? <MenuItem value="potential">Potential</MenuItem> : null}
          </TextField>
          {action === 'assign_owner' ? (
            <TextField select size="small" label="Sales owner" value={value} onChange={(event) => setValue(event.target.value)} sx={{ minWidth: 180 }}>
              {owners.map((owner) => <MenuItem key={owner.id} value={owner.id}>{owner.name}</MenuItem>)}
            </TextField>
          ) : null}
          {action === 'qualification' ? (
            <TextField select size="small" label="Qualification" value={value} onChange={(event) => setValue(event.target.value)} sx={{ minWidth: 180 }}>
              <MenuItem value="unreviewed">Not Reviewed</MenuItem>
              {(lookups?.qualification_statuses ?? []).map((row) => <MenuItem key={row.id} value={row.code ?? row.id}>{row.name}</MenuItem>)}
            </TextField>
          ) : null}
          {action === 'research' ? (
            <TextField select size="small" label="Research" value={value} onChange={(event) => setValue(event.target.value)} sx={{ minWidth: 180 }}>
              <MenuItem value="not_started">Not Started</MenuItem>
              {(lookups?.research_statuses ?? []).map((row) => <MenuItem key={row.id} value={row.code ?? row.id}>{row.name}</MenuItem>)}
            </TextField>
          ) : null}
          {action === 'potential' ? (
            <TextField select size="small" label="Potential" value={value} onChange={(event) => setValue(event.target.value)} sx={{ minWidth: 160 }}>
              <MenuItem value="not_assessed">Not Assessed</MenuItem>
              <MenuItem value="high">High</MenuItem>
              <MenuItem value="medium">Medium</MenuItem>
              <MenuItem value="low">Low</MenuItem>
            </TextField>
          ) : null}
          {action ? <Button size="small" variant="contained" onClick={() => void openPreview()}>Review change</Button> : null}
        </Stack>
      ) : null}
      {history.length > 0 ? (
        <Typography variant="caption" color="text.secondary">
          Latest bulk change: {history[0].operation} to {history[0].target_value}, {history[0].affected_count} accounts.
        </Typography>
      ) : null}
      <Dialog open={saveOpen} onClose={() => setSaveOpen(false)}>
        <DialogTitle>{currentView ? 'Update view' : 'Save view'}</DialogTitle>
        <DialogContent>
          <Stack spacing={1} sx={{ mt: 1, minWidth: 320 }}>
            <TextField label="Name" value={name} onChange={(event) => setName(event.target.value)} />
            <TextField label="Description" value={description} onChange={(event) => setDescription(event.target.value)} />
            {canShare ? (
              <TextField select label="Visibility" value={shared ? 'shared' : 'personal'} onChange={(event) => setShared(event.target.value === 'shared')}>
                <MenuItem value="personal">Personal</MenuItem>
                <MenuItem value="shared">Shared with Sales</MenuItem>
              </TextField>
            ) : <Typography variant="body2">This view stays personal.</Typography>}
          </Stack>
        </DialogContent>
        <DialogActions>
          <Button onClick={() => setSaveOpen(false)}>Cancel</Button>
          <Button variant="contained" onClick={() => void saveView()}>Save</Button>
        </DialogActions>
      </Dialog>
      <Dialog open={preview !== null} onClose={() => setPreview(null)}>
        <DialogTitle>Confirm bulk change</DialogTitle>
        <DialogContent>
          {preview ? (
            <Stack spacing={1}>
              <Typography>{preview.count} accounts will be updated to {preview.new_value}.</Typography>
              <Typography variant="body2">Only this field changes. Account IDs, research notes, and other fields stay as they are.</Typography>
              {preview.action === 'assign_owner' ? (
                <Typography variant="body2">
                  Current ownership: {preview.owners.map((row) => `${row.name} ${row.count}`).join(', ') || 'none'}. {preview.replaces_existing} existing assignments will be replaced.
                </Typography>
              ) : null}
            </Stack>
          ) : null}
        </DialogContent>
        <DialogActions>
          <Button onClick={() => setPreview(null)}>Cancel</Button>
          <Button variant="contained" onClick={() => void apply()}>Apply</Button>
        </DialogActions>
      </Dialog>
    </Stack>
  );
}

export type { SalesSavedView };
