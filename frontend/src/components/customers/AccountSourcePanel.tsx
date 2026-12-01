import { useState } from 'react';
import { Typography } from '@mui/material';
import { useQuery, useQueryClient } from '@tanstack/react-query';
import { apiClient, getErrorMessage } from '../../api/client';
import { customersApi } from '../../api/resources';
import { FormField, FormSection } from '../ui/design-system';
import { ProsohmButton } from '../ui/ProsohmButton';

type Context = {
  website: string | null;
  domain: string;
  country: string | null;
  state: string | null;
  city: string | null;
  region: string | null;
  industry: string | null;
  parent: { account_id: string | null; company_name: string } | null;
  subsidiaries: Array<{ account_id: string | null; company_name: string }>;
  import_batch: { batch_id: string; source_filename: string; outcome: string; imported_at: string | null } | null;
  exceptions: Array<{ category: string; readiness_status: string }>;
};

export function AccountSourcePanel({ customerId, canLinkParent }: { customerId: string; canLinkParent: boolean }) {
  const queryClient = useQueryClient();
  const [parentCode, setParentCode] = useState('');
  const [message, setMessage] = useState('');
  const context = useQuery({
    queryKey: ['account-context', customerId],
    queryFn: async () => (await apiClient.get<Context>(`/sales/import-prep/accounts/${customerId}/context`)).data,
  });
  const row = context.data;

  const saveParent = async () => {
    setMessage('');
    try {
      let parentId: string | null = null;
      const code = parentCode.trim();
      if (code) {
        const found = await customersApi.listPaginated({ search: code, page: 1, page_size: 20 });
        const match = found.items.find((item) => item.code === code);
        if (!match) {
          setMessage('No customer has that Account ID.');
          return;
        }
        parentId = match.id;
      }
      await apiClient.post(`/sales/import-prep/accounts/${customerId}/parent`, { parent_customer_id: parentId });
      setMessage(parentId ? 'Parent link saved.' : 'Parent link cleared.');
      void queryClient.invalidateQueries({ queryKey: ['account-context', customerId] });
    } catch (error) {
      setMessage(getErrorMessage(error));
    }
  };

  if (!row) return null;
  return (
    <FormSection title="Sales source">
      <Typography variant="body2">Website {row.website || '—'} · Domain {row.domain || '—'}</Typography>
      <Typography variant="body2">
        {row.city || '—'}, {row.state || '—'}, {row.country || '—'}
      </Typography>
      <Typography variant="body2">
        Region and industry are not stored on the customer record.
      </Typography>
      <Typography variant="body2">
        Parent {row.parent ? `${row.parent.account_id || ''} ${row.parent.company_name}` : '—'}
      </Typography>
      <Typography variant="body2">
        Subsidiaries {row.subsidiaries.length === 0 ? '—' : row.subsidiaries.map((item) => item.company_name).join(', ')}
      </Typography>
      <Typography variant="body2">
        Import {row.import_batch ? `${row.import_batch.source_filename} · ${row.import_batch.outcome}` : 'No import batch'}
      </Typography>
      <Typography variant="body2">
        Exceptions {row.exceptions.length === 0 ? 'none' : row.exceptions.map((item) => `${item.category} (${item.readiness_status})`).join('; ')}
      </Typography>
      {canLinkParent ? (
        <>
          <FormField label="Parent Account ID" value={parentCode} onChange={(event) => setParentCode(event.target.value)} />
          <ProsohmButton onClick={() => void saveParent()}>Save parent link</ProsohmButton>
          {message ? <Typography variant="body2">{message}</Typography> : null}
        </>
      ) : null}
    </FormSection>
  );
}
