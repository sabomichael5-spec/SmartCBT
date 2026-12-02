import { useState, useRef } from 'react';
import { api } from '../../services/api';
import type { ImportPreviewResponse, ImportConfirmResponse } from '../../services/api';

type ImportStage = 'template' | 'preview' | 'confirm' | 'result';

interface StudentImportWorkflowProps {
  onClose: () => void;
  onImportComplete: () => void;
}

export function StudentImportWorkflow({ onClose, onImportComplete }: StudentImportWorkflowProps) {
  const [stage, setStage] = useState<ImportStage>('template');
  const [isLoading, setIsLoading] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const [success, setSuccess] = useState<string | null>(null);
  
  // Template stage
  const [downloadingTemplate, setDownloadingTemplate] = useState(false);
  
  // Preview stage
  const [selectedFile, setSelectedFile] = useState<File | null>(null);
  const [previewData, setPreviewData] = useState<ImportPreviewResponse | null>(null);
  const fileInputRef = useRef<HTMLInputElement>(null);
  
  // Confirm stage
  const [confirming, setConfirming] = useState(false);
  
  // Result stage
  const [resultData, setResultData] = useState<ImportConfirmResponse | null>(null);
  const [downloadingReport, setDownloadingReport] = useState(false);

  const downloadTemplate = async () => {
    setDownloadingTemplate(true);
    setError(null);
    
    try {
      const response = await api.downloadStudentTemplate();
      if (response.data) {
        const url = window.URL.createObjectURL(response.data);
        const a = document.createElement('a');
        a.href = url;
        a.download = 'student_registration_template.xlsx';
        document.body.appendChild(a);
        a.click();
        window.URL.revokeObjectURL(url);
        document.body.removeChild(a);
        setSuccess('Template downloaded successfully');
      } else {
        setError(response.error || 'Failed to download template');
      }
    } catch (err) {
      setError(err instanceof Error ? err.message : 'Failed to download template');
    } finally {
      setDownloadingTemplate(false);
    }
  };

  const handleFileSelect = (e: React.ChangeEvent<HTMLInputElement>) => {
    if (e.target.files && e.target.files[0]) {
      const file = e.target.files[0];
      if (file.name.endsWith('.xlsx')) {
        setSelectedFile(file);
        setError(null);
      } else {
        setError('Please select a valid .xlsx file');
        e.target.value = '';
      }
    }
  };

  const uploadAndPreview = async () => {
    if (!selectedFile) {
      setError('Please select a file first');
      return;
    }
    
    setIsLoading(true);
    setError(null);
    
    try {
      const response = await api.previewStudentImport(selectedFile);
      if (response.data) {
        setPreviewData(response.data);
        setStage('preview');
      } else {
        setError(response.error || 'Failed to preview file');
      }
    } catch (err) {
      setError(err instanceof Error ? err.message : 'Failed to preview file');
    } finally {
      setIsLoading(false);
    }
  };

  const confirmImport = async () => {
    if (!previewData) return;
    
    setConfirming(true);
    setError(null);
    
    try {
      const response = await api.confirmStudentImport(previewData.batch_id);
      if (response.data) {
        setResultData(response.data);
        setStage('result');
      } else {
        setError(response.error || 'Failed to confirm import');
      }
    } catch (err) {
      setError(err instanceof Error ? err.message : 'Failed to confirm import');
    } finally {
      setConfirming(false);
    }
  };

  const cancelImport = async () => {
    if (!previewData) return;
    
    setIsLoading(true);
    setError(null);
    
    try {
      const response = await api.cancelStudentImport(previewData.batch_id);
      if (response.data) {
        setSuccess('Import cancelled successfully');
        setTimeout(() => {
          resetWorkflow();
        }, 1500);
      } else {
        setError(response.error || 'Failed to cancel import');
      }
    } catch (err) {
      setError(err instanceof Error ? err.message : 'Failed to cancel import');
    } finally {
      setIsLoading(false);
    }
  };

  const downloadErrorReport = async () => {
    if (!previewData) return;
    
    setDownloadingReport(true);
    setError(null);
    
    try {
      const response = await api.downloadImportErrorReport(previewData.batch_id);
      if (response.data) {
        const url = window.URL.createObjectURL(response.data);
        const a = document.createElement('a');
        a.href = url;
        a.download = `import_error_report_${previewData.batch_id}.xlsx`;
        document.body.appendChild(a);
        a.click();
        window.URL.revokeObjectURL(url);
        document.body.removeChild(a);
        setSuccess('Error report downloaded');
      } else {
        setError(response.error || 'Failed to download error report');
      }
    } catch (err) {
      setError(err instanceof Error ? err.message : 'Failed to download error report');
    } finally {
      setDownloadingReport(false);
    }
  };

  const resetWorkflow = () => {
    setStage('template');
    setSelectedFile(null);
    setPreviewData(null);
    setResultData(null);
    setError(null);
    setSuccess(null);
    if (fileInputRef.current) {
      fileInputRef.current.value = '';
    }
  };

  const goBack = () => {
    if (stage === 'preview') {
      setStage('template');
      setSelectedFile(null);
      setPreviewData(null);
      setError(null);
      if (fileInputRef.current) {
        fileInputRef.current.value = '';
      }
    } else if (stage === 'confirm') {
      setStage('preview');
    }
  };

  const renderTemplateStage = () => (
    <div className="space-y-6">
      <div className="text-center">
        <div className="w-16 h-16 bg-green-100 dark:bg-green-900/30 rounded-full flex items-center justify-center mx-auto mb-4">
          <svg className="w-8 h-8 text-green-600 dark:text-green-400" fill="none" stroke="currentColor" viewBox="0 0 24 24">
            <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M4 16v1a3 3 0 003 3h10a3 3 0 003-3v-1m-4-8l-4-4m0 0L8 8m4-4v12" />
          </svg>
        </div>
        <h3 className="text-xl font-semibold text-gray-900 dark:text-white">Download Excel Template</h3>
        <p className="mt-2 text-gray-600 dark:text-gray-400 max-w-md mx-auto">
          Download the official student registration template, fill it with your student data, 
          then upload it for preview and import.
        </p>
      </div>

      <div className="bg-gray-50 dark:bg-gray-800 rounded-xl p-6 border border-gray-200 dark:border-gray-700">
        <h4 className="font-medium text-gray-900 dark:text-white mb-4">Instructions</h4>
        <ul className="space-y-2 text-gray-700 dark:text-gray-300 text-sm">
          <li className="flex items-start gap-2"><svg className="w-5 h-5 text-green-500 flex-shrink-0 mt-0.5" fill="currentColor" viewBox="0 0 20 20"><path fillRule="evenodd" d="M16.707 5.293a1 1 0 010 1.414l-8 8a1 1 0 01-1.414 0l-4-4a1 1 0 011.414-1.414L8 12.586l7.293-7.293a1 1 0 011.414 0z" clipRule="evenodd" /></svg> Fill in the <strong>'Student Registration'</strong> sheet with student details</li>
          <li className="flex items-start gap-2"><svg className="w-5 h-5 text-green-500 flex-shrink-0 mt-0.5" fill="currentColor" viewBox="0 0 20 20"><path fillRule="evenodd" d="M16.707 5.293a1 1 0 010 1.414l-8 8a1 1 0 01-1.414 0l-4-4a1 1 0 011.414-1.414L8 12.586l7.293-7.293a1 1 0 011.414 0z" clipRule="evenodd" /></svg> Required fields (marked with *) must not be empty: Full Name, Matric Number, Department, Level, Academic Session</li>
          <li className="flex items-start gap-2"><svg className="w-5 h-5 text-green-500 flex-shrink-0 mt-0.5" fill="currentColor" viewBox="0 0 20 20"><path fillRule="evenodd" d="M16.707 5.293a1 1 0 010 1.414l-8 8a1 1 0 01-1.414 0l-4-4a1 1 0 011.414-1.414L8 12.586l7.293-7.293a1 1 0 011.414 0z" clipRule="evenodd" /></svg> Level must be one of: 100, 200, 300, 400, 500</li>
          <li className="flex items-start gap-2"><svg className="w-5 h-5 text-green-500 flex-shrink-0 mt-0.5" fill="currentColor" viewBox="0 0 20 20"><path fillRule="evenodd" d="M16.707 5.293a1 1 0 010 1.414l-8 8a1 1 0 01-1.414 0l-4-4a1 1 0 011.414-1.414L8 12.586l7.293-7.293a1 1 0 011.414 0z" clipRule="evenodd" /></svg> Matriculation numbers should be unique per lecturer</li>
          <li className="flex items-start gap-2"><svg className="w-5 h-5 text-green-500 flex-shrink-0 mt-0.5" fill="currentColor" viewBox="0 0 20 20"><path fillRule="evenodd" d="M16.707 5.293a1 1 0 010 1.414l-8 8a1 1 0 01-1.414 0l-4-4a1 1 0 011.414-1.414L8 12.586l7.293-7.293a1 1 0 011.414 0z" clipRule="evenodd" /></svg> Do not modify the column headers</li>
          <li className="flex items-start gap-2"><svg className="w-5 h-5 text-green-500 flex-shrink-0 mt-0.5" fill="currentColor" viewBox="0 0 20 20"><path fillRule="evenodd" d="M16.707 5.293a1 1 0 010 1.414l-8 8a1 1 0 01-1.414 0l-4-4a1 1 0 011.414-1.414L8 12.586l7.293-7.293a1 1 0 011.414 0z" clipRule="evenodd" /></svg> Delete the example row before importing</li>
        </ul>
      </div>

      <div className="flex flex-col sm:flex-row gap-4 justify-center pt-4">
        <button
          onClick={downloadTemplate}
          disabled={downloadingTemplate}
          className="px-6 py-3 bg-green-600 text-white rounded-lg hover:bg-green-700 transition-colors font-medium flex items-center gap-2 disabled:opacity-50"
        >
          <svg className="w-5 h-5" fill="none" stroke="currentColor" viewBox="0 0 24 24">
            <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M4 16v1a3 3 0 003 3h10a3 3 0 003-3v-1m-4-8l-4-4m0 0L8 8m4-4v12" />
          </svg>
          {downloadingTemplate ? 'Downloading...' : 'Download Template'}
        </button>
        <div className="flex flex-col sm:flex-row gap-3 w-full sm:w-auto">
          <label className="px-6 py-3 bg-blue-600 text-white rounded-lg hover:bg-blue-700 transition-colors font-medium flex items-center justify-center gap-2 cursor-pointer">
            <svg className="w-5 h-5" fill="none" stroke="currentColor" viewBox="0 0 24 24">
              <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M7 16a4 4 0 01-.88-7.903A5 5 0 1115.9 6L16 6a5 5 0 011 9.9M15 13l-3-3m0 0l-3 3m3-3v12" />
            </svg>
            Select Excel File
            <input
              type="file"
              ref={fileInputRef}
              accept=".xlsx"
              onChange={handleFileSelect}
              className="hidden"
              disabled={isLoading}
            />
          </label>
          <button
            onClick={uploadAndPreview}
            disabled={!selectedFile || isLoading}
            className="px-6 py-3 bg-blue-600 text-white rounded-lg hover:bg-blue-700 transition-colors font-medium disabled:opacity-50 disabled:cursor-not-allowed flex items-center justify-center gap-2"
          >
            <svg className="w-5 h-5" fill="none" stroke="currentColor" viewBox="0 0 24 24">
              <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M4 16v1a3 3 0 003 3h10a3 3 0 003-3v-1m-4-8l-4-4m0 0L8 8m4-4v12" />
            </svg>
            {isLoading ? 'Uploading...' : 'Upload & Preview'}
          </button>
        </div>
      </div>

      {success && (
        <div className="p-4 bg-green-50 dark:bg-green-900/30 border border-green-200 dark:border-green-800 rounded-lg text-green-700 dark:text-green-300 text-sm">
          {success}
        </div>
      )}
    </div>
  );

  const renderPreviewStage = () => {
    if (!previewData) return null;
    
    const { total_rows, valid_rows, invalid_rows, duplicate_rows, rows } = previewData;
    const invalidRows = rows.filter(r => !r.is_valid);

    return (
      <div className="space-y-6">
        {/* Summary Cards */}
        <div className="grid grid-cols-2 md:grid-cols-4 gap-4">
          <div className="bg-white dark:bg-gray-800 rounded-xl p-4 border border-gray-200 dark:border-gray-700">
            <p className="text-sm text-gray-500 dark:text-gray-400">Total Rows</p>
            <p className="text-2xl font-bold text-gray-900 dark:text-white">{total_rows}</p>
          </div>
          <div className="bg-white dark:bg-gray-800 rounded-xl p-4 border border-gray-200 dark:border-gray-700">
            <p className="text-sm text-gray-500 dark:text-gray-400">Valid</p>
            <p className="text-2xl font-bold text-green-600 dark:text-green-400">{valid_rows}</p>
          </div>
          <div className="bg-white dark:bg-gray-800 rounded-xl p-4 border border-gray-200 dark:border-gray-700">
            <p className="text-sm text-gray-500 dark:text-gray-400">Invalid</p>
            <p className="text-2xl font-bold text-red-600 dark:text-red-400">{invalid_rows}</p>
          </div>
          <div className="bg-white dark:bg-gray-800 rounded-xl p-4 border border-gray-200 dark:border-gray-700">
            <p className="text-sm text-gray-500 dark:text-gray-400">Duplicates</p>
            <p className="text-2xl font-bold text-yellow-600 dark:text-yellow-400">{duplicate_rows}</p>
          </div>
        </div>

        {/* Preview Table */}
        <div className="bg-white dark:bg-gray-800 rounded-xl border border-gray-200 dark:border-gray-700 overflow-hidden">
          <div className="p-4 border-b border-gray-200 dark:border-gray-700">
            <h4 className="font-semibold text-gray-900 dark:text-white">Preview</h4>
          </div>
          <div className="overflow-x-auto max-h-96">
            <table className="w-full">
              <thead className="bg-gray-50 dark:bg-gray-900/50 sticky top-0">
                <tr>
                  <th className="px-4 py-3 text-left text-xs font-semibold text-gray-500 dark:text-gray-400 uppercase tracking-wider">Row</th>
                  <th className="px-4 py-3 text-left text-xs font-semibold text-gray-500 dark:text-gray-400 uppercase tracking-wider">Full Name</th>
                  <th className="px-4 py-3 text-left text-xs font-semibold text-gray-500 dark:text-gray-400 uppercase tracking-wider">Matric Number</th>
                  <th className="px-4 py-3 text-left text-xs font-semibold text-gray-500 dark:text-gray-400 uppercase tracking-wider">Department</th>
                  <th className="px-4 py-3 text-left text-xs font-semibold text-gray-500 dark:text-gray-400 uppercase tracking-wider">Level</th>
                  <th className="px-4 py-3 text-left text-xs font-semibold text-gray-500 dark:text-gray-400 uppercase tracking-wider">Programme</th>
                  <th className="px-4 py-3 text-left text-xs font-semibold text-gray-500 dark:text-gray-400 uppercase tracking-wider">Session</th>
                  <th className="px-4 py-3 text-left text-xs font-semibold text-gray-500 dark:text-gray-400 uppercase tracking-wider">Campus</th>
                  <th className="px-4 py-3 text-left text-xs font-semibold text-gray-500 dark:text-gray-400 uppercase tracking-wider">Status</th>
                </tr>
              </thead>
              <tbody className="divide-y divide-gray-200 dark:divide-gray-700">
                {rows.map((row) => (
                  <tr key={row.row_number} className={row.is_valid ? '' : 'bg-red-50 dark:bg-red-900/20'}>
                    <td className="px-4 py-3 text-sm text-gray-900 dark:text-white">{row.row_number}</td>
                    <td className="px-4 py-3 text-sm text-gray-900 dark:text-white">{row.full_name}</td>
                    <td className="px-4 py-3 text-sm text-gray-900 dark:text-white font-mono">{row.matric_number}</td>
                    <td className="px-4 py-3 text-sm text-gray-900 dark:text-white">{row.department}</td>
                    <td className="px-4 py-3 text-sm text-gray-900 dark:text-white">{row.level} Level</td>
                    <td className="px-4 py-3 text-sm text-gray-900 dark:text-white">{row.programme || '-'}</td>
                    <td className="px-4 py-3 text-sm text-gray-900 dark:text-white">{row.academic_session}</td>
                    <td className="px-4 py-3 text-sm text-gray-900 dark:text-white">{row.campus || '-'}</td>
                    <td className="px-4 py-3">
                      <span className={`inline-flex px-2 py-1 text-xs font-semibold rounded-full ${
                        row.is_valid
                          ? 'bg-green-100 text-green-800 dark:bg-green-900/30 dark:text-green-400'
                          : 'bg-red-100 text-red-800 dark:bg-red-900/30 dark:text-red-400'
                      }`}>
                        {row.is_valid ? 'Valid' : 'Invalid'}
                      </span>
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>

          {/* Error Details for Invalid Rows */}
          {invalidRows.length > 0 && (
            <div className="border-t border-gray-200 dark:border-gray-700 p-4 bg-red-50 dark:bg-red-900/20">
              <h5 className="font-medium text-red-800 dark:text-red-200 mb-3">Validation Errors</h5>
              <div className="space-y-2 max-h-64 overflow-y-auto">
                {invalidRows.map((row) => (
                  <div key={row.row_number} className="text-sm text-red-700 dark:text-red-300 bg-white dark:bg-red-900/30 p-3 rounded-lg">
                    <p className="font-medium">Row {row.row_number} ({row.matric_number || 'N/A'}):</p>
                    <ul className="list-disc list-inside mt-1 space-y-1">
                      {row.errors?.map((error, idx) => (
                        <li key={idx}>{error}</li>
                      ))}
                    </ul>
                  </div>
                ))}
              </div>
            </div>
          )}
        </div>

        {/* Actions */}
        <div className="flex justify-between pt-4">
          <button
            onClick={goBack}
            className="px-4 py-2 text-sm font-medium text-gray-700 dark:text-gray-200 bg-gray-100 dark:bg-gray-700 rounded-lg hover:bg-gray-200 dark:hover:bg-gray-600 transition-colors"
          >
            Back
          </button>
          <div className="flex gap-3">
            <button
              onClick={cancelImport}
              disabled={isLoading}
              className="px-4 py-2 text-sm font-medium text-red-700 dark:text-red-300 bg-red-100 dark:bg-red-900/30 rounded-lg hover:bg-red-200 dark:hover:bg-red-900/50 transition-colors disabled:opacity-50"
            >
              Cancel Import
            </button>
            <button
              onClick={() => setStage('confirm')}
              disabled={valid_rows === 0}
              className="px-6 py-2 text-sm font-medium text-white bg-green-600 rounded-lg hover:bg-green-700 transition-colors disabled:opacity-50 disabled:cursor-not-allowed"
            >
              Confirm Import ({valid_rows} students)
            </button>
          </div>
        </div>
      </div>
    );
  };

  const renderConfirmStage = () => {
    if (!previewData) return null;
    
    return (
      <div className="space-y-6 text-center">
        <div className="w-16 h-16 bg-yellow-100 dark:bg-yellow-900/30 rounded-full flex items-center justify-center mx-auto mb-4">
          <svg className="w-8 h-8 text-yellow-600 dark:text-yellow-400" fill="none" stroke="currentColor" viewBox="0 0 24 24">
            <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M12 9v2m0 4h.01m-6.938 4h13.856c1.54 0 2.502-1.667 1.732-3L13.732 4c-.77-1.333-2.694-1.333-3.464 0L3.34 16c-.77 1.333.192 3 1.732 3z" />
          </svg>
        </div>
        <h3 className="text-xl font-semibold text-gray-900 dark:text-white">Confirm Import</h3>
        <p className="mt-2 text-gray-600 dark:text-gray-400 max-w-md mx-auto">
          You are about to import <strong className="text-gray-900 dark:text-white">{previewData.valid_rows}</strong> students. 
          This action will create student records in the system.
        </p>

        <div className="bg-gray-50 dark:bg-gray-800 rounded-xl p-6 border border-gray-200 dark:border-gray-700 text-left">
          <h4 className="font-medium text-gray-900 dark:text-white mb-3">Summary</h4>
          <dl className="space-y-2 text-sm text-gray-700 dark:text-gray-300">
            <div className="flex justify-between"><dt>Valid students to import:</dt><dd className="font-medium text-green-600 dark:text-green-400">{previewData.valid_rows}</dd></div>
            <div className="flex justify-between"><dt>Invalid rows (will be skipped):</dt><dd className="font-medium text-red-600 dark:text-red-400">{previewData.invalid_rows}</dd></div>
            <div className="flex justify-between"><dt>Duplicate rows (will be skipped):</dt><dd className="font-medium text-yellow-600 dark:text-yellow-400">{previewData.duplicate_rows}</dd></div>
          </dl>
        </div>

        <div className="flex justify-center gap-3">
          <button
            onClick={goBack}
            className="px-6 py-2 text-sm font-medium text-gray-700 dark:text-gray-200 bg-gray-100 dark:bg-gray-700 rounded-lg hover:bg-gray-200 dark:hover:bg-gray-600 transition-colors"
          >
            Back
          </button>
          <button
            onClick={confirmImport}
            disabled={confirming}
            className="px-6 py-2 text-sm font-medium text-white bg-green-600 rounded-lg hover:bg-green-700 transition-colors disabled:opacity-50 disabled:cursor-not-allowed flex items-center gap-2"
          >
            {confirming ? (
              <>
                <svg className="animate-spin h-5 w-5" viewBox="0 0 24 24">
                  <circle className="opacity-25" cx="12" cy="12" r="10" stroke="currentColor" strokeWidth="4" fill="none" />
                  <path className="opacity-75" fill="currentColor" d="M4 12a8 8 0 018-8V0C5.373 0 0 5.373 0 12h4zm2 5.291A7.962 7.962 0 014 12H0c0 3.042 1.135 5.824 3 7.938l3-2.647z" />
                </svg>
                Importing...
              </>
            ) : (
              'Confirm Import'
            )}
          </button>
        </div>

        {error && (
          <div className="p-4 bg-red-50 dark:bg-red-900/30 border border-red-200 dark:border-red-800 rounded-lg text-red-700 dark:text-red-300 text-sm">
            {error}
          </div>
        )}
      </div>
    );
  };

  const renderResultStage = () => {
    if (!resultData) return null;
    
    const isSuccess = resultData.status === 'success';
    
    return (
      <div className="space-y-6 text-center">
        <div className={`w-16 h-16 rounded-full flex items-center justify-center mx-auto mb-4 ${isSuccess ? 'bg-green-100 dark:bg-green-900/30' : 'bg-red-100 dark:bg-red-900/30'}`}>
          <svg className={`w-8 h-8 ${isSuccess ? 'text-green-600 dark:text-green-400' : 'text-red-600 dark:text-red-400'}`} fill="none" stroke="currentColor" viewBox="0 0 24 24">
            {isSuccess ? (
              <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M5 13l4 4L19 7" />
            ) : (
              <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M6 18L18 6M6 6l12 12" />
            )}
          </svg>
        </div>
        
        <h3 className="text-xl font-semibold text-gray-900 dark:text-white">
          {isSuccess ? 'Import Successful' : 'Import Failed'}
        </h3>
        
        <p className="mt-2 text-gray-600 dark:text-gray-400 max-w-md mx-auto">
          {resultData.message}
        </p>

        <div className="bg-gray-50 dark:bg-gray-800 rounded-xl p-6 border border-gray-200 dark:border-gray-700 text-left">
          <h4 className="font-medium text-gray-900 dark:text-white mb-3">Results</h4>
          <dl className="space-y-2 text-sm text-gray-700 dark:text-gray-300">
            <div className="flex justify-between">
              <dt>Successfully imported:</dt>
              <dd className="font-medium text-green-600 dark:text-green-400">{resultData.imported}</dd>
            </div>
            <div className="flex justify-between">
              <dt>Failed:</dt>
              <dd className="font-medium text-red-600 dark:text-red-400">{resultData.failed}</dd>
            </div>
          </dl>

          {resultData.failures.length > 0 && (
            <div className="mt-4 pt-4 border-t border-gray-200 dark:border-gray-700">
              <h5 className="font-medium text-red-800 dark:text-red-200 mb-2">Failures</h5>
              <div className="space-y-1 max-h-48 overflow-y-auto">
                {resultData.failures.map((failure, idx) => (
                  <div key={idx} className="text-sm text-red-700 dark:text-red-300 bg-white dark:bg-red-900/30 p-2 rounded">
                    Row {failure.row_number} (Matric: {failure.matric_number}): {failure.error}
                  </div>
                ))}
              </div>
            </div>
          )}

          {resultData.students.length > 0 && (
            <div className="mt-4 pt-4 border-t border-gray-200 dark:border-gray-700">
              <h5 className="font-medium text-green-800 dark:text-green-200 mb-2">Imported Students</h5>
              <div className="space-y-1 max-h-48 overflow-y-auto">
                {resultData.students.map((student, idx) => (
                  <div key={idx} className="text-sm text-green-700 dark:text-green-300 bg-white dark:bg-green-900/30 p-2 rounded">
                    {student.full_name} ({student.matric_number})
                  </div>
                ))}
              </div>
            </div>
          )}

          {previewData && previewData.invalid_rows > 0 && (
            <div className="mt-4 pt-4 border-t border-gray-200 dark:border-gray-700">
              <button
                onClick={downloadErrorReport}
                disabled={downloadingReport}
                className="w-full px-4 py-2 text-sm font-medium text-white bg-red-600 rounded-lg hover:bg-red-700 transition-colors disabled:opacity-50 flex items-center justify-center gap-2"
              >
                <svg className="w-5 h-5" fill="none" stroke="currentColor" viewBox="0 0 24 24">
                  <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M4 16v1a3 3 0 003 3h10a3 3 0 003-3v-1m-4-8l-4-4m0 0L8 8m4-4v12" />
                </svg>
                {downloadingReport ? 'Downloading...' : 'Download Error Report'}
              </button>
            </div>
          )}
        </div>

        <div className="flex justify-center gap-3">
          <button
            onClick={() => {
              onImportComplete();
              onClose();
            }}
            className="px-6 py-2 text-sm font-medium text-white bg-blue-600 rounded-lg hover:bg-blue-700 transition-colors"
          >
            Done
          </button>
          <button
            onClick={resetWorkflow}
            className="px-6 py-2 text-sm font-medium text-gray-700 dark:text-gray-200 bg-gray-100 dark:bg-gray-700 rounded-lg hover:bg-gray-200 dark:hover:bg-gray-600 transition-colors"
          >
            Import More
          </button>
        </div>

        {error && (
          <div className="p-4 bg-red-50 dark:bg-red-900/30 border border-red-200 dark:border-red-800 rounded-lg text-red-700 dark:text-red-300 text-sm">
            {error}
          </div>
        )}
      </div>
    );
  };

  return (
    <div className="fixed inset-0 z-50 overflow-y-auto">
      <div className="flex min-h-full items-center justify-center p-4">
        <div className="fixed inset-0 bg-black/50 transition-opacity" onClick={onClose} />
        
        <div className="relative bg-white dark:bg-gray-800 rounded-xl shadow-xl max-w-4xl w-full max-h-[90vh] overflow-y-auto">
          <div className="flex items-center justify-between p-6 border-b border-gray-200 dark:border-gray-700 sticky top-0 bg-white dark:bg-gray-800 z-10 rounded-t-xl">
            <div>
              <h2 className="text-xl font-semibold text-gray-900 dark:text-white">Import Students (Excel)</h2>
              <p className="text-sm text-gray-500 dark:text-gray-400 mt-1">
                {stage === 'template' && 'Step 1 of 4: Download Template'}
                {stage === 'preview' && 'Step 2 of 4: Preview Data'}
                {stage === 'confirm' && 'Step 3 of 4: Confirm Import'}
                {stage === 'result' && 'Step 4 of 4: Import Complete'}
              </p>
            </div>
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

          <div className="p-6">
            {error && stage !== 'result' && (
              <div className="mb-6 p-4 bg-red-50 dark:bg-red-900/30 border border-red-200 dark:border-red-800 rounded-lg text-red-700 dark:text-red-300 text-sm" role="alert">
                {error}
              </div>
            )}

            {stage === 'template' && renderTemplateStage()}
            {stage === 'preview' && renderPreviewStage()}
            {stage === 'confirm' && renderConfirmStage()}
            {stage === 'result' && renderResultStage()}
          </div>
        </div>
      </div>
    </div>
  );
}