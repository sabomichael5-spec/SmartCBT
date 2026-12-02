import { Navigate } from 'react-router-dom';
import { useAuth } from '../context/AuthContext';
import { AdminDashboard } from '../pages/AdminDashboard';
import { LecturerDashboard } from '../pages/LecturerDashboard';
import { LoadingScreen } from '../components/LoadingScreen';

export function DashboardRouter() {
  const { user, isLoading } = useAuth();
  
  if (isLoading) {
    return <LoadingScreen />;
  }
  
  if (!user) {
    return <Navigate to="/login" replace />;
  }
  
  if (user.role === 'ADMIN') {
    return <AdminDashboard />;
  }
  
  if (user.role === 'LECTURER') {
    return <LecturerDashboard />;
  }
  
  return <Navigate to="/login" replace />;
}