import { useState } from 'react';
import { useAuth } from '../context/AuthContext';
import type { Student } from '../services/api';
import { StudentList } from '../components/students/StudentList';
import { StudentDetails } from '../components/students/StudentDetails';

export function AdminStudents() {
  const { user } = useAuth();
  const [selectedStudent, setSelectedStudent] = useState<Student | null>(null);

  const handleView = (student: Student) => {
    setSelectedStudent(student);
  };

  const handleCloseDetails = () => {
    setSelectedStudent(null);
  };

  if (!user || user.role !== 'ADMIN') {
    return null;
  }

  return (
    <div className="min-h-screen bg-gray-50 dark:bg-gray-900">
      <header className="bg-white dark:bg-gray-800 shadow-sm border-b border-gray-200 dark:border-gray-700 sticky top-0 z-40">
        <div className="max-w-7xl mx-auto px-4 sm:px-6 lg:px-8">
          <div className="flex items-center justify-between h-16">
            <div className="flex items-center gap-3">
              <button
                onClick={() => window.history.back()}
                className="p-2 text-gray-500 hover:text-gray-700 dark:text-gray-400 dark:hover:text-gray-200 rounded-lg hover:bg-gray-100 dark:hover:bg-gray-700 transition-colors"
                aria-label="Back to Dashboard"
              >
                <svg className="w-6 h-6" fill="none" stroke="currentColor" viewBox="0 0 24 24">
                  <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M10 19l-7-7m0 0l7-7m-7 7h18" />
                </svg>
              </button>
              <div className="w-10 h-10 bg-blue-600 rounded-lg flex items-center justify-center">
                <svg className="w-6 h-6 text-white" fill="none" stroke="currentColor" viewBox="0 0 24 24">
                  <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M9 12l2 2 4-4m6 2a9 9 0 11-18 0 9 9 0 0118 0z" />
                </svg>
              </div>
              <div>
                <h1 className="text-xl font-bold text-gray-900 dark:text-white">Student Records</h1>
                <p className="text-sm text-gray-500 dark:text-gray-400">View and manage all students in your institution</p>
              </div>
            </div>
            
            <div className="flex items-center gap-4">
              <div className="hidden sm:block text-right">
                <p className="text-sm font-medium text-gray-900 dark:text-white">{user.full_name}</p>
                <p className="text-xs text-gray-500 dark:text-gray-400">{user.institution} &middot; Administrator</p>
              </div>
            </div>
          </div>
        </div>
      </header>

      <main className="max-w-7xl mx-auto px-4 sm:px-6 lg:px-8 py-8">
        <div className="mb-6">
          <h2 className="text-2xl font-bold text-gray-900 dark:text-white">Student Management</h2>
          <p className="mt-1 text-gray-600 dark:text-gray-400">
            View all students, filter by various criteria, and view detailed information.
            <br />
            <span className="text-blue-600 dark:text-blue-400 font-medium">Note:</span> Student registration is reserved for lecturers.
          </p>
        </div>

        <StudentList
          isAdmin={true}
          onStudentClick={handleView}
          onCreateNew={undefined}
          onImportClick={undefined}
        />

        {/* Student Details Modal */}
        <StudentDetails
          student={selectedStudent}
          onClose={handleCloseDetails}
          onEdit={undefined}
          onArchive={undefined}
          isAdmin={true}
        />
      </main>

      <footer className="bg-white dark:bg-gray-800 border-t border-gray-200 dark:border-gray-700 mt-12">
        <div className="max-w-7xl mx-auto px-4 sm:px-6 lg:px-8 py-4">
          <p className="text-center text-sm text-gray-500 dark:text-gray-400">
            SmartCBT &copy; 2026 - Computer-Based Testing & Result Management System
          </p>
        </div>
      </footer>
    </div>
  );
}