/**
 * 前端类型定义
 */

// 文件类型
export const FileType = {
  DOCUMENT: "document",
  CODE: "code",
  DATA: "data",
  IMAGE: "image",
  OTHER: "other"
} as const;
export type FileType = typeof FileType[keyof typeof FileType];

// 用途类型
export const UsageType = {
  REFERENCE: "reference",    // 参考文件
  MATERIAL: "material",      // 资料文件
  EXECUTABLE: "executable",  // 执行文件
  TEST: "test"              // 测试文件
} as const;
export type UsageType = typeof UsageType[keyof typeof UsageType];

// 文件信息
export interface FileInfo {
  path: string;
  name: string;
  extension: string;
  size: number;
  created_date: string;
  modified_date: string;
  file_type: FileType;
  title?: string;
  description?: string;
  content_preview?: string;
  usage_type?: UsageType;
  is_project_folder: boolean;
  project_path?: string;
}

// 时间范围
export interface TimeRange {
  start: string;
  end: string;
}

// 子分类
export interface SubCategories {
  reference?: FileInfo[];
  material?: FileInfo[];
  executable?: FileInfo[];
  test?: FileInfo[];
}

// 聚类信息
export interface ClusterInfo {
  id: string;
  name: string;
  description?: string;
  files: FileInfo[];
  file_count: number;
  created_date: string;
  keywords: string[];
  time_range: TimeRange;
  debug_log?: string[];
  sub_categories: SubCategories;
}

// 扫描请求
export interface ScanRequest {
  path: string;
  recursive: boolean;
  max_depth: number;
  exclude_patterns: string[];
}

// 扫描响应
export interface ScanResponse {
  status: string;
  message: string;
  total_files: number;
  processed_files: number;
  current_file?: string;
  progress: number;
}

// 聚类请求
export interface ClusterRequest {
  intents?: string[];
  num_clusters?: number;
  include_time: boolean;
  include_projects: boolean;
}

// 聚类响应
export interface ClusterResponse {
  status: string;
  clusters: ClusterInfo[];
  total_files: number;
  processing_time: number;
}

// 操作响应
export interface OperationResponse {
  success: boolean;
  message: string;
  data?: any;
}

// API错误响应
export interface ApiError {
  detail: string;
}

// 目录条目
export interface DirEntry {
  name: string;
  path: string;
}

// 目录浏览响应
export interface BrowseResponse {
  path: string;
  parent: string | null;
  dirs: DirEntry[];
}
