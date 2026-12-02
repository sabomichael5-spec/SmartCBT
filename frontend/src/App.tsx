import { BrowserRouter, Routes, Route, Navigate } from 'react-router-dom';
import { AuthProvider } from './context/AuthContext';
import { LoginPage } from './pages/LoginPage';
import { AdminDashboard } from './pages/AdminDashboard';
import { LecturerDashboard } from './pages/LecturerDashboard';
import { AdminSubjects } from './pages/AdminSubjects';
import { LecturerSubjects } from './pages/LecturerSubjects';
import { AdminStudents } from './pages/AdminStudents';
import { LecturerStudents } from './pages/LecturerStudents';
import { LecturerExaminations } from './pages/LecturerExaminations';
import { ProtectedRoute } from './components/ProtectedRoute';
import { DashboardRouter } from './components/DashboardRouter';

function App() {
  return (
    <BrowserRouter>
      <AuthProvider>
        <Routes>
          <Route path="/login" element={<LoginPage />} />
          
          <Route element={<ProtectedRoute />}>
            <Route path="/dashboard" element={<DashboardRouter />} />
            <Route path="/admin/*" element={<AdminDashboard />} />
            <Route path="/lecturer/*" element={<LecturerDashboard />} />
          </Route>

          <Route element={<ProtectedRoute allowedRoles={['ADMIN']} />}>
            <Route path="/admin/subjects" element={<AdminSubjects />} />
            <Route path="/admin/students" element={<AdminStudents />} />
          </Route>

          <Route element={<ProtectedRoute allowedRoles={['LECTURER']} />}>
            <Route path="/lecturer/subjects" element={<LecturerSubjects />} />
            <Route path="/lecturer/students" element={<LecturerStudents />} />
            <Route path="/lecturer/examinations" element={<LecturerExaminations />} />
          </Route>

          <Route path="/" element={<Navigate to="/dashboard" replace />} />
          <Route path="*" element={<Navigate to="/dashboard" replace />} />
        </Routes>
      </AuthProvider>
    </BrowserRouter>
  );
}

export default App;