import { useState, useEffect } from 'react';
import { api, type Examination } from '../../services/api';

interface StatsModalProps {
  examination: Examination;
  onClose: () => void;
}

export function StatsModal({ examination, onClose }: StatsModalProps) {
  const [stats, setStats] = useState<{
    total_candidates: number;
    started_count: number;
    in_progress_count: number;
    submitted_count: number;
    graded_count: number;
    not_started_count: number;
    interrupted_count: number;
    average_score: string | null;
    highest_score: string | null;
    lowest_score: string | null;
    pass_rate: string | null;
  } | null>(null);
  const [loading, setLoading] = useState(true);

  useEffect(() => {
    fetchStats();
  }, [examination.id]);

  const fetchStats = async () => {
    setLoading(true);
    try {
      const response = await api.getExaminationStats(examination.id);
      if (response.data) {
        setStats(response.data);
      }
    } catch (err) {
      console.error('Failed to fetch stats:', err);
    } finally {
      setLoading(false);
    }
  };

  return (
    <div className="fixed inset-0 z-50 overflow-y-auto">
      <div className="flex min-h-full items-center justify-center p-4">
        <div className="fixed inset-0 bg-black/50 transition-opacity" onClick={onClose} />
        
        <div className="relative bg-white dark:bg-gray-800 rounded-xl shadow-xl max-w-3xl w-full max-h-[90vh] overflow-y-auto">
          <div className="flex items-center justify-between p-6 border-b border-gray-200 dark:border-gray-700 sticky top-0 bg-white dark:bg-gray-800 z-10 rounded-t-xl">
            <h2 className="text-xl font-semibold text-gray-900 dark:text-white">
              Statistics - {examination.title}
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
            {loading ? (
              <div className="text-center py-12">
                <svg className="animate-spin h-8 w-8 text-green-600 mx-auto mb-2" viewBox="0 0 24 24">
                  <circle className="opacity-25" cx="12" cy="12" r="10" stroke="currentColor" strokeWidth="4" fill="none" />
                  <path className="opacity-75" fill="currentColor" d="M4 12a8 8 0 018-8V0C5.373 0 0 5.373 0 12h4zm2 5.291A7.962 7.962 0 014 12H0c0 3.042 1.135 5.824 3 7.938l3-2.647z" />
                </svg>
                <p className="text-gray-500 dark:text-gray-400">Loading statistics...</p>
              </div>
            ) : stats ? (
              <>
                {/* Overview Cards */}
                <div className="grid grid-cols-2 md:grid-cols-4 gap-4">
                  <div className="p-4 bg-blue-50 dark:bg-blue-900/20 border border-blue-200 dark:border-blue-800 rounded-lg">
                    <p className="text-sm text-blue-700 dark:text-blue-400">Total Candidates</p>
                    <p className="text-3xl font-bold text-blue-900 dark:text-blue-200">{stats.total_candidates}</p>
                  </div>
                  <div className="p-4 bg-yellow-50 dark:bg-yellow-900/20 border border-yellow-200 dark:border-yellow-800 rounded-lg">
                    <p className="text-sm text-yellow-700 dark:text-yellow-400">In Progress</p>
                    <p className="text-3xl font-bold text-yellow-900 dark:text-yellow-200">{stats.in_progress_count}</p>
                  </div>
                  <div className="p-4 bg-green-50 dark:bg-green-900/20 border border-green-200 dark:border-green-800 rounded-lg">
                    <p className="text-sm text-green-700 dark:text-green-400">Submitted</p>
                    <p className="text-3xl font-bold text-green-900 dark:text-green-200">{stats.submitted_count}</p>
                  </div>
                  <div className="p-4 bg-gray-50 dark:bg-gray-700/50 border border-gray-200 dark:border-gray-700 rounded-lg">
                    <p className="text-sm text-gray-700 dark:text-gray-400">Not Started</p>
                    <p className="text-3xl font-bold text-gray-900 dark:text-white">{stats.not_started_count}</p>
                  </div>
                </div>

                <div className="grid grid-cols-2 md:grid-cols-4 gap-4">
                  <div className="p-4 bg-purple-50 dark:bg-purple-900/20 border border-purple-200 dark:border-purple-800 rounded-lg">
                    <p className="text-sm text-purple-700 dark:text-purple-400">Graded</p>
                    <p className="text-3xl font-bold text-purple-900 dark:text-purple-200">{stats.graded_count}</p>
                  </div>
                  <div className="p-4 bg-red-50 dark:bg-red-900/20 border border-red-200 dark:border-red-800 rounded-lg">
                    <p className="text-sm text-red-700 dark:text-red-400">Interrupted</p>
                    <p className="text-3xl font-bold text-red-900 dark:text-red-200">{stats.interrupted_count}</p>
                  </div>
                  <div className="p-4 bg-indigo-50 dark:bg-indigo-900/20 border border-indigo-200 dark:border-indigo-800 rounded-lg">
                    <p className="text-sm text-indigo-700 dark:text-indigo-400">Pass Rate</p>
                    <p className="text-3xl font-bold text-indigo-900 dark:text-indigo-200">{stats.pass_rate}%</p>
                  </div>
                  <div className="p-4 bg-orange-50 dark:bg-orange-900/20 border border-orange-200 dark:border-orange-800 rounded-lg">
                    <p className="text-sm text-orange-700 dark:text-orange-400">Avg Score</p>
                    <p className="text-3xl font-bold text-orange-900 dark:text-orange-200">{stats.average_score || 'N/A'}</p>
                  </div>
                </div>

                {/* Score Distribution */}
                <div className="border border-gray-200 dark:border-gray-700 rounded-lg p-6">
                  <h3 className="text-lg font-semibold text-gray-900 dark:text-white mb-4">Score Distribution</h3>
                  <div className="grid grid-cols-3 gap-4">
                    <div className="text-center p-4 bg-gray-50 dark:bg-gray-700/50 rounded-lg">
                      <p className="text-2xl font-bold text-gray-900 dark:text-white">{stats.highest_score || 'N/A'}</p>
                      <p className="text-sm text-gray-500 dark:text-gray-400">Highest Score</p>
                    </div>
                    <div className="text-center p-4 bg-gray-50 dark:bg-gray-700/50 rounded-lg">
                      <p className="text-2xl font-bold text-gray-900 dark:text-white">{stats.average_score || 'N/A'}</p>
                      <p className="text-sm text-gray-500 dark:text-gray-400">Average Score</p>
                    </div>
                    <div className="text-center p-4 bg-gray-50 dark:bg-gray-700/50 rounded-lg">
                      <p className="text-2xl font-bold text-gray-900 dark:text-white">{stats.lowest_score || 'N/A'}</p>
                      <p className="text-sm text-gray-500 dark:text-gray-400">Lowest Score</p>
                    </div>
                  </div>
                </div>

                {/* Progress Bar */}
                <div className="border border-gray-200 dark:border-gray-700 rounded-lg p-6">
                  <h3 className="text-lg font-semibold text-gray-900 dark:text-white mb-4">Progress Overview</h3>
                  <div className="space-y-4">
                    <div>
                      <div className="flex justify-between text-sm mb-1">
                        <span className="text-gray-600 dark:text-gray-400">Started</span>
                        <span className="font-medium text-gray-900 dark:text-white">
                          {stats.started_count} / {stats.total_candidates} ({(stats.total_candidates > 0 ? (stats.started_count / stats.total_candidates * 100).toFixed(1) : 0)}%)
                        </span>
                      </div>
                      <div className="h-2 bg-gray-200 dark:bg-gray-700 rounded-full overflow-hidden">
                        <div 
                          className="h-full bg-blue-600 rounded-full transition-all"
                          style={{ width: `${stats.total_candidates > 0 ? (stats.started_count / stats.total_candidates * 100) : 0}%` }}
                        />
                      </div>
                    </div>
                    <div>
                      <div className="flex justify-between text-sm mb-1">
                        <span className="text-gray-600 dark:text-gray-400">Submitted</span>
                        <span className="font-medium text-gray-900 dark:text-white">
                          {stats.submitted_count} / {stats.total_candidates} ({(stats.total_candidates > 0 ? (stats.submitted_count / stats.total_candidates * 100).toFixed(1) : 0)}%)
                        </span>
                      </div>
                      <div className="h-2 bg-gray-200 dark:bg-gray-700 rounded-full overflow-hidden">
                        <div 
                          className="h-full bg-green-600 rounded-full transition-all"
                          style={{ width: `${stats.total_candidates > 0 ? (stats.submitted_count / stats.total_candidates * 100) : 0}%` }}
                        />
                      </div>
                    </div>
                    <div>
                      <div className="flex justify-between text-sm mb-1">
                        <span className="text-gray-600 dark:text-gray-400">Graded</span>
                        <span className="font-medium text-gray-900 dark:text-white">
                          {stats.graded_count} / {stats.total_candidates} ({(stats.total_candidates > 0 ? (stats.graded_count / stats.total_candidates * 100).toFixed(1) : 0)}%)
                        </span>
                      </div>
                      <div className="h-2 bg-gray-200 dark:bg-gray-700 rounded-full overflow-hidden">
                        <div 
                          className="h-full bg-purple-600 rounded-full transition-all"
                          style={{ width: `${stats.total_candidates > 0 ? (stats.graded_count / stats.total_candidates * 100) : 0}%` }}
                        />
                      </div>
                    </div>
                  </div>
                </div>
              </>
            )}
          </div>
        </div>
      </div>
    </div>
  );
}