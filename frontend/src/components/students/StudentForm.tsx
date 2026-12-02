import { useState, useEffect, type FormEvent, type ChangeEvent } from 'react';
import type { StudentCreateRequest, StudentUpdateRequest, Student } from '../../services/api';

interface StudentFormProps {
  initialData?: Student | null;
  onSubmit: (data: StudentCreateRequest | StudentUpdateRequest) => Promise<void>;
  onCancel: () => void;
  isSubmitting: boolean;
  isEditing: boolean;
}

const LEVELS = [100, 200, 300, 400, 500];

export function StudentForm({ 
  initialData, 
  onSubmit, 
  onCancel, 
  isSubmitting, 
  isEditing 
}: StudentFormProps) {
  const [formData, setFormData] = useState<StudentCreateRequest | StudentUpdateRequest>({
    full_name: '',
    matric_number: '',
    department: '',
    level: 100,
    programme: '',
    academic_session: '',
    campus: '',
    is_active: true,
  });
  const [errors, setErrors] = useState<Record<string, string>>({});

  useEffect(() => {
    if (initialData) {
      setFormData({
        full_name: initialData.full_name,
        matric_number: initialData.matric_number,
        department: initialData.department,
        level: initialData.level,
        programme: initialData.programme,
        academic_session: initialData.academic_session,
        campus: initialData.campus,
        is_active: initialData.is_active,
      });
      setErrors({});
    } else {
      setFormData({
        full_name: '',
        matric_number: '',
        department: '',
        level: 100,
        programme: '',
        academic_session: '',
        campus: '',
        is_active: true,
      });
      setErrors({});
    }
  }, [initialData, isEditing]);

  const validateField = (name: string, value: string | number | boolean): string | null => {
    switch (name) {
      case 'full_name':
        if (!value || (typeof value === 'string' && !value.trim())) return 'Full name is required';
        break;
      case 'matric_number':
        if (!value || (typeof value === 'string' && !value.trim())) return 'Matriculation number is required';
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
        {/* Full Name */}
        <div>
          <label htmlFor="full_name" className="block text-sm font-medium text-gray-700 dark:text-gray-300 mb-1.5">
            Full Name <span className="text-red-500">*</span>
          </label>
          <input
            type="text"
            id="full_name"
            name="full_name"
            value={formData.full_name}
            onChange={handleChange}
            onBlur={handleBlur}
            disabled={isSubmitting}
            className={`w-full px-4 py-3 border rounded-lg bg-white dark:bg-gray-700 text-gray-900 dark:text-white placeholder-gray-400 focus:outline-none focus:ring-2 focus:ring-blue-500 focus:border-transparent disabled:opacity-50 disabled:cursor-not-allowed transition-colors ${
              errors.full_name ? 'border-red-500 focus:ring-red-500' : 'border-gray-300 dark:border-gray-600'
            }`}
            placeholder="e.g., John Doe"
            aria-invalid={errors.full_name ? 'true' : 'false'}
            aria-describedby={errors.full_name ? 'full_name-error' : undefined}
          />
          {errors.full_name && (
            <p id="full_name-error" className="mt-1 text-sm text-red-600 dark:text-red-400" role="alert">{errors.full_name}</p>
          )}
        </div>

        {/* Matric Number */}
        <div>
          <label htmlFor="matric_number" className="block text-sm font-medium text-gray-700 dark:text-gray-300 mb-1.5">
            Matriculation Number <span className="text-red-500">*</span>
          </label>
          <input
            type="text"
            id="matric_number"
            name="matric_number"
            value={formData.matric_number}
            onChange={handleChange}
            onBlur={handleBlur}
            disabled={isSubmitting}
            className={`w-full px-4 py-3 border rounded-lg bg-white dark:bg-gray-700 text-gray-900 dark:text-white placeholder-gray-400 focus:outline-none focus:ring-2 focus:ring-blue-500 focus:border-transparent disabled:opacity-50 disabled:cursor-not-allowed transition-colors ${
              errors.matric_number ? 'border-red-500 focus:ring-red-500' : 'border-gray-300 dark:border-gray-600'
            }`}
            placeholder="e.g., CSC2021001"
            aria-invalid={errors.matric_number ? 'true' : 'false'}
            aria-describedby={errors.matric_number ? 'matric_number-error' : undefined}
          />
          {errors.matric_number && (
            <p id="matric_number-error" className="mt-1 text-sm text-red-600 dark:text-red-400" role="alert">{errors.matric_number}</p>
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

        {/* Programme (Optional) */}
        <div>
          <label htmlFor="programme" className="block text-sm font-medium text-gray-700 dark:text-gray-300 mb-1.5">
            Programme (Optional)
          </label>
          <input
            type="text"
            id="programme"
            name="programme"
            value={formData.programme}
            onChange={handleChange}
            onBlur={handleBlur}
            disabled={isSubmitting}
            className="w-full px-4 py-3 border border-gray-300 dark:border-gray-600 rounded-lg bg-white dark:bg-gray-700 text-gray-900 dark:text-white placeholder-gray-400 focus:outline-none focus:ring-2 focus:ring-blue-500 focus:border-transparent disabled:opacity-50 disabled:cursor-not-allowed transition-colors"
            placeholder="e.g., B.Sc. Computer Science"
          />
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

        {/* Campus (Optional) */}
        <div>
          <label htmlFor="campus" className="block text-sm font-medium text-gray-700 dark:text-gray-300 mb-1.5">
            Campus (Optional)
          </label>
          <input
            type="text"
            id="campus"
            name="campus"
            value={formData.campus}
            onChange={handleChange}
            onBlur={handleBlur}
            disabled={isSubmitting}
            className="w-full px-4 py-3 border border-gray-300 dark:border-gray-600 rounded-lg bg-white dark:bg-gray-700 text-gray-900 dark:text-white placeholder-gray-400 focus:outline-none focus:ring-2 focus:ring-blue-500 focus:border-transparent disabled:opacity-50 disabled:cursor-not-allowed transition-colors"
            placeholder="e.g., Main Campus"
          />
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
              {isEditing ? 'Updating...' : 'Registering...'}
            </>
          ) : (
            isEditing ? 'Update Student' : 'Register Student'
          )}
        </button>
      </div>
    </form>
  );
}