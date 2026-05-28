import { useState } from 'react'
import './App.css'
import FolderSelector from './components/FolderSelector'
import type { ScanProgress } from './components/FolderSelector'
import ScanProgressBar from './components/ScanProgressBar'
import IntentInput from './components/IntentInput'
import ClusterResults from './components/ClusterResults'
import { LanguageProvider, useTranslation } from './i18n'
import type { ClusterInfo } from './types'

function HeaderTitle() {
  const { t } = useTranslation()
  return (
    <div className="min-w-0">
      <h1 className="text-xl font-bold text-slate-800 truncate">{t('title')}</h1>
      <p className="text-xs text-slate-500 mt-0.5 truncate">{t('subtitle')}</p>
    </div>
  )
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
  const [clusters, setClusters] = useState<ClusterInfo[]>([])

  const handleScanStart = () => {
    setCurrentStep('scanning')
  }

  const handleProgress = (progress: ScanProgress) => {
    setScanProgress(progress)
  }

  const handleScanComplete = () => {
    setCurrentStep('clustering')
  }

  const handleClusterComplete = (response: { clusters: ClusterInfo[] }) => {
    setClusters(response.clusters)
    setCurrentStep('results')
  }

  const handleBack = () => {
    if (currentStep === 'clustering') {
      setCurrentStep('select')
      setScanProgress({
        status: 'idle',
        message: '',
        progress: 0,
        totalFiles: 0,
        processedFiles: 0
      })
    } else if (currentStep === 'results') {
      setCurrentStep('clustering')
      setClusters([])
    }
  }

  return (
    <LanguageProvider>
      <AppContent
        currentStep={currentStep}
        setCurrentStep={setCurrentStep}
        scanProgress={scanProgress}
        setScanProgress={setScanProgress}
        clusters={clusters}
        setClusters={setClusters}
        onScanStart={handleScanStart}
        onProgress={handleProgress}
        onScanComplete={handleScanComplete}
        onClusterComplete={handleClusterComplete}
        onBack={handleBack}
      />
    </LanguageProvider>
  )
}

interface AppContentProps {
  currentStep: 'select' | 'scanning' | 'clustering' | 'results'
  setCurrentStep: (s: 'select' | 'scanning' | 'clustering' | 'results') => void
  scanProgress: ScanProgress
  setScanProgress: (p: ScanProgress) => void
  clusters: ClusterInfo[]
  setClusters: (c: ClusterInfo[]) => void
  onScanStart: () => void
  onProgress: (p: ScanProgress) => void
  onScanComplete: () => void
  onClusterComplete: (r: { clusters: ClusterInfo[] }) => void
  onBack: () => void
}

function AppContent({ currentStep, setCurrentStep, scanProgress, setScanProgress, clusters, setClusters, onScanStart, onProgress, onScanComplete, onClusterComplete, onBack }: AppContentProps) {
  const { t } = useTranslation()
  return (
    <div className="min-h-screen bg-gradient-to-br from-sky-50 via-slate-50 to-violet-50">
      {/* 头部 */}
      <header className="bg-white/70 backdrop-blur-md border-b border-slate-200/60 sticky top-0 z-10">
        <div className="max-w-7xl mx-auto px-8 md:px-12 lg:px-20 py-5">
          <div className="flex items-center justify-between">
            <div className="flex items-center space-x-3 min-w-0">
              <div className="w-10 h-10 bg-gradient-to-br from-sky-500 to-violet-500 rounded-2xl flex items-center justify-center shadow-sm">
                <svg className="w-5 h-5 text-white" fill="none" stroke="currentColor" strokeWidth={2.2} viewBox="0 0 24 24">
                  <path strokeLinecap="round" strokeLinejoin="round" d="M19 11H5m14 0a2 2 0 012 2v6a2 2 0 01-2 2H5a2 2 0 01-2-2v-6a2 2 0 012-2m14 0V9a2 2 0 00-2-2M5 11V9a2 2 0 012-2m0 0V5a2 2 0 012-2h6a2 2 0 012 2v2M7 7h10" />
                </svg>
              </div>
              <div className="min-w-0">
                <HeaderTitle />
              </div>
            </div>

            {/* 右侧：步骤指示与语言切换 */}
            <div className="flex items-center space-x-6">
              <div className="hidden md:flex items-center space-x-2">
                <StepIndicator number={1} labelKey="step_select" active={currentStep === 'select'} completed={['scanning', 'clustering', 'results'].includes(currentStep)} />
                <div className="w-10 h-0.5 bg-slate-200" />
                <StepIndicator number={2} labelKey="step_scan" active={currentStep === 'scanning'} completed={currentStep === 'results'} />
                <div className="w-10 h-0.5 bg-slate-200" />
                <StepIndicator number={3} labelKey="step_cluster" active={currentStep === 'clustering'} completed={currentStep === 'results'} />
                <div className="w-10 h-0.5 bg-slate-200" />
                <StepIndicator number={4} labelKey="step_results" active={currentStep === 'results'} completed={false} />
              </div>
              
              <div className="hidden sm:block w-px h-6 bg-slate-200/80" />
              
              <LanguageToggle />
            </div>
          </div>
        </div>
      </header>

      {/* 主要内容 */}
      <main className="max-w-7xl mx-auto px-8 md:px-12 lg:px-20 py-10">
        {currentStep === 'results' ? (
          <div className="space-y-8">
            <ClusterResults clusters={clusters} />
            <div className="flex space-x-4 max-w-2xl mx-auto">
              <button
                onClick={onBack}
                className="flex-1 py-3 px-6 rounded-2xl font-medium text-slate-700 bg-white border border-slate-200 hover:bg-slate-50 shadow-sm transition-colors"
              >
                {t('back_adjust')}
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
                className="flex-1 py-3 px-6 rounded-2xl font-medium text-white bg-gradient-to-r from-sky-500 to-violet-500 hover:from-sky-600 hover:to-violet-600 shadow-md transition-all"
              >
                {t('start_new')}
              </button>
            </div>
          </div>
        ) : (
          <div className="bg-white/80 backdrop-blur-sm rounded-3xl shadow-[0_1px_3px_rgba(15,23,42,0.04)] border border-slate-200/60 p-8">
            {currentStep === 'select' && (
              <FolderSelector
                onScanStart={onScanStart}
                onProgress={onProgress}
                onComplete={onScanComplete}
              />
            )}

            {currentStep === 'scanning' && (
              <div className="space-y-6">
                <ScanProgressBar progress={scanProgress} />
                {scanProgress.status === 'completed' && (
                  <button
                    onClick={() => setCurrentStep('clustering')}
                    className="w-full py-3 px-6 rounded-2xl font-medium text-white bg-gradient-to-r from-sky-500 to-violet-500 hover:from-sky-600 hover:to-violet-600 shadow-md transition-all"
                  >
                    {t('continue_cluster')}
                  </button>
                )}
              </div>
            )}

            {currentStep === 'clustering' && (
              <div className="space-y-6">
                <IntentInput onClusterComplete={(r) => onClusterComplete(r)} />
                <button
                  onClick={onBack}
                  className="w-full py-3 px-6 rounded-2xl font-medium text-slate-700 bg-white border border-slate-200 hover:bg-slate-50 transition-colors"
                >
                  {t('back_select')}
                </button>
              </div>
            )}
          </div>
        )}
      </main>

      {/* 页脚 */}
      <footer className="border-t border-slate-200/60 mt-12 bg-white/40 backdrop-blur-sm">
        <div className="max-w-7xl mx-auto px-8 md:px-12 lg:px-20 py-6">
          <div className="text-center text-xs text-slate-500">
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
  label?: string
  labelKey?: string
  active: boolean
  completed: boolean
}

function StepIndicator({ number, label, labelKey, active, completed }: StepIndicatorProps) {
  const { t } = useTranslation()
  return (
    <div className="flex items-center space-x-2">
      <div className={`w-7 h-7 rounded-full flex items-center justify-center text-xs font-semibold transition-colors ${
        completed ? 'bg-emerald-500 text-white' :
        active ? 'bg-gradient-to-br from-sky-500 to-violet-500 text-white shadow-sm' :
        'bg-slate-100 text-slate-500'
      }`}>
        {completed ? '✓' : number}
      </div>
      <span className={`text-xs font-medium ${
        active ? 'text-slate-800' :
        completed ? 'text-emerald-600' :
        'text-slate-400'
      }`}>
        {labelKey ? t(labelKey) : label}
      </span>
    </div>
  )
}

function LanguageToggle() {
  const { locale, setLocale } = useTranslation()
  return (
    <button
      onClick={() => setLocale(locale === 'zh' ? 'en' : 'zh')}
      className="group flex items-center space-x-1.5 px-2 py-1 rounded-full bg-slate-100/50 hover:bg-slate-200/50 border border-slate-200/60 transition-all shadow-sm flex-shrink-0"
    >
      <span className={`text-[9px] font-bold transition-colors ${locale === 'zh' ? 'text-sky-600' : 'text-slate-400'}`}>中</span>
      <div className="w-6 h-3 bg-white rounded-full border border-slate-200 relative">
        <div className={`absolute top-0.5 w-1.5 h-1.5 rounded-full transition-all duration-300 shadow-sm ${
          locale === 'zh' ? 'left-0.5 bg-sky-500' : 'left-3 bg-violet-500'
        }`} />
      </div>
      <span className={`text-[9px] font-bold transition-colors ${locale === 'en' ? 'text-violet-600' : 'text-slate-400'}`}>EN</span>
    </button>
  )
}

export default App
