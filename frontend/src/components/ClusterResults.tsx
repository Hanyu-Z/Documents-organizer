/**
 * 聚类结果展示组件
 * 每个聚类是一个柔和风格的卡片块，内部分类作为嵌套的小组件，
 * 文件以图标网格的形式展示，整体配色清新柔和。
 */
import { useState } from 'react';
import {
  FileText,
  FileCode2,
  FileSpreadsheet,
  FileImage,
  File as FileIcon,
  Download,
  Edit2,
  ChevronDown,
  ChevronUp,
  Sparkles,
  ExternalLink,
  FolderSearch,
  Calendar,
  Files,
  Check,
  X,
  MessageSquareText,
  } from 'lucide-react';
  import type { ClusterInfo, FileInfo } from '../types';

import { clusterApi, systemApi } from '../services/api';
import { useTranslation } from '../i18n'

interface ClusterResultsProps {
  clusters: ClusterInfo[];
  onClusterRename?: (clusterId: string, newName: string) => void;
  onClusterExport?: (clusterId: string) => void;
}

// 柔和的莫兰迪 / 马卡龙系配色，循环使用
const CLUSTER_THEMES = [
  { accent: 'from-sky-400 to-blue-400', soft: 'from-sky-50 to-blue-50/40', ring: 'ring-sky-200/60', text: 'text-sky-700', bg: 'bg-sky-50' },
  { accent: 'from-violet-400 to-purple-400', soft: 'from-violet-50 to-purple-50/40', ring: 'ring-violet-200/60', text: 'text-violet-700', bg: 'bg-violet-50' },
  { accent: 'from-emerald-400 to-teal-400', soft: 'from-emerald-50 to-teal-50/40', ring: 'ring-emerald-200/60', text: 'text-emerald-700', bg: 'bg-emerald-50' },
  { accent: 'from-amber-400 to-orange-400', soft: 'from-amber-50 to-orange-50/40', ring: 'ring-amber-200/60', text: 'text-amber-700', bg: 'bg-amber-50' },
  { accent: 'from-rose-400 to-pink-400', soft: 'from-rose-50 to-pink-50/40', ring: 'ring-rose-200/60', text: 'text-rose-700', bg: 'bg-rose-50' },
  { accent: 'from-cyan-400 to-teal-400', soft: 'from-cyan-50 to-teal-50/40', ring: 'ring-cyan-200/60', text: 'text-cyan-700', bg: 'bg-cyan-50' },
];

const CATEGORY_COLORS = [
  { icon: '📁', chip: 'bg-cyan-100 text-cyan-700', soft: 'bg-cyan-50/80', border: 'border-cyan-200/60' },
  { icon: '🗂️', chip: 'bg-indigo-100 text-indigo-700', soft: 'bg-indigo-50/80', border: 'border-indigo-200/60' },
  { icon: '📑', chip: 'bg-fuchsia-100 text-fuchsia-700', soft: 'bg-fuchsia-50/80', border: 'border-fuchsia-200/60' },
  { icon: '📦', chip: 'bg-rose-100 text-rose-700', soft: 'bg-rose-50/80', border: 'border-rose-200/60' },
  { icon: '🏷️', chip: 'bg-orange-100 text-orange-700', soft: 'bg-orange-50/80', border: 'border-orange-200/60' },
  { icon: '🧩', chip: 'bg-lime-100 text-lime-700', soft: 'bg-lime-50/80', border: 'border-lime-200/60' },
  { icon: '✨', chip: 'bg-teal-100 text-teal-700', soft: 'bg-teal-50/80', border: 'border-teal-200/60' },
];

function getCategoryTheme(categoryKey: string) {
  const knownThemes: Record<string, any> = {
    reference: { translationKey: 'category_reference', icon: '📚', chip: 'bg-sky-100 text-sky-700', soft: 'bg-sky-50/80', border: 'border-sky-200/60' },
    material: { translationKey: 'category_material', icon: '📄', chip: 'bg-emerald-100 text-emerald-700', soft: 'bg-emerald-50/80', border: 'border-emerald-200/60' },
    executable: { translationKey: 'category_executable', icon: '⚡', chip: 'bg-amber-100 text-amber-700', soft: 'bg-amber-50/80', border: 'border-amber-200/60' },
    test: { translationKey: 'category_test', icon: '🧪', chip: 'bg-violet-100 text-violet-700', soft: 'bg-violet-50/80', border: 'border-violet-200/60' },
  };

  if (knownThemes[categoryKey]) return knownThemes[categoryKey];

  let hash = 0;
  for (let i = 0; i < categoryKey.length; i++) {
    hash = categoryKey.charCodeAt(i) + ((hash << 5) - hash);
  }
  const index = Math.abs(hash) % CATEGORY_COLORS.length;
  const color = CATEGORY_COLORS[index];
  
  const formattedName = categoryKey.charAt(0).toUpperCase() + categoryKey.slice(1);
  return { ...color, name: formattedName };
}

// 按扩展名 → 友好图标 & 配色
function getFileVisual(file: FileInfo) {
  const ext = (file.extension || '').toLowerCase().replace(/^\./, '');
  if (['pdf'].includes(ext)) {
    return { Icon: FileText, color: 'text-rose-500', bg: 'bg-rose-50' };
  }
  if (['doc', 'docx'].includes(ext)) {
    return { Icon: FileText, color: 'text-sky-500', bg: 'bg-sky-50' };
  }
  if (['md', 'markdown', 'txt'].includes(ext)) {
    return { Icon: FileText, color: 'text-slate-500', bg: 'bg-slate-50' };
  }
  if (['xls', 'xlsx', 'csv'].includes(ext)) {
    return { Icon: FileSpreadsheet, color: 'text-emerald-500', bg: 'bg-emerald-50' };
  }
  if (['png', 'jpg', 'jpeg', 'gif', 'svg', 'webp'].includes(ext)) {
    return { Icon: FileImage, color: 'text-pink-500', bg: 'bg-pink-50' };
  }
  if (['py', 'js', 'ts', 'tsx', 'jsx', 'java', 'cpp', 'c', 'h', 'go', 'rs', 'rb', 'php'].includes(ext)) {
    return { Icon: FileCode2, color: 'text-violet-500', bg: 'bg-violet-50' };
  }
  if (['json', 'yaml', 'yml', 'xml'].includes(ext)) {
    return { Icon: FileCode2, color: 'text-amber-500', bg: 'bg-amber-50' };
  }
  switch (file.file_type) {
    case 'document':
      return { Icon: FileText, color: 'text-sky-500', bg: 'bg-sky-50' };
    case 'code':
      return { Icon: FileCode2, color: 'text-violet-500', bg: 'bg-violet-50' };
    case 'data':
      return { Icon: FileSpreadsheet, color: 'text-emerald-500', bg: 'bg-emerald-50' };
    case 'image':
      return { Icon: FileImage, color: 'text-pink-500', bg: 'bg-pink-50' };
    default:
      return { Icon: FileIcon, color: 'text-slate-500', bg: 'bg-slate-50' };
  }
}

export default function ClusterResults({
  clusters,
  onClusterRename,
  onClusterExport,
}: ClusterResultsProps) {
  const { t, locale } = useTranslation()
  const [collapsedClusters, setCollapsedClusters] = useState<Set<string>>(() => {
    return new Set(clusters.map(c => c.id));
  });
  const [editingCluster, setEditingCluster] = useState<string | null>(null);
  const [newClusterName, setNewClusterName] = useState('');
  const [showDebugLog, setShowDebugLog] = useState<Set<string>>(new Set());

  const toggleDebug = (clusterId: string) => {
    const next = new Set(showDebugLog);
    if (next.has(clusterId)) {
      next.delete(clusterId);
    } else {
      next.add(clusterId);
      // 开启调试时，自动展开聚类卡片
      const nextCollapsed = new Set(collapsedClusters);
      nextCollapsed.delete(clusterId);
      setCollapsedClusters(nextCollapsed);
    }
    setShowDebugLog(next);
  };

  const toggleCluster = (clusterId: string) => {
    const next = new Set(collapsedClusters);
    if (next.has(clusterId)) next.delete(clusterId);
    else next.add(clusterId);
    setCollapsedClusters(next);
  };

  const handleRename = (clusterId: string) => {
    if (newClusterName.trim()) onClusterRename?.(clusterId, newClusterName.trim());
    setEditingCluster(null);
    setNewClusterName('');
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

  const handleOpenFile = async (file: FileInfo) => {
    try {
      await systemApi.openFile(file.path);
    } catch (error: any) {
      alert('打开失败: ' + (error?.response?.data?.detail || (error as Error).message));
    }
  };

  const handleRevealFile = async (file: FileInfo) => {
    try {
      await systemApi.revealFile(file.path);
    } catch (error: any) {
      alert('显示失败: ' + (error?.response?.data?.detail || (error as Error).message));
    }
  };

  const formatDate = (dateStr: string) =>
    new Date(dateStr).toLocaleDateString(locale === 'zh' ? 'zh-CN' : 'en-US', { year: 'numeric', month: 'short', day: 'numeric' });

  const formatFileSize = (bytes: number) => {
    if (bytes < 1024) return bytes + ' B';
    if (bytes < 1024 * 1024) return (bytes / 1024).toFixed(1) + ' KB';
    return (bytes / (1024 * 1024)).toFixed(1) + ' MB';
  };

  const totalFiles = clusters.reduce((sum, c) => sum + c.file_count, 0);

  if (clusters.length === 0) {
    return (
      <div className="text-center py-16 text-slate-400">
        <Files className="w-12 h-12 mx-auto mb-3 text-slate-200" />
        {t('no_results')}
      </div>
    );
  }

  return (
    <div className="space-y-6">
      {/* 总览条 */}
      <div className="flex items-center justify-between px-1">
        <div>
          <h2 className="text-2xl font-bold text-slate-800">{t('results_title')}</h2>
          <p className="text-sm text-slate-500 mt-1">
            {t('total_clusters', { count: clusters.length })}
            ·{' '}
            {t('total_files', { count: totalFiles })}
          </p>
        </div>
      </div>

      {/* 聚类网格 */}
      <div className="grid grid-cols-1 xl:grid-cols-2 gap-6">
        {clusters.map((cluster, clusterIdx) => {
          const theme = CLUSTER_THEMES[clusterIdx % CLUSTER_THEMES.length];
          const collapsed = collapsedClusters.has(cluster.id);
          const isHighlighted = cluster.name.startsWith('🎯');
          const displayName = isHighlighted ? cluster.name.slice(2).trim() : cluster.name;

          return (
            <article
              key={cluster.id}
              className={`group/cluster rounded-3xl bg-white border border-slate-200/70 shadow-[0_1px_3px_rgba(15,23,42,0.04)] hover:shadow-[0_8px_24px_rgba(15,23,42,0.06)] transition-shadow overflow-hidden ${
                isHighlighted ? `ring-2 ${theme.ring}` : ''
              }`}
            >
              {/* 头部 */}
              <header className={`relative px-6 pt-5 pb-4 bg-gradient-to-br ${theme.soft}`}>
                <div className="flex items-start justify-between gap-3">
                  <div className="flex items-start space-x-3 flex-1 min-w-0">
                    <div
                      className={`flex-shrink-0 w-11 h-11 rounded-2xl bg-gradient-to-br ${theme.accent} text-white flex items-center justify-center shadow-sm`}
                    >
                      <Sparkles className="w-5 h-5" strokeWidth={2.2} />
                    </div>
                    <div className="flex-1 min-w-0">
                      {editingCluster === cluster.id ? (
                        <div className="flex items-center space-x-1">
                          <input
                            type="text"
                            value={newClusterName}
                            onChange={(e) => setNewClusterName(e.target.value)}
                            onKeyDown={(e) => {
                              if (e.key === 'Enter') handleRename(cluster.id);
                              if (e.key === 'Escape') {
                                setEditingCluster(null);
                                setNewClusterName('');
                              }
                            }}
                            className="flex-1 px-3 py-1.5 text-base font-bold border border-slate-200 rounded-lg focus:outline-none focus:ring-2 focus:ring-sky-400 bg-white"
                            autoFocus
                          />
                          <button
                            onClick={() => handleRename(cluster.id)}
                            className="p-1.5 hover:bg-white rounded-lg"
                          >
                            <Check className="w-4 h-4 text-emerald-600" />
                          </button>
                          <button
                            onClick={() => {
                              setEditingCluster(null);
                              setNewClusterName('');
                            }}
                            className="p-1.5 hover:bg-white rounded-lg"
                          >
                            <X className="w-4 h-4 text-slate-500" />
                          </button>
                        </div>
                      ) : (
                        <h3 className="text-lg font-semibold text-slate-800 truncate leading-snug">
                          {displayName}
                          {isHighlighted && (
                            <span className="ml-2 text-[10px] font-medium px-1.5 py-0.5 bg-amber-100 text-amber-700 rounded-full align-middle">
                              {t('step_cluster')}
                            </span>
                          )}
                        </h3>
                      )}
                      <div className="mt-1.5 flex flex-wrap items-center gap-x-3 gap-y-1 text-xs text-slate-500">
                        <span className="inline-flex items-center">
                          <Files className="w-3.5 h-3.5 mr-1" />
                          {t('file_count', { count: cluster.file_count })}
                        </span>
                        {cluster.time_range.start && (
                          <span className="inline-flex items-center">
                            <Calendar className="w-3.5 h-3.5 mr-1" />
                            {formatDate(cluster.time_range.start)}
                            {cluster.time_range.start !== cluster.time_range.end &&
                              ` – ${formatDate(cluster.time_range.end)}`}
                          </span>
                        )}
                      </div>
                    </div>
                  </div>

                  <div className="flex items-center space-x-0.5 flex-shrink-0">
                    {editingCluster !== cluster.id && (
                      <>
                        <button
                          onClick={() => toggleDebug(cluster.id)}
                          className={`p-1.5 rounded-lg transition-colors ${
                            showDebugLog.has(cluster.id) ? 'bg-white text-sky-600 shadow-sm' : 'hover:bg-white/80 text-slate-500 hover:text-slate-700'
                          }`}
                          title="View Clustering Logic"
                        >
                          <MessageSquareText className="w-4 h-4" />
                        </button>
                        <button
                          onClick={() => {
                            setEditingCluster(cluster.id);
                            setNewClusterName(displayName);
                          }}
                          className="p-1.5 rounded-lg hover:bg-white/80 text-slate-500 hover:text-slate-700 transition-colors"
                          title={t('rename')}
                        >
                          <Edit2 className="w-4 h-4" />
                        </button>
                        <button
                          onClick={() => handleExport(cluster.id)}
                          className="p-1.5 rounded-lg hover:bg-white/80 text-slate-500 hover:text-slate-700 transition-colors"
                          title={t('export_zip')}
                        >
                          <Download className="w-4 h-4" />
                        </button>
                        <button
                          onClick={() => toggleCluster(cluster.id)}
                          className="p-1.5 rounded-lg hover:bg-white/80 text-slate-500 hover:text-slate-700 transition-colors"
                          title={collapsed ? t('expand') : t('collapse')}
                        >
                          {collapsed ? (
                            <ChevronDown className="w-4 h-4" />
                          ) : (
                            <ChevronUp className="w-4 h-4" />
                          )}
                        </button>
                      </>
                    )}
                  </div>
                </div>

                {/* 关键词 */}
                {cluster.keywords && cluster.keywords.length > 0 && (
                  <div className="mt-3 flex flex-wrap gap-2">
                    {cluster.keywords.slice(0, 6).map((kw, idx) => (
                      <span
                        key={idx}
                        className={`inline-flex items-center px-2.5 py-1 text-xs font-medium rounded-lg bg-white/50 backdrop-blur-sm ${theme.text} transition-colors hover:bg-white/70`}
                      >
                        <span className="opacity-50 mr-1">#</span>
                        {kw}
                      </span>
                    ))}
                  </div>
                )}
              </header>

              {/* 内容 */}
              {!collapsed && (
                <div className="p-5 space-y-5 bg-slate-50/40 border-t border-white/50">
                  {/* 逻辑推理记录 */}
                  {showDebugLog.has(cluster.id) && (
                    <div className="bg-slate-900/90 rounded-2xl p-4 shadow-inner">
                      <div className="flex items-center justify-between mb-3">
                        <h4 className="text-xs font-bold text-sky-400 uppercase tracking-wider flex items-center">
                          <MessageSquareText className="w-3 h-3 mr-1.5" />
                          Clustering Logic Inference Record
                        </h4>
                        <span className="text-[10px] text-slate-500 font-mono">DEBUG MODE</span>
                      </div>
                      <div className="space-y-1.5 max-h-48 overflow-y-auto pr-2 custom-scrollbar">
                        {cluster.debug_log && cluster.debug_log.length > 0 ? (
                          cluster.debug_log.map((log, idx) => (
                            <div key={idx} className="text-[11px] font-mono text-slate-300 border-l-2 border-slate-700 pl-3 py-0.5 leading-relaxed">
                              {log}
                            </div>
                          ))
                        ) : (
                          <div className="text-[11px] font-mono text-slate-500 italic pl-3">
                            (No reasoning records for this cluster - likely mathematical grouping or project folder)
                          </div>
                        )}
                      </div>
                    </div>
                  )}

                  {cluster.name.startsWith('📁 项目：') ? (
                    // 仅显示为单一的项目文件夹
                    <div 
                      className="group/file relative flex flex-col items-center text-center p-8 rounded-2xl bg-white border border-slate-200/60 hover:border-sky-300 hover:shadow-lg hover:-translate-y-1 transition-all cursor-pointer max-w-xs mx-auto"
                      onClick={() => {
                        const projectFile = cluster.files[0];
                        if (projectFile && projectFile.project_path) {
                          systemApi.openFile(projectFile.project_path);
                        } else if (projectFile) {
                          const dir = projectFile.path.substring(0, projectFile.path.lastIndexOf('/'));
                          systemApi.openFile(dir);
                        }
                      }}
                    >
                      <div className="w-24 h-24 rounded-3xl bg-sky-50 flex items-center justify-center mb-5 group-hover/file:scale-105 transition-transform duration-300 shadow-sm border border-sky-100">
                        <FolderSearch className="w-12 h-12 text-sky-500" strokeWidth={1.5} />
                      </div>
                      <div className="text-base font-bold text-slate-800">
                        {displayName}
                      </div>
                      <div className="text-sm font-medium text-slate-500 mt-2">
                        {t('contains_files', { count: cluster.file_count })}
                      </div>
                      <div className="text-xs text-slate-400 mt-1.5 px-4">
                        {t('browse')}
                      </div>
                    </div>
                  ) : (
                    <>
                    {/* 普通的按用途分类展示文件 */}
                    {Object.entries(cluster.sub_categories)
                    .filter(([_, files]) => files && files.length > 0)
                    .map(([categoryKey, files]) => {
                      const cat = getCategoryTheme(categoryKey);
                      const catDisplayName = cat.translationKey ? t(cat.translationKey) : cat.name;

                      return (
                        <section
                          key={categoryKey}
                          className={`rounded-2xl border ${cat.border} ${cat.soft} p-1.5 backdrop-blur-sm shadow-sm transition-shadow hover:shadow-md`}
                        >
                          {/* 子分类头部 */}
                          <div className="px-4 py-3 flex items-center justify-between bg-white/60 rounded-xl mb-2">
                            <div className="flex items-center space-x-2.5">
                              <span className="text-lg">{cat.icon}</span>
                              <span className="text-sm font-bold text-slate-700 tracking-wide">
                                {catDisplayName}
                              </span>
                            </div>
                            <span
                              className={`text-xs font-bold px-2.5 py-1 rounded-lg ${cat.chip}`}
                            >
                              {files?.length || 0}
                            </span>
                          </div>

                          {/* 文件图标网格 */}
                          <div className="p-2.5 grid grid-cols-2 sm:grid-cols-3 lg:grid-cols-4 gap-3">
                            {files?.map((file: FileInfo, idx: number) => {
                              const v = getFileVisual(file);
                              return (
                                <div
                                  key={idx}
                                  className="group/file relative flex flex-col items-center text-center p-4 rounded-xl bg-white border border-slate-200/50 hover:border-slate-300 hover:shadow-md hover:-translate-y-0.5 transition-all cursor-pointer"
                                  onClick={() => handleOpenFile(file)}
                                  title={`${file.name}\n${file.path}\n点击打开`}
                                >
                                  {/* 图标 */}
                                  <div
                                    className={`w-14 h-14 rounded-2xl ${v.bg} flex items-center justify-center mb-3 group-hover/file:scale-105 transition-transform duration-300`}
                                  >
                                    <v.Icon className={`w-7 h-7 ${v.color}`} strokeWidth={1.8} />
                                  </div>
                                  {/* 文件名（两行截断） */}
                                  <div
                                    className="text-xs font-semibold text-slate-700 leading-tight w-full overflow-hidden px-1"
                                    style={{
                                      display: '-webkit-box',
                                      WebkitLineClamp: 2,
                                      WebkitBoxOrient: 'vertical',
                                      wordBreak: 'break-all',
                                    }}
                                  >
                                    {file.name}
                                  </div>
                                  <div className="text-[10px] text-slate-400 mt-1.5 font-medium">
                                    {formatFileSize(file.size)}
                                  </div>

                                  {/* hover 浮动操作 */}
                                  <div className="absolute top-1.5 right-1.5 flex space-x-1 opacity-0 group-hover/file:opacity-100 transition-opacity">
                                    <button
                                      type="button"
                                      onClick={(e) => {
                                        e.stopPropagation();
                                        handleOpenFile(file);
                                      }}
                                      className="p-1.5 rounded-lg bg-white/90 backdrop-blur-sm shadow-sm border border-slate-200 hover:bg-slate-50 transition-colors"
                                      title={t('open_default_app')}
                                    >
                                      <ExternalLink className="w-3.5 h-3.5 text-slate-500" />
                                    </button>
                                    <button
                                      type="button"
                                      onClick={(e) => {
                                        e.stopPropagation();
                                        handleRevealFile(file);
                                      }}
                                      className="p-1.5 rounded-lg bg-white/90 backdrop-blur-sm shadow-sm border border-slate-200 hover:bg-slate-50 transition-colors"
                                      title={t('reveal_in_finder')}
                                    >
                                      <FolderSearch className="w-3.5 h-3.5 text-slate-500" />
                                    </button>
                                  </div>
                                </div>
                              );
                            })}
                          </div>
                        </section>
                      );
                    })}

                  {!cluster.name.startsWith('📁 项目：') && Object.values(cluster.sub_categories).every(
                    (files) => !files || files.length === 0
                  ) && (
                    <div className="text-center py-4 text-xs text-slate-400">
                      {t('no_results')}
                    </div>
                  )}
                  </>
                  )}
                </div>
              )}
            </article>
          );
        })}
      </div>
    </div>
  );
}

