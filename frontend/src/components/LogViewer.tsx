import { useState, useEffect, useRef } from 'react'
import { instanceService } from '../services/instanceService'
import './LogViewer.css'

interface LogViewerProps {
  instanceId: string
  instanceName: string
  onClose: () => void
}

export default function LogViewer({ instanceId, instanceName, onClose }: LogViewerProps) {
  const [logs, setLogs] = useState<string>('')
  const [loading, setLoading] = useState(true)
  const [error, setError] = useState<string | null>(null)
  const logEndRef = useRef<HTMLDivElement>(null)
  const intervalRef = useRef<NodeJS.Timeout | null>(null)

  const loadLogs = async () => {
    try {
      setError(null)
      const logData = await instanceService.getLogs(instanceId, 200)
      setLogs(logData)
    } catch (err: any) {
      setError(err.response?.data?.detail || 'Failed to load logs')
      setLogs('')
    } finally {
      setLoading(false)
    }
  }

  useEffect(() => {
    loadLogs()
    
    // Auto-refresh logs every 2 seconds
    intervalRef.current = setInterval(() => {
      loadLogs()
    }, 2000)

    return () => {
      if (intervalRef.current) {
        clearInterval(intervalRef.current)
      }
    }
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [instanceId])

  useEffect(() => {
    // Auto-scroll to bottom when logs update
    if (logEndRef.current) {
      logEndRef.current.scrollIntoView({ behavior: 'smooth' })
    }
  }, [logs])

  const handleRefresh = () => {
    setLoading(true)
    loadLogs()
  }

  const handleClear = () => {
    setLogs('')
  }

  return (
    <div className="log-viewer-overlay" onClick={onClose}>
      <div className="log-viewer-window" onClick={(e) => e.stopPropagation()}>
        <div className="log-viewer-header">
          <div className="log-viewer-title">
            <span className="log-viewer-icon">▸</span>
            <span>Ollama Logs - {instanceName}</span>
          </div>
          <div className="log-viewer-controls">
            <button className="log-viewer-btn" onClick={handleRefresh} title="Refresh">
              ↻
            </button>
            <button className="log-viewer-btn" onClick={handleClear} title="Clear">
              ⌫
            </button>
            <button className="log-viewer-btn log-viewer-close" onClick={onClose} title="Close">
              ×
            </button>
          </div>
        </div>
        <div className="log-viewer-content">
          {loading && logs === '' && (
            <div className="log-viewer-loading">Loading logs...</div>
          )}
          {error && (
            <div className="log-viewer-error">
              <strong>Error:</strong> {error}
            </div>
          )}
          {!loading && !error && logs === '' && (
            <div className="log-viewer-empty">No logs available</div>
          )}
          {logs && (
            <pre className="log-viewer-logs">
              {logs}
              <div ref={logEndRef} />
            </pre>
          )}
        </div>
      </div>
    </div>
  )
}
