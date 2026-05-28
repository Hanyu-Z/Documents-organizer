/**
 * 意图输入组件 — 支持多选 / 不选（自动按主题聚类）
 */
import { useState } from 'react';
import { Sparkles, Loader2, X, Plus } from 'lucide-react';
import { clusterApi } from '../services/api';
import { useTranslation } from '../i18n'

interface ClusterRequest {
  intents?: string[];
  num_clusters?: number;
  include_time: boolean;
  include_projects: boolean;
}

interface ClusterResponse {
  status: string;
  clusters: any[];
  total_files: number;
  processing_time: number;
}

interface IntentInputProps {
  onClusterComplete: (response: ClusterResponse) => void;
}

export default function IntentInput({ onClusterComplete }: IntentInputProps) {
  const { t, locale } = useTranslation()
  const [selectedIntents, setSelectedIntents] = useState<string[]>([]);
  const [customInput, setCustomInput] = useState('');
  const sampleIntents = locale === 'zh'
    ? [
        '整理资料文献',
        '整理项目文件',
        '提取某主题相关资料',
        '归档学习笔记',
        '整理实验与数据',
      ]
    : [
        'Organize reference materials',
        'Organize project files',
        'Extract topic-related resources',
        'Archive study notes',
        'Organize experiment and data files',
      ];
  const [includeTime, setIncludeTime] = useState(true);
  const [includeProjects, setIncludeProjects] = useState(true);
  const [processing, setProcessing] = useState(false);

  const toggleIntent = (intent: string) => {
    setSelectedIntents((prev) =>
      prev.includes(intent) ? prev.filter((i) => i !== intent) : [...prev, intent]
    );
  };

  const addCustomIntent = () => {
    const v = customInput.trim();
    if (v && !selectedIntents.includes(v)) {
      setSelectedIntents((prev) => [...prev, v]);
    }
    setCustomInput('');
  };

  const removeIntent = (intent: string) => {
    setSelectedIntents((prev) => prev.filter((i) => i !== intent));
  };

  const handleCluster = async () => {
    setProcessing(true);

    try {
      const request: ClusterRequest = {
        intents: selectedIntents.length > 0 ? selectedIntents : undefined,
        include_time: includeTime,
        include_projects: includeProjects,
      };

      const response = await clusterApi.createClusters(request);
      onClusterComplete(response);
    } catch (error) {
      console.error(t('cluster_failed') + ':', error);
      alert(t('cluster_failed') + ': ' + (error as Error).message);
    } finally {
      setProcessing(false);
    }
  };

  return (
    <div className="space-y-6">
      {/* 标题 */}
      <div className="flex items-center space-x-3">
        <Sparkles className="w-8 h-8 text-purple-600" />
        <div>
          <h2 className="text-2xl font-bold text-gray-900">{t('cluster_title')}</h2>
          <p className="text-sm text-gray-600 mt-1">{t('cluster_sub')}</p>
        </div>
      </div>

      {/* 已选意图 */}
      <div>
        <label className="block text-sm font-medium text-gray-700 mb-2">
          {t('selected_intents_label')}
          {selectedIntents.length === 0 && (
            <span className="ml-2 text-xs text-gray-400 font-normal">{t('picking')}</span>
          )}
        </label>
        <div className="flex flex-wrap gap-2 min-h-[40px] p-2 border border-dashed border-gray-300 rounded-lg bg-gray-50">
          {selectedIntents.length === 0 && (
            <span className="text-xs text-gray-400 self-center">
              {t('intent_none_selected')}
            </span>
          )}
          {selectedIntents.map((it) => (
            <span
              key={it}
              className="inline-flex items-center px-3 py-1 bg-purple-100 text-purple-700 rounded-full text-sm"
            >
              {it}
              <button
                type="button"
                onClick={() => removeIntent(it)}
                className="ml-1.5 hover:bg-purple-200 rounded-full p-0.5"
                title="移除"
              >
                <X className="w-3 h-3" />
              </button>
            </span>
          ))}
        </div>
      </div>

      {/* 候选意图 chips */}
      <div>
        <label className="block text-sm font-medium text-gray-700 mb-2">{t('intent_suggestions')}</label>
        <div className="flex flex-wrap gap-2">
          {sampleIntents.map((s) => {
            const active = selectedIntents.includes(s);
            return (
              <button
                key={s}
                type="button"
                onClick={() => toggleIntent(s)}
                className={`px-3 py-1.5 text-sm rounded-full border transition-colors ${
                  active
                    ? 'bg-purple-600 text-white border-purple-600 hover:bg-purple-700'
                    : 'bg-white text-gray-700 border-gray-300 hover:border-purple-400 hover:bg-purple-50'
                }`}
              >
                {s}
              </button>
            );
          })}
        </div>
      </div>

      {/* 自定义意图 */}
      <div>
        <label className="block text-sm font-medium text-gray-700 mb-2">{t('add')}</label>
        <div className="flex space-x-2">
          <input
            type="text"
            value={customInput}
            onChange={(e) => setCustomInput(e.target.value)}
            onKeyDown={(e) => {
              if (e.key === 'Enter') {
                e.preventDefault();
                addCustomIntent();
              }
            }}
            placeholder={t('picking')}
            className="flex-1 px-4 py-2 border border-gray-300 rounded-lg focus:ring-2 focus:ring-purple-500 focus:border-transparent text-sm"
          />
          <button
            type="button"
            onClick={addCustomIntent}
            disabled={!customInput.trim()}
            className="px-4 py-2 bg-purple-600 hover:bg-purple-700 disabled:bg-gray-300 disabled:cursor-not-allowed text-white rounded-lg flex items-center space-x-1 text-sm transition-colors"
          >
            <Plus className="w-4 h-4" />
            <span>{t('add')}</span>
          </button>
        </div>
      </div>

      {/* 聚类设置 */}
      <div className="grid grid-cols-1 md:grid-cols-2 gap-4">
        <div className="flex items-center space-x-3">
          <input
            type="checkbox"
            id="includeTime"
            checked={includeTime}
            onChange={(e) => setIncludeTime(e.target.checked)}
            className="w-4 h-4 text-purple-600 focus:ring-purple-500 border-gray-300 rounded"
          />
          <label htmlFor="includeTime" className="text-sm text-gray-700">
            {t('include_time')}
          </label>
        </div>
        <div className="flex items-center space-x-3">
          <input
            type="checkbox"
            id="includeProjects"
            checked={includeProjects}
            onChange={(e) => setIncludeProjects(e.target.checked)}
            className="w-4 h-4 text-purple-600 focus:ring-purple-500 border-gray-300 rounded"
          />
          <label htmlFor="includeProjects" className="text-sm text-gray-700">
            {t('include_projects')}
          </label>
        </div>
      </div>

      <div className="text-xs text-gray-500 -mt-3">
        💡 {t('subtitle')}
      </div>

      {/* 开始聚类按钮 */}
      <button
        onClick={handleCluster}
        disabled={processing}
        className={`w-full py-3 px-6 rounded-lg font-medium text-white transition-all flex items-center justify-center space-x-2 ${
          processing
            ? 'bg-gray-400 cursor-not-allowed'
            : 'bg-purple-600 hover:bg-purple-700 active:bg-purple-800'
        }`}
      >
        {processing ? (
          <>
            <Loader2 className="w-5 h-5 animate-spin" />
            <span>{t('clustering')}</span>
          </>
        ) : (
          <>
            <Sparkles className="w-5 h-5" />
            <span>{t('start_cluster')}</span>
          </>
        )}
      </button>

      {/* 处理提示 */}
      {processing && (
        <div className="bg-blue-50 border border-blue-200 rounded-lg p-4">
          <div className="flex items-start space-x-3">
            <Loader2 className="w-5 h-5 text-blue-600 animate-spin mt-0.5" />
            <div>
              <p className="text-sm font-medium text-blue-900">{t('clustering')}</p>
              <p className="text-xs text-blue-700 mt-1">{t('scanning')}</p>
            </div>
          </div>
        </div>
      )}
    </div>
  );
}
