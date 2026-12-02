import { useState, useEffect } from 'react';
import { api, type Examination, type CandidateAccess, type Student } from '../../services/api';

interface CandidateManagementProps {
  examination: Examination;
  onClose: () => void;
}

export function CandidateManagement({ examination, onClose }: CandidateManagementProps) {
  const [candidates, setCandidates] = useState<CandidateAccess[]>([]);
  const [students, setStudents] = useState<Student[]>([]);
  const [loading, setLoading] = useState(true);
  const [studentLoading, setStudentLoading] = useState(true);
  const [search, setSearch] = useState('');
  const [filter, setFilter] = useState<'all' | 'eligible' | 'ineligible'>('all');

  useEffect(() => {
    fetchCandidates();
    fetchStudents();
  }, [examination.id]);

  const fetchCandidates = async () => {
    setLoading(true);
    try {
      const response = await api.getExaminationCandidates(examination.id);
      if (response.data) {
        setCandidates(response.data.candidates);
      }
    } catch (err) {
      console.error('Failed to fetch candidates:', err);
    } finally {
      setLoading(false);
    }
  };

  const fetchStudents = async () => {
    setStudentLoading(true);
    try {
      const response = await api.getStudents({ is_active: 'true' });
      if (response.data) {
        setStudents(response.data.students);
      }
    } catch (err) {
      console.error('Failed to fetch students:', err);
    } finally {
      setStudentLoading(false);
    }
  };

  const handleToggleEligibility = async (candidate: CandidateAccess) => {
    try {
      const response = await api.updateCandidateAccess(
        examination.id,
        candidate.student,
        !candidate.is_eligible
      );
      if (response.error) {
        alert(response.error);
      } else {
        fetchCandidates();
      }
    } catch (err) {
      alert(err instanceof Error ? err.message : 'Failed to update candidate');
    }
  };

  const handleBulkAction = async (action: 'grant' | 'revoke') => {
    const studentIds = students
      .filter(s => !candidates.some(c => c.student === s.id.toString()) || action === 'grant')
      .map(s => s.id.toString());

    if (studentIds.length === 0) {
      alert('No students to update');
      return;
    }

    try {
      const response = await api.bulkCandidateAction(examination.id, { student_ids: studentIds, action });
      if (response.error) {
        alert(response.error);
      } else {
        fetchCandidates();
      }
    } catch (err) {
      alert(err instanceof Error ? err.message : 'Failed to update candidates');
    }
  };

  const filteredCandidates = candidates.filter(c => {
    if (filter === 'eligible') return c.is_eligible;
    if (filter === 'ineligible') return !c.is_eligible;
    return true;
  }).filter(c => {
    if (!search) return true;
    return (
      c.student_name.toLowerCase().includes(search.toLowerCase()) ||
      c.student_matric.toLowerCase().includes(search.toLowerCase())
    );
  });

  return (
    <div className="fixed inset-0 z-50 overflow-y-auto">
      <div className="flex min-h-full items-center justify-center p-4">
        <div className="fixed inset-0 bg-black/50 transition-opacity" onClick={onClose} />
        
        <div className="relative bg-white dark:bg-gray-800 rounded-xl shadow-xl max-w-4xl w-full max-h-[90vh] overflow-y-auto">
          <div className="flex items-center justify-between p-6 border-b border-gray-200 dark:border-gray-700 sticky top-0 bg-white dark:bg-gray-800 z-10 rounded-t-xl">
            <h2 className="text-xl font-semibold text-gray-900 dark:text-white">
              Manage Candidates - {examination.title}
            </h2>
            <button
              onClick={onClose}
              className="p-2 text-gray-400 hover:text-gray-600 dark:hover:text-gray-300 rounded-lg hover:bg-gray-100 dark:hover:bg-gray-700 transition-colors"
            >
              <svg className="w-6 h-6" fill="none" stroke="currentColor" viewBox="0 0 24 24">
                <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M6 18L18 6M6 6l12 12" />
              </svg>
            </button>
          </div>

          <div className="p-6 space-y-6">
            {/* Stats */}
            <div className="grid grid-cols-3 gap-4 p-4 bg-gray-50 dark:bg-gray-700/50 rounded-lg">
              <div className="text-center">
                <p className="text-2xl font-bold text-gray-900 dark:text-white">{candidates.length}</p>
                <p className="text-sm text-gray-500 dark:text-gray-400">Total Candidates</p>
              </div>
              <div className="text-center">
                <p className="text-2xl font-bold text-green-600 dark:text-green-400">
                  {candidates.filter(c => c.is_eligible).length}
                </p>
                <p className="text-sm text-gray-500 dark:text-gray-400">Eligible</p>
              </div>
              <div className="text-center">
                <p className="text-2xl font-bold text-red-600 dark:text-red-400">
                  {candidates.filter(c => !c.is_eligible).length}
                </p>
                <p className="text-sm text-gray-500 dark:text-gray-400">Ineligible</p>
              </div>
            </div>

            {/* Search & Filter */}
            <div className="flex flex-col sm:flex-row gap-4">
              <div className="flex-1">
                <input
                  type="text"
                  placeholder="Search candidates..."
                  value={search}
                  onChange={(e) => setSearch(e.target.value)}
                  className="w-full px-4 py-2 border border-gray-300 dark:border-gray-600 rounded-lg bg-white dark:bg-gray-700 text-gray-900 dark:text-white focus:outline-none focus:ring-2 focus:ring-blue-500"
                />
              </div>
              <div className="flex gap-2">
                {(['all', 'eligible', 'ineligible'] as const).map(f => (
                  <button
                    key={f}
                    onClick={() => setFilter(f)}
                    className={`px-4 py-2 text-sm rounded-lg transition-colors ${
                      filter === f
                        ? 'bg-green-600 text-white'
                        : 'bg-gray-100 dark:bg-gray-700 text-gray-700 dark:text-gray-200 hover:bg-gray-200 dark:hover:bg-gray-600'
                    }`}
                  >
                    {f.charAt(0).toUpperCase() + f.slice(1)}
                  </button>
                ))}
              </div>
            </div>

            {/* Bulk Actions */}
            <div className="flex gap-3 p-4 bg-gray-50 dark:bg-gray-700/50 rounded-lg">
              <button
                onClick={() => handleBulkAction('grant')}
                className="px-4 py-2 bg-green-600 hover:bg-green-700 text-white rounded-lg transition-colors"
              >
                Grant Access to All
              </button>
              <button
                onClick={() => handleBulkAction('revoke')}
                className="px-4 py-2 bg-red-600 hover:bg-red-700 text-white rounded-lg transition-colors"
              >
                Revoke Access from All
              </button>
            </div>

            {/* Candidates List */}
            <div className="border border-gray-200 dark:border-gray-700 rounded-lg overflow-hidden">
              <table className="w-full">
                <thead className="bg-gray-50 dark:bg-gray-900/50">
                  <tr>
                    <th className="px-4 py-3 text-left text-xs font-medium text-gray-500 dark:text-gray-400 uppercase tracking-wider">Student</th>
                    <th className="px-4 py-3 text-left text-xs font-medium text-gray-500 dark:text-gray-400 uppercase tracking-wider">Matric Number</th>
                    <th className="px-4 py-3 text-left text-xs font-medium text-gray-500 dark:text-gray-400 uppercase tracking-wider">Department</th>
                    <th className="px-4 py-3 text-left text-xs font-medium text-gray-500 dark:text-gray-400 uppercase tracking-wider">Attempts Used</th>
                    <th className="px-4 py-3 text-left text-xs font-medium text-gray-500 dark:text-gray-400 uppercase tracking-wider">Status</th>
                    <th className="px-4 py-3 text-left text-xs font-medium text-gray-500 dark:text-gray-400 uppercase tracking-wider">Action</th>
                  </tr>
                </thead>
                <tbody className="divide-y divide-gray-200 dark:divide-gray-700">
                  {loading ? (
                    <tr>
                      <td colSpan={6} className="px-4 py-12 text-center">
                        <div className="flex items-center justify-center gap-2">
                          <svg className="animate-spin h-5 w-5 text-green-600" viewBox="0 0 24 24">
                            <circle className="opacity-25" cx="12" cy="12" r="10" stroke="currentColor" strokeWidth="4" fill="none" />
                            <path className="opacity-75" fill="currentColor" d="M4 12a8 8 0 018-8V0C5.373 0 0 5.373 0 12h4zm2 5.291A7.962 7.962 0 014 12H0c0 3.042 1.135 5.824 3 7.938l3-2.647z" />
                          </svg>
                          Loading candidates...
                        </div>
                      </td>
                    </tr>
                  ) : filteredCandidates.length === 0 ? (
                    <tr>
                      <td colSpan={6} className="px-4 py-12 text-center text-gray-500 dark:text-gray-400">
                        No candidates found
                      </td>
                    </tr>
                  ) : (
                    filteredCandidates.map(candidate => (
                      <tr key={candidate.id} className="hover:bg-gray-50 dark:hover:bg-gray-700/50">
                        <td className="px-4 py-3">
                          <p className="font-medium text-gray-900 dark:text-white">{candidate.student_name}</p>
                        </td>
                        <td className="px-4 py-3">
                          <p className="text-gray-900 dark:text-white">{candidate.student_matric}</p>
                        </td>
                        <td className="px-4 py-3">
                          <p className="text-gray-500 dark:text-gray-400 text-sm">
                            {students.find(s => s.id.toString() === candidate.student)?.department || 'N/A'}
                          </p>
                        </td>
                        <td className="px-4 py-3">
                          <p className="text-gray-900 dark:text-white">{candidate.attempts_used}</p>
                        </td>
                        <td className="px-4 py-3">
                          <span className={`inline-flex px-2 py-1 text-xs font-semibold rounded-full ${
                            candidate.is_eligible
                              ? 'bg-green-100 text-green-800 dark:bg-green-900/30 dark:text-green-400'
                              : 'bg-red-100 text-red-800 dark:bg-red-900/30 dark:text-red-400'
                          }`}>
                            {candidate.is_eligible ? 'Eligible' : 'Ineligible'}
                          </span>
                        </td>
                        <td className="px-4 py-3">
                          <button
                            onClick={() => handleToggleEligibility(candidate)}
                            className={`px-3 py-1 text-sm rounded-lg transition-colors ${
                              candidate.is_eligible
                                ? 'bg-red-100 text-red-700 hover:bg-red-200 dark:bg-red-900/30 dark:text-red-400 dark:hover:bg-red-900/50'
                                : 'bg-green-100 text-green-700 hover:bg-green-200 dark:bg-green-900/30 dark:text-green-400 dark:hover:bg-green-900/50'
                            }`}
                          >
                            {candidate.is_eligible ? 'Revoke' : 'Grant'}
                          </button>
                        </td>
                      </tr>
                    ))
                  )}
                </tbody>
              </table>
            </div>

            {/* Available Students Not Yet Added */}
            <div className="border border-gray-200 dark:border-gray-700 rounded-lg">
              <div className="p-4 bg-gray-50 dark:bg-gray-700/50 border-b border-gray-200 dark:border-gray-700">
                <h3 className="text-lg font-semibold text-gray-900 dark:text-white">
                  Add More Students ({students.filter(s => !candidates.some(c => c.student === s.id.toString())).length} available)
                </h3>
              </div>
              <div className="max-h-64 overflow-y-auto p-4 space-y-2">
                {studentLoading ? (
                  <div className="text-center py-4 text-gray-500">Loading...</div>
                ) : (
                  students
                    .filter(s => !candidates.some(c => c.student === s.id.toString()))
                    .filter(s => 
                      s.full_name.toLowerCase().includes(search.toLowerCase()) ||
                      s.matric_number.toLowerCase().includes(search.toLowerCase())
                    )
                    .map(student => (
                      <label
                        key={student.id}
                        className="flex items-center gap-3 p-3 bg-gray-50 dark:bg-gray-700/50 rounded-lg cursor-pointer hover:bg-gray-100 dark:hover:bg-gray-700"
                      >
                        <input
                          type="checkbox"
                          onChange={() => {
                            api.bulkCandidateAction(examination.id, { student_ids: [student.id.toString()], action: 'grant' });
                            setTimeout(fetchCandidates, 500);
                          }}
                          className="w-4 h-4 text-green-600 border-gray-300 rounded focus:ring-green-500"
                        />
                        <div className="flex-1 min-w-0">
                          <p className="font-medium text-gray-900 dark:text-white truncate">{student.full_name}</p>
                          <p className="text-sm text-gray-500 dark:text-gray-400">
                            {student.matric_number} • {student.department} • {student.level} Level
                          </p>
                        </div>
                      </label>
                    ))
                )}
              </div>
            </div>
          </div>
        </div>
      </div>
    </div>
  );
}