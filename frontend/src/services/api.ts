const API_BASE_URL = import.meta.env.VITE_API_BASE_URL || 'http://127.0.0.1:8000/api';

interface ApiResponse<T> {
  data?: T;
  error?: string;
  status: number;
}

interface CsrfResponse {
  csrfToken: string;
}

interface LoginRequest {
  email: string;
  password: string;
}

interface LoginResponse {
  status: string;
  message: string;
  user: User;
}

interface User {
  id: number;
  full_name: string;
  username: string;
  email: string;
  role: 'ADMIN' | 'LECTURER';
  institution: string;
  institution_id: number;
  is_active: boolean;
}

interface MeResponse {
  status: string;
  user: User;
}

interface LogoutResponse {
  status: string;
  message: string;
}

// Subject types
interface Subject {
  id: number;
  title: string;
  code: string;
  faculty: string;
  department: string;
  level: number;
  academic_session: string;
  semester: string;
  description: string;
  is_active: boolean;
  created_at: string;
  updated_at: string;
  lecturer_name: string;
  institution_name: string;
}

interface SubjectListResponse {
  status: string;
  count: number;
  subjects: Subject[];
}

interface SubjectDetailResponse {
  status: string;
  subject: Subject;
}

interface SubjectCreateRequest {
  title: string;
  code: string;
  faculty: string;
  department: string;
  level: number;
  academic_session: string;
  semester: string;
  description?: string;
  is_active?: boolean;
}

interface SubjectUpdateRequest {
  title?: string;
  code?: string;
  faculty?: string;
  department?: string;
  level?: number;
  academic_session?: string;
  semester?: string;
  description?: string;
  is_active?: boolean;
}

// Student types
interface Student {
  id: number;
  full_name: string;
  matric_number: string;
  department: string;
  level: number;
  programme: string;
  academic_session: string;
  campus: string;
  is_active: boolean;
  created_at: string;
  updated_at: string;
  lecturer_name: string;
  institution_name: string;
}

interface StudentListResponse {
  status: string;
  count: number;
  students: Student[];
}

interface StudentDetailResponse {
  status: string;
  student: Student;
}

interface StudentCreateRequest {
  full_name: string;
  matric_number: string;
  department: string;
  level: number;
  programme?: string;
  academic_session: string;
  campus?: string;
  is_active?: boolean;
}

interface StudentUpdateRequest {
  full_name?: string;
  matric_number?: string;
  department?: string;
  level?: number;
  programme?: string;
  academic_session?: string;
  campus?: string;
  is_active?: boolean;
}

// Question types
interface Question {
  id: string;
  question_text: string;
  question_type: 'MCQ' | 'TRUE_FALSE' | 'MULTIPLE_SELECT';
  options: Record<string, string>;
  correct_answers: string[];
  marks: string;
  topic: string;
  difficulty: 'EASY' | 'MEDIUM' | 'HARD';
  image: string | null;
  is_active: boolean;
  created_at: string;
  updated_at: string;
  subject: number;
  subject_code: string;
  subject_title: string;
  lecturer_name: string;
}

interface QuestionListResponse {
  status: string;
  count: number;
  questions: Question[];
}

interface QuestionDetailResponse {
  status: string;
  question: Question;
}

// Import types
interface ImportPreviewRow {
  row_number: number;
  full_name: string;
  matric_number: string;
  department: string;
  level: number;
  programme: string;
  academic_session: string;
  campus: string;
  is_valid: boolean;
  errors?: string[];
}

interface ImportPreviewResponse {
  status: string;
  batch_id: string;
  file_name: string;
  total_rows: number;
  valid_rows: number;
  invalid_rows: number;
  duplicate_rows: number;
  rows: ImportPreviewRow[];
}

interface ImportConfirmRequest {
  batch_id: string;
}

interface ImportConfirmResponse {
  status: string;
  message: string;
  imported: number;
  failed: number;
  students: Array<{
    id: number;
    matric_number: string;
    full_name: string;
  }>;
  failures: Array<{
    row_number: number;
    matric_number: string;
    error: string;
  }>;
}

interface ImportCancelRequest {
  batch_id: string;
}

interface ImportCancelResponse {
  status: string;
  message: string;
}

interface ImportBatch {
  id: string;
  file_name: string;
  status: 'pending' | 'confirmed' | 'cancelled' | 'expired';
  total_rows: number;
  valid_rows: number;
  invalid_rows: number;
  duplicate_rows: number;
  created_at: string;
  expires_at: string;
  confirmed_at: string | null;
}

// Examination types
interface ExaminationQuestion {
  id: string;
  question: string;
  question_text: string;
  question_type: string;
  options: Record<string, string>;
  topic: string;
  difficulty: string;
  order: number;
  marks: string;
}

interface CandidateAccess {
  id: string;
  student: string;
  student_name: string;
  student_matric: string;
  is_eligible: boolean;
  attempts_used: number;
  granted_at: string;
  revoked_at: string | null;
}

interface Examination {
  id: string;
  title: string;
  description: string;
  instructions: string;
  subject: number;
  subject_code: string;
  subject_title: string;
  lecturer_name: string;
  institution_name: string;
  status: 'draft' | 'active' | 'disabled' | 'completed';
  exam_date: string;
  start_time: string;
  end_time: string;
  duration_minutes: number;
  total_marks: string;
  number_of_questions: number;
  shuffle_questions: boolean;
  shuffle_options: boolean;
  max_attempts: number;
  show_score_immediately: boolean;
  access_code: string;
  examination_questions: ExaminationQuestion[];
  candidate_accesses: CandidateAccess[];
  candidate_count: number;
  attempt_count: number;
  submitted_count: number;
  in_progress_count: number;
  is_accessible: boolean;
  is_upcoming: boolean;
  is_expired: boolean;
  created_at: string;
  updated_at: string;
  activated_at: string | null;
  completed_at: string | null;
}

interface ExaminationListResponse {
  status: string;
  count: number;
  examinations: Examination[];
}

interface ExaminationDetailResponse {
  status: string;
  examination: Examination;
}

interface ExaminationCreateRequest {
  title: string;
  description?: string;
  instructions?: string;
  subject: number;
  exam_date: string;
  start_time: string;
  end_time: string;
  duration_minutes: number;
  shuffle_questions?: boolean;
  shuffle_options?: boolean;
  max_attempts?: number;
  show_score_immediately?: boolean;
  access_code?: string;
  questions?: Array<{
    question_id: string;
    order?: number;
    marks: string;
  }>;
  eligible_student_ids?: string[];
}

interface ExaminationUpdateRequest {
  title?: string;
  description?: string;
  instructions?: string;
  exam_date?: string;
  start_time?: string;
  end_time?: string;
  duration_minutes?: number;
  shuffle_questions?: boolean;
  shuffle_options?: boolean;
  max_attempts?: number;
  show_score_immediately?: boolean;
  access_code?: string;
  questions?: Array<{
    question_id: string;
    order?: number;
    marks: string;
  }>;
  eligible_student_ids?: string[];
}

interface ExaminationStatusRequest {
  status: 'draft' | 'active' | 'disabled' | 'completed';
}

interface ExaminationStatsResponse {
  status: string;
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
}

interface BulkCandidateActionRequest {
  student_ids: string[];
  action: 'grant' | 'revoke';
}

interface ExaminationEvent {
  id: string;
  examination: string;
  student: string | null;
  student_name: string | null;
  student_matric: string | null;
  attempt: string | null;
  event_type: string;
  description: string;
  metadata: Record<string, any>;
  ip_address: string | null;
  user_agent: string;
  created_at: string;
}

interface ExaminationEventListResponse {
  status: string;
  count: number;
  events: ExaminationEvent[];
}

interface ExaminationAttempt {
  id: string;
  examination: string;
  examination_title: string;
  student: string;
  student_name: string;
  student_matric: string;
  attempt_number: number;
  status: 'in_progress' | 'submitted' | 'graded' | 'interrupted' | 'expired';
  started_at: string;
  submitted_at: string | null;
  graded_at: string | null;
  allocated_duration_seconds: number;
  accumulated_active_seconds: number;
  last_heartbeat_at: string | null;
  paused_at: string | null;
  resumed_at: string | null;
  interruption_count: number;
  remaining_seconds: number;
  is_timed_out: boolean;
  score: string | null;
  total_marks: string;
  is_graded: boolean;
  ip_address: string | null;
  user_agent: string;
}

interface ExaminationAttemptListResponse {
  status: string;
  count: number;
  attempts: ExaminationAttempt[];
}

interface ExaminationAttemptDetailResponse {
  status: string;
  attempt: ExaminationAttempt;
}

interface Answer {
  id: string;
  question: string;
  question_text: string;
  question_type: string;
  options: Record<string, string>;
  correct_answers: string[];
  question_marks: string;
  selected_answers: string[];
  is_correct: boolean | null;
  marks_awarded: string | null;
  answered_at: string;
  updated_at: string;
  is_flagged: boolean;
}

interface AnswerListResponse {
  status: string;
  answers: Answer[];
}

interface AnswerSubmitRequest {
  answers: Array<{
    question_id: string;
    selected_answers: string[];
    is_flagged?: boolean;
  }>;
}

interface HeartbeatResponse {
  remaining_seconds: number;
  accumulated_seconds: number;
}

interface LiveMonitorResponse {
  examination: Examination;
  total_registered: number;
  started: number;
  in_progress: number;
  submitted: number;
  interrupted: number;
  not_started: number;
  active_attempts: ExaminationAttempt[];
  interrupted_attempts: ExaminationAttempt[];
}

class ApiService {
  private csrfToken: string | null = null;

  private async request<T>(
    endpoint: string,
    options: RequestInit = {}
  ): Promise<ApiResponse<T>> {
    const url = `${API_BASE_URL}${endpoint}`;
    
    const headers: HeadersInit = {
      'Content-Type': 'application/json',
      ...options.headers,
    };

    if (this.csrfToken && options.method && options.method.toUpperCase() !== 'GET') {
      (headers as Record<string, string>)['X-CSRFToken'] = this.csrfToken;
    }

    try {
      const response = await fetch(url, {
        ...options,
        headers,
        credentials: 'include',
      });

      const contentType = response.headers.get('content-type');
      const isJson = contentType?.includes('application/json');
      const data = isJson ? await response.json() : await response.text();

      if (!response.ok) {
        const errorMessage = isJson && data?.detail 
          ? data.detail 
          : isJson && data?.non_field_errors 
            ? data.non_field_errors.join(', ')
            : isJson && data?.error
              ? typeof data.error === 'object'
                ? Object.entries(data.error).map(([key, val]) => `${key}: ${Array.isArray(val) ? val.join(', ') : val}`).join('; ')
                : data.error
              : `HTTP ${response.status}: ${response.statusText}`;
        return { error: errorMessage, status: response.status };
      }

      return { data: data as T, status: response.status };
    } catch (err) {
      return { 
        error: err instanceof Error ? err.message : 'Network error', 
        status: 0 
      };
    }
  }

  private async requestBlob(
    endpoint: string,
    options: RequestInit = {}
  ): Promise<ApiResponse<Blob>> {
    const url = `${API_BASE_URL}${endpoint}`;
    
    const headers: HeadersInit = {
      ...options.headers,
    };

    if (this.csrfToken && options.method && options.method.toUpperCase() !== 'GET') {
      (headers as Record<string, string>)['X-CSRFToken'] = this.csrfToken;
    }

    try {
      const response = await fetch(url, {
        ...options,
        headers,
        credentials: 'include',
      });

      if (!response.ok) {
        const contentType = response.headers.get('content-type');
        const isJson = contentType?.includes('application/json');
        const data = isJson ? await response.json() : await response.text();
        const errorMessage = isJson && data?.detail 
          ? data.detail 
          : isJson && data?.error
            ? typeof data.error === 'object'
              ? Object.entries(data.error).map(([key, val]) => `${key}: ${Array.isArray(val) ? val.join(', ') : val}`).join('; ')
              : data.error
            : `HTTP ${response.status}: ${response.statusText}`;
        return { error: errorMessage, status: response.status };
      }

      const blob = await response.blob();
      return { data: blob, status: response.status };
    } catch (err) {
      return { 
        error: err instanceof Error ? err.message : 'Network error', 
        status: 0 
      };
    }
  }

  private async requestFormData<T>(
    endpoint: string,
    formData: FormData
  ): Promise<ApiResponse<T>> {
    const url = `${API_BASE_URL}${endpoint}`;
    
    const headers: HeadersInit = {};
    if (this.csrfToken) {
      headers['X-CSRFToken'] = this.csrfToken;
    }

    try {
      const response = await fetch(url, {
        method: 'POST',
        body: formData,
        headers,
        credentials: 'include',
      });

      const contentType = response.headers.get('content-type');
      const isJson = contentType?.includes('application/json');
      const data = isJson ? await response.json() : await response.text();

      if (!response.ok) {
        const errorMessage = isJson && data?.detail 
          ? data.detail 
          : isJson && data?.non_field_errors 
            ? data.non_field_errors.join(', ')
            : isJson && data?.error
              ? typeof data.error === 'object'
                ? Object.entries(data.error).map(([key, val]) => `${key}: ${Array.isArray(val) ? val.join(', ') : val}`).join('; ')
                : data.error
              : `HTTP ${response.status}: ${response.statusText}`;
        return { error: errorMessage, status: response.status };
      }

      return { data: data as T, status: response.status };
    } catch (err) {
      return { 
        error: err instanceof Error ? err.message : 'Network error', 
        status: 0 
      };
    }
  }

  async getCsrfToken(): Promise<string> {
    const response = await this.request<CsrfResponse>('/auth/csrf/', { method: 'GET' });
    if (response.data?.csrfToken) {
      this.csrfToken = response.data.csrfToken;
      return response.data.csrfToken;
    }
    throw new Error(response.error || 'Failed to get CSRF token');
  }

  async login(email: string, password: string): Promise<ApiResponse<LoginResponse>> {
    await this.getCsrfToken();
    return this.request<LoginResponse>('/auth/login/', {
      method: 'POST',
      body: JSON.stringify({ email, password }),
    });
  }

  async logout(): Promise<ApiResponse<LogoutResponse>> {
    return this.request<LogoutResponse>('/auth/logout/', {
      method: 'POST',
      body: JSON.stringify({}),
    });
  }

  async getCurrentUser(): Promise<ApiResponse<MeResponse>> {
    return this.request<MeResponse>('/auth/me/', { method: 'GET' });
  }

  // Subject API methods
  async getSubjects(params?: Record<string, string>): Promise<ApiResponse<SubjectListResponse>> {
    const queryString = params ? '?' + new URLSearchParams(params).toString() : '';
    return this.request<SubjectListResponse>(`/subjects/${queryString}`, { method: 'GET' });
  }

  async createSubject(subjectData: SubjectCreateRequest): Promise<ApiResponse<SubjectDetailResponse>> {
    await this.getCsrfToken();
    return this.request<SubjectDetailResponse>('/subjects/', {
      method: 'POST',
      body: JSON.stringify(subjectData),
    });
  }

  async getSubject(id: number): Promise<ApiResponse<SubjectDetailResponse>> {
    return this.request<SubjectDetailResponse>(`/subjects/${id}/`, { method: 'GET' });
  }

  async updateSubject(id: number, subjectData: SubjectUpdateRequest): Promise<ApiResponse<SubjectDetailResponse>> {
    await this.getCsrfToken();
    return this.request<SubjectDetailResponse>(`/subjects/${id}/`, {
      method: 'PATCH',
      body: JSON.stringify(subjectData),
    });
  }

  async deactivateSubject(id: number): Promise<ApiResponse<SubjectDetailResponse>> {
    await this.getCsrfToken();
    return this.request<SubjectDetailResponse>(`/subjects/${id}/deactivate/`, {
      method: 'PATCH',
      body: JSON.stringify({}),
    });
  }

  // Student API methods
  async getStudents(params?: Record<string, string>): Promise<ApiResponse<StudentListResponse>> {
    const queryString = params ? '?' + new URLSearchParams(params).toString() : '';
    return this.request<StudentListResponse>(`/students/${queryString}`, { method: 'GET' });
  }

  async createStudent(studentData: StudentCreateRequest): Promise<ApiResponse<StudentDetailResponse>> {
    await this.getCsrfToken();
    return this.request<StudentDetailResponse>('/students/', {
      method: 'POST',
      body: JSON.stringify(studentData),
    });
  }

  async getStudent(id: number): Promise<ApiResponse<StudentDetailResponse>> {
    return this.request<StudentDetailResponse>(`/students/${id}/`, { method: 'GET' });
  }

  async updateStudent(id: number, studentData: StudentUpdateRequest): Promise<ApiResponse<StudentDetailResponse>> {
    await this.getCsrfToken();
    return this.request<StudentDetailResponse>(`/students/${id}/`, {
      method: 'PATCH',
      body: JSON.stringify(studentData),
    });
  }

  async archiveStudent(id: number): Promise<ApiResponse<StudentDetailResponse>> {
    await this.getCsrfToken();
    return this.request<StudentDetailResponse>(`/students/${id}/archive/`, {
      method: 'PATCH',
      body: JSON.stringify({}),
    });
  }

  async downloadStudentTemplate(): Promise<ApiResponse<Blob>> {
    return this.requestBlob('/students/import/template/', { method: 'GET' });
  }

  async previewStudentImport(file: File): Promise<ApiResponse<ImportPreviewResponse>> {
    const formData = new FormData();
    formData.append('file', file);
    return this.requestFormData<ImportPreviewResponse>('/students/import/preview/', formData);
  }

  async confirmStudentImport(batchId: string): Promise<ApiResponse<ImportConfirmResponse>> {
    await this.getCsrfToken();
    return this.request<ImportConfirmResponse>('/students/import/confirm/', {
      method: 'POST',
      body: JSON.stringify({ batch_id: batchId }),
    });
  }

  async cancelStudentImport(batchId: string): Promise<ApiResponse<ImportCancelResponse>> {
    await this.getCsrfToken();
    return this.request<ImportCancelResponse>('/students/import/cancel/', {
      method: 'POST',
      body: JSON.stringify({ batch_id: batchId }),
    });
  }

  async downloadImportErrorReport(batchId: string): Promise<ApiResponse<Blob>> {
    return this.requestBlob(`/students/import/error-report/${batchId}/`, { method: 'GET' });
  }

  // Examination API methods
  async getExaminations(params?: Record<string, string>): Promise<ApiResponse<ExaminationListResponse>> {
    const queryString = params ? '?' + new URLSearchParams(params).toString() : '';
    return this.request<ExaminationListResponse>(`/examinations/${queryString}`, { method: 'GET' });
  }

  async createExamination(examData: ExaminationCreateRequest): Promise<ApiResponse<ExaminationDetailResponse>> {
    await this.getCsrfToken();
    return this.request<ExaminationDetailResponse>('/examinations/', {
      method: 'POST',
      body: JSON.stringify(examData),
    });
  }

  async getExamination(id: string): Promise<ApiResponse<ExaminationDetailResponse>> {
    return this.request<ExaminationDetailResponse>(`/examinations/${id}/`, { method: 'GET' });
  }

  async updateExamination(id: string, examData: ExaminationUpdateRequest): Promise<ApiResponse<ExaminationDetailResponse>> {
    await this.getCsrfToken();
    return this.request<ExaminationDetailResponse>(`/examinations/${id}/`, {
      method: 'PATCH',
      body: JSON.stringify(examData),
    });
  }

  async updateExaminationStatus(id: string, status: string): Promise<ApiResponse<ExaminationDetailResponse>> {
    await this.getCsrfToken();
    return this.request<ExaminationDetailResponse>(`/examinations/${id}/status/`, {
      method: 'PATCH',
      body: JSON.stringify({ status }),
    });
  }

  async activateExamination(id: string): Promise<ApiResponse<ExaminationDetailResponse>> {
    await this.getCsrfToken();
    return this.request<ExaminationDetailResponse>(`/examinations/${id}/activate/`, {
      method: 'POST',
      body: JSON.stringify({}),
    });
  }

  async deactivateExamination(id: string): Promise<ApiResponse<ExaminationDetailResponse>> {
    await this.getCsrfToken();
    return this.request<ExaminationDetailResponse>(`/examinations/${id}/deactivate/`, {
      method: 'POST',
      body: JSON.stringify({}),
    });
  }

  async getExaminationStats(id: string): Promise<ApiResponse<ExaminationStatsResponse>> {
    return this.request<ExaminationStatsResponse>(`/examinations/${id}/stats/`, { method: 'GET' });
  }

  async getExaminationEvents(id: string, params?: Record<string, string>): Promise<ApiResponse<ExaminationEventListResponse>> {
    const queryString = params ? '?' + new URLSearchParams(params).toString() : '';
    return this.request<ExaminationEventListResponse>(`/examinations/${id}/events/${queryString}`, { method: 'GET' });
  }

  async bulkCandidateAction(id: string, data: BulkCandidateActionRequest): Promise<ApiResponse<{detail: string}>> {
    await this.getCsrfToken();
    return this.request<{detail: string}>(`/examinations/${id}/candidates/bulk/`, {
      method: 'POST',
      body: JSON.stringify(data),
    });
  }

  async getExaminationCandidates(id: string, params?: Record<string, string>): Promise<ApiResponse<{status: string; candidates: CandidateAccess[]}>> {
    const queryString = params ? '?' + new URLSearchParams(params).toString() : '';
    return this.request<{status: string; candidates: CandidateAccess[]}>(`/examinations/${id}/candidates/${queryString}`, { method: 'GET' });
  }

  async updateCandidateAccess(id: string, studentId: string, isEligible: boolean): Promise<ApiResponse<{status: string; candidate: CandidateAccess}>> {
    await this.getCsrfToken();
    return this.request<{status: string; candidate: CandidateAccess}>(`/examinations/${id}/candidates/${studentId}/`, {
      method: 'PATCH',
      body: JSON.stringify({ is_eligible: isEligible }),
    });
  }

  // Student-facing examination methods
  async getStudentExaminations(params?: Record<string, string>): Promise<ApiResponse<ExaminationListResponse>> {
    const queryString = params ? '?' + new URLSearchParams(params).toString() : '';
    return this.request<ExaminationListResponse>(`/examinations/student/${queryString}`, { method: 'GET' });
  }

  async getStudentExaminationAttempt(examId: string): Promise<ApiResponse<ExaminationAttemptDetailResponse>> {
    return this.request<ExaminationAttemptDetailResponse>(`/examinations/student/${examId}/attempt/`, { method: 'GET' });
  }

  // Attempt methods
  async getAttempt(attemptId: string): Promise<ApiResponse<ExaminationAttemptDetailResponse>> {
    return this.request<ExaminationAttemptDetailResponse>(`/examinations/attempts/${attemptId}/`, { method: 'GET' });
  }

  async heartbeatAttempt(attemptId: string): Promise<ApiResponse<HeartbeatResponse>> {
    await this.getCsrfToken();
    return this.request<HeartbeatResponse>(`/examinations/attempts/${attemptId}/heartbeat/`, {
      method: 'POST',
      body: JSON.stringify({}),
    });
  }

  async pauseAttempt(attemptId: string): Promise<ApiResponse<{detail: string; remaining_seconds: number}>> {
    await this.getCsrfToken();
    return this.request<{detail: string; remaining_seconds: number}>(`/examinations/attempts/${attemptId}/pause/`, {
      method: 'POST',
      body: JSON.stringify({}),
    });
  }

  async resumeAttempt(attemptId: string): Promise<ApiResponse<{detail: string; remaining_seconds: number}>> {
    await this.getCsrfToken();
    return this.request<{detail: string; remaining_seconds: number}>(`/examinations/attempts/${attemptId}/resume/`, {
      method: 'POST',
      body: JSON.stringify({}),
    });
  }

  async saveAnswers(attemptId: string, data: AnswerSubmitRequest): Promise<ApiResponse<{detail: string; remaining_seconds: number}>> {
    await this.getCsrfToken();
    return this.request<{detail: string; remaining_seconds: number}>(`/examinations/attempts/${attemptId}/answers/`, {
      method: 'POST',
      body: JSON.stringify(data),
    });
  }

  async getAttemptAnswers(attemptId: string): Promise<ApiResponse<AnswerListResponse>> {
    return this.request<AnswerListResponse>(`/examinations/attempts/${attemptId}/answers/`, { method: 'GET' });
  }

  async submitAttempt(attemptId: string): Promise<ApiResponse<ExaminationAttemptDetailResponse>> {
    await this.getCsrfToken();
    return this.request<ExaminationAttemptDetailResponse>(`/examinations/attempts/${attemptId}/submit/`, {
      method: 'POST',
      body: JSON.stringify({}),
    });
  }

  // Instructor monitoring
  async getLiveMonitor(examId: string): Promise<ApiResponse<LiveMonitorResponse>> {
    return this.request<LiveMonitorResponse>(`/examinations/${examId}/monitor/live/`, { method: 'GET' });
  }

  clearCsrfToken(): void {
    this.csrfToken = null;
  }
}

export const api = new ApiService();
export type { 
  User, LoginResponse, MeResponse, LoginRequest, 
  Subject, SubjectListResponse, SubjectDetailResponse, SubjectCreateRequest, SubjectUpdateRequest,
  Student, StudentListResponse, StudentDetailResponse, StudentCreateRequest, StudentUpdateRequest,
  ImportPreviewRow, ImportPreviewResponse, ImportConfirmRequest, ImportConfirmResponse,
  ImportCancelRequest, ImportCancelResponse, ImportBatch,
  Examination, ExaminationListResponse, ExaminationDetailResponse, ExaminationCreateRequest, ExaminationUpdateRequest,
  ExaminationStatusRequest, ExaminationStatsResponse, BulkCandidateActionRequest,
  ExaminationEvent, ExaminationEventListResponse,
  ExaminationAttempt, ExaminationAttemptListResponse, ExaminationAttemptDetailResponse,
  Answer, AnswerListResponse, AnswerSubmitRequest, HeartbeatResponse, LiveMonitorResponse,
  ExaminationQuestion, CandidateAccess
};