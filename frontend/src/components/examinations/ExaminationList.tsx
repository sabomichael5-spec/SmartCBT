import { useState, useEffect, useCallback } from 'react';
import { useAuth } from '../../context/AuthContext';
import { api, type Examination, type ExaminationListResponse } from '../../services/api';
import { ExaminationForm } from './ExaminationForm';
import { ExaminationDetails } from './ExaminationDetails';
import { CandidateManagement } from './CandidateManagement';
import { StatsModal } from './StatsModal';

interface ExaminationListProps {
  onExaminationClick?: (exam: Examination) => void;
  onCreateNew?: () => void;
}

export function ExaminationList({ onExaminationClick, onCreateNew }: ExaminationListProps) {
  const { user } = useAuth();
  const [examinations, setExaminations] = useState<Examination[]>([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);
  const [selectedExam, setSelectedExam] = useState<Examination | null>(null);
  const [showForm, setShowForm] = useState(false);
  const [editingExam, setEditingExam] = useState<Examination | null>(null);
  const [showDetails, setShowDetails] = useState(false);
  const [showCandidates, setShowCandidates] = useState(false);
  const [showStats, setShowStats] = useState(false);
  const [search, setSearch] = useState('');
  const [statusFilter, setStatusFilter] = useState('');
  const [subjectFilter, setSubjectFilter] = useState('');
  const [page, setPage] = useState(1);
  const [totalPages, setTotalPages] = useState(1);
  const [totalCount, setTotalCount] = useState(0);
  const isAdmin = user?.role === 'ADMIN';

  const fetchExaminations = useCallback(async () => {
    setLoading(true);
    setError(null);
    try {
      const params: Record<string, string> = { page: page.toString() };
      if (search) params.search = search;
      if (statusFilter) params.status = statusFilter;
      if (subjectFilter) params.subject = subjectFilter;
      
      const response = await api.getExaminations(params);
      if (response.error) {
        setError(response.error);
      } else if (response.data) {
        setExaminations(response.data.examinations);
        setTotalCount(response.data.count);
        setTotalPages(Math.ceil(response.data.count / 20));
      }
    } catch (err) {
      setError(err instanceof Error ? err.message : 'Failed to load examinations');
    } finally {
      setLoading(false);
    }
  }, [page, search, statusFilter, subjectFilter]);

  useEffect(() => {
    fetchExaminations();
  }, [fetchExaminations]);

  const handleView = (exam: Examination) => {
    setSelectedExam(exam);
    setShowDetails(true);
    onExaminationClick?.(exam);
  };

  const handleCreateNew = () => {
    setEditingExam(null);
    setShowForm(true);
    onCreateNew?.();
  };

  const handleEdit = (exam: Examination) => {
    setEditingExam(exam);
    setShowForm(true);
  };

  const handleManageCandidates = (exam: Examination) => {
    setSelectedExam(exam);
    setShowCandidates(true);
  };

  const handleViewStats = (exam: Examination) => {
    setSelectedExam(exam);
    setShowStats(true);
  };

  const handleActivate = async (exam: Examination) => {
    if (!confirm(`Activate "${exam.title}"? Students will be able to access it during the scheduled time.`)) return;
    try {
      const response = await api.activateExamination(exam.id);
      if (response.error) {
        alert(response.error);
      } else {
        fetchExaminations();
      }
    } catch (err) {
      alert(err instanceof Error ? err.message : 'Failed to activate examination');
    }
  };

  const handleDeactivate = async (exam: Examination) => {
    if (!confirm(`Deactivate "${exam.title}"? Students will no longer be able to access it.`)) return;
    try {
      const response = await api.deactivateExamination(exam.id);
      if (response.error) {
        alert(response.error);
      } else {
        fetchExaminations();
      }
    } catch (err) {
      alert(err instanceof Error ? err.message : 'Failed to deactivate examination');
    }
  };

  const handleStatusChange = async (exam: Examination, newStatus: 'draft' | 'active' | 'disabled' | 'completed') => {
    try {
      const response = await api.updateExaminationStatus(exam.id, newStatus);
      if (response.error) {
        alert(response.error);
      } else {
        fetchExaminations();
      }
    } catch (err) {
      alert(err instanceof Error ? err.message : 'Failed to update status');
    }
  };

  const handleCloseForm = () => {
    setShowForm(false);
    setEditingExam(null);
  };

  const handleFormSubmit = async (data: any) => {
    try {
      if (editingExam) {
        const response = await api.updateExamination(editingExam.id, data);
        if (response.error) {
          alert(response.error);
        } else {
          handleCloseForm();
          fetchExaminations();
        }
      } else {
        const response = await api.createExamination(data);
        if (response.error) {
          alert(response.error);
        } else {
          handleCloseForm();
          fetchExaminations();
        }
      }
    } catch (err) {
      alert(err instanceof Error ? err.message : 'Failed to save examination');
    }
  };

  const getStatusBadge = (status: string) => {
    const styles: Record<string, string> = {
      draft: 'bg-gray-100 text-gray-800 dark:bg-gray-700 dark:text-gray-200',
      active: 'bg-green-100 text-green-800 dark:bg-green-900/30 dark:text-green-400',
      disabled: 'bg-red-100 text-red-800 dark:bg-red-900/30 dark:text-red-400',
      completed: 'bg-blue-100 text-blue-800 dark:bg-blue-900/30 dark:text-blue-400',
    };
    return styles[status] || styles.draft;
  };

  const getStatusActions = (exam: Examination) => {
    const actions: Array<{ label: string; onClick: () => void; variant: 'primary' | 'secondary' | 'danger' }> = [];
    
    if (exam.status === 'draft') {
      actions.push({ label: 'Activate', onClick: () => handleActivate(exam), variant: 'primary' });
      actions.push({ label: 'Disable', onClick: () => handleStatusChange(exam, 'disabled'), variant: 'secondary' });
    } else if (exam.status === 'active') {
      actions.push({ label: 'Deactivate', onClick: () => handleDeactivate(exam), variant: 'danger' });
      actions.push({ label: 'Complete', onClick: () => handleStatusChange(exam, 'completed'), variant: 'secondary' });
    } else if (exam.status === 'disabled') {
      actions.push({ label: 'Activate', onClick: () => handleActivate(exam), variant: 'primary' });
      actions.push({ label: 'Move to Draft', onClick: () => handleStatusChange(exam, 'draft'), variant: 'secondary' });
    }
    
    return actions;
  };

  if (!user || (user.role !== 'LECTURER' && user.role !== 'ADMIN')) {
    return null;
  }

  return (
    <div className="bg-white dark:bg-gray-800 rounded-xl shadow-sm border border-gray-200 dark:border-gray-700 overflow-hidden">
      {/* Header */}
      <div className="p-6 border-b border-gray-200 dark:border-gray-700 flex flex-col sm:flex-row sm:items-center sm:justify-between gap-4">
        <div>
          <h2 className="text-xl font-semibold text-gray-900 dark:text-white">Examinations</h2>
          <p className="text-sm text-gray-500 dark:text-gray-400 mt-1">
            {totalCount} examination{totalCount !== 1 ? 's' : ''} found
          </p>
        </div>
        <div className="flex items-center gap-3">
          <select
            value={statusFilter}
            onChange={(e) => setStatusFilter(e.target.value)}
            className="px-3 py-2 border border-gray-300 dark:border-gray-600 rounded-lg bg-white dark:bg-gray-700 text-gray-900 dark:text-white text-sm focus:outline-none focus:ring-2 focus:ring-blue-500"
          >
            <option value="">All Statuses</option>
            <option value="draft">Draft</option>
            <option value="active">Active</option>
            <option value="disabled">Disabled</option>
            <option value="completed">Completed</option>
          </select>
          {onCreateNew && (
            <button
              onClick={handleCreateNew}
              className="px-4 py-2 bg-green-600 hover:bg-green-700 text-white text-sm font-medium rounded-lg transition-colors"
            >
              Create Examination
            </button>
          )}
        </div>
      </div>

      {/* Search */}
      <div className="p-6 border-b border-gray-200 dark:border-gray-700">
        <div className="flex flex-col sm:flex-row gap-4">
          <div className="flex-1">
            <input
              type="text"
              placeholder="Search examinations..."
              value={search}
              onChange={(e) => setSearch(e.target.value)}
              className="w-full px-4 py-2 border border-gray-300 dark:border-gray-600 rounded-lg bg-white dark:bg-gray-700 text-gray-900 dark:text-white placeholder-gray-400 focus:outline-none focus:ring-2 focus:ring-blue-500"
            />
          </div>
        </div>
      </div>

      {/* Table */}
      <div className="overflow-x-auto">
        <table className="w-full">
          <thead className="bg-gray-50 dark:bg-gray-900/50">
            <tr>
              <th className="px-6 py-3 text-left text-xs font-medium text-gray-500 dark:text-gray-400 uppercase tracking-wider">Examination</th>
              <th className="px-6 py-3 text-left text-xs font-medium text-gray-500 dark:text-gray-400 uppercase tracking-wider">Subject</th>
              <th className="px-6 py-3 text-left text-xs font-medium text-gray-500 dark:text-gray-400 uppercase tracking-wider">Date & Time</th>
              <th className="px-6 py-3 text-left text-xs font-medium text-gray-500 dark:text-gray-400 uppercase tracking-wider">Duration</th>
              <th className="px-6 py-3 text-left text-xs font-medium text-gray-500 dark:text-gray-400 uppercase tracking-wider">Questions</th>
              <th className="px-6 py-3 text-left text-xs font-medium text-gray-500 dark:text-gray-400 uppercase tracking-wider">Candidates</th>
              <th className="px-6 py-3 text-left text-xs font-medium text-gray-500 dark:text-gray-400 uppercase tracking-wider">Status</th>
              <th className="px-6 py-3 text-left text-xs font-medium text-gray-500 dark:text-gray-400 uppercase tracking-wider">Actions</th>
            </tr>
          </thead>
          <tbody className="divide-y divide-gray-200 dark:divide-gray-700">
            {loading ? (
              <tr>
                <td colSpan={8} className="px-6 py-12 text-center text-gray-500 dark:text-gray-400">
                  <div className="flex items-center justify-center gap-2">
                    <svg className="animate-spin h-5 w-5 text-green-600" viewBox="0 0 24 24">
                      <circle className="opacity-25" cx="12" cy="12" r="10" stroke="currentColor" strokeWidth="4" fill="none" />
                      <path className="opacity-75" fill="currentColor" d="M4 12a8 8 0 018-8V0C5.373 0 0 5.373 0 12h4zm2 5.291A7.962 7.962 0 014 12H0c0 3.042 1.135 5.824 3 7.938l3-2.647z" />
                    </svg>
                    Loading examinations...
                  </div>
                </td>
              </tr>
            ) : examinations.length === 0 ? (
              <tr>
                <td colSpan={8} className="px-6 py-12 text-center text-gray-500 dark:text-gray-400">
                  No examinations found. {onCreateNew ? 'Create your first examination!' : ''}
                </td>
              </tr>
            ) : (
              examinations.map((exam) => (
                <tr key={exam.id} className="hover:bg-gray-50 dark:hover:bg-gray-700/50 cursor-pointer" onClick={() => handleView(exam)}>
                  <td className="px-6 py-4">
                    <div>
                      <p className="font-medium text-gray-900 dark:text-white">{exam.title}</p>
                      <p className="text-sm text-gray-500 dark:text-gray-400">{exam.subject_code}</p>
                    </div>
                  </td>
                  <td className="px-6 py-4">
                    <p className="text-sm text-gray-900 dark:text-white">{exam.subject_title}</p>
                  </td>
                  <td className="px-6 py-4">
                    <p className="text-sm text-gray-900 dark:text-white">
                      {new Date(exam.exam_date).toLocaleDateString()}
                    </p>
                    <p className="text-sm text-gray-500 dark:text-gray-400">
                      {exam.start_time} - {exam.end_time}
                    </p>
                  </td>
                  <td className="px-6 py-4">
                    <p className="text-sm text-gray-900 dark:text-white">{exam.duration_minutes} min</p>
                  </td>
                  <td className="px-6 py-4">
                    <p className="text-sm text-gray-900 dark:text-white">{exam.number_of_questions}</p>
                  </td>
                  <td className="px-6 py-4">
                    <p className="text-sm text-gray-900 dark:text-white">{exam.candidate_count}</p>
                    {exam.in_progress_count > 0 && (
                      <p className="text-xs text-blue-600 dark:text-blue-400">{exam.in_progress_count} in progress</p>
                    )}
                  </td>
                  <td className="px-6 py-4">
                    <span className={`inline-flex px-2 py-1 text-xs font-semibold rounded-full ${getStatusBadge(exam.status)}`}>
                      {exam.status.charAt(0).toUpperCase() + exam.status.slice(1)}
                    </span>
                    {exam.is_accessible && (
                      <span className="ml-2 inline-flex px-2 py-1 text-xs font-semibold rounded-full bg-green-100 text-green-800 dark:bg-green-900/30 dark:text-green-400">
                        Live
                      </span>
                    )}
                  </td>
                  <td className="px-6 py-4">
                    <div className="flex items-center gap-2">
                      <button
                        onClick={(e) => { e.stopPropagation(); handleView(exam); }}
                        className="p-2 text-gray-500 hover:text-gray-700 dark:text-gray-400 dark:hover:text-gray-200 rounded-lg hover:bg-gray-100 dark:hover:bg-gray-700 transition-colors"
                        title="View Details"
                      >
                        <svg className="w-5 h-5" fill="none" stroke="currentColor" viewBox="0 0 24 24">
                          <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M15 12a3 3 0 11-6 0 3 3 0 016 0z" />
                          <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M2.458 12C3.732 7.943 7.523 5 12 5c4.478 0 8.268 2.943 9.542 7-1.274 4.057-5.064 7-9.542 7-4.477 0-8.268-2.943-9.542-7z" />
                        </svg>
                      </button>
                      <button
                        onClick={(e) => { e.stopPropagation(); handleEdit(exam); }}
                        className="p-2 text-gray-500 hover:text-gray-700 dark:text-gray-400 dark:hover:text-gray-200 rounded-lg hover:bg-gray-100 dark:hover:bg-gray-700 transition-colors"
                        title="Edit"
                        disabled={exam.status !== 'draft'}
                      >
                        <svg className="w-5 h-5" fill="none" stroke="currentColor" viewBox="0 0 24 24">
                          <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M11 5H6a2 2 0 00-2 2v11a2 2 0 002 2h11a2 2 0 002-2v-5m-1.414-9.414a2 2 0 112.828 2.828L11.828 15H9v-2.828l8.586-8.586z" />
                        </svg>
                      </button>
                      <button
                        onClick={(e) => { e.stopPropagation(); handleManageCandidates(exam); }}
                        className="p-2 text-gray-500 hover:text-gray-700 dark:text-gray-400 dark:hover:text-gray-200 rounded-lg hover:bg-gray-100 dark:hover:bg-gray-700 transition-colors"
                        title="Manage Candidates"
                      >
                        <svg className="w-5 h-5" fill="none" stroke="currentColor" viewBox="0 0 24 24">
                          <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M17 20h5v-2a3 3 0 00-5.356-1.857M17 20H7m10 0v-2c0-.656-.126-1.283-.356-1.857M7 20H2v-2a3 3 0 015.356-1.857M7 20v-2c0-.656.126-1.283.356-1.857m0 0a5.002 5.002 0 019.288 0M15 7a3 3 0 11-6 0 3 3 0 016 0zm6 3a2 2 0 11-4 0 2 2 0 014 0zM7 10a2 2 0 11-4 0 2 2 0 014 0z" />
                        </svg>
                      </button>
                      {exam.status === 'active' && (
                        <button
                          onClick={(e) => { e.stopPropagation(); handleViewStats(exam); }}
                          className="p-2 text-gray-500 hover:text-gray-700 dark:text-gray-400 dark:hover:text-gray-200 rounded-lg hover:bg-gray-100 dark:hover:bg-gray-700 transition-colors"
                          title="View Statistics"
                        >
                          <svg className="w-5 h-5" fill="none" stroke="currentColor" viewBox="0 0 24 24">
                            <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M9 19v-6a2 2 0 00-2-2H5a2 2 0 00-2 2v6a2 2 0 002 2h2a2 2 0 002-2zm0 0V9a2 2 0 012-2h2a2 2 0 012 2v10m-6 0a2 2 0 002 2h2a2 2 0 002-2m0 0V5a2 2 0 012-2h2a2 2 0 012 2v14a2 2 0 01-2 2h-2a2 2 0 01-2-2z" />
                          </svg>
                        </button>
                      )}
                      {exam.status === 'draft' && (
                        <button
                          onClick={(e) => { e.stopPropagation(); handleActivate(exam); }}
                          className="p-2 text-green-600 hover:text-green-700 dark:text-green-400 dark:hover:text-green-300 rounded-lg hover:bg-green-50 dark:hover:bg-green-900/20 transition-colors"
                          title="Activate"
                        >
                          <svg className="w-5 h-5" fill="none" stroke="currentColor" viewBox="0 0 24 24">
                            <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M5 13l4 4L19 7" />
                          </svg>
                        </button>
                      )}
                    </div>
                  </td>
                </tr>
              ))
            )}
          </tbody>
        </table>
      </div>

      {/* Pagination */}
      {totalPages > 1 && (
        <div className="px-6 py-4 border-t border-gray-200 dark:border-gray-700 flex items-center justify-between">
          <p className="text-sm text-gray-500 dark:text-gray-400">
            Showing {((page - 1) * 20) + 1} to {Math.min(page * 20, totalCount)} of {totalCount}
          </p>
          <div className="flex gap-2">
            <button
              onClick={() => setPage(p => Math.max(1, p - 1))}
              disabled={page === 1}
              className="px-3 py-1 text-sm border border-gray-300 dark:border-gray-600 rounded-lg disabled:opacity-50 disabled:cursor-not-allowed"
            >
              Previous
            </button>
            <button
              onClick={() => setPage(p => Math.min(totalPages, p + 1))}
              disabled={page === totalPages}
              className="px-3 py-1 text-sm border border-gray-300 dark:border-gray-600 rounded-lg disabled:opacity-50 disabled:cursor-not-allowed"
            >
              Next
            </button>
          </div>
        </div>
      )}

      {/* Modals */}
      {showDetails && selectedExam && (
        <ExaminationDetails
          examination={selectedExam}
          onClose={() => { setShowDetails(false); setSelectedExam(null); }}
          onEdit={handleEdit}
          onManageCandidates={handleManageCandidates}
          onViewStats={handleViewStats}
          onActivate={handleActivate}
          onDeactivate={handleDeactivate}
        />
      )}

      {(showForm || editingExam) && (
        <div className="fixed inset-0 z-50 overflow-y-auto">
          <div className="flex min-h-full items-center justify-center p-4">
            <div className="fixed inset-0 bg-black/50 transition-opacity" onClick={handleCloseForm} />
            <div className="relative bg-white dark:bg-gray-800 rounded-xl shadow-xl max-w-4xl w-full max-h-[90vh] overflow-y-auto">
              <div className="flex items-center justify-between p-6 border-b border-gray-200 dark:border-gray-700 sticky top-0 bg-white dark:bg-gray-800 z-10 rounded-t-xl">
                <h2 className="text-xl font-semibold text-gray-900 dark:text-white">
                  {editingExam ? 'Edit Examination' : 'Create Examination'}
                </h2>
                <button
                  onClick={handleCloseForm}
                  className="p-2 text-gray-400 hover:text-gray-600 dark:hover:text-gray-300 rounded-lg hover:bg-gray-100 dark:hover:bg-gray-700 transition-colors"
                >
                  <svg className="w-6 h-6" fill="none" stroke="currentColor" viewBox="0 0 24 24">
                    <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M6 18L18 6M6 6l12 12" />
                  </svg>
                </button>
              </div>
              <div className="p-6">
                <ExaminationForm
                  initialData={editingExam}
                  onSubmit={handleFormSubmit}
                  onCancel={handleCloseForm}
                  isEditing={!!editingExam}
                />
              </div>
            </div>
          </div>
        </div>
      )}

      {showCandidates && selectedExam && (
        <CandidateManagement
          examination={selectedExam}
          onClose={() => { setShowCandidates(false); setSelectedExam(null); }}
        />
      )}

      {showStats && selectedExam && (
        <StatsModal
          examination={selectedExam}
          onClose={() => { setShowStats(false); setSelectedExam(null); }}
        />
      )}
    </div>
  );
}