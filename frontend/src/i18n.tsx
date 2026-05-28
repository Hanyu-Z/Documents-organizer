import { createContext, useContext, useState } from 'react'
import type { ReactNode } from 'react'

type Locale = 'zh' | 'en'

const translations: Record<Locale, Record<string, string>> = {
  zh: {
    title: '智能文档聚类助手',
    subtitle: '基于大模型的智能文件整理系统',
    step_select: '选择文件夹',
    step_scan: '扫描文件',
    step_cluster: '智能聚类',
    step_results: '查看结果',
    back_adjust: '返回调整聚类设置',
    start_new: '开始新的整理',
    continue_cluster: '继续进行智能聚类',
    back_select: '返回重新选择文件夹',
    folder_title: '选择文件夹',
    folder_sub: '选择要整理的文件夹，系统将自动分析文件内容并进行语义聚类',
    quick_select: '快速选择',
    browse: '浏览...',
    picking: '等待选择...',
    scan_start: '开始扫描',
    scanning: '正在扫描...',
    cluster_title: '智能聚类',
    cluster_sub: '可选择整理意图（多选/不选均可），AI 将自动按主题聚类',
    add: '添加',
    start_cluster: '开始智能聚类',
    clustering: '正在聚类...',
    results_title: '聚类结果',
    no_results: '暂无聚类结果',
    desktop: '桌面',
    documents: '文档',
    downloads: '下载',
    user_home: '用户目录',
    root: '根目录',
    select_folder_first: '请先选择要扫描的文件夹',
    picker_failed: '打开选择器失败',
    only_supports_mac: '仅支持 macOS',
    path_selected: '已成功选择路径：{path}',
    copy_success: '已复制到剪贴板：{path}',
    copy_failed: '选择：{path}（复制失败）',
    start_scan_button: '开始扫描',
    scanning_button: '正在扫描...',
    scanning_files: '正在扫描文件...',
    scan_complete: '扫描完成!',
    scan_failed: '扫描失败',
    processed_files: '已处理 {processed} / {total} 个文件',
    processing_file: '正在处理：{file}',
    enter_path_placeholder: '输入绝对路径后回车跳转',
    go: '跳转',
    cancel: '取消',
    select_copy_path: '选择并复制路径',
    select_folder: '选择文件夹',
    no_subfolders: '此目录下没有可访问的子文件夹',
    parent_directory: '上级目录',
    loading: '加载中...',
    intent_none_selected: '未选择任何意图，将完全按文件主题自动聚类',
    selected_intents_label: '已选意图',
    intent_placeholder: '输入你的整理目标，例如“整理会议记录”',
    intent_suggestions: '意图建议',
    include_time: '包含时间信息',
    include_projects: '包含项目文件',
    cluster_failed: '聚类失败',
    rename: '重命名',
    export_zip: '导出为 ZIP',
    expand: '展开',
    collapse: '折叠',
    open_default_app: '用默认应用打开',
    reveal_in_finder: '在文件管理器中显示',
    contains_files: '包含 {count} 个文件',
    footer_credit: '清华大学全球创新学院（GIX）- 大模型与生成式人工智能课程项目',
    footer_brand: '© 2026 智能文档聚类系统',
    category_reference: '参考',
    category_material: '资料',
    category_executable: '执行',
    category_test: '测试',
    total_clusters: '共 {count} 个主题',
    total_files: '{count} 个文件',
    file_count: '{count} 个文件',
  },
  en: {
    title: 'Smart Document Clustering',
    subtitle: 'AI-driven local document organizer',
    step_select: 'Select Folder',
    step_scan: 'Scan Files',
    step_cluster: 'Smart Clustering',
    step_results: 'View Results',
    back_adjust: 'Back to adjust clusters',
    start_new: 'Start New Organization',
    continue_cluster: 'Continue to cluster',
    back_select: 'Back to folder selection',
    folder_title: 'Select Folder',
    folder_sub: 'Choose a folder to organize; the system will analyze files and perform semantic clustering',
    quick_select: 'Quick Select',
    browse: 'Browse...',
    picking: 'Waiting...',
    scan_start: 'Start Scan',
    scanning: 'Scanning...',
    cluster_title: 'Smart Clustering',
    cluster_sub: 'Choose intents (optional); the AI will cluster by topic',
    add: 'Add',
    start_cluster: 'Start Clustering',
    clustering: 'Clustering...',
    results_title: 'Cluster Results',
    no_results: 'No cluster results yet',
    desktop: 'Desktop',
    documents: 'Documents',
    downloads: 'Downloads',
    user_home: 'Home',
    root: 'Root',
    select_folder_first: 'Please select a folder to scan first',
    picker_failed: 'Failed to open picker',
    only_supports_mac: 'Only supported on macOS',
    path_selected: 'Selected path: {path}',
    copy_success: 'Copied to clipboard: {path}',
    copy_failed: 'Selected: {path} (copy failed)',
    start_scan_button: 'Start Scan',
    scanning_button: 'Scanning...',
    scanning_files: 'Scanning files...',
    scan_complete: 'Scan complete!',
    scan_failed: 'Scan failed',
    processed_files: '{processed} / {total} files processed',
    processing_file: 'Processing: {file}',
    enter_path_placeholder: 'Enter absolute path and press Enter',
    go: 'Go',
    cancel: 'Cancel',
    select_copy_path: 'Select and copy path',
    select_folder: 'Select folder',
    no_subfolders: 'No accessible subfolders in this directory',
    parent_directory: 'Parent directory',
    loading: 'Loading...',
    intent_none_selected: 'No intents selected — clustering will run by topic',
    selected_intents_label: 'Selected intents',
    intent_placeholder: 'Type a goal, like "organize meeting notes"',
    intent_suggestions: 'Suggested intents',
    include_time: 'Include time data',
    include_projects: 'Include project files',
    cluster_failed: 'Clustering failed',
    rename: 'Rename',
    export_zip: 'Export ZIP',
    expand: 'Expand',
    collapse: 'Collapse',
    open_default_app: 'Open with default app',
    reveal_in_finder: 'Reveal in file manager',
    contains_files: 'Contains {count} files',
    footer_credit: 'Tsinghua University Global Innovation Exchange (GIX) — Generative AI Course Project',
    footer_brand: '© 2026 Smart Document Clustering',
    category_reference: 'Reference',
    category_material: 'Materials',
    category_executable: 'Execution',
    category_test: 'Test',
    total_clusters: '{count} themes',
    total_files: '{count} files',
    file_count: '{count} files',
  }
}

const LanguageContext = createContext<{
  locale: Locale
  setLocale: (l: Locale) => void
}>({ locale: 'zh', setLocale: () => {} })

export function LanguageProvider({ children }: { children: ReactNode }) {
  const [locale, setLocale] = useState<Locale>('zh')
  return (
    <LanguageContext.Provider value={{ locale, setLocale }}>
      {children}
    </LanguageContext.Provider>
  )
}

export function useTranslation() {
  const { locale, setLocale } = useContext(LanguageContext)
  function t(key: string, vars?: Record<string, string | number>) {
    let result = translations[locale][key] ?? translations['zh'][key] ?? key
    if (vars) {
      for (const [k, v] of Object.entries(vars)) {
        result = result.replace(new RegExp(`\\{${k}\\}`, 'g'), String(v))
      }
    }
    return result
  }
  return { t, locale, setLocale }
}

export default LanguageContext
