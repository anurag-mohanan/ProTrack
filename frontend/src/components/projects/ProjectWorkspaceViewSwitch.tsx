import { WorkforceViewSwitch } from '../workforce/WorkforceViewSwitch';

export function ProjectWorkspaceViewSwitch({
  value,
  onChange,
  tone = 'light',
}: {
  value: 'board' | 'list';
  onChange: (next: 'board' | 'list') => void;
  tone?: 'light' | 'dark';
}) {
  return (
    <WorkforceViewSwitch
      tone={tone}
      ariaLabel="Projects view"
      value={value}
      views={[
        { id: 'board', label: 'Planning Board' },
        { id: 'list', label: 'Projects List' },
      ]}
      onChange={onChange}
    />
  );
}
