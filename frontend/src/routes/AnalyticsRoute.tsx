import type { ReactNode } from 'react';
import { Navigate } from 'react-router-dom';
import { MODULE_REPORTS, MODULE_REPORTS_ANALYTICS } from '../config/accessControl';
import { useAuth } from '../context/AuthContext';
import { accessContextFromUser, userHasModule } from '../utils/permissions';

/** Hub access matches the catalog: either reporting module. No new permission is granted. */
export function AnalyticsRoute({ children }: { children: ReactNode }) {
  const { user } = useAuth();
  const ctx = accessContextFromUser(user);
  if (!userHasModule(ctx, MODULE_REPORTS_ANALYTICS) && !userHasModule(ctx, MODULE_REPORTS)) {
    return <Navigate to="/dashboard" replace />;
  }
  return children;
}
