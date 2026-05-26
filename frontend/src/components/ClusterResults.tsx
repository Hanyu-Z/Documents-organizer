/**
 * 聚类结果展示组件
 */
import { useState } from 'react';
import {
  Folder,
  FileText,
  Code,
  Database,
  Image as ImageIcon,
  Download,
  Edit2,
  ChevronDown,
  ChevronRight,
  Sparkles
} from 'lucide-react';
import type { ClusterInfo, FileInfo } from '../types';
import { clusterApi } from '../services/api';

interface ClusterResultsProps {
  clusters: ClusterInfo[];
  onClusterRename?: (clusterId: string, newName: string) => void;
  onClusterExport?: (clusterId: string) => void;
}

export default function ClusterResults({
  clusters,
  onClusterRename,
  onClusterExport
}: ClusterResultsProps) {
  const [expandedClusters, setExpandedClusters] = useState<Set<string>>(new Set());
  const [expandedCategories, setExpandedCategories] = useState<Set<string>>(new Set());
  const [editingCluster, setEditingCluster] = useState<string | null>(null);
  const [newClusterName, setNewClusterName] = useState('');

  const toggleCluster = (clusterId: string) => {
    const newExpanded = new Set(expandedClusters);
    if (newExpanded.has(clusterId)) {
      newExpanded.delete(clusterId);
    } else {
      newExpanded.add(clusterId);
    }
    setExpandedClusters(newExpanded);
  };

  const toggleCategory = (key: string) => {
    const newExpanded = new Set(expandedCategories);
    if (newExpanded.has(key)) {
      newExpanded.delete(key);
    } else {
      newExpanded.add(key);
    }
    setExpandedCategories(newExpanded);
  };

  const handleRename = (clusterId: string) => {
    if (newClusterName.trim()) {
      onClusterRename?.(clusterId, newClusterName);
      setEditingCluster(null);
      setNewClusterName('');
    }
  };

  const handleExport = async (clusterId: string) => {
    try {
      await clusterApi.exportCluster(clusterId);
      onClusterExport?.(clusterId);
    } catch (error) {
      console.error('导出失败:', error);
      alert('导出失败: ' + (error as Error).message);
    }
  };

  const getFileIcon = (file: FileInfo) => {
    switch (file.file_type) {
      case 'document':
        return <FileText className="w-4 h-4 text-blue-500" />;
      case 'code':
        return <Code className="w-4 h-4 text-green-500" />;
      case 'data':
        return <Database className="w-4 h-4 text-purple-500" />;
      case 'image':
        return <ImageIcon className="w-4 h-4 text-pink-500" />;
      default:
        return <FileText className="w-4 h-4 text-gray-500" />;
    }
  };

  const getCategoryInfo = (key: string) => {
    const categories = {
      reference: { name: '参考文件', icon: '📚', color: 'blue' },
      material: { name: '资料文件', icon: '📄', color: 'green' },
      executable: { name: '执行文件', icon: '⚡', color: 'yellow' },
      test: { name: '测试文件', icon: '🧪', color: 'purple' }
    };
    return categories[key as keyof typeof categories] || { name: key, icon: '📁', color: 'gray' };
  };

  const formatDate = (dateStr: string) => {
    return new Date(dateStr).toLocaleDateString('zh-CN', {
      year: 'numeric',
      month: 'short',
      day: 'numeric'
    });
  };

  const formatFileSize = (bytes: number) => {
    if (bytes < 1024) return bytes + ' B';
    if (bytes < 1024 * 1024) return (bytes / 1024).toFixed(1) + ' KB';
    return (bytes / (1024 * 1024)).toFixed(1) + ' MB';
  };

  return (
    <div className="space-y-4">
      <div className="flex items-center justify-between">
        <h2 className="text-2xl font-bold text-gray-900">聚类结果</h2>
        <div className="text-sm text-gray-600">
          共 {clusters.length} 个聚类
        </div>
      </div>

      {clusters.map((cluster) => (
        <div
          key={cluster.id}
          className="bg-white rounded-lg border border-gray-200 overflow-hidden"
        >
          {/* 聚类头部 */}
          <div className="p-4 bg-gray-50 border-b border-gray-200">
            <div className="flex items-center justify-between">
              <div className="flex items-center space-x-3 flex-1">
                {cluster.name.startsWith('🎯') && <Sparkles className="w-5 h-5 text-yellow-500" />}
                <button
                  onClick={() => toggleCluster(cluster.id)}
                  className="flex items-center space-x-2 flex-1 text-left"
                >
                  {expandedClusters.has(cluster.id) ? (
                    <ChevronDown className="w-5 h-5 text-gray-400" />
                  ) : (
                    <ChevronRight className="w-5 h-5 text-gray-400" />
                  )}
                  {editingCluster === cluster.id ? (
                    <input
                      type="text"
                      value={newClusterName}
                      onChange={(e) => setNewClusterName(e.target.value)}
                      onKeyPress={(e) => e.key === 'Enter' && handleRename(cluster.id)}
                      onBlur={() => handleRename(cluster.id)}
                      className="flex-1 px-2 py-1 border border-blue-500 rounded focus:outline-none"
                      autoFocus
                    />
                  ) : (
                    <h3 className="font-semibold text-gray-900">{cluster.name}</h3>
                  )}
                </button>
              </div>

              <div className="flex items-center space-x-2">
                <span className="text-sm text-gray-600">{cluster.file_count} 个文件</span>
                <button
                  onClick={() => {
                    setEditingCluster(cluster.id);
                    setNewClusterName(cluster.name);
                  }}
                  className="p-1 hover:bg-gray-200 rounded"
                  title="重命名"
                >
                  <Edit2 className="w-4 h-4 text-gray-600" />
                </button>
                <button
                  onClick={() => handleExport(cluster.id)}
                  className="p-1 hover:bg-gray-200 rounded"
                  title="导出"
                >
                  <Download className="w-4 h-4 text-gray-600" />
                </button>
              </div>
            </div>

            {/* 聚类信息 */}
            <div className="mt-3 flex items-center space-x-4 text-sm text-gray-600">
              {cluster.time_range.start && (
                <span>
                  {formatDate(cluster.time_range.start)} - {formatDate(cluster.time_range.end)}
                </span>
              )}
              {cluster.keywords.length > 0 && (
                <div className="flex items-center space-x-1">
                  <span>关键词:</span>
                  {cluster.keywords.map((keyword, idx) => (
                    <span
                      key={idx}
                      className="px-2 py-0.5 bg-blue-100 text-blue-700 rounded text-xs"
                    >
                      {keyword}
                    </span>
                  ))}
                </div>
              )}
            </div>
          </div>

          {/* 聚类内容 */}
          {expandedClusters.has(cluster.id) && (
            <div className="p-4">
              {/* 子分类 */}
              {Object.entries(cluster.sub_categories).filter(([_, files]) => files && files.length > 0).map(([categoryKey, files]) => {
                const categoryInfo = getCategoryInfo(categoryKey);
                const categoryKeyFull = `${cluster.id}-${categoryKey}`;
                const isExpanded = expandedCategories.has(categoryKeyFull);

                return (
                  <div key={categoryKey} className="mb-4 last:mb-0">
                    <button
                      onClick={() => toggleCategory(categoryKeyFull)}
                      className="flex items-center space-x-2 w-full text-left p-2 hover:bg-gray-50 rounded"
                    >
                      {isExpanded ? (
                        <ChevronDown className="w-4 h-4 text-gray-400" />
                      ) : (
                        <ChevronRight className="w-4 h-4 text-gray-400" />
                      )}
                      <span className="text-lg">{categoryInfo.icon}</span>
                      <span className="font-medium text-gray-700">{categoryInfo.name}</span>
                      <span className="text-sm text-gray-500">({files?.length || 0})</span>
                    </button>

                    {isExpanded && files && (
                      <div className="ml-6 mt-2 space-y-1">
                        {files.map((file, idx) => (
                          <div
                            key={idx}
                            className="flex items-center space-x-3 p-2 hover:bg-gray-50 rounded text-sm"
                          >
                            {getFileIcon(file)}
                            <div className="flex-1 min-w-0">
                              <div className="font-medium text-gray-900 truncate">{file.name}</div>
                              <div className="text-xs text-gray-500 truncate">{file.path}</div>
                            </div>
                            <div className="text-xs text-gray-500">
                              {formatFileSize(file.size)}
                            </div>
                          </div>
                        ))}
                      </div>
                    )}
                  </div>
                );
              })}
            </div>
          )}
        </div>
      ))}
    </div>
  );
}
