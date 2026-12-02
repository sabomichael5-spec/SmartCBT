import { useState, useEffect } from 'react';
import { api, type Subject, type Student, type Examination, type ExaminationCreateRequest, type ExaminationUpdateRequest } from '../../services/api';

interface ExaminationFormProps {
  initialData?: Examination | null;
  onSubmit: (data: ExaminationCreateRequest | ExaminationUpdateRequest) => void;
  onCancel: () => void;
  isEditing?: boolean;
}

export function ExaminationForm({ initialData, onSubmit, onCancel, isEditing }: ExaminationFormProps) {
  const [subjects, setSubjects] = useState<Subject[]>([]);
  const [students, setStudents] = useState<Student[]>([]);
  const [loading, setLoading] = useState(false);
  const [subjectLoading, setSubjectLoading] = useState(true);
  const [studentLoading, setStudentLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);
  const [searchQuery, setSearchQuery] = useState('');
  const [questionSearch, setQuestionSearch] = useState('');

  const [formData, setFormData] = useState({
    title: '',
    description: '',
    instructions: '',
    subject: '',
    exam_date: '',
    start_time: '',
    end_time: '',
    duration_minutes: 60,
    shuffle_questions: true,
    shuffle_options: true,
    max_attempts: 1,
    show_score_immediately: false,
    access_code: '',
    questions: [] as Array<{ question_id: string; order: number; marks: string }>,
    eligible_student_ids: [] as string[],
  });

  const [showQuestionSelector, setShowQuestionSelector] = useState(false);
  const [availableQuestions, setAvailableQuestions] = useState<Array<{id: string; text: string; type: string; marks: string}>>([]);
  const [questionLoading, setQuestionLoading] = useState(false);

  useEffect(() => {
    fetchSubjects();
    fetchStudents();
  }, []);

  useEffect(() => {
    if (initialData) {
      setFormData({
        title: initialData.title,
        description: initialData.description,
        instructions: initialData.instructions,
        subject: initialData.subject.toString(),
        exam_date: initialData.exam_date,
        start_time: initialData.start_time.slice(0, 5),
        end_time: initialData.end_time.slice(0, 5),
        duration_minutes: initialData.duration_minutes,
        shuffle_questions: initialData.shuffle_questions,
        shuffle_options: initialData.shuffle_options,
        max_attempts: initialData.max_attempts,
        show_score_immediately: initialData.show_score_immediately,
        access_code: initialData.access_code,
        questions: initialData.examination_questions?.map(q => ({
          question_id: q.question,
          order: q.order,
          marks: q.marks
        })) || [],
        eligible_student_ids: initialData.candidate_accesses
          ?.filter(c => c.is_eligible)
          .map(c => c.student) || [],
      });
      
      // Fetch questions for selected subject
      if (initialData.subject) {
        fetchQuestionsForSubject(initialData.subject.toString());
      }
    } else {
      // Set default date to tomorrow
      const tomorrow = new Date();
      tomorrow.setDate(tomorrow.getDate() + 1);
      setFormData(prev => ({
        ...prev,
        exam_date: tomorrow.toISOString().split('T')[0],
        start_time: '09:00',
        end_time: '10:00',
      }));
    }
  }, [initialData]);

  useEffect(() => {
    if (formData.subject) {
      fetchQuestionsForSubject(formData.subject);
    } else {
      setAvailableQuestions([]);
    }
  }, [formData.subject]);

  const fetchSubjects = async () => {
    setSubjectLoading(true);
    try {
      const response = await api.getSubjects({ is_active: 'true' });
      if (response.data) {
        setSubjects(response.data.subjects);
      }
    } catch (err) {
      console.error('Failed to fetch subjects:', err);
    } finally {
      setSubjectLoading(false);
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

  const fetchQuestionsForSubject = async (subjectId: string) => {
    setQuestionLoading(true);
    try {
      const response = await api.getQuestions({ subject: subjectId, is_active: 'true' });
      if (response.data) {
        setAvailableQuestions(response.data.questions.map(q => ({
          id: q.id,
          text: q.question_text,
          type: q.question_type,
          marks: q.marks.toString()
        })));
      }
    } catch (err) {
      console.error('Failed to fetch questions:', err);
    } finally {
      setQuestionLoading(false);
    }
  };

  const handleChange = (field: string, value: any) => {
    setFormData(prev => ({ ...prev, [field]: value }));
  };

  const handleQuestionSelect = (question: { id: string; text: string; type: string; marks: string }) => {
    const exists = formData.questions.some(q => q.question_id === question.id);
    if (exists) {
      alert('This question is already added');
      return;
    }
    setFormData(prev => ({
      ...prev,
      questions: [...prev.questions, {
        question_id: question.id,
        order: prev.questions.length,
        marks: question.marks
      }]
    }));
    setShowQuestionSelector(false);
  };

  const removeQuestion = (index: number) => {
    setFormData(prev => ({
      ...prev,
      questions: prev.questions.filter((_, i) => i !== index)
    }));
  };

  const updateQuestionMarks = (index: number, marks: string) => {
    setFormData(prev => ({
      ...prev,
      questions: prev.questions.map((q, i) => i === index ? { ...q, marks } : q)
    }));
  };

  const moveQuestion = (index: number, direction: 'up' | 'down') => {
    setFormData(prev => {
      const newQuestions = [...prev.questions];
      const targetIndex = direction === 'up' ? index - 1 : index + 1;
      if (targetIndex < 0 || targetIndex >= newQuestions.length) return prev;
      [newQuestions[index], newQuestions[targetIndex]] = [newQuestions[targetIndex], newQuestions[index]];
      return {
        ...prev,
        questions: newQuestions.map((q, i) => ({ ...q, order: i }))
      };
    });
  };

  const handleStudentToggle = (studentId: string) => {
    setFormData(prev => {
      const ids = prev.eligible_student_ids;
      if (ids.includes(studentId)) {
        return { ...prev, eligible_student_ids: ids.filter(id => id !== studentId) };
      } else {
        return { ...prev, eligible_student_ids: [...ids, studentId] };
      }
    });
  };

  const validateForm = (): boolean => {
    if (!formData.title.trim()) {
      setError('Examination title is required');
      return false;
    }
    if (!formData.subject) {
      setError('Subject is required');
      return false;
    }
    if (!formData.exam_date) {
      setError('Examination date is required');
      return false;
    }
    if (!formData.start_time || !formData.end_time) {
      setError('Start and end times are required');
      return false;
    }
    if (formData.start_time >= formData.end_time) {
      setError('End time must be after start time');
      return false;
    }
    if (formData.duration_minutes < 1) {
      setError('Duration must be at least 1 minute');
      return false;
    }
    if (formData.questions.length === 0) {
      setError('At least one question is required');
      return false;
    }
    if (formData.eligible_student_ids.length === 0) {
      setError('At least one eligible student is required');
      return false;
    }
    setError(null);
    return true;
  };

  const handleSubmit = (e: React.FormEvent) => {
    e.preventDefault();
    if (!validateForm()) return;
    onSubmit(formData);
  };

  const totalMarks = formData.questions.reduce((sum, q) => sum + parseFloat(q.marks || '0'), 0);

  return (
    <form onSubmit={handleSubmit} className="space-y-6">
      {error && (
        <div className="p-4 bg-red-50 dark:bg-red-900/30 border border-red-200 dark:border-red-800 rounded-lg text-red-700 dark:text-red-300 text-sm">
          {error}
        </div>
      )}

      {/* Basic Information */}
      <div className="border border-gray-200 dark:border-gray-700 rounded-lg p-6">
        <h3 className="text-lg font-semibold text-gray-900 dark:text-white mb-4">Basic Information</h3>
        <div className="grid grid-cols-1 md:grid-cols-2 gap-4">
          <div>
            <label className="block text-sm font-medium text-gray-700 dark:text-gray-300 mb-1">
              Examination Title *
            </label>
            <input
              type="text"
              value={formData.title}
              onChange={(e) => handleChange('title', e.target.value)}
              className="w-full px-4 py-2 border border-gray-300 dark:border-gray-600 rounded-lg bg-white dark:bg-gray-700 text-gray-900 dark:text-white focus:outline-none focus:ring-2 focus:ring-blue-500"
              placeholder="e.g., Midterm Examination - Computer Science 101"
            />
          </div>
          <div>
            <label className="block text-sm font-medium text-gray-700 dark:text-gray-300 mb-1">
              Subject *
            </label>
            <select
              value={formData.subject}
              onChange={(e) => handleChange('subject', e.target.value)}
              className="w-full px-4 py-2 border border-gray-300 dark:border-gray-600 rounded-lg bg-white dark:bg-gray-700 text-gray-900 dark:text-white focus:outline-none focus:ring-2 focus:ring-blue-500"
              disabled={isEditing}
            >
              <option value="">Select a subject</option>
              {subjectLoading ? (
                <option value="" disabled>Loading...</option>
              ) : (
                subjects.map(s => (
                  <option key={s.id} value={s.id.toString()}>
                    {s.code} - {s.title} ({s.level} Level, {s.semester} Semester)
                  </option>
                ))
              )}
            </select>
          </div>
        </div>

        <div className="mt-4">
          <label className="block text-sm font-medium text-gray-700 dark:text-gray-300 mb-1">
            Description
          </label>
          <textarea
            value={formData.description}
            onChange={(e) => handleChange('description', e.target.value)}
            rows={3}
            className="w-full px-4 py-2 border border-gray-300 dark:border-gray-600 rounded-lg bg-white dark:bg-gray-700 text-gray-900 dark:text-white focus:outline-none focus:ring-2 focus:ring-blue-500"
            placeholder="Optional description of the examination..."
          />
        </div>

        <div className="mt-4">
          <label className="block text-sm font-medium text-gray-700 dark:text-gray-300 mb-1">
            Instructions for Students
          </label>
          <textarea
            value={formData.instructions}
            onChange={(e) => handleChange('instructions', e.target.value)}
            rows={4}
            className="w-full px-4 py-2 border border-gray-300 dark:border-gray-600 rounded-lg bg-white dark:bg-gray-700 text-gray-900 dark:text-white focus:outline-none focus:ring-2 focus:ring-blue-500"
            placeholder="Instructions that students will see before starting the examination..."
          />
        </div>
      </div>

      {/* Schedule */}
      <div className="border border-gray-200 dark:border-gray-700 rounded-lg p-6">
        <h3 className="text-lg font-semibold text-gray-900 dark:text-white mb-4">Schedule & Duration</h3>
        <div className="grid grid-cols-1 md:grid-cols-3 gap-4">
          <div>
            <label className="block text-sm font-medium text-gray-700 dark:text-gray-300 mb-1">
              Examination Date *
            </label>
            <input
              type="date"
              value={formData.exam_date}
              onChange={(e) => handleChange('exam_date', e.target.value)}
              className="w-full px-4 py-2 border border-gray-300 dark:border-gray-600 rounded-lg bg-white dark:bg-gray-700 text-gray-900 dark:text-white focus:outline-none focus:ring-2 focus:ring-blue-500"
            />
          </div>
          <div>
            <label className="block text-sm font-medium text-gray-700 dark:text-gray-300 mb-1">
              Start Time *
            </label>
            <input
              type="time"
              value={formData.start_time}
              onChange={(e) => handleChange('start_time', e.target.value)}
              className="w-full px-4 py-2 border border-gray-300 dark:border-gray-600 rounded-lg bg-white dark:bg-gray-700 text-gray-900 dark:text-white focus:outline-none focus:ring-2 focus:ring-blue-500"
            />
          </div>
          <div>
            <label className="block text-sm font-medium text-gray-700 dark:text-gray-300 mb-1">
              End Time *
            </label>
            <input
              type="time"
              value={formData.end_time}
              onChange={(e) => handleChange('end_time', e.target.value)}
              className="w-full px-4 py-2 border border-gray-300 dark:border-gray-600 rounded-lg bg-white dark:bg-gray-700 text-gray-900 dark:text-white focus:outline-none focus:ring-2 focus:ring-blue-500"
            />
          </div>
          <div>
            <label className="block text-sm font-medium text-gray-700 dark:text-gray-300 mb-1">
              Duration (minutes) *
            </label>
            <input
              type="number"
              min="1"
              max="480"
              value={formData.duration_minutes}
              onChange={(e) => handleChange('duration_minutes', parseInt(e.target.value) || 0)}
              className="w-full px-4 py-2 border border-gray-300 dark:border-gray-600 rounded-lg bg-white dark:bg-gray-700 text-gray-900 dark:text-white focus:outline-none focus:ring-2 focus:ring-blue-500"
            />
          </div>
        </div>
      </div>

      {/* Configuration */}
      <div className="border border-gray-200 dark:border-gray-700 rounded-lg p-6">
        <h3 className="text-lg font-semibold text-gray-900 dark:text-white mb-4">Configuration</h3>
        <div className="grid grid-cols-1 md:grid-cols-2 gap-4">
          <div>
            <label className="block text-sm font-medium text-gray-700 dark:text-gray-300 mb-1">
              Max Attempts
            </label>
            <input
              type="number"
              min="1"
              max="10"
              value={formData.max_attempts}
              onChange={(e) => handleChange('max_attempts', parseInt(e.target.value) || 1)}
              className="w-full px-4 py-2 border border-gray-300 dark:border-gray-600 rounded-lg bg-white dark:bg-gray-700 text-gray-900 dark:text-white focus:outline-none focus:ring-2 focus:ring-blue-500"
            />
          </div>
          <div>
            <label className="block text-sm font-medium text-gray-700 dark:text-gray-300 mb-1">
              Access Code (Optional)
            </label>
            <input
              type="text"
              value={formData.access_code}
              onChange={(e) => handleChange('access_code', e.target.value)}
              className="w-full px-4 py-2 border border-gray-300 dark:border-gray-600 rounded-lg bg-white dark:bg-gray-700 text-gray-900 dark:text-white focus:outline-none focus:ring-2 focus:ring-blue-500"
              placeholder="Leave blank for no access code"
            />
          </div>
        </div>

        <div className="mt-4 space-y-3">
          <label className="flex items-center gap-3 cursor-pointer">
            <input
              type="checkbox"
              checked={formData.shuffle_questions}
              onChange={(e) => handleChange('shuffle_questions', e.target.checked)}
              className="w-4 h-4 text-green-600 border-gray-300 rounded focus:ring-green-500"
            />
            <span className="text-sm text-gray-700 dark:text-gray-300">Shuffle question order</span>
          </label>
          <label className="flex items-center gap-3 cursor-pointer">
            <input
              type="checkbox"
              checked={formData.shuffle_options}
              onChange={(e) => handleChange('shuffle_options', e.target.checked)}
              className="w-4 h-4 text-green-600 border-gray-300 rounded focus:ring-green-500"
            />
            <span className="text-sm text-gray-700 dark:text-gray-300">Shuffle answer options</span>
          </label>
          <label className="flex items-center gap-3 cursor-pointer">
            <input
              type="checkbox"
              checked={formData.show_score_immediately}
              onChange={(e) => handleChange('show_score_immediately', e.target.checked)}
              className="w-4 h-4 text-green-600 border-gray-300 rounded focus:ring-green-500"
            />
            <span className="text-sm text-gray-700 dark:text-gray-300">Show score immediately after submission</span>
          </label>
        </div>
      </div>

      {/* Questions */}
      <div className="border border-gray-200 dark:border-gray-700 rounded-lg p-6">
        <div className="flex items-center justify-between mb-4">
          <h3 className="text-lg font-semibold text-gray-900 dark:text-white">
            Questions ({formData.questions.length}) - Total Marks: {totalMarks.toFixed(2)}
          </h3>
          <button
            type="button"
            onClick={() => setShowQuestionSelector(true)}
            className="px-4 py-2 bg-green-600 hover:bg-green-700 text-white text-sm font-medium rounded-lg transition-colors"
          >
            Add Questions
          </button>
        </div>

        {formData.questions.length === 0 ? (
          <div className="text-center py-8 text-gray-500 dark:text-gray-400">
            <svg className="w-12 h-12 mx-auto mb-4 opacity-50" fill="none" stroke="currentColor" viewBox="0 0 24 24">
              <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M9 5H7a2 2 0 00-2 2v12a2 2 0 002 2h10a2 2 0 002-2V7a2 2 0 00-2-2h-2M9 5a2 2 0 002 2h2a2 2 0 002-2M9 5a2 2 0 012-2h2a2 2 0 012 2m-6 9l2 2 4-4" />
            </svg>
            <p>No questions added yet. Click "Add Questions" to select from the question bank.</p>
          </div>
        ) : (
          <div className="space-y-2 max-h-96 overflow-y-auto">
            {formData.questions.map((q, index) => {
              const question = availableQuestions.find(aq => aq.id === q.question_id);
              return (
                <div key={q.question_id} className="flex items-center gap-3 p-3 bg-gray-50 dark:bg-gray-700/50 rounded-lg">
                  <button
                    type="button"
                    onClick={() => moveQuestion(index, 'up')}
                    disabled={index === 0}
                    className="p-1 text-gray-400 hover:text-gray-600 dark:hover:text-gray-300 disabled:opacity-50"
                  >
                    <svg className="w-5 h-5" fill="none" stroke="currentColor" viewBox="0 0 24 24">
                      <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M5 10l7-7m0 0l7 7m-7-7v18" />
                    </svg>
                  </button>
                  <span className="w-8 text-center text-sm font-medium text-gray-900 dark:text-white">
                    {index + 1}
                  </span>
                  <div className="flex-1 min-w-0">
                    <p className="text-sm font-medium text-gray-900 dark:text-white truncate">
                      {question?.text || 'Loading...'}
                    </p>
                    <p className="text-xs text-gray-500 dark:text-gray-400">
                      {question?.type} • {question?.marks} marks
                    </p>
                  </div>
                  <div className="flex items-center gap-2">
                    <input
                      type="number"
                      min="0.01"
                      step="0.5"
                      value={q.marks}
                      onChange={(e) => updateQuestionMarks(index, e.target.value)}
                      className="w-20 px-2 py-1 border border-gray-300 dark:border-gray-600 rounded bg-white dark:bg-gray-700 text-gray-900 dark:text-white text-sm focus:outline-none focus:ring-2 focus:ring-blue-500"
                    />
                    <span className="text-sm text-gray-500 dark:text-gray-400">marks</span>
                    <button
                      type="button"
                      onClick={() => removeQuestion(index)}
                      className="p-2 text-red-500 hover:text-red-700 rounded-lg hover:bg-red-50 dark:hover:bg-red-900/20 transition-colors"
                    >
                      <svg className="w-5 h-5" fill="none" stroke="currentColor" viewBox="0 0 24 24">
                        <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M6 18L18 6M6 6l12 12" />
                      </svg>
                    </button>
                    <button
                      type="button"
                      onClick={() => moveQuestion(index, 'down')}
                      disabled={index === formData.questions.length - 1}
                      className="p-1 text-gray-400 hover:text-gray-600 dark:hover:text-gray-300 disabled:opacity-50"
                    >
                      <svg className="w-5 h-5" fill="none" stroke="currentColor" viewBox="0 0 24 24">
                        <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M19 14l-7 7m0 0l-7-7m7 7V4" />
                      </svg>
                    </button>
                  </div>
                </div>
              );
            })}
          </div>
        )}
      </div>

      {/* Eligible Students */}
      <div className="border border-gray-200 dark:border-gray-700 rounded-lg p-6">
        <h3 className="text-lg font-semibold text-gray-900 dark:text-white mb-4">
          Eligible Students ({formData.eligible_student_ids.length} selected)
        </h3>
        
        <div className="mb-4">
          <input
            type="text"
            placeholder="Search students..."
            className="w-full px-4 py-2 border border-gray-300 dark:border-gray-600 rounded-lg bg-white dark:bg-gray-700 text-gray-900 dark:text-white focus:outline-none focus:ring-2 focus:ring-blue-500"
            onChange={(e) => setSearchQuery(e.target.value)}
          />
        </div>

        <div className="max-h-64 overflow-y-auto space-y-2">
          {studentLoading ? (
            <div className="text-center py-4 text-gray-500">Loading students...</div>
          ) : students.length === 0 ? (
            <div className="text-center py-4 text-gray-500">No students found</div>
          ) : (
            students
              .filter(student => 
                student.full_name.toLowerCase().includes(searchQuery.toLowerCase()) ||
                student.matric_number.toLowerCase().includes(searchQuery.toLowerCase()) ||
                student.department.toLowerCase().includes(searchQuery.toLowerCase())
              )
              .map(student => (
              <label
                key={student.id}
                className="flex items-center gap-3 p-3 bg-gray-50 dark:bg-gray-700/50 rounded-lg cursor-pointer hover:bg-gray-100 dark:hover:bg-gray-700"
              >
                <input
                  type="checkbox"
                  checked={formData.eligible_student_ids.includes(student.id.toString())}
                  onChange={() => handleStudentToggle(student.id.toString())}
                  className="w-4 h-4 text-green-600 border-gray-300 rounded focus:ring-green-500"
                />
                <div className="flex-1 min-w-0">
                  <p className="font-medium text-gray-900 dark:text-white truncate">
                    {student.full_name}
                  </p>
                  <p className="text-sm text-gray-500 dark:text-gray-400">
                    {student.matric_number} • {student.department} • {student.level} Level
                  </p>
                </div>
              </label>
            ))
          )}
        </div>
      </div>

      {/* Actions */}
      <div className="flex justify-end gap-4 pt-4 border-t border-gray-200 dark:border-gray-700">
        <button
          type="button"
          onClick={onCancel}
          className="px-6 py-2 text-gray-700 dark:text-gray-200 bg-gray-100 dark:bg-gray-700 rounded-lg hover:bg-gray-200 dark:hover:bg-gray-600 font-medium transition-colors"
        >
          Cancel
        </button>
        <button
          type="submit"
          disabled={loading}
          className="px-6 py-2 bg-green-600 hover:bg-green-700 disabled:bg-green-400 text-white font-medium rounded-lg transition-colors"
        >
          {loading ? 'Saving...' : (isEditing ? 'Update Examination' : 'Create Examination')}
        </button>
      </div>

      {/* Question Selector Modal */}
      {showQuestionSelector && (
        <div className="fixed inset-0 z-50 overflow-y-auto">
          <div className="flex min-h-full items-center justify-center p-4">
            <div className="fixed inset-0 bg-black/50" onClick={() => setShowQuestionSelector(false)} />
            <div className="relative bg-white dark:bg-gray-800 rounded-xl shadow-xl max-w-3xl w-full max-h-[80vh] overflow-hidden">
              <div className="flex items-center justify-between p-4 border-b border-gray-200 dark:border-gray-700 sticky top-0 bg-white dark:bg-gray-800 z-10">
                <h3 className="text-lg font-semibold text-gray-900 dark:text-white">Select Questions</h3>
                <button
                  onClick={() => setShowQuestionSelector(false)}
                  className="p-2 text-gray-400 hover:text-gray-600"
                >
                  <svg className="w-6 h-6" fill="none" stroke="currentColor" viewBox="0 0 24 24">
                    <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M6 18L18 6M6 6l12 12" />
                  </svg>
                </button>
              </div>
              <div className="p-4 border-b border-gray-200 dark:border-gray-700">
                <input
                  type="text"
                  placeholder="Search questions..."
                  className="w-full px-4 py-2 border border-gray-300 dark:border-gray-600 rounded-lg bg-white dark:bg-gray-700 text-gray-900 dark:text-white focus:outline-none focus:ring-2 focus:ring-blue-500"
                  onChange={(e) => setQuestionSearch(e.target.value)}
                />
              </div>
              <div className="max-h-96 overflow-y-auto p-4">
                {questionLoading ? (
                  <div className="text-center py-8">Loading questions...</div>
                ) : availableQuestions.length === 0 ? (
                  <div className="text-center py-8 text-gray-500">No questions available for this subject</div>
                ) : (
                  availableQuestions
                    .filter(q => 
                      !formData.questions.some(fq => fq.question_id === q.id) &&
                      q.text.toLowerCase().includes(questionSearch.toLowerCase())
                    )
                    .map(q => (
                      <button
                        key={q.id}
                        type="button"
                        onClick={() => handleQuestionSelect(q)}
                        className="w-full text-left p-3 border border-gray-200 dark:border-gray-700 rounded-lg hover:bg-gray-50 dark:hover:bg-gray-700/50 transition-colors"
                      >
                        <p className="font-medium text-gray-900 dark:text-white">{q.text}</p>
                        <p className="text-sm text-gray-500 dark:text-gray-400">
                          {q.type} • {q.marks} marks
                        </p>
                      </button>
                    ))
                )}
              </div>
            </div>
          </div>
        </div>
      )}
    </form>
  );
}