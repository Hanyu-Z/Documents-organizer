/**
 * 意图输入组件
 */
import { useState } from 'react';
import { Sparkles, Loader2 } from 'lucide-react';
import { clusterApi } from '../services/api';

interface ClusterRequest {
  intent?: string;
  num_clusters: number;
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
  const [intent, setIntent] = useState('');
  const [numClusters, setNumClusters] = useState(5);
  const [includeTime, setIncludeTime] = useState(true);
  const [includeProjects, setIncludeProjects] = useState(true);
  const [processing, setProcessing] = useState(false);

  const handleCluster = async () => {
    setProcessing(true);

    try {
      const request: ClusterRequest = {
        intent: intent || undefined,
        num_clusters: numClusters,
        include_time: includeTime,
        include_projects: includeProjects
      };

      const response = await clusterApi.createClusters(request);
      onClusterComplete(response);

    } catch (error) {
      console.error('聚类失败:', error);
      alert('聚类失败: ' + (error as Error).message);
    } finally {
      setProcessing(false);
    }
  };

  const sampleIntents = [
    '整理我的学习资料',
    '按项目类型分组',
    '找出所有相关的文档',
    '按时间顺序组织文件'
  ];

  return (
    <div className="space-y-6">
      {/* 标题 */}
      <div className="flex items-center space-x-3">
        <Sparkles className="w-8 h-8 text-purple-600" />
        <div>
          <h2 className="text-2xl font-bold text-gray-900">智能聚类</h2>
          <p className="text-sm text-gray-600 mt-1">
            描述你的整理意图，AI将自动为你归类文件
          </p>
        </div>
      </div>

      {/* 意图输入 */}
      <div>
        <label className="block text-sm font-medium text-gray-700 mb-2">
          整理意图（可选）
        </label>
        <textarea
          value={intent}
          onChange={(e) => setIntent(e.target.value)}
          placeholder="例如：我想整理大模型相关的学习资料..."
          rows={3}
          className="w-full px-4 py-3 border border-gray-300 rounded-lg focus:ring-2 focus:ring-purple-500 focus:border-transparent resize-none"
        />

        {/* 示例意图 */}
        <div className="mt-3">
          <p className="text-xs text-gray-500 mb-2">快速选择：</p>
          <div className="flex flex-wrap gap-2">
            {sampleIntents.map((sample, idx) => (
              <button
                key={idx}
                onClick={() => setIntent(sample)}
                className="px-3 py-1 text-sm bg-gray-100 hover:bg-gray-200 rounded-full transition-colors"
              >
                {sample}
              </button>
            ))}
          </div>
        </div>
      </div>

      {/* 聚类设置 */}
      <div className="grid grid-cols-1 md:grid-cols-3 gap-4">
        {/* 聚类数量 */}
        <div>
          <label className="block text-sm font-medium text-gray-700 mb-2">
            聚类数量: {numClusters}
          </label>
          <input
            type="range"
            min="2"
            max="15"
            value={numClusters}
            onChange={(e) => setNumClusters(parseInt(e.target.value))}
            className="w-full"
          />
        </div>

        {/* 时间因素 */}
        <div className="flex items-center space-x-3">
          <input
            type="checkbox"
            id="includeTime"
            checked={includeTime}
            onChange={(e) => setIncludeTime(e.target.checked)}
            className="w-4 h-4 text-purple-600 focus:ring-purple-500 border-gray-300 rounded"
          />
          <label htmlFor="includeTime" className="text-sm text-gray-700">
            考虑文件创建时间
          </label>
        </div>

        {/* 项目包结构 */}
        <div className="flex items-center space-x-3">
          <input
            type="checkbox"
            id="includeProjects"
            checked={includeProjects}
            onChange={(e) => setIncludeProjects(e.target.checked)}
            className="w-4 h-4 text-purple-600 focus:ring-purple-500 border-gray-300 rounded"
          />
          <label htmlFor="includeProjects" className="text-sm text-gray-700">
            保持项目包结构
          </label>
        </div>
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
            <span>正在聚类...</span>
          </>
        ) : (
          <>
            <Sparkles className="w-5 h-5" />
            <span>开始智能聚类</span>
          </>
        )}
      </button>

      {/* 处理提示 */}
      {processing && (
        <div className="bg-blue-50 border border-blue-200 rounded-lg p-4">
          <div className="flex items-start space-x-3">
            <Loader2 className="w-5 h-5 text-blue-600 animate-spin mt-0.5" />
            <div>
              <p className="text-sm font-medium text-blue-900">正在处理文件</p>
              <p className="text-xs text-blue-700 mt-1">
                这可能需要几分钟时间，请稍候...
              </p>
            </div>
          </div>
        </div>
      )}
    </div>
  );
}
