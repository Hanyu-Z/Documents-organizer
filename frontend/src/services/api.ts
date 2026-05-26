/**
 * API服务
 */
import axios from 'axios';
import type {
  ScanRequest,
  ScanResponse,
  ClusterRequest,
  ClusterResponse,
  OperationResponse,
  BrowseResponse
} from '../types';

// API基础URL
const API_BASE_URL = import.meta.env.VITE_API_URL || 'http://localhost:8000';

// 创建axios实例
const apiClient = axios.create({
  baseURL: API_BASE_URL,
  headers: {
    'Content-Type': 'application/json',
  },
  timeout: 300000, // 5分钟超时
});

// 请求拦截器
apiClient.interceptors.request.use(
  (config) => {
    console.log(`API请求: ${config.method?.toUpperCase()} ${config.url}`);
    return config;
  },
  (error) => {
    console.error('API请求错误:', error);
    return Promise.reject(error);
  }
);

// 响应拦截器
apiClient.interceptors.response.use(
  (response) => {
    console.log(`API响应: ${response.config.url}`, response.data);
    return response;
  },
  (error) => {
    console.error('API响应错误:', error.response?.data || error.message);
    return Promise.reject(error);
  }
);

/**
 * 文件扫描API
 */
export const scanApi = {
  /**
   * 启动文件扫描
   */
  startScan: async (request: ScanRequest): Promise<ScanResponse> => {
    const response = await apiClient.post<ScanResponse>('/api/scan/start', request);
    return response.data;
  },

  /**
   * 获取扫描进度
   */
  getProgress: async (): Promise<ScanResponse> => {
    const response = await apiClient.get<ScanResponse>('/api/scan/progress');
    return response.data;
  },

  /**
   * 获取已扫描的文件列表
   */
  getFiles: async (): Promise<OperationResponse> => {
    const response = await apiClient.get<OperationResponse>('/api/files');
    return response.data;
  }
};

/**
 * 聚类API
 */
export const clusterApi = {
  /**
   * 创建聚类
   */
  createClusters: async (request: ClusterRequest): Promise<ClusterResponse> => {
    const response = await apiClient.post<ClusterResponse>('/api/cluster', request);
    return response.data;
  },

  /**
   * 重命名聚类
   */
  renameCluster: async (clusterId: string, newName: string): Promise<OperationResponse> => {
    const response = await apiClient.post<OperationResponse>(
      `/api/cluster/${clusterId}/rename`,
      { new_name: newName }
    );
    return response.data;
  },

  /**
   * 导出聚类
   */
  exportCluster: async (clusterId: string): Promise<OperationResponse> => {
    const response = await apiClient.post<OperationResponse>(
      `/api/cluster/${clusterId}/export`
    );
    return response.data;
  }
};

/**
 * 系统API
 */
export const systemApi = {
  /**
   * 健康检查
   */
  healthCheck: async (): Promise<{ status: string }> => {
    const response = await apiClient.get<{ status: string }>('/health');
    return response.data;
  },

  /**
   * 浏览目录（列出子文件夹）
   */
  browse: async (path?: string): Promise<BrowseResponse> => {
    const response = await apiClient.get<BrowseResponse>('/api/browse', {
      params: path ? { path } : undefined,
    });
    return response.data;
  },

  /**
   * 调起本机原生「选择文件夹」对话框
   */
  nativePicker: async (): Promise<{ canceled: boolean; path: string | null }> => {
    const response = await apiClient.post<{ canceled: boolean; path: string | null }>(
      '/api/native-picker'
    );
    return response.data;
  },

  /**
   * 在系统默认应用中打开文件
   */
  openFile: async (path: string): Promise<{ success: boolean; path: string }> => {
    const response = await apiClient.post<{ success: boolean; path: string }>(
      '/api/open',
      null,
      { params: { path } }
    );
    return response.data;
  },

  /**
   * 在文件管理器中显示并选中该文件
   */
  revealFile: async (path: string): Promise<{ success: boolean; path: string }> => {
    const response = await apiClient.post<{ success: boolean; path: string }>(
      '/api/reveal',
      null,
      { params: { path } }
    );
    return response.data;
  }
};

export default apiClient;
