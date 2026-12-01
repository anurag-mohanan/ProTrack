import { Navigate } from 'react-router-dom';
import { useAuth } from '../context/AuthContext';
import { accessContextFromUser, workforceDefaultPath } from '../utils/permissions';

export function WorkforceHomeRedirect() {
  const { user } = useAuth();
  return <Navigate to={workforceDefaultPath(accessContextFromUser(user))} replace />;
}
