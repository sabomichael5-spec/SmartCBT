import { useState, useEffect } from 'react';
import { api, type Examination, type ExaminationQuestion } from '../../services/api';

interface ExaminationDetailsProps {
  examination: Examination;
  onClose: () => void;
  onEdit: (exam: Examination) => void;
  onManageCandidates: (exam: Examination) => void;
  onViewStats: (exam: Examination) => void;
  onActivate: (exam: Examination) => void;
  onDeactivate: (exam: Examination) => void;
}

export function ExaminationDetails({
  examination,
  onClose,
  onEdit,
  onManageCandidates,
  onViewStats,
  onActivate,
  onDeactivate,
}: ExaminationDetailsProps) {
  const [questions, setQuestions] = useState<ExaminationQuestion[]>([]);
  const [loading, setLoading] = useState(true);

  useEffect(() => {
    fetchQuestions();
  }, [examination.id]);

  const fetchQuestions = async () => {
    setLoading(true);
    try {
      const response = await api.getExamination(examination.id);
      if (response.data) {
        setQuestions(response.data.examination.examination_questions || []);
      }
    } catch (err) {
      console.error('Failed to fetch examination details:', err);
    } finally {
      setLoading(false);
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

  const formatDate = (dateStr: string) => {
    return new Date(dateStr).toLocaleDateString('en-US', {
      weekday: 'long',
      year: 'numeric',
      month: 'long',
      day: 'numeric',
    });
  };

  const formatTime = (timeStr: string) => {
    const [hours, minutes] = timeStr.split(':');
    const hour = parseInt(hours);
    const ampm = hour >= 12 ? 'PM' : 'AM';
    const hour12 = hour % 12 || 12;
    return `${hour12}:${minutes} ${ampm}`;
  };

  return (
    <div className="fixed inset-0 z-50 overflow-y-auto">
      <div className="flex min-h-full items-center justify-center p-4">
        <div className="fixed inset-0 bg-black/50 transition-opacity" onClick={onClose} />
        
        <div className="relative bg-white dark:bg-gray-800 rounded-xl shadow-xl max-w-4xl w-full max-h-[90vh] overflow-y-auto">
          {/* Header */}
          <div className="flex items-start justify-between p-6 border-b border-gray-200 dark:border-gray-700 sticky top-0 bg-white dark:bg-gray-800 z-10 rounded-t-xl">
            <div className="flex-1 pr-4">
              <div className="flex items-center gap-3 mb-2">
                <h2 className="text-xl font-semibold text-gray-900 dark:text-white">{examination.title}</h2>
                <span className={`inline-flex px-3 py-1 text-sm font-semibold rounded-full ${getStatusBadge(examination.status)}`}>
                  {examination.status.charAt(0).toUpperCase() + examination.status.slice(1)}
                </span>
                {examination.is_accessible && (
                  <span className="inline-flex px-3 py-1 text-sm font-semibold rounded-full bg-green-100 text-green-800 dark:bg-green-900/30 dark:text-green-400">
                    Live Now
                  </span>
                )}
              </div>
              <p className="text-gray-600 dark:text-gray-400">{examination.subject_code} - {examination.subject_title}</p>
            </div>
            <button
              onClick={onClose}
              className="p-2 text-gray-400 hover:text-gray-600 dark:hover:text-gray-300 rounded-lg hover:bg-gray-100 dark:hover:bg-gray-700 transition-colors flex-shrink-0"
            >
              <svg className="w-6 h-6" fill="none" stroke="currentColor" viewBox="0 0 24 24">
                <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M6 18L18 6M6 6l12 12" />
              </svg>
            </button>
          </div>

          <div className="p-6 space-y-6">
            {/* Schedule */}
            <div className="grid grid-cols-1 md:grid-cols-3 gap-4 p-4 bg-gray-50 dark:bg-gray-700/50 rounded-lg">
              <div>
                <p className="text-sm text-gray-500 dark:text-gray-400">Date</p>
                <p className="font-medium text-gray-900 dark:text-white">{formatDate(examination.exam_date)}</p>
              </div>
              <div>
                <p className="text-sm text-gray-500 dark:text-gray-400">Time</p>
                <p className="font-medium text-gray-900 dark:text-white">
                  {formatTime(examination.start_time)} - {formatTime(examination.end_time)}
                </p>
              </div>
              <div>
                <p className="text-sm text-gray-500 dark:text-gray-400">Duration</p>
                <p className="font-medium text-gray-900 dark:text-white">{examination.duration_minutes} minutes</p>
              </div>
            </div>

            {/* Configuration */}
            <div className="grid grid-cols-1 md:grid-cols-3 gap-4 p-4 bg-gray-50 dark:bg-gray-700/50 rounded-lg">
              <div>
                <p className="text-sm text-gray-500 dark:text-gray-400">Questions</p>
                <p className="font-medium text-gray-900 dark:text-white">{examination.number_of_questions}</p>
              </div>
              <div>
                <p className="text-sm text-gray-500 dark:text-gray-400">Total Marks</p>
                <p className="font-medium text-gray-900 dark:text-white">{examination.total_marks}</p>
              </div>
              <div>
                <p className="text-sm text-gray-500 dark:text-gray-400">Max Attempts</p>
                <p className="font-medium text-gray-900 dark:text-white">{examination.max_attempts}</p>
              </div>
              <div>
                <p className="text-sm text-gray-500 dark:text-gray-400">Shuffle Questions</p>
                <p className="font-medium text-gray-900 dark:text-white">{examination.shuffle_questions ? 'Yes' : 'No'}</p>
              </div>
              <div>
                <p className="text-sm text-gray-500 dark:text-gray-400">Shuffle Options</p>
                <p className="font-medium text-gray-900 dark:text-white">{examination.shuffle_options ? 'Yes' : 'No'}</p>
              </div>
              <div>
                <p className="text-sm text-gray-500 dark:text-gray-400">Show Score Immediately</p>
                <p className="font-medium text-gray-900 dark:text-white">{examination.show_score_immediately ? 'Yes' : 'No'}</p>
              </div>
            </div>

            {/* Description & Instructions */}
            {examination.description && (
              <div>
                <h3 className="text-lg font-semibold text-gray-900 dark:text-white mb-2">Description</h3>
                <p className="text-gray-600 dark:text-gray-400 whitespace-pre-wrap">{examination.description}</p>
              </div>
            )}

            {examination.instructions && (
              <div>
                <h3 className="text-lg font-semibold text-gray-900 dark:text-white mb-2">Student Instructions</h3>
                <div className="p-4 bg-blue-50 dark:bg-blue-900/20 border border-blue-200 dark:border-blue-800 rounded-lg">
                  <p className="text-gray-700 dark:text-gray-300 whitespace-pre-wrap">{examination.instructions}</p>
                </div>
              </div>
            )}

            {/* Questions List */}
            <div>
              <div className="flex items-center justify-between mb-4">
                <h3 className="text-lg font-semibold text-gray-900 dark:text-white">
                  Questions ({questions.length})
                </h3>
              </div>
              
              {loading ? (
                <div className="text-center py-8">
                  <svg className="animate-spin h-8 w-8 text-green-600 mx-auto mb-2" viewBox="0 0 24 24">
                    <circle className="opacity-25" cx="12" cy="12" r="10" stroke="currentColor" strokeWidth="4" fill="none" />
                    <path className="opacity-75" fill="currentColor" d="M4 12a8 8 0 018-8V0C5.373 0 0 5.373 0 12h4zm2 5.291A7.962 7.962 0 014 12H0c0 3.042 1.135 5.824 3 7.938l3-2.647z" />
                  </svg>
                  <p className="text-gray-500 dark:text-gray-400">Loading questions...</p>
                </div>
              ) : questions.length === 0 ? (
                <div className="text-center py-8 text-gray-500 dark:text-gray-400">
                  <svg className="w-12 h-12 mx-auto mb-4 opacity-50" fill="none" stroke="currentColor" viewBox="0 0 24 24">
                    <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M9 5H7a2 2 0 00-2 2v12a2 2 0 002 2h10a2 2 0 002-2V7a2 2 0 00-2-2h-2M9 5a2 2 0 002 2h2a2 2 0 002-2M9 5a2 2 0 012-2h2a2 2 0 012 2m-6 9l2 2 4-4" />
                  </svg>
                  <p>No questions added to this examination.</p>
                </div>
              ) : (
                <div className="space-y-2 max-h-96 overflow-y-auto">
                  {questions.map((eq, index) => (
                    <div key={eq.id} className="p-4 bg-gray-50 dark:bg-gray-700/50 rounded-lg">
                      <div className="flex items-start gap-4">
                        <span className="w-8 h-8 flex items-center justify-center bg-green-100 dark:bg-green-900/30 text-green-700 dark:text-green-400 rounded-full font-semibold text-sm flex-shrink-0">
                          {eq.order + 1}
                        </span>
                        <div className="flex-1 min-w-0">
                          <p className="font-medium text-gray-900 dark:text-white">{eq.question_text}</p>
                          <div className="flex flex-wrap gap-4 mt-2 text-sm text-gray-500 dark:text-gray-400">
                            <span>{eq.question_type}</span>
                            <span>{eq.marks} marks</span>
                            {eq.topic && <span>Topic: {eq.topic}</span>}
                            {eq.difficulty && <span>Difficulty: {eq.difficulty}</span>}
                          </div>
                          {eq.options && Object.keys(eq.options).length > 0 && (
                            <div className="mt-2 text-sm text-gray-600 dark:text-gray-400">
                              <strong>Options:</strong>{' '}
                              {Object.entries(eq.options).map(([key, value]) => (
                                <span key={key} className="inline-block mr-2">
                                  {key}. {value}
                                </span>
                              ))}
                            </div>
                          )}
                        </div>
                      </div>
                    </div>
                  ))}
                </div>
              )}
            </div>

            {/* Statistics Summary */}
            <div className="grid grid-cols-1 md:grid-cols-4 gap-4 p-4 bg-gray-50 dark:bg-gray-700/50 rounded-lg">
              <div className="text-center">
                <p className="text-2xl font-bold text-gray-900 dark:text-white">{examination.candidate_count}</p>
                <p className="text-sm text-gray-500 dark:text-gray-400">Registered Candidates</p>
              </div>
              <div className="text-center">
                <p className="text-2xl font-bold text-blue-600 dark:text-blue-400">{examination.in_progress_count}</p>
                <p className="text-sm text-gray-500 dark:text-gray-400">In Progress</p>
              </div>
              <div className="text-center">
                <p className="text-2xl font-bold text-green-600 dark:text-green-400">{examination.submitted_count}</p>
                <p className="text-sm text-gray-500 dark:text-gray-400">Submitted</p>
              </div>
              <div className="text-center">
                <p className="text-2xl font-bold text-gray-600 dark:text-gray-400">
                  {examination.candidate_count - examination.in_progress_count - examination.submitted_count}
                </p>
                <p className="text-sm text-gray-500 dark:text-gray-400">Not Started</p>
              </div>
            </div>

            {/* Actions */}
            <div className="flex flex-wrap gap-3 pt-4 border-t border-gray-200 dark:border-gray-700">
              {examination.status === 'draft' && (
                <>
                  <button
                    onClick={() => { onEdit(examination); onClose(); }}
                    className="px-4 py-2 bg-blue-600 hover:bg-blue-700 text-white rounded-lg transition-colors"
                  >
                    Edit Examination
                  </button>
                  <button
                    onClick={() => onActivate(examination)}
                    className="px-4 py-2 bg-green-600 hover:bg-green-700 text-white rounded-lg transition-colors"
                  >
                    Activate
                  </button>
                  <button
                    onClick={() => onManageCandidates(examination)}
                    className="px-4 py-2 border border-gray-300 dark:border-gray-600 text-gray-700 dark:text-gray-200 rounded-lg hover:bg-gray-100 dark:hover:bg-gray-700 transition-colors"
                  >
                    Manage Candidates
                  </button>
                </>
              )}
              {examination.status === 'active' && (
                <>
                  <button
                    onClick={() => onViewStats(examination)}
                    className="px-4 py-2 bg-blue-600 hover:bg-blue-700 text-white rounded-lg transition-colors"
                  >
                    View Statistics
                  </button>
                  <button
                    onClick={() => onManageCandidates(examination)}
                    className="px-4 py-2 border border-gray-300 dark:border-gray-600 text-gray-700 dark:text-gray-200 rounded-lg hover:bg-gray-100 dark:hover:bg-gray-700 transition-colors"
                  >
                    Manage Candidates
                  </button>
                  <button
                    onClick={() => onDeactivate(examination)}
                    className="px-4 py-2 bg-red-600 hover:bg-red-700 text-white rounded-lg transition-colors"
                  >
                    Deactivate
                  </button>
                </>
              )}
              {examination.status === 'disabled' && (
                <>
                  <button
                    onClick={() => onActivate(examination)}
                    className="px-4 py-2 bg-green-600 hover:bg-green-700 text-white rounded-lg transition-colors"
                  >
                    Reactivate
                  </button>
                  <button
                    onClick={() => onManageCandidates(examination)}
                    className="px-4 py-2 border border-gray-300 dark:border-gray-600 text-gray-700 dark:text-gray-200 rounded-lg hover:bg-gray-100 dark:hover:bg-gray-700 transition-colors"
                  >
                    Manage Candidates
                  </button>
                </>
              )}
              {examination.status === 'completed' && (
                <>
                  <button
                    onClick={() => onViewStats(examination)}
                    className="px-4 py-2 bg-blue-600 hover:bg-blue-700 text-white rounded-lg transition-colors"
                  >
                    View Statistics
                  </button>
                </>
              )}
            </div>
          </div>
        </div>
      </div>
    </div>
  );
}