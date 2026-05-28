/**
 * 交互式文件夹浏览器
 * 通过后端 /api/browse 接口列出子目录，用户点击导航
 */
import { useEffect, useState } from 'react';
import { ArrowUp, Folder, Loader2, X, Home, HardDrive, Check } from 'lucide-react';
import { systemApi } from '../services/api';
import type { BrowseResponse } from '../types';
import { useTranslation } from '../i18n'

interface FolderBrowserProps {
  initialPath?: string;
  onSelect: (path: string) => void;
  onClose: () => void;
}

const QUICK_JUMPS = [
  { label: 'root', path: '/', icon: HardDrive },
  { label: 'user_home', path: '~', icon: Home },
  { label: '/Users', path: '/Users', icon: Folder },
  { label: '/Applications', path: '/Applications', icon: Folder },
  { label: '/Volumes', path: '/Volumes', icon: HardDrive },
];

export default function FolderBrowser({ initialPath, onSelect, onClose }: FolderBrowserProps) {
  const { t } = useTranslation()
  const [data, setData] = useState<BrowseResponse | null>(null);
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const [manualPath, setManualPath] = useState('');
  const [copyHint, setCopyHint] = useState<string | null>(null);

  const load = async (path?: string) => {
    setLoading(true);
    setError(null);
    try {
      const resp = await systemApi.browse(path);
      setData(resp);
      setManualPath(resp.path);
    } catch (e: any) {
      setError(e?.response?.data?.detail || (e as Error).message);
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    load(initialPath);
  }, [initialPath]);

  const copyToClipboard = async (text: string) => {
    try {
      if (navigator.clipboard && window.isSecureContext) {
        await navigator.clipboard.writeText(text);
      } else {
        // 不安全上下文 (http) 下的降级方案
        const ta = document.createElement('textarea');
        ta.value = text;
        ta.style.position = 'fixed';
        ta.style.opacity = '0';
        document.body.appendChild(ta);
        ta.select();
        document.execCommand('copy');
        document.body.removeChild(ta);
      }
      return true;
    } catch {
      return false;
    }
  };

  const handleConfirm = async () => {
    if (!data) return;
    const ok = await copyToClipboard(data.path);
    setCopyHint(ok ? t('copy_success', { path: data.path }) : t('copy_failed', { path: data.path }));
    onSelect(data.path);
  };

  return (
    <div
      className="fixed inset-0 z-50 flex items-center justify-center bg-black/40 p-4"
      onClick={onClose}
    >
      <div
        className="bg-white rounded-xl shadow-2xl w-full max-w-2xl max-h-[85vh] flex flex-col overflow-hidden"
        onClick={(e) => e.stopPropagation()}
      >
        {/* 头部 */}
        <div className="flex items-center justify-between px-5 py-4 border-b border-gray-200">
          <div className="flex items-center space-x-2">
            <Folder className="w-5 h-5 text-blue-600" />
            <h3 className="font-semibold text-gray-900">{t('select_folder')}</h3>
          </div>
          <button onClick={onClose} className="p-1 hover:bg-gray-100 rounded">
            <X className="w-5 h-5 text-gray-500" />
          </button>
        </div>

        {/* 快捷跳转 */}
        <div className="flex flex-wrap items-center gap-2 px-5 py-3 border-b border-gray-200">
          {QUICK_JUMPS.map((q) => {
            const Icon = q.icon;
            return (
              <button
                key={q.label}
                onClick={() => load(q.path)}
                className="flex items-center space-x-1 px-3 py-1.5 text-xs rounded-full border border-gray-200 hover:bg-blue-50 hover:border-blue-300 transition-colors"
                title={q.path}
              >
                <Icon className="w-3.5 h-3.5 text-gray-600" />
                <span className="text-gray-700">{t(q.label as string)}</span>
              </button>
            );
          })}
        </div>

        {/* 当前路径 + 上级 + 手输 */}
        <div className="flex items-center space-x-2 px-5 py-3 bg-gray-50 border-b border-gray-200">
          <button
            onClick={() => data?.parent && load(data.parent)}
            disabled={!data?.parent}
            className="p-1.5 rounded hover:bg-gray-200 disabled:opacity-40 disabled:cursor-not-allowed flex-shrink-0"
            title={t('parent_directory')}
          >
            <ArrowUp className="w-4 h-4 text-gray-700" />
          </button>
          <input
            type="text"
            value={manualPath}
            onChange={(e) => setManualPath(e.target.value)}
            onKeyDown={(e) => {
              if (e.key === 'Enter') load(manualPath);
            }}
            placeholder="输入绝对路径后回车跳转"
            className="flex-1 px-3 py-1.5 text-sm font-mono border border-gray-200 rounded focus:outline-none focus:ring-2 focus:ring-blue-500 bg-white"
          />
          <button
            onClick={() => load(manualPath)}
            className="px-3 py-1.5 text-xs text-white bg-blue-600 hover:bg-blue-700 rounded transition-colors flex-shrink-0"
          >
            {t('go')}
          </button>
        </div>

        {/* 列表 */}
        <div className="flex-1 overflow-y-auto min-h-[200px]">
          {loading && (
            <div className="flex items-center justify-center py-12 text-gray-500">
              <Loader2 className="w-5 h-5 animate-spin mr-2" />
              {t('loading')}
            </div>
          )}
          {error && (
            <div className="m-5 p-3 bg-red-50 border border-red-200 rounded text-sm text-red-700">
              {error}
            </div>
          )}
          {!loading && !error && data && data.dirs.length === 0 && (
            <div className="text-center py-12 text-sm text-gray-500">
              {t('no_subfolders')}
            </div>
          )}
          {!loading && !error && data && data.dirs.length > 0 && (
            <ul className="divide-y divide-gray-100">
              {data.dirs.map((d) => (
                <li key={d.path}>
                  <button
                    onClick={() => load(d.path)}
                    className="w-full flex items-center space-x-3 px-5 py-2.5 text-left hover:bg-blue-50 transition-colors"
                  >
                    <Folder className="w-4 h-4 text-blue-500 flex-shrink-0" />
                    <span className="text-sm text-gray-800 truncate">{d.name}</span>
                  </button>
                </li>
              ))}
            </ul>
          )}
        </div>

        {/* 复制提示 */}
        {copyHint && (
          <div className="px-5 py-2 bg-green-50 border-t border-green-200 text-xs text-green-700 flex items-center space-x-1.5">
            <Check className="w-3.5 h-3.5 flex-shrink-0" />
            <span className="truncate">{copyHint}</span>
          </div>
        )}

        {/* 底部确认 */}
        <div className="flex items-center justify-end space-x-3 px-5 py-3 border-t border-gray-200 bg-gray-50">
          <button
            onClick={onClose}
            className="px-4 py-2 text-sm text-gray-700 hover:bg-gray-200 rounded-lg transition-colors"
          >
            {t('cancel')}
          </button>
          <button
            onClick={handleConfirm}
            disabled={!data}
            className="px-4 py-2 text-sm font-medium text-white bg-blue-600 hover:bg-blue-700 disabled:bg-gray-300 disabled:cursor-not-allowed rounded-lg transition-colors"
          >
            {t('select_copy_path')}
          </button>
        </div>
      </div>
    </div>
  );
}
