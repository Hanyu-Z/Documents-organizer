import { useState } from 'react'
import './App.css'
import FolderSelector from './components/FolderSelector'
import type { ScanProgress } from './components/FolderSelector'
import ScanProgressBar from './components/ScanProgressBar'
import IntentInput from './components/IntentInput'
import ClusterResults from './components/ClusterResults'

interface ClusterResponse {
  status: string;
  clusters: any[];
  total_files: number;
  processing_time: number;
}

function App() {
  const [currentStep, setCurrentStep] = useState<'select' | 'scanning' | 'clustering' | 'results'>('select')
  const [scanProgress, setScanProgress] = useState<ScanProgress>({
    status: 'idle',
    message: '',
    progress: 0,
    totalFiles: 0,
    processedFiles: 0
  })
  const [clusters, setClusters] = useState<ClusterResponse['clusters']>([])

  const handleScanStart = () => {
    setCurrentStep('scanning')
  }

  const handleProgress = (progress: ScanProgress) => {
    setScanProgress(progress)
  }

  const handleScanComplete = () => {
    setCurrentStep('clustering')
  }

  const handleClusterComplete = (response: ClusterResponse) => {
    setClusters(response.clusters)
    setCurrentStep('results')
  }

  const handleBack = () => {
    if (currentStep === 'clustering') {
      setCurrentStep('select')
    } else if (currentStep === 'results') {
      setCurrentStep('clustering')
      setClusters([])
    }
  }

  return (
    <div className="min-h-screen bg-gradient-to-br from-blue-50 to-purple-50">
      {/* 头部 */}
      <header className="bg-white shadow-sm">
        <div className="max-w-7xl mx-auto px-4 sm:px-6 lg:px-8 py-6">
          <div className="flex items-center justify-between">
            <div className="flex items-center space-x-3">
              <div className="w-10 h-10 bg-gradient-to-br from-blue-600 to-purple-600 rounded-lg flex items-center justify-center">
                <svg className="w-6 h-6 text-white" fill="none" stroke="currentColor" viewBox="0 0 24 24">
                  <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M19 11H5m14 0a2 2 0 012 2v6a2 2 0 01-2 2H5a2 2 0 01-2-2v-6a2 2 0 012-2m14 0V9a2 2 0 00-2-2M5 11V9a2 2 0 012-2m0 0V5a2 2 0 012-2h6a2 2 0 012 2v2M7 7h10" />
                </svg>
              </div>
              <div>
                <h1 className="text-2xl font-bold text-gray-900">智能文档聚类助手</h1>
                <p className="text-sm text-gray-600">基于大模型的智能文件整理系统</p>
              </div>
            </div>

            {/* 步骤指示 */}
            <div className="hidden md:flex items-center space-x-2">
              <StepIndicator number={1} label="选择文件夹" active={currentStep === 'select'} completed={['scanning', 'clustering', 'results'].includes(currentStep)} />
              <div className="w-12 h-0.5 bg-gray-200" />
              <StepIndicator number={2} label="扫描文件" active={currentStep === 'scanning'} completed={currentStep === 'results'} />
              <div className="w-12 h-0.5 bg-gray-200" />
              <StepIndicator number={3} label="智能聚类" active={currentStep === 'clustering'} completed={currentStep === 'results'} />
              <div className="w-12 h-0.5 bg-gray-200" />
              <StepIndicator number={4} label="查看结果" active={currentStep === 'results'} completed={false} />
            </div>
          </div>
        </div>
      </header>

      {/* 主要内容 */}
      <main className="max-w-7xl mx-auto px-4 sm:px-6 lg:px-8 py-8">
        <div className="bg-white rounded-2xl shadow-lg p-8">
          {currentStep === 'select' && (
            <FolderSelector
              onScanStart={handleScanStart}
              onProgress={handleProgress}
              onComplete={handleScanComplete}
            />
          )}

          {currentStep === 'scanning' && (
            <div className="space-y-6">
              <ScanProgressBar progress={scanProgress} />
              {scanProgress.status === 'completed' && (
                <button
                  onClick={() => setCurrentStep('clustering')}
                  className="w-full py-3 px-6 rounded-lg font-medium text-white bg-blue-600 hover:bg-blue-700 transition-colors"
                >
                  继续进行智能聚类
                </button>
              )}
            </div>
          )}

          {currentStep === 'clustering' && (
            <div className="space-y-6">
              <IntentInput onClusterComplete={handleClusterComplete} />
              <button
                onClick={handleBack}
                className="w-full py-3 px-6 rounded-lg font-medium text-gray-700 bg-gray-200 hover:bg-gray-300 transition-colors"
              >
                返回重新选择文件夹
              </button>
            </div>
          )}

          {currentStep === 'results' && (
            <div className="space-y-6">
              <ClusterResults clusters={clusters} />
              <div className="flex space-x-4">
                <button
                  onClick={handleBack}
                  className="flex-1 py-3 px-6 rounded-lg font-medium text-gray-700 bg-gray-200 hover:bg-gray-300 transition-colors"
                >
                  返回调整聚类设置
                </button>
                <button
                  onClick={() => {
                    setCurrentStep('select')
                    setClusters([])
                    setScanProgress({
                      status: 'idle',
                      message: '',
                      progress: 0,
                      totalFiles: 0,
                      processedFiles: 0
                    })
                  }}
                  className="flex-1 py-3 px-6 rounded-lg font-medium text-white bg-blue-600 hover:bg-blue-700 transition-colors"
                >
                  开始新的整理
                </button>
              </div>
            </div>
          )}
        </div>
      </main>

      {/* 页脚 */}
      <footer className="bg-white border-t border-gray-200 mt-12">
        <div className="max-w-7xl mx-auto px-4 sm:px-6 lg:px-8 py-6">
          <div className="text-center text-sm text-gray-600">
            <p>清华大学全球创新学院（GIX）- 大模型与生成式人工智能课程项目</p>
            <p className="mt-1">© 2026 智能文档聚类系统</p>
          </div>
        </div>
      </footer>
    </div>
  )
}

interface StepIndicatorProps {
  number: number
  label: string
  active: boolean
  completed: boolean
}

function StepIndicator({ number, label, active, completed }: StepIndicatorProps) {
  return (
    <div className="flex items-center space-x-2">
      <div className={`w-8 h-8 rounded-full flex items-center justify-center text-sm font-medium ${
        completed ? 'bg-green-500 text-white' :
        active ? 'bg-blue-600 text-white' :
        'bg-gray-200 text-gray-600'
      }`}>
        {completed ? '✓' : number}
      </div>
      <span className={`text-sm font-medium ${
        active ? 'text-blue-600' :
        completed ? 'text-green-600' :
        'text-gray-500'
      }`}>
        {label}
      </span>
    </div>
  )
}

export default App
