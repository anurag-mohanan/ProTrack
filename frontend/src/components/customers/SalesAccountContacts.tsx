import { useState } from 'react';
import { useMutation, useQuery, useQueryClient } from '@tanstack/react-query';
import { Button, Stack, Table, TableBody, TableCell, TableHead, TableRow, TextField, Typography } from '@mui/material';
import { Link as RouterLink } from 'react-router-dom';
import { salesContactsApi } from '../../api/salesContacts';
import { ContentCard } from '../ui/cards';

export function SalesAccountContacts({ customerId, canCreate }: { customerId: string; canCreate: boolean }) {
  const [firstName, setFirstName] = useState('');
  const [jobTitle, setJobTitle] = useState('');
  const queryClient = useQueryClient();
  const contacts = useQuery({ queryKey: ['account-sales-contacts', customerId], queryFn: () => salesContactsApi.account(customerId) });
  const create = useMutation({
    mutationFn: () => salesContactsApi.create({ customer_id: customerId, first_name: firstName, job_title: jobTitle }),
    onSuccess: async () => {
      setFirstName('');
      setJobTitle('');
      await queryClient.invalidateQueries({ queryKey: ['account-sales-contacts', customerId] });
    },
  });

  return (
    <ContentCard>
      <Stack direction="row" sx={{ mb: 1, justifyContent: 'space-between', alignItems: 'center' }}>
        <Typography variant="h6">Contacts ({contacts.data?.length ?? 0})</Typography>
        <Button component={RouterLink} to={`/admin/sales-contacts?customer_id=${customerId}`} size="small">Open contact list</Button>
      </Stack>
      <Table size="small">
        <TableHead>
          <TableRow>
            <TableCell>Name</TableCell>
            <TableCell>Title</TableCell>
            <TableCell>Roles</TableCell>
            <TableCell>Influence</TableCell>
            <TableCell>Relationship</TableCell>
            <TableCell>Owner</TableCell>
            <TableCell>Email</TableCell>
            <TableCell>Phone</TableCell>
            <TableCell>Last</TableCell>
            <TableCell>Follow-up</TableCell>
          </TableRow>
        </TableHead>
        <TableBody>
          {(contacts.data ?? []).map((row) => (
            <TableRow key={row.id}>
              <TableCell><Button component={RouterLink} to={`/admin/sales-contacts?contact=${row.id}`} size="small">{row.full_name}</Button></TableCell>
              <TableCell>{row.job_title}</TableCell>
              <TableCell>{row.roles.map((role) => role.name).join(', ')}</TableCell>
              <TableCell>{row.influence_name}</TableCell>
              <TableCell>{row.relationship_name}</TableCell>
              <TableCell>{row.owner_name || 'Unassigned'}</TableCell>
              <TableCell>{row.work_email}</TableCell>
              <TableCell>{row.work_phone}</TableCell>
              <TableCell>{row.last_contact_on}</TableCell>
              <TableCell>{row.next_follow_up_on}</TableCell>
            </TableRow>
          ))}
        </TableBody>
      </Table>
      {canCreate ? (
        <Stack direction="row" spacing={1} sx={{ mt: 1, alignItems: 'center' }}>
          <TextField size="small" label="Name" value={firstName} onChange={(event) => setFirstName(event.target.value)} />
          <TextField size="small" label="Job title" value={jobTitle} onChange={(event) => setJobTitle(event.target.value)} />
          <Button onClick={() => create.mutate()} disabled={!firstName.trim()}>Add</Button>
        </Stack>
      ) : null}
    </ContentCard>
  );
}
