import { useState } from 'react';
import { useAuth } from '../context/AuthContext';
import { api } from '../services/api';
import type { Subject } from '../services/api';
import { SubjectList } from '../components/subjects/SubjectList';
import { SubjectForm } from '../components/subjects/SubjectForm';
import { SubjectDetails } from '../components/subjects/SubjectDetails';

export function LecturerSubjects() {
  const { user } = useAuth();
  const [selectedSubject, setSelectedSubject] = useState<Subject | null>(null);
  const [showForm, setShowForm] = useState(false);
  const [editingSubject, setEditingSubject] = useState<Subject | null>(null);
  const [isSubmitting, setIsSubmitting] = useState(false);
  const [formError, setFormError] = useState<string | null>(null);

  const handleCreateNew = () => {
    setEditingSubject(null);
    setFormError(null);
    setShowForm(true);
  };

  const handleEdit = (subject: Subject) => {
    setEditingSubject(subject);
    setFormError(null);
    setShowForm(true);
  };

  const handleView = (subject: Subject) => {
    setSelectedSubject(subject);
  };

  const handleCloseDetails = () => {
    setSelectedSubject(null);
  };

  const handleCloseForm = () => {
    setShowForm(false);
    setEditingSubject(null);
    setFormError(null);
  };

  const handleSubmit = async (data: any) => {
    setIsSubmitting(true);
    setFormError(null);

    try {
      if (editingSubject) {
        const response = await api.updateSubject(editingSubject.id, data);
        if (response.error) {
          setFormError(response.error);
        } else {
          setShowForm(false);
          setEditingSubject(null);
        }
      } else {
        const response = await api.createSubject(data);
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

  const handleDeactivate = async (subject: Subject) => {
    if (!confirm(`Are you sure you want to deactivate "${subject.title}"? This action cannot be undone.`)) {
      return;
    }

    try {
      const response = await api.deactivateSubject(subject.id);
      if (response.error) {
        alert(response.error);
      }
    } catch (err) {
      alert(err instanceof Error ? err.message : 'Failed to deactivate subject');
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
                  <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M12 6.253v13m0-13C10.832 5.477 9.246 5 7.5 5S4.168 5.477 3 6.253v13C4.168 18.477 5.754 18 7.5 18s3.332.477 4.5 1.253m0-13C13.168 5.477 14.754 5 16.5 5c1.747 0 3.332.477 4.5 1.253v13C19.832 18.477 18.247 18 16.5 18c-1.746 0-3.332.477-4.5 1.253" />
                </svg>
              </div>
              <div>
                <h1 className="text-xl font-bold text-gray-900 dark:text-white">My Subjects</h1>
                <p className="text-sm text-gray-500 dark:text-gray-400">Manage your course subjects</p>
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
          <h2 className="text-2xl font-bold text-gray-900 dark:text-white">Subject Management</h2>
          <p className="mt-1 text-gray-600 dark:text-gray-400">
            Create, view, edit, and manage your subjects.
          </p>
        </div>

        <SubjectList
          isAdmin={false}
          onSubjectClick={handleView}
          onCreateNew={handleCreateNew}
        />

        {/* Subject Details Modal */}
        <SubjectDetails
          subject={selectedSubject}
          onClose={handleCloseDetails}
          onEdit={handleEdit}
          onDeactivate={handleDeactivate}
          isAdmin={false}
        />

        {/* Create/Edit Form Modal */}
        {(showForm || editingSubject) && (
          <div className="fixed inset-0 z-50 overflow-y-auto">
            <div className="flex min-h-full items-center justify-center p-4">
              <div className="fixed inset-0 bg-black/50 transition-opacity" onClick={handleCloseForm} />
              
              <div className="relative bg-white dark:bg-gray-800 rounded-xl shadow-xl max-w-3xl w-full max-h-[90vh] overflow-y-auto">
                <div className="flex items-center justify-between p-6 border-b border-gray-200 dark:border-gray-700 sticky top-0 bg-white dark:bg-gray-800 z-10 rounded-t-xl">
                  <h2 className="text-xl font-semibold text-gray-900 dark:text-white">
                    {editingSubject ? 'Edit Subject' : 'Create New Subject'}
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
                  <SubjectForm
                    initialData={editingSubject}
                    onSubmit={handleSubmit}
                    onCancel={handleCloseForm}
                    isSubmitting={isSubmitting}
                    isEditing={!!editingSubject}
                  />
                </div>
              </div>
            </div>
          </div>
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