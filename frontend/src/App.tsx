import { BrowserRouter, Routes, Route, NavLink } from 'react-router-dom'
import { useEffect } from 'react'
import AlertBanner from './components/AlertBanner'
import Dashboard from './pages/Dashboard'
import StockDetail from './pages/StockDetail'
import About from './pages/About'
import { useWebSocket } from './hooks/useWebSocket'
import { useAlertStore } from './store/alertStore'
import { fetchAlerts } from './api/alerts'
import { Wifi, WifiOff } from 'lucide-react'

function AppInner() {
  const { isConnected } = useWebSocket()
  const setAlerts = useAlertStore((s) => s.setAlerts)

  // Hydrate alerts from REST on mount (covers page refreshes)
  useEffect(() => {
    fetchAlerts().then(setAlerts).catch(() => {})
  }, [setAlerts])

  return (
    <div className="flex min-h-screen flex-col bg-slate-950">
      <AlertBanner />

      {/* Nav */}
      <header className="border-b border-slate-800 bg-slate-900/80 backdrop-blur sticky top-0 z-40">
        <div className="mx-auto flex h-12 max-w-screen-2xl items-center justify-between px-4 sm:px-6">
          <div className="flex items-center gap-3">
            <NavLink to="/" className="text-lg font-black tracking-tight text-white hover:text-indigo-300 transition-colors">
              Plasius
            </NavLink>
            <span className="text-xs text-slate-500 hidden sm:block">Emerging Stock Intelligence</span>
          </div>
          <div className="flex items-center gap-3 sm:gap-4 text-xs">
            <NavLink
              to="/about"
              className={({ isActive }) =>
                isActive ? 'text-indigo-400' : 'text-slate-500 hover:text-slate-300 transition-colors'
              }
            >
              <span className="hidden sm:inline">How it works</span>
              <span className="sm:hidden">About</span>
            </NavLink>
            {isConnected ? (
              <span className="flex items-center gap-1 text-emerald-500">
                <Wifi size={12} />
                <span className="hidden sm:inline">Live</span>
              </span>
            ) : (
              <span className="flex items-center gap-1 text-slate-500">
                <WifiOff size={12} />
                <span className="hidden sm:inline">Offline</span>
              </span>
            )}
          </div>
        </div>
      </header>

      {/* Main */}
      <main className="mx-auto flex w-full max-w-screen-2xl flex-1 flex-col p-4 sm:p-6 overflow-hidden" style={{ height: 'calc(100vh - 3rem)' }}>
        <Routes>
          <Route path="/" element={<Dashboard />} />
          <Route path="/stock/:ticker" element={<StockDetail />} />
          <Route path="/about" element={<div className="overflow-y-auto flex-1"><About /></div>} />
        </Routes>
      </main>
    </div>
  )
}

export default function App() {
  return (
    <BrowserRouter>
      <AppInner />
    </BrowserRouter>
  )
}
