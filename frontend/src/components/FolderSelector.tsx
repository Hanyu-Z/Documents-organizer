/**
 * 文件夹选择器组件
 */
import { useState } from 'react';
import { FolderOpen, Home, Monitor, HardDrive, Check } from 'lucide-react';
import { scanApi, systemApi } from '../services/api';
import type { ScanRequest } from '../types';
import FolderBrowser from './FolderBrowser';

interface FolderSelectorProps {
  onScanStart: () => void;
  onProgress: (progress: ScanProgress) => void;
  onComplete: () => void;
}

export interface ScanProgress {
  status: string;
  message: string;
  progress: number;
  totalFiles: number;
  processedFiles: number;
  currentFile?: string;
}

export default function FolderSelector({
  onScanStart,
  onProgress,
  onComplete
}: FolderSelectorProps) {
  const [scanning, setScanning] = useState(false);
  const [selectedPath, setSelectedPath] = useState<string>('');
  const [browserOpen, setBrowserOpen] = useState(false);
  const [pickingNative, setPickingNative] = useState(false);
  const [copyHint, setCopyHint] = useState<string | null>(null);

  const copyToClipboard = async (text: string) => {
    try {
      if (navigator.clipboard && window.isSecureContext) {
        await navigator.clipboard.writeText(text);
      } else {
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

  const applyPickedPath = async (path: string) => {
    setSelectedPath(path);
    const ok = await copyToClipboard(path);
    setCopyHint(ok ? `已选择并复制到剪贴板：${path}` : `已选择：${path}（剪贴板复制失败）`);
    setTimeout(() => setCopyHint(null), 3500);
  };

  const handleNativePicker = async () => {
    setPickingNative(true);
    try {
      const result = await systemApi.nativePicker();
      if (!result.canceled && result.path) {
        await applyPickedPath(result.path);
      }
    } catch (error: any) {
      const detail = error?.response?.data?.detail || (error as Error).message;
      // 不支持原生选择器时降级到内置浏览器
      if (typeof detail === 'string' && detail.includes('仅支持 macOS')) {
        setBrowserOpen(true);
      } else {
        alert('打开选择器失败：' + detail);
      }
    } finally {
      setPickingNative(false);
    }
  };

  // 预设的常用路径
  const homeDir = (import.meta.env.VITE_HOME_DIR as string) || '/Users/zs';
  const commonPaths = [
    { name: '桌面', path: `${homeDir}/Desktop`, icon: Monitor },
    { name: '文档', path: `${homeDir}/Documents`, icon: FolderOpen },
    { name: '下载', path: `${homeDir}/Downloads`, icon: FolderOpen },
    { name: '用户目录', path: homeDir, icon: Home },
    { name: '根目录', path: '/', icon: HardDrive },
  ];

  const handleQuickSelect = (path: string) => {
    setSelectedPath(path);
  };

  const handleScan = async () => {
    if (!selectedPath) {
      alert('请先选择要扫描的文件夹');
      return;
    }

    setScanning(true);
    onScanStart();

    try {
      // 启动扫描
      const request: ScanRequest = {
        path: selectedPath,
        recursive: true,
        max_depth: 5,
        exclude_patterns: []
      };

      await scanApi.startScan(request);

      // 轮询进度
      const pollProgress = setInterval(async () => {
        try {
          const progress = await scanApi.getProgress();
          onProgress({
            status: progress.status,
            message: progress.message,
            progress: progress.progress,
            totalFiles: progress.total_files,
            processedFiles: progress.processed_files,
            currentFile: progress.current_file
          });

          if (progress.status === 'completed') {
            clearInterval(pollProgress);
            setScanning(false);
            onComplete();
          } else if (progress.status === 'error') {
            clearInterval(pollProgress);
            setScanning(false);
            alert('扫描出错: ' + progress.message);
          }
        } catch (error) {
          console.error('获取进度失败:', error);
          clearInterval(pollProgress);
          setScanning(false);
        }
      }, 1000); // 每秒查询一次

    } catch (error) {
      console.error('启动扫描失败:', error);
      alert('启动扫描失败: ' + (error as Error).message);
      setScanning(false);
    }
  };

  return (
    <div className="space-y-6">
      {/* 标题 */}
      <div>
        <h2 className="text-2xl font-bold text-gray-900">选择文件夹</h2>
        <p className="mt-2 text-sm text-gray-600">
          选择要整理的文件夹，系统将自动分析文件内容并进行语义聚类
        </p>
      </div>

      {/* 快速选择 */}
      <div>
        <label className="block text-sm font-medium text-gray-700 mb-3">
          快速选择
        </label>
        <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-3 gap-3">
          {commonPaths.map((item) => {
            const Icon = item.icon;
            return (
              <button
                key={item.name}
                onClick={() => handleQuickSelect(item.path)}
                className={`flex items-center space-x-3 p-4 rounded-lg border-2 transition-all ${
                  selectedPath === item.path
                    ? 'border-blue-500 bg-blue-50'
                    : 'border-gray-200 hover:border-gray-300 hover:bg-gray-50'
                }`}
              >
                <Icon className="w-5 h-5 text-gray-600" />
                <div className="text-left">
                  <div className="font-medium text-gray-900">{item.name}</div>
                  <div className="text-xs text-gray-500 truncate">{item.path}</div>
                </div>
              </button>
            );
          })}
        </div>
      </div>

      {/* 自定义路径输入 */}
      <div>
        <label className="block text-sm font-medium text-gray-700 mb-2">
          或输入自定义路径
        </label>
        <div className="flex space-x-2">
          <input
            type="text"
            value={selectedPath}
            onChange={(e) => setSelectedPath(e.target.value)}
            placeholder="/Users/zs/CustomFolder"
            className="flex-1 px-4 py-2 border border-gray-300 rounded-lg focus:ring-2 focus:ring-blue-500 focus:border-transparent"
          />
          <button
            type="button"
            onClick={handleNativePicker}
            disabled={pickingNative}
            className="px-4 py-2 border border-gray-300 rounded-lg hover:bg-gray-50 disabled:opacity-60 disabled:cursor-not-allowed transition-colors flex items-center space-x-2 text-sm text-gray-700"
            title="打开系统选择文件夹对话框"
          >
            <FolderOpen className="w-4 h-4" />
            <span>{pickingNative ? '等待选择...' : '浏览...'}</span>
          </button>
        </div>
        {copyHint && (
          <div className="mt-2 flex items-center space-x-1.5 px-3 py-2 bg-green-50 border border-green-200 rounded text-xs text-green-700">
            <Check className="w-3.5 h-3.5 flex-shrink-0" />
            <span className="truncate">{copyHint}</span>
          </div>
        )}
      </div>

      {/* 扫描按钮 */}
      <button
        onClick={handleScan}
        disabled={scanning || !selectedPath}
        className={`w-full py-3 px-6 rounded-lg font-medium text-white transition-all ${
          scanning || !selectedPath
            ? 'bg-gray-300 cursor-not-allowed'
            : 'bg-blue-600 hover:bg-blue-700 active:bg-blue-800'
        }`}
      >
        {scanning ? '正在扫描...' : '开始扫描'}
      </button>

      {browserOpen && (
        <FolderBrowser
          initialPath={selectedPath || undefined}
          onSelect={(path) => {
            applyPickedPath(path);
            setBrowserOpen(false);
          }}
          onClose={() => setBrowserOpen(false)}
        />
      )}
    </div>
  );
}
