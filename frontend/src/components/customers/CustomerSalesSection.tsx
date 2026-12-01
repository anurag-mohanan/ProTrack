import { useEffect, useMemo, useState } from 'react';
import { Stack, Typography } from '@mui/material';
import { getErrorMessage } from '../../api/client';
import {
  salesProfileApi,
  type SalesLookups,
  type SalesOwnerCandidate,
  type SalesProfileState,
  type SalesProfileWrite,
} from '../../api/salesProfile';
import { FormField, FormSection, FormSelect } from '../ui/design-system';
import { ProsohmButton } from '../ui/ProsohmButton';

interface CustomerSalesSectionProps {
  customerId: string;
  customerName: string;
  customerCode: string | null;
  canCreate: boolean;
  canEditNotes: boolean;
  canAssignOwner: boolean;
  canChangeType: boolean;
  canChangeStatus: boolean;
  canChangePriority: boolean;
  canChangeQualification: boolean;
  canChangeResearch: boolean;
  canEditIntelligence: boolean;
  canConfigure: boolean;
  onSaved: () => void;
}

const emptyLookups: SalesLookups = {
  account_types: [],
  relationship_statuses: [],
  priorities: [],
  qualification_statuses: [],
  research_statuses: [],
};

export function CustomerSalesSection({
  customerId,
  customerName,
  customerCode,
  canCreate,
  canEditNotes,
  canAssignOwner,
  canChangeType,
  canChangeStatus,
  canChangePriority,
  canChangeQualification,
  canChangeResearch,
  canEditIntelligence,
  canConfigure,
  onSaved,
}: CustomerSalesSectionProps) {
  const [state, setState] = useState<SalesProfileState | null>(null);
  const [lookups, setLookups] = useState<SalesLookups>(emptyLookups);
  const [owners, setOwners] = useState<SalesOwnerCandidate[]>([]);
  const [loading, setLoading] = useState(true);
  const [saving, setSaving] = useState(false);
  const [error, setError] = useState('');
  const [typeId, setTypeId] = useState('');
  const [statusId, setStatusId] = useState('');
  const [priorityId, setPriorityId] = useState('');
  const [ownerId, setOwnerId] = useState('');
  const [notes, setNotes] = useState('');
  const [qualificationId, setQualificationId] = useState('');
  const [researchId, setResearchId] = useState('');
  const [targetMarket, setTargetMarket] = useState('');
  const [capabilities, setCapabilities] = useState('');
  const [interests, setInterests] = useState('');
  const [competitors, setCompetitors] = useState('');
  const [lastResearched, setLastResearched] = useState('');
  const [nextReview, setNextReview] = useState('');
  const [newType, setNewType] = useState('');
  const [newStatus, setNewStatus] = useState('');
  const [newPriority, setNewPriority] = useState('');

  const load = async () => {
    setLoading(true);
    setError('');
    try {
      const [profile, options, people] = await Promise.all([
        salesProfileApi.get(customerId),
        salesProfileApi.lookups(canConfigure),
        salesProfileApi.owners(),
      ]);
      setState(profile);
      setLookups(options);
      setOwners(people);
      const row = profile.profile;
      setTypeId(row?.account_type_id ?? '');
      setStatusId(row?.relationship_status_id ?? '');
      setPriorityId(row?.priority_id ?? '');
      setOwnerId(row?.owner_user_id ?? '');
      setNotes(row?.notes ?? '');
      setQualificationId(row?.qualification_status_id ?? '');
      setResearchId(row?.research_status_id ?? '');
      setTargetMarket(row?.target_market ?? '');
      setCapabilities(row?.capabilities ?? '');
      setInterests(row?.areas_of_interest ?? '');
      setCompetitors(row?.competitor_notes ?? '');
      setLastResearched(row?.last_researched_on ?? '');
      setNextReview(row?.next_review_on ?? '');
    } catch (err) {
      setError(getErrorMessage(err));
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    void load();
    // Reload when the open customer changes.
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [customerId]);

  const typeOptions = useMemo(
    () => [
      { value: '', label: '—' },
      ...lookups.account_types
        .filter((row) => row.is_active || row.id === typeId)
        .map((row) => ({ value: row.id, label: row.name })),
    ],
    [lookups.account_types, typeId],
  );
  const statusOptions = useMemo(
    () => [
      { value: '', label: '—' },
      ...lookups.relationship_statuses
        .filter((row) => row.is_active || row.id === statusId)
        .map((row) => ({ value: row.id, label: row.name })),
    ],
    [lookups.relationship_statuses, statusId],
  );
  const priorityOptions = useMemo(
    () => [
      { value: '', label: 'Not Assessed' },
      ...lookups.priorities
        .filter((row) => row.is_active || row.id === priorityId)
        .map((row) => ({ value: row.id, label: row.name })),
    ],
    [lookups.priorities, priorityId],
  );
  const ownerOptions = useMemo(
    () => [{ value: '', label: '—' }, ...owners.map((row) => ({ value: row.id, label: row.name }))],
    [owners],
  );

  const save = async () => {
    if (!state) return;
    setSaving(true);
    setError('');
    const current = state.profile;
    const body: SalesProfileWrite = {};
    const typeValue = typeId || null;
    const statusValue = statusId || null;
    const priorityValue = priorityId || null;
    const ownerValue = ownerId || null;
    const notesValue = notes.trim() ? notes.trim() : null;
    if ((current?.account_type_id ?? null) !== typeValue) body.account_type_id = typeValue;
    if ((current?.relationship_status_id ?? null) !== statusValue) body.relationship_status_id = statusValue;
    if ((current?.priority_id ?? null) !== priorityValue) body.priority_id = priorityValue;
    if ((current?.owner_user_id ?? null) !== ownerValue) body.owner_user_id = ownerValue;
    if ((current?.notes ?? null) !== notesValue) body.notes = notesValue;
    const qualificationValue = qualificationId || null;
    const researchValue = researchId || null;
    const marketValue = targetMarket.trim() || null;
    const capabilityValue = capabilities.trim() || null;
    const interestValue = interests.trim() || null;
    const competitorValue = competitors.trim() || null;
    const researchedValue = lastResearched || null;
    const reviewValue = nextReview || null;
    if ((current?.qualification_status_id ?? null) !== qualificationValue) body.qualification_status_id = qualificationValue;
    if ((current?.research_status_id ?? null) !== researchValue) body.research_status_id = researchValue;
    if ((current?.target_market ?? null) !== marketValue) body.target_market = marketValue;
    if ((current?.capabilities ?? null) !== capabilityValue) body.capabilities = capabilityValue;
    if ((current?.areas_of_interest ?? null) !== interestValue) body.areas_of_interest = interestValue;
    if ((current?.competitor_notes ?? null) !== competitorValue) body.competitor_notes = competitorValue;
    if ((current?.last_researched_on ?? null) !== researchedValue) body.last_researched_on = researchedValue;
    if ((current?.next_review_on ?? null) !== reviewValue) body.next_review_on = reviewValue;
    try {
      const next = current
        ? Object.keys(body).length
          ? await salesProfileApi.update(customerId, body)
          : state
        : await salesProfileApi.create(customerId, body);
      setState(next);
      onSaved();
    } catch (err) {
      setError(getErrorMessage(err));
    } finally {
      setSaving(false);
    }
  };

  const addLookup = async (kind: string, name: string, clear: () => void) => {
    const cleaned = name.trim();
    if (!cleaned) return;
    setError('');
    try {
      await salesProfileApi.createLookup(kind, cleaned);
      clear();
      setLookups(await salesProfileApi.lookups(true));
    } catch (err) {
      setError(getErrorMessage(err));
    }
  };

  const profile = state?.profile;
  const qualificationOptions = useMemo(
    () => [
      { value: '', label: 'Not Reviewed' },
      ...(lookups.qualification_statuses ?? [])
        .filter((row) => row.is_active || row.id === qualificationId)
        .map((row) => ({ value: row.id, label: row.name })),
    ],
    [lookups.qualification_statuses, qualificationId],
  );
  const researchOptions = useMemo(
    () => [
      { value: '', label: 'Not Started' },
      ...(lookups.research_statuses ?? [])
        .filter((row) => row.is_active || row.id === researchId)
        .map((row) => ({ value: row.id, label: row.name })),
    ],
    [lookups.research_statuses, researchId],
  );
  const readOnly = Boolean(profile) && !canEditNotes && !canAssignOwner && !canChangeType && !canChangeStatus && !canChangePriority && !canChangeQualification && !canChangeResearch && !canEditIntelligence;

  return (
    <FormSection title="Sales">
      <FormField label="Customer ID" value={customerId} slotProps={{ input: { readOnly: true } }} />
      <FormField label="Customer name" value={customerName || '—'} slotProps={{ input: { readOnly: true } }} />
      <FormField label="Customer code" value={customerCode || '—'} slotProps={{ input: { readOnly: true } }} />
      {loading ? <Typography variant="body2">Loading sales profile…</Typography> : null}
      {error ? (
        <Typography variant="body2" color="error">
          {error}
        </Typography>
      ) : null}
      {!loading && state && !profile ? (
        <Stack spacing={1}>
          <Typography variant="body2" color="text.secondary">
            No sales profile yet. Customer notes and commercial records are unchanged.
          </Typography>
          <FormField label="Sales profile status" value="Not created" slotProps={{ input: { readOnly: true } }} />
          {canCreate ? (
            <>
              {canChangeType ? (
                <FormSelect label="Account type" value={typeId} onChange={(event) => setTypeId(String(event.target.value))} options={typeOptions} />
              ) : null}
              {canChangeStatus ? (
                <FormSelect label="Relationship status" value={statusId} onChange={(event) => setStatusId(String(event.target.value))} options={statusOptions} />
              ) : null}
              {canChangePriority ? (
                <FormSelect label="Potential" value={priorityId} onChange={(event) => setPriorityId(String(event.target.value))} options={priorityOptions} />
              ) : null}
              {canChangeQualification ? (
                <FormSelect label="Qualification" value={qualificationId} onChange={(event) => setQualificationId(String(event.target.value))} options={qualificationOptions} />
              ) : null}
              {canChangeResearch ? (
                <FormSelect label="Research" value={researchId} onChange={(event) => setResearchId(String(event.target.value))} options={researchOptions} />
              ) : null}
              {canAssignOwner ? (
                <FormSelect label="Sales owner" value={ownerId} onChange={(event) => setOwnerId(String(event.target.value))} options={ownerOptions} />
              ) : null}
              {canEditNotes ? (
                <FormField label="Sales notes" value={notes} onChange={(event) => setNotes(event.target.value)} multiline minRows={2} />
              ) : null}
              {canEditIntelligence ? (
                <>
                  <FormField label="Target market" value={targetMarket} onChange={(event) => setTargetMarket(event.target.value)} />
                  <FormField label="Tooling and manufacturing capabilities" value={capabilities} onChange={(event) => setCapabilities(event.target.value)} multiline minRows={2} />
                  <FormField label="Areas of interest" value={interests} onChange={(event) => setInterests(event.target.value)} multiline minRows={2} />
                  <FormField label="Competitor information" value={competitors} onChange={(event) => setCompetitors(event.target.value)} multiline minRows={2} />
                  <FormField label="Last researched" type="date" value={lastResearched} onChange={(event) => setLastResearched(event.target.value)} />
                  <FormField label="Next review" type="date" value={nextReview} onChange={(event) => setNextReview(event.target.value)} />
                </>
              ) : null}
              <ProsohmButton buttonVariant="primary" size="small" disabled={saving} onClick={() => void save()}>
                {saving ? 'Saving…' : 'Create sales profile'}
              </ProsohmButton>
            </>
          ) : (
            <Typography variant="body2">You can view this customer, and you cannot create a sales profile.</Typography>
          )}
        </Stack>
      ) : null}
      {!loading && profile ? (
        <Stack spacing={1}>
          <FormField
            label="Sales profile status"
            value="Created"
            slotProps={{ input: { readOnly: true } }}
          />
          <FormSelect
            label="Account type"
            value={typeId}
            onChange={(event) => setTypeId(String(event.target.value))}
            options={typeOptions}
            disabled={!canChangeType || readOnly}
          />
          <FormSelect
            label="Relationship status"
            value={statusId}
            onChange={(event) => setStatusId(String(event.target.value))}
            options={statusOptions}
            disabled={!canChangeStatus || readOnly}
          />
          <FormSelect
            label="Potential"
            value={priorityId}
            onChange={(event) => setPriorityId(String(event.target.value))}
            options={priorityOptions}
            disabled={!canChangePriority || readOnly}
          />
          <FormSelect
            label="Qualification"
            value={qualificationId}
            onChange={(event) => setQualificationId(String(event.target.value))}
            options={qualificationOptions}
            disabled={!canChangeQualification || readOnly}
          />
          <FormSelect
            label="Research"
            value={researchId}
            onChange={(event) => setResearchId(String(event.target.value))}
            options={researchOptions}
            disabled={!canChangeResearch || readOnly}
          />
          <FormSelect
            label="Sales owner"
            value={ownerId}
            onChange={(event) => setOwnerId(String(event.target.value))}
            options={ownerOptions}
            disabled={!canAssignOwner || readOnly}
          />
          <FormField
            label="Sales notes"
            value={notes}
            onChange={(event) => setNotes(event.target.value)}
            multiline
            minRows={2}
            slotProps={{ input: { readOnly: !canEditNotes } }}
          />
          <FormField label="Target market" value={targetMarket} onChange={(event) => setTargetMarket(event.target.value)} slotProps={{ input: { readOnly: !canEditIntelligence } }} />
          <FormField label="Tooling and manufacturing capabilities" value={capabilities} onChange={(event) => setCapabilities(event.target.value)} multiline minRows={2} slotProps={{ input: { readOnly: !canEditIntelligence } }} />
          <FormField label="Areas of interest" value={interests} onChange={(event) => setInterests(event.target.value)} multiline minRows={2} slotProps={{ input: { readOnly: !canEditIntelligence } }} />
          <FormField label="Competitor information" value={competitors} onChange={(event) => setCompetitors(event.target.value)} multiline minRows={2} slotProps={{ input: { readOnly: !canEditIntelligence } }} />
          <FormField label="Last researched" type="date" value={lastResearched} onChange={(event) => setLastResearched(event.target.value)} slotProps={{ input: { readOnly: !canEditIntelligence } }} />
          <FormField label="Next review" type="date" value={nextReview} onChange={(event) => setNextReview(event.target.value)} slotProps={{ input: { readOnly: !canEditIntelligence } }} />
          {!readOnly ? (
            <ProsohmButton buttonVariant="primary" size="small" disabled={saving} onClick={() => void save()}>
              {saving ? 'Saving…' : 'Save sales profile'}
            </ProsohmButton>
          ) : null}
        </Stack>
      ) : null}
      {canConfigure && !loading ? (
        <Stack spacing={1} sx={{ mt: 1 }}>
          <Stack direction="row" spacing={1}>
            <FormField label="New account type" value={newType} onChange={(event) => setNewType(event.target.value)} />
            <ProsohmButton buttonVariant="outlined" size="small" onClick={() => void addLookup('account-types', newType, () => setNewType(''))} sx={{ alignSelf: 'center' }}>
              Add type
            </ProsohmButton>
          </Stack>
          <Stack direction="row" spacing={1}>
            <FormField label="New relationship status" value={newStatus} onChange={(event) => setNewStatus(event.target.value)} />
            <ProsohmButton buttonVariant="outlined" size="small" onClick={() => void addLookup('relationship-statuses', newStatus, () => setNewStatus(''))} sx={{ alignSelf: 'center' }}>
              Add status
            </ProsohmButton>
          </Stack>
          <Stack direction="row" spacing={1}>
            <FormField label="New priority" value={newPriority} onChange={(event) => setNewPriority(event.target.value)} />
            <ProsohmButton buttonVariant="outlined" size="small" onClick={() => void addLookup('priorities', newPriority, () => setNewPriority(''))} sx={{ alignSelf: 'center' }}>
              Add priority
            </ProsohmButton>
          </Stack>
        </Stack>
      ) : null}
    </FormSection>
  );
}
