import type { Subject } from '../../services/api';

interface SubjectDetailsProps {
  subject: Subject | null;
  onClose: () => void;
  onEdit?: (subject: Subject) => void;
  onDeactivate?: (subject: Subject) => void;
  isAdmin?: boolean;
}

export function SubjectDetails({ 
  subject, 
  onClose, 
  onEdit, 
  onDeactivate,
  isAdmin = false 
}: SubjectDetailsProps) {
  if (!subject) return null;

  const getSemesterLabel = (semester: string) => {
    return semester === 'first' ? 'First Semester' : 'Second Semester';
  };

  const getLevelLabel = (level: number) => {
    return `${level} Level`;
  };

  const formatDate = (dateString: string) => {
    return new Date(dateString).toLocaleDateString('en-US', {
      year: 'numeric',
      month: 'long',
      day: 'numeric',
    });
  };

  return (
    <div className="fixed inset-0 z-50 overflow-y-auto">
      <div className="flex min-h-full items-center justify-center p-4">
        <div className="fixed inset-0 bg-black/50 transition-opacity" onClick={onClose} />
        
        <div className="relative bg-white dark:bg-gray-800 rounded-xl shadow-xl max-w-3xl w-full max-h-[90vh] overflow-y-auto">
          <div className="flex items-center justify-between p-6 border-b border-gray-200 dark:border-gray-700 sticky top-0 bg-white dark:bg-gray-800 z-10 rounded-t-xl">
            <h2 className="text-xl font-semibold text-gray-900 dark:text-white">Subject Details</h2>
            <button
              onClick={onClose}
              className="p-2 text-gray-400 hover:text-gray-600 dark:hover:text-gray-300 rounded-lg hover:bg-gray-100 dark:hover:bg-gray-700 transition-colors"
              aria-label="Close"
            >
              <svg className="w-6 h-6" fill="none" stroke="currentColor" viewBox="0 0 24 24">
                <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M6 18L18 6M6 6l12 12" />
              </svg>
            </button>
          </div>

          <div className="p-6 space-y-6">
            {/* Header with Code and Status */}
            <div className="flex flex-col sm:flex-row sm:items-center sm:justify-between gap-4">
              <div>
                <div className="flex items-center gap-3">
                  <span className="px-3 py-1 bg-blue-100 dark:bg-blue-900/30 text-blue-800 dark:text-blue-400 text-sm font-mono font-semibold rounded-lg">
                    {subject.code}
                  </span>
                  <span className={`inline-flex px-3 py-1 text-sm font-semibold rounded-lg ${
                    subject.is_active
                      ? 'bg-green-100 text-green-800 dark:bg-green-900/30 dark:text-green-400'
                      : 'bg-red-100 text-red-800 dark:bg-red-900/30 dark:text-red-400'
                  }`}>
                    {subject.is_active ? 'Active' : 'Inactive'}
                  </span>
                </div>
                <h3 className="mt-2 text-2xl font-bold text-gray-900 dark:text-white">{subject.title}</h3>
              </div>
              <div className="flex items-center gap-2">
                {onEdit && (
                  <button
                    onClick={() => onEdit(subject)}
                    className="px-4 py-2 bg-blue-600 text-white rounded-lg hover:bg-blue-700 transition-colors text-sm font-medium flex items-center gap-2"
                  >
                    <svg className="w-4 h-4" fill="none" stroke="currentColor" viewBox="0 0 24 24">
                      <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M11 5H6a2 2 0 00-2 2v11a2 2 0 002 2h11a2 2 0 002-2v-5m-1.414-9.414a2 2 0 112.828 2.828L11.828 15H9v-2.828l8.586-8.586z" />
                    </svg>
                    Edit
                  </button>
                )}
                {onDeactivate && subject.is_active && (
                  <button
                    onClick={() => onDeactivate(subject)}
                    className="px-4 py-2 bg-red-600 text-white rounded-lg hover:bg-red-700 transition-colors text-sm font-medium flex items-center gap-2"
                  >
                    <svg className="w-4 h-4" fill="none" stroke="currentColor" viewBox="0 0 24 24">
                      <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M12 9v2m0 4h.01m-6.938 4h13.856c1.54 0 2.502-1.667 1.732-3L13.732 4c-.77-1.333-2.694-1.333-3.464 0L3.34 16c-.77 1.333.192 3 1.732 3z" />
                    </svg>
                    Deactivate
                  </button>
                )}
              </div>
            </div>

            <div className="grid grid-cols-1 sm:grid-cols-2 gap-6">
              {/* Course Information */}
              <div className="space-y-4">
                <h4 className="text-sm font-semibold text-gray-900 dark:text-white uppercase tracking-wider text-blue-600 dark:text-blue-400">Course Information</h4>
                
                <dl className="space-y-4">
                  <div>
                    <dt className="text-sm text-gray-500 dark:text-gray-400">Faculty</dt>
                    <dd className="mt-1 text-gray-900 dark:text-white">{subject.faculty}</dd>
                  </div>
                  <div>
                    <dt className="text-sm text-gray-500 dark:text-gray-400">Department</dt>
                    <dd className="mt-1 text-gray-900 dark:text-white">{subject.department}</dd>
                  </div>
                  <div>
                    <dt className="text-sm text-gray-500 dark:text-gray-400">Level</dt>
                    <dd className="mt-1 text-gray-900 dark:text-white">{getLevelLabel(subject.level)}</dd>
                  </div>
                  <div>
                    <dt className="text-sm text-gray-500 dark:text-gray-400">Academic Session</dt>
                    <dd className="mt-1 text-gray-900 dark:text-white">{subject.academic_session}</dd>
                  </div>
                  <div>
                    <dt className="text-sm text-gray-500 dark:text-gray-400">Semester</dt>
                    <dd className="mt-1 text-gray-900 dark:text-white">{getSemesterLabel(subject.semester)}</dd>
                  </div>
                </dl>
              </div>

              {/* Institutional Information */}
              <div className="space-y-4">
                <h4 className="text-sm font-semibold text-gray-900 dark:text-white uppercase tracking-wider text-green-600 dark:text-green-400">Institutional Information</h4>
                
                <dl className="space-y-4">
                  <div>
                    <dt className="text-sm text-gray-500 dark:text-gray-400">Institution</dt>
                    <dd className="mt-1 text-gray-900 dark:text-white">{subject.institution_name}</dd>
                  </div>
                  {isAdmin && (
                    <div>
                      <dt className="text-sm text-gray-500 dark:text-gray-400">Lecturer</dt>
                      <dd className="mt-1 text-gray-900 dark:text-white">{subject.lecturer_name}</dd>
                    </div>
                  )}
                  <div>
                    <dt className="text-sm text-gray-500 dark:text-gray-400">Created</dt>
                    <dd className="mt-1 text-gray-900 dark:text-white">{formatDate(subject.created_at)}</dd>
                  </div>
                  <div>
                    <dt className="text-sm text-gray-500 dark:text-gray-400">Last Updated</dt>
                    <dd className="mt-1 text-gray-900 dark:text-white">{formatDate(subject.updated_at)}</dd>
                  </div>
                </dl>
              </div>
            </div>

            {/* Description */}
            {subject.description && (
              <div className="space-y-2">
                <h4 className="text-sm font-semibold text-gray-900 dark:text-white uppercase tracking-wider text-purple-600 dark:text-purple-400">Description</h4>
                <p className="text-gray-700 dark:text-gray-300 whitespace-pre-wrap bg-gray-50 dark:bg-gray-700/50 p-4 rounded-lg">{subject.description}</p>
              </div>
            )}
          </div>
        </div>
      </div>
    </div>
  );
}