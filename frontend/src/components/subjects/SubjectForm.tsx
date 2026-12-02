import { useState, useEffect, type FormEvent, type ChangeEvent } from 'react';
import type { SubjectCreateRequest, SubjectUpdateRequest, Subject } from '../../services/api';

interface SubjectFormProps {
  initialData?: Subject | null;
  onSubmit: (data: SubjectCreateRequest | SubjectUpdateRequest) => Promise<void>;
  onCancel: () => void;
  isSubmitting: boolean;
  isEditing: boolean;
}

const LEVELS = [100, 200, 300, 400, 500];
const SEMESTERS = [
  { value: 'first', label: 'First Semester' },
  { value: 'second', label: 'Second Semester' },
];

export function SubjectForm({ 
  initialData, 
  onSubmit, 
  onCancel, 
  isSubmitting, 
  isEditing 
}: SubjectFormProps) {
  const [formData, setFormData] = useState<SubjectCreateRequest | SubjectUpdateRequest>({
    title: '',
    code: '',
    faculty: '',
    department: '',
    level: 100,
    academic_session: '',
    semester: 'first',
    description: '',
    is_active: true,
  });
  const [errors, setErrors] = useState<Record<string, string>>({});

  useEffect(() => {
    if (initialData) {
      setFormData({
        title: initialData.title,
        code: initialData.code,
        faculty: initialData.faculty,
        department: initialData.department,
        level: initialData.level,
        academic_session: initialData.academic_session,
        semester: initialData.semester,
        description: initialData.description,
        is_active: initialData.is_active,
      });
      setErrors({});
    } else {
      setFormData({
        title: '',
        code: '',
        faculty: '',
        department: '',
        level: 100,
        academic_session: '',
        semester: 'first',
        description: '',
        is_active: true,
      });
      setErrors({});
    }
  }, [initialData, isEditing]);

  const validateField = (name: string, value: string | number | boolean): string | null => {
    switch (name) {
      case 'title':
        if (!value || (typeof value === 'string' && !value.trim())) return 'Course title is required';
        break;
      case 'code':
        if (!value || (typeof value === 'string' && !value.trim())) return 'Course code is required';
        break;
      case 'faculty':
        if (!value || (typeof value === 'string' && !value.trim())) return 'Faculty is required';
        break;
      case 'department':
        if (!value || (typeof value === 'string' && !value.trim())) return 'Department is required';
        break;
      case 'level':
        if (!LEVELS.includes(value as number)) return 'Invalid level';
        break;
      case 'academic_session':
        if (!value || (typeof value === 'string' && !value.trim())) return 'Academic session is required';
        break;
      case 'semester':
        if (!['first', 'second'].includes(value as string)) return 'Invalid semester';
        break;
    }
    return null;
  };

  const handleChange = (e: ChangeEvent<HTMLInputElement | HTMLSelectElement | HTMLTextAreaElement>) => {
    const { name, value, type } = e.target;
    const newValue = type === 'checkbox' ? (e.target as HTMLInputElement).checked : value;
    
    setFormData(prev => ({ ...prev, [name]: newValue }));
    
    // Clear error for this field when user types
    if (errors[name]) {
      const error = validateField(name, newValue);
      setErrors(prev => {
        if (error) return prev;
        const newErrors = { ...prev };
        delete newErrors[name];
        return newErrors;
      });
    }
  };

  const handleBlur = (e: ChangeEvent<HTMLInputElement | HTMLSelectElement | HTMLTextAreaElement>) => {
    const { name, value, type } = e.target;
    const newValue = type === 'checkbox' ? (e.target as HTMLInputElement).checked : value;
    const error = validateField(name, newValue);
    setErrors(prev => {
      const newErrors = { ...prev };
      if (error) {
        newErrors[name] = error;
      } else {
        delete newErrors[name];
      }
      return newErrors;
    });
  };

  const validateForm = (): boolean => {
    const newErrors: Record<string, string> = {};
    
    (Object.keys(formData) as Array<keyof typeof formData>).forEach(key => {
      const value = formData[key];
      if (value !== undefined) {
        const error = validateField(key, value);
        if (error) newErrors[key] = error;
      }
    });
    
    setErrors(newErrors);
    return Object.keys(newErrors).length === 0;
  };

  const handleSubmit = async (e: FormEvent) => {
    e.preventDefault();
    
    if (!validateForm()) return;
    if (isSubmitting) return;
    
    await onSubmit(formData);
  };

  return (
    <form onSubmit={handleSubmit} className="space-y-6" noValidate>
      <div className="grid grid-cols-1 lg:grid-cols-2 gap-6">
        {/* Course Title */}
        <div>
          <label htmlFor="title" className="block text-sm font-medium text-gray-700 dark:text-gray-300 mb-1.5">
            Course Title <span className="text-red-500">*</span>
          </label>
          <input
            type="text"
            id="title"
            name="title"
            value={formData.title}
            onChange={handleChange}
            onBlur={handleBlur}
            disabled={isSubmitting}
            className={`w-full px-4 py-3 border rounded-lg bg-white dark:bg-gray-700 text-gray-900 dark:text-white placeholder-gray-400 focus:outline-none focus:ring-2 focus:ring-blue-500 focus:border-transparent disabled:opacity-50 disabled:cursor-not-allowed transition-colors ${
              errors.title ? 'border-red-500 focus:ring-red-500' : 'border-gray-300 dark:border-gray-600'
            }`}
            placeholder="e.g., Introduction to Computer Science"
            aria-invalid={errors.title ? 'true' : 'false'}
            aria-describedby={errors.title ? 'title-error' : undefined}
          />
          {errors.title && (
            <p id="title-error" className="mt-1 text-sm text-red-600 dark:text-red-400" role="alert">{errors.title}</p>
          )}
        </div>

        {/* Course Code */}
        <div>
          <label htmlFor="code" className="block text-sm font-medium text-gray-700 dark:text-gray-300 mb-1.5">
            Course Code <span className="text-red-500">*</span>
          </label>
          <input
            type="text"
            id="code"
            name="code"
            value={formData.code}
            onChange={handleChange}
            onBlur={handleBlur}
            disabled={isSubmitting}
            className={`w-full px-4 py-3 border rounded-lg bg-white dark:bg-gray-700 text-gray-900 dark:text-white placeholder-gray-400 focus:outline-none focus:ring-2 focus:ring-blue-500 focus:border-transparent disabled:opacity-50 disabled:cursor-not-allowed transition-colors ${
              errors.code ? 'border-red-500 focus:ring-red-500' : 'border-gray-300 dark:border-gray-600'
            }`}
            placeholder="e.g., CSC101"
            aria-invalid={errors.code ? 'true' : 'false'}
            aria-describedby={errors.code ? 'code-error' : undefined}
          />
          {errors.code && (
            <p id="code-error" className="mt-1 text-sm text-red-600 dark:text-red-400" role="alert">{errors.code}</p>
          )}
        </div>

        {/* Faculty */}
        <div>
          <label htmlFor="faculty" className="block text-sm font-medium text-gray-700 dark:text-gray-300 mb-1.5">
            Faculty <span className="text-red-500">*</span>
          </label>
          <input
            type="text"
            id="faculty"
            name="faculty"
            value={formData.faculty}
            onChange={handleChange}
            onBlur={handleBlur}
            disabled={isSubmitting}
            className={`w-full px-4 py-3 border rounded-lg bg-white dark:bg-gray-700 text-gray-900 dark:text-white placeholder-gray-400 focus:outline-none focus:ring-2 focus:ring-blue-500 focus:border-transparent disabled:opacity-50 disabled:cursor-not-allowed transition-colors ${
              errors.faculty ? 'border-red-500 focus:ring-red-500' : 'border-gray-300 dark:border-gray-600'
            }`}
            placeholder="e.g., Faculty of Science"
            aria-invalid={errors.faculty ? 'true' : 'false'}
            aria-describedby={errors.faculty ? 'faculty-error' : undefined}
          />
          {errors.faculty && (
            <p id="faculty-error" className="mt-1 text-sm text-red-600 dark:text-red-400" role="alert">{errors.faculty}</p>
          )}
        </div>

        {/* Department */}
        <div>
          <label htmlFor="department" className="block text-sm font-medium text-gray-700 dark:text-gray-300 mb-1.5">
            Department <span className="text-red-500">*</span>
          </label>
          <input
            type="text"
            id="department"
            name="department"
            value={formData.department}
            onChange={handleChange}
            onBlur={handleBlur}
            disabled={isSubmitting}
            className={`w-full px-4 py-3 border rounded-lg bg-white dark:bg-gray-700 text-gray-900 dark:text-white placeholder-gray-400 focus:outline-none focus:ring-2 focus:ring-blue-500 focus:border-transparent disabled:opacity-50 disabled:cursor-not-allowed transition-colors ${
              errors.department ? 'border-red-500 focus:ring-red-500' : 'border-gray-300 dark:border-gray-600'
            }`}
            placeholder="e.g., Computer Science"
            aria-invalid={errors.department ? 'true' : 'false'}
            aria-describedby={errors.department ? 'department-error' : undefined}
          />
          {errors.department && (
            <p id="department-error" className="mt-1 text-sm text-red-600 dark:text-red-400" role="alert">{errors.department}</p>
          )}
        </div>

        {/* Level */}
        <div>
          <label htmlFor="level" className="block text-sm font-medium text-gray-700 dark:text-gray-300 mb-1.5">
            Level <span className="text-red-500">*</span>
          </label>
          <select
            id="level"
            name="level"
            value={formData.level}
            onChange={handleChange}
            onBlur={handleBlur}
            disabled={isSubmitting}
            className={`w-full px-4 py-3 border rounded-lg bg-white dark:bg-gray-700 text-gray-900 dark:text-white focus:outline-none focus:ring-2 focus:ring-blue-500 focus:border-transparent disabled:opacity-50 disabled:cursor-not-allowed transition-colors ${
              errors.level ? 'border-red-500 focus:ring-red-500' : 'border-gray-300 dark:border-gray-600'
            }`}
            aria-invalid={errors.level ? 'true' : 'false'}
            aria-describedby={errors.level ? 'level-error' : undefined}
          >
            {LEVELS.map(level => (
              <option key={level} value={level}>{level} Level</option>
            ))}
          </select>
          {errors.level && (
            <p id="level-error" className="mt-1 text-sm text-red-600 dark:text-red-400" role="alert">{errors.level}</p>
          )}
        </div>

        {/* Academic Session */}
        <div>
          <label htmlFor="academic_session" className="block text-sm font-medium text-gray-700 dark:text-gray-300 mb-1.5">
            Academic Session <span className="text-red-500">*</span>
          </label>
          <input
            type="text"
            id="academic_session"
            name="academic_session"
            value={formData.academic_session}
            onChange={handleChange}
            onBlur={handleBlur}
            disabled={isSubmitting}
            className={`w-full px-4 py-3 border rounded-lg bg-white dark:bg-gray-700 text-gray-900 dark:text-white placeholder-gray-400 focus:outline-none focus:ring-2 focus:ring-blue-500 focus:border-transparent disabled:opacity-50 disabled:cursor-not-allowed transition-colors ${
              errors.academic_session ? 'border-red-500 focus:ring-red-500' : 'border-gray-300 dark:border-gray-600'
            }`}
            placeholder="e.g., 2026/2027"
            aria-invalid={errors.academic_session ? 'true' : 'false'}
            aria-describedby={errors.academic_session ? 'academic_session-error' : undefined}
          />
          {errors.academic_session && (
            <p id="academic_session-error" className="mt-1 text-sm text-red-600 dark:text-red-400" role="alert">{errors.academic_session}</p>
          )}
        </div>

        {/* Semester */}
        <div>
          <label htmlFor="semester" className="block text-sm font-medium text-gray-700 dark:text-gray-300 mb-1.5">
            Semester <span className="text-red-500">*</span>
          </label>
          <select
            id="semester"
            name="semester"
            value={formData.semester}
            onChange={handleChange}
            onBlur={handleBlur}
            disabled={isSubmitting}
            className={`w-full px-4 py-3 border rounded-lg bg-white dark:bg-gray-700 text-gray-900 dark:text-white focus:outline-none focus:ring-2 focus:ring-blue-500 focus:border-transparent disabled:opacity-50 disabled:cursor-not-allowed transition-colors ${
              errors.semester ? 'border-red-500 focus:ring-red-500' : 'border-gray-300 dark:border-gray-600'
            }`}
            aria-invalid={errors.semester ? 'true' : 'false'}
            aria-describedby={errors.semester ? 'semester-error' : undefined}
          >
            {SEMESTERS.map(s => (
              <option key={s.value} value={s.value}>{s.label}</option>
            ))}
          </select>
          {errors.semester && (
            <p id="semester-error" className="mt-1 text-sm text-red-600 dark:text-red-400" role="alert">{errors.semester}</p>
          )}
        </div>

        {/* Is Active (only for editing) */}
        {isEditing && (
          <div className="flex items-center">
            <input
              type="checkbox"
              id="is_active"
              name="is_active"
              checked={formData.is_active ?? true}
              onChange={handleChange}
              disabled={isSubmitting}
              className="w-4 h-4 text-blue-600 bg-gray-100 dark:bg-gray-700 border-gray-300 dark:border-gray-600 rounded focus:ring-2 focus:ring-blue-500 focus:ring-offset-2 dark:focus:ring-offset-gray-800"
            />
            <label htmlFor="is_active" className="ml-2 block text-sm font-medium text-gray-700 dark:text-gray-300">
              Active
            </label>
          </div>
        )}
      </div>

      {/* Description */}
      <div>
        <label htmlFor="description" className="block text-sm font-medium text-gray-700 dark:text-gray-300 mb-1.5">
          Description (Optional)
        </label>
        <textarea
          id="description"
          name="description"
          value={formData.description}
          onChange={handleChange}
          disabled={isSubmitting}
          rows={4}
          className={`w-full px-4 py-3 border rounded-lg bg-white dark:bg-gray-700 text-gray-900 dark:text-white placeholder-gray-400 focus:outline-none focus:ring-2 focus:ring-blue-500 focus:border-transparent disabled:opacity-50 disabled:cursor-not-allowed transition-colors ${
            'border-gray-300 dark:border-gray-600'
          }`}
          placeholder="Enter a brief description of the course..."
        />
      </div>

      {/* Action Buttons */}
      <div className="flex items-center justify-end gap-4 pt-4 border-t border-gray-200 dark:border-gray-700">
        <button
          type="button"
          onClick={onCancel}
          disabled={isSubmitting}
          className="px-4 py-2 text-sm font-medium text-gray-700 dark:text-gray-200 bg-gray-100 dark:bg-gray-700 rounded-lg hover:bg-gray-200 dark:hover:bg-gray-600 transition-colors disabled:opacity-50"
        >
          Cancel
        </button>
        <button
          type="submit"
          disabled={isSubmitting}
          className="px-4 py-2 text-sm font-medium text-white bg-blue-600 rounded-lg hover:bg-blue-700 transition-colors disabled:opacity-50 disabled:cursor-not-allowed flex items-center gap-2"
        >
          {isSubmitting ? (
            <>
              <svg className="animate-spin h-5 w-5" viewBox="0 0 24 24">
                <circle className="opacity-25" cx="12" cy="12" r="10" stroke="currentColor" strokeWidth="4" fill="none" />
                <path className="opacity-75" fill="currentColor" d="M4 12a8 8 0 018-8V0C5.373 0 0 5.373 0 12h4zm2 5.291A7.962 7.962 0 014 12H0c0 3.042 1.135 5.824 3 7.938l3-2.647z" />
              </svg>
              {isEditing ? 'Updating...' : 'Creating...'}
            </>
          ) : (
            isEditing ? 'Update Subject' : 'Create Subject'
          )}
        </button>
      </div>
    </form>
  );
}