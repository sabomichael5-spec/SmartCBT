import { useState } from 'react';
import { useAuth } from '../context/AuthContext';
import { api } from '../services/api';
import type { Student } from '../services/api';
import { StudentList } from '../components/students/StudentList';
import { StudentForm } from '../components/students/StudentForm';
import { StudentDetails } from '../components/students/StudentDetails';
import { StudentImportWorkflow } from '../components/students/StudentImportWorkflow';

export function LecturerStudents() {
  const { user } = useAuth();
  const [selectedStudent, setSelectedStudent] = useState<Student | null>(null);
  const [showForm, setShowForm] = useState(false);
  const [editingStudent, setEditingStudent] = useState<Student | null>(null);
  const [isSubmitting, setIsSubmitting] = useState(false);
  const [formError, setFormError] = useState<string | null>(null);
  const [showImportWorkflow, setShowImportWorkflow] = useState(false);

  const handleCreateNew = () => {
    setEditingStudent(null);
    setFormError(null);
    setShowForm(true);
  };

  const handleImportClick = () => {
    setShowImportWorkflow(true);
  };

  const handleEdit = (student: Student) => {
    setEditingStudent(student);
    setFormError(null);
    setShowForm(true);
  };

  const handleView = (student: Student) => {
    setSelectedStudent(student);
  };

  const handleCloseDetails = () => {
    setSelectedStudent(null);
  };

  const handleCloseForm = () => {
    setShowForm(false);
    setEditingStudent(null);
    setFormError(null);
  };

  const handleCloseImportWorkflow = () => {
    setShowImportWorkflow(false);
  };

  const handleImportComplete = () => {
    // The StudentList will automatically refresh via its internal fetch
    // We don't need to do anything here as the list uses its own fetch
  };

  const handleSubmit = async (data: any) => {
    setIsSubmitting(true);
    setFormError(null);

    try {
      if (editingStudent) {
        const response = await api.updateStudent(editingStudent.id, data);
        if (response.error) {
          setFormError(response.error);
        } else {
          setShowForm(false);
          setEditingStudent(null);
        }
      } else {
        const response = await api.createStudent(data);
        if (response.error) {
          setFormError(response.error);
        } else {
          setShowForm(false);
        }
      }
    } catch (err) {
      setFormError(err instanceof Error ? err.message : 'An unexpected error occurred');
    } finally {
      setIsSubmitting(false);
    }
  };

  const handleArchive = async (student: Student) => {
    if (!confirm(`Are you sure you want to archive "${student.full_name}" (${student.matric_number})? This action can be reversed by editing the student and marking them as active again.`)) {
      return;
    }

    try {
      const response = await api.archiveStudent(student.id);
      if (response.error) {
        alert(response.error);
      } else {
        // Refresh will happen automatically via StudentList
        if (selectedStudent?.id === student.id) {
          setSelectedStudent(null);
        }
      }
    } catch (err) {
      alert(err instanceof Error ? err.message : 'Failed to archive student');
    }
  };

  if (!user || user.role !== 'LECTURER') {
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
              <div className="w-10 h-10 bg-green-600 rounded-lg flex items-center justify-center">
                <svg className="w-6 h-6 text-white" fill="none" stroke="currentColor" viewBox="0 0 24 24">
                  <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M17 20h5v-2a3 3 0 00-5.356-1.857M17 20H7m10 0v-2c0-.656-.126-1.283-.356-1.857M7 20H2v-2a3 3 0 015.356-1.857M7 20v-2c0-.656.126-1.283.356-1.857m0 0a5.002 5.002 0 019.288 0M15 7a3 3 0 11-6 0 3 3 0 016 0zm6 3a2 2 0 11-4 0 2 2 0 014 0zM7 10a2 2 0 11-4 0 2 2 0 014 0z" />
                </svg>
              </div>
              <div>
                <h1 className="text-xl font-bold text-gray-900 dark:text-white">My Students</h1>
                <p className="text-sm text-gray-500 dark:text-gray-400">Manage your registered students</p>
              </div>
            </div>
            
            <div className="flex items-center gap-4">
              <div className="hidden sm:block text-right">
                <p className="text-sm font-medium text-gray-900 dark:text-white">{user.full_name}</p>
                <p className="text-xs text-gray-500 dark:text-gray-400">{user.institution} &middot; Lecturer</p>
              </div>
            </div>
          </div>
        </div>
      </header>

      <main className="max-w-7xl mx-auto px-4 sm:px-6 lg:px-8 py-8">
        <div className="mb-6">
          <h2 className="text-2xl font-bold text-gray-900 dark:text-white">Student Management</h2>
          <p className="mt-1 text-gray-600 dark:text-gray-400">
            Register, view, edit, and archive your students. Import multiple students via Excel.
          </p>
        </div>

        <StudentList
          isAdmin={false}
          onStudentClick={handleView}
          onCreateNew={handleCreateNew}
          onImportClick={handleImportClick}
        />

        {/* Student Details Modal */}
        <StudentDetails
          student={selectedStudent}
          onClose={handleCloseDetails}
          onEdit={handleEdit}
          onArchive={handleArchive}
          isAdmin={false}
        />

        {/* Create/Edit Form Modal */}
        {(showForm || editingStudent) && (
          <div className="fixed inset-0 z-50 overflow-y-auto">
            <div className="flex min-h-full items-center justify-center p-4">
              <div className="fixed inset-0 bg-black/50 transition-opacity" onClick={handleCloseForm} />
              
              <div className="relative bg-white dark:bg-gray-800 rounded-xl shadow-xl max-w-3xl w-full max-h-[90vh] overflow-y-auto">
                <div className="flex items-center justify-between p-6 border-b border-gray-200 dark:border-gray-700 sticky top-0 bg-white dark:bg-gray-800 z-10 rounded-t-xl">
                  <h2 className="text-xl font-semibold text-gray-900 dark:text-white">
                    {editingStudent ? 'Edit Student' : 'Register New Student'}
                  </h2>
                  <button
                    onClick={handleCloseForm}
                    className="p-2 text-gray-400 hover:text-gray-600 dark:hover:text-gray-300 rounded-lg hover:bg-gray-100 dark:hover:bg-gray-700 transition-colors"
                    aria-label="Close"
                  >
                    <svg className="w-6 h-6" fill="none" stroke="currentColor" viewBox="0 0 24 24">
                      <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M6 18L18 6M6 6l12 12" />
                    </svg>
                  </button>
                </div>

                <div className="p-6">
                  {formError && (
                    <div className="mb-6 p-4 bg-red-50 dark:bg-red-900/30 border border-red-200 dark:border-red-800 rounded-lg text-red-700 dark:text-red-300 text-sm" role="alert">
                      {formError}
                    </div>
                  )}
                  <StudentForm
                    initialData={editingStudent}
                    onSubmit={handleSubmit}
                    onCancel={handleCloseForm}
                    isSubmitting={isSubmitting}
                    isEditing={!!editingStudent}
                  />
                </div>
              </div>
            </div>
          </div>
        )}

        {/* Import Workflow Modal */}
        {showImportWorkflow && (
          <StudentImportWorkflow
            onClose={handleCloseImportWorkflow}
            onImportComplete={handleImportComplete}
          />
        )}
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