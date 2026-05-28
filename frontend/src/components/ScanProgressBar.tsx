/**
 * 扫描进度条组件
 */
import { FileText, Loader2 } from 'lucide-react';
import type { ScanProgress } from './FolderSelector';
import { useTranslation } from '../i18n'

interface ScanProgressBarProps {
  progress: ScanProgress;
}

export default function ScanProgressBar({ progress }: ScanProgressBarProps) {
  const { t } = useTranslation()
  const { progress: percentage, totalFiles, processedFiles, currentFile, status, message } = progress;
  const isScanning = status === 'scanning' || status === 'started';
  const isCompleted = status === 'completed';
  const isError = status === 'error';

  return (
    <div className="space-y-4">
      {/* 状态指示 */}
      <div className="flex items-center space-x-3">
        {isScanning && (
          <Loader2 className="w-6 h-6 text-blue-600 animate-spin" />
        )}
        {isCompleted && (
          <div className="w-6 h-6 rounded-full bg-green-500 flex items-center justify-center">
            <svg className="w-4 h-4 text-white" fill="none" stroke="currentColor" viewBox="0 0 24 24">
              <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M5 13l4 4L19 7" />
            </svg>
          </div>
        )}
        {isError && (
          <div className="w-6 h-6 rounded-full bg-red-500 flex items-center justify-center">
            <svg className="w-4 h-4 text-white" fill="none" stroke="currentColor" viewBox="0 0 24 24">
              <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M6 18L18 6M6 6l12 12" />
            </svg>
          </div>
        )}

        <div className="flex-1">
          {isScanning && (
            <p className="text-sm font-medium text-gray-900">{message || t('scanning_files')}</p>
          )}
          {isCompleted && (
            <p className="text-sm font-medium text-green-600">{t('scan_complete')}</p>
          )}
          {isError && (
            <>
              <p className="text-sm font-medium text-red-600">{t('scan_failed')}</p>
              {message && (
                <p className="text-xs text-gray-500 mt-1">{message}</p>
              )}
            </>
          )}
        </div>
      </div>

      {/* 进度条 */}
      <div className="relative">
        <div className="overflow-hidden h-2 text-xs flex rounded bg-gray-200">
          <div
            style={{ width: `${percentage * 100}%` }}
            className={`shadow-none flex flex-col text-center whitespace-nowrap text-white justify-center transition-all duration-500 ${
              isCompleted ? 'bg-green-500' : isError ? 'bg-red-500' : 'bg-blue-600'
            }`}
          />
        </div>
        <div className="absolute inset-0 flex items-center justify-center">
          <span className="text-xs font-medium text-gray-700 bg-white bg-opacity-75 px-2 rounded">
            {Math.round(percentage * 100)}%
          </span>
        </div>
      </div>

      {/* 统计信息 */}
      {(isScanning || isCompleted) && (
        <div className="flex items-center justify-between text-sm">
          <div className="flex items-center space-x-2">
            <FileText className="w-4 h-4 text-gray-500" />
            <span className="text-gray-600">
              {t('processed_files', { processed: processedFiles, total: totalFiles })}
            </span>
          </div>
        </div>
      )}

      {/* 当前文件 */}
      {isScanning && currentFile && (
        <div className="text-xs text-gray-500 truncate" title={currentFile}>
          {t('processing_file', { file: currentFile })}
        </div>
      )}
    </div>
  );
}
