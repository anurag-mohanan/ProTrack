import { useEffect, useState } from 'react';
import { Stack, Typography } from '@mui/material';
import { getErrorMessage } from '../../api/client';
import { salesProfileApi, type SalesActivity, type SalesNote } from '../../api/salesProfile';
import { FormField, FormSection, FormSelect } from '../ui/design-system';
import { ProsohmButton } from '../ui/ProsohmButton';

const activityTypes = [
  { value: 'research', label: 'Research' },
  { value: 'email', label: 'Email' },
  { value: 'phone_call', label: 'Phone Call' },
  { value: 'linkedin', label: 'LinkedIn' },
  { value: 'meeting', label: 'Meeting' },
  { value: 'follow_up', label: 'Follow-up' },
  { value: 'other', label: 'Other' },
];

interface SalesAccountWorkProps {
  customerId: string;
  canAddNote: boolean;
  canCreateActivity: boolean;
  canUpdateActivity: boolean;
}

export function SalesAccountWork({
  customerId,
  canAddNote,
  canCreateActivity,
  canUpdateActivity,
}: SalesAccountWorkProps) {
  const [notes, setNotes] = useState<SalesNote[]>([]);
  const [activities, setActivities] = useState<SalesActivity[]>([]);
  const [note, setNote] = useState('');
  const [activityType, setActivityType] = useState('research');
  const [activityOn, setActivityOn] = useState(new Date().toISOString().slice(0, 10));
  const [summary, setSummary] = useState('');
  const [followUp, setFollowUp] = useState('');
  const [error, setError] = useState('');
  const today = new Date().toISOString().slice(0, 10);

  const load = async () => {
    const [noteRows, activityRows] = await Promise.all([
      salesProfileApi.notes(customerId),
      salesProfileApi.activities(customerId),
    ]);
    setNotes(noteRows);
    setActivities(activityRows);
  };

  useEffect(() => {
    void load().catch((err) => setError(getErrorMessage(err)));
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [customerId]);

  const addNote = async () => {
    if (!note.trim()) return;
    setError('');
    try {
      await salesProfileApi.addNote(customerId, note.trim());
      setNote('');
      await load();
    } catch (err) {
      setError(getErrorMessage(err));
    }
  };

  const addActivity = async () => {
    setError('');
    try {
      await salesProfileApi.addActivity(customerId, {
        activity_type: activityType,
        activity_on: activityOn,
        summary,
        follow_up_on: followUp || null,
      });
      setSummary('');
      setFollowUp('');
      await load();
    } catch (err) {
      setError(getErrorMessage(err));
    }
  };

  const complete = async (activityId: string) => {
    setError('');
    try {
      await salesProfileApi.updateActivity(activityId, { completed: true });
      await load();
    } catch (err) {
      setError(getErrorMessage(err));
    }
  };

  const openFollowUps = activities.filter((row) => row.follow_up_on && !row.completed_at);
  const overdue = openFollowUps.filter((row) => (row.follow_up_on ?? '') < today);
  const upcoming = openFollowUps.filter((row) => (row.follow_up_on ?? '') >= today);

  return (
    <>
      <FormSection title="Notes">
        {notes.length === 0 ? <Typography variant="body2">No dated notes yet.</Typography> : null}
        {notes.map((row) => (
          <Stack key={row.id} spacing={0.25}>
            <Typography variant="caption" color="text.secondary">
              {row.author_name} · {row.created_at ? new Date(row.created_at).toLocaleString() : ''}
            </Typography>
            <Typography variant="body2">{row.body}</Typography>
          </Stack>
        ))}
        {canAddNote ? (
          <Stack spacing={1}>
            <FormField label="Add a note" value={note} onChange={(event) => setNote(event.target.value)} multiline minRows={2} />
            <ProsohmButton buttonVariant="outlined" size="small" onClick={() => void addNote()} sx={{ alignSelf: 'flex-start' }}>
              Save note
            </ProsohmButton>
          </Stack>
        ) : null}
      </FormSection>
      <FormSection title="Follow-ups">
        {openFollowUps.length === 0 ? <Typography variant="body2">No open follow-ups.</Typography> : null}
        {overdue.map((row) => (
          <Typography key={row.id} variant="body2" color="error">
            Overdue {row.follow_up_on}: {row.summary || row.activity_type_label}
          </Typography>
        ))}
        {upcoming.map((row) => (
          <Typography key={row.id} variant="body2">
            {row.follow_up_on}: {row.summary || row.activity_type_label}
          </Typography>
        ))}
      </FormSection>
      <FormSection title="Activity">
        {activities.map((row) => (
          <Stack key={row.id} direction="row" spacing={1} sx={{ alignItems: 'center' }}>
            <Typography variant="body2" sx={{ flex: 1 }}>
              {row.activity_on} · {row.activity_type_label}
              {row.owner_name ? ` · ${row.owner_name}` : ''} · {row.summary || 'No summary'}
              {row.outcome ? ` · ${row.outcome}` : ''}
              {row.completed_at ? ' · Completed' : ''}
            </Typography>
            {canUpdateActivity && !row.completed_at ? (
              <ProsohmButton buttonVariant="outlined" size="small" onClick={() => void complete(row.id)}>
                Complete
              </ProsohmButton>
            ) : null}
          </Stack>
        ))}
        {canCreateActivity ? (
          <Stack spacing={1}>
            <FormSelect label="Activity type" value={activityType} onChange={(event) => setActivityType(String(event.target.value))} options={activityTypes} />
            <FormField label="Activity date" type="date" value={activityOn} onChange={(event) => setActivityOn(event.target.value)} />
            <FormField label="Summary" value={summary} onChange={(event) => setSummary(event.target.value)} multiline minRows={2} />
            <FormField label="Follow-up date" type="date" value={followUp} onChange={(event) => setFollowUp(event.target.value)} />
            <ProsohmButton buttonVariant="outlined" size="small" onClick={() => void addActivity()} sx={{ alignSelf: 'flex-start' }}>
              Record activity
            </ProsohmButton>
          </Stack>
        ) : null}
        {error ? (
          <Typography variant="body2" color="error">
            {error}
          </Typography>
        ) : null}
      </FormSection>
    </>
  );
}
