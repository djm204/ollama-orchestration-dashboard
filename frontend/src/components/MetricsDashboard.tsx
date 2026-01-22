import { useState, useEffect } from 'react'
import { Instance } from '../types'
import { metricsService, InstanceMetrics, SystemResources } from '../services/metricsService'
import './MetricsDashboard.css'

interface MetricsDashboardProps {
  instances: Instance[]
}

export default function MetricsDashboard({ instances }: MetricsDashboardProps) {
  const [systemResources, setSystemResources] = useState<SystemResources | null>(null)
  const [instancesMetrics, setInstancesMetrics] = useState<InstanceMetrics[]>([])
  const [loading, setLoading] = useState(false)
  const [autoRefresh, setAutoRefresh] = useState(true)

  const loadMetrics = async () => {
    try {
      setLoading(true)
      const [resources, metrics] = await Promise.all([
        metricsService.getSystemResources(),
        metricsService.getAllInstancesMetrics()
      ])
      setSystemResources(resources)
      setInstancesMetrics(metrics)
    } catch (error) {
      console.error('Failed to load metrics:', error)
    } finally {
      setLoading(false)
    }
  }

  useEffect(() => {
    loadMetrics()
    
    if (autoRefresh) {
      const interval = setInterval(loadMetrics, 5000) // Refresh every 5 seconds
      return () => clearInterval(interval)
    }
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [autoRefresh, instances.length])

  const formatBytes = (bytes: number) => {
    const gb = bytes / (1024 * 1024 * 1024)
    if (gb >= 1) return `${gb.toFixed(2)} GB`
    const mb = bytes / (1024 * 1024)
    if (mb >= 1) return `${mb.toFixed(2)} MB`
    const kb = bytes / 1024
    return `${kb.toFixed(2)} KB`
  }

  const formatPercent = (value: number) => {
    return `${value.toFixed(1)}%`
  }

  return (
    <div className="metrics-dashboard">
      <div className="metrics-header">
        <h2>Metrics & Resources</h2>
        <div className="metrics-controls">
          <label className="auto-refresh-toggle">
            <input
              type="checkbox"
              checked={autoRefresh}
              onChange={(e) => setAutoRefresh(e.target.checked)}
            />
            Auto-refresh (5s)
          </label>
          <button className="btn-secondary" onClick={loadMetrics} disabled={loading}>
            {loading ? 'Loading...' : '↻ Refresh'}
          </button>
        </div>
      </div>

      {systemResources && (
        <div className="system-resources">
          <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', marginBottom: '16px' }}>
            <h3>System Resources</h3>
            {systemResources.is_wsl2 && (
              <div className="wsl2-warning">
                ⚠️ Running in WSL2 - Metrics show WSL2 allocated resources, not full Windows host
              </div>
            )}
          </div>
          <div className="resources-grid">
            <div className="resource-card">
              <div className="resource-header">
                <span className="resource-icon">🖥️</span>
                <span className="resource-title">CPU</span>
              </div>
              <div className="resource-value">{systemResources.cpu.count} cores</div>
              <div className="resource-bar">
                <div
                  className="resource-bar-fill cpu"
                  style={{ width: `${systemResources.cpu.percent}%` }}
                />
              </div>
              <div className="resource-details">
                <span>Used: {formatPercent(systemResources.cpu.percent)}</span>
                <span>Available: {formatPercent(systemResources.cpu.available_percent)}</span>
              </div>
              {systemResources.cpu.frequency_mhz && (
                <div className="resource-extra">Frequency: {systemResources.cpu.frequency_mhz} MHz</div>
              )}
            </div>

            <div className="resource-card">
              <div className="resource-header">
                <span className="resource-icon">💾</span>
                <span className="resource-title">Memory</span>
              </div>
              <div className="resource-value">{formatBytes(systemResources.memory.total_bytes)}</div>
              {systemResources.is_wsl2 && systemResources.memory.wsl2_limit_bytes && (
                <div className="wsl2-note" style={{ fontSize: '11px', color: 'var(--text-light)', marginBottom: '4px' }}>
                  WSL2 Limit: {formatBytes(systemResources.memory.wsl2_limit_bytes)}
                </div>
              )}
              <div className="resource-bar">
                <div
                  className="resource-bar-fill memory"
                  style={{ width: `${systemResources.memory.percent}%` }}
                />
              </div>
              <div className="resource-details">
                <span>Used: {formatBytes(systemResources.memory.used_bytes)} ({formatPercent(systemResources.memory.percent)})</span>
                <span>Available: {formatBytes(systemResources.memory.available_bytes)} ({formatPercent(systemResources.memory.available_percent)})</span>
              </div>
            </div>

            <div className="resource-card">
              <div className="resource-header">
                <span className="resource-icon">💿</span>
                <span className="resource-title">Disk {systemResources.disk.mountpoint || '(Root)'}</span>
              </div>
              <div className="resource-value">{formatBytes(systemResources.disk.total_bytes)}</div>
              <div className="resource-bar">
                <div
                  className="resource-bar-fill disk"
                  style={{ width: `${systemResources.disk.percent}%` }}
                />
              </div>
              <div className="resource-details">
                <span>Used: {formatBytes(systemResources.disk.used_bytes)} ({formatPercent(systemResources.disk.percent)})</span>
                <span>Free: {formatBytes(systemResources.disk.free_bytes)} ({formatPercent(systemResources.disk.available_percent)})</span>
              </div>
            </div>

            {systemResources.all_disks && systemResources.all_disks.length > 1 && (
              <div className="resource-card disks-card" style={{ gridColumn: 'span 2' }}>
                <div className="resource-header">
                  <span className="resource-icon">💿</span>
                  <span className="resource-title">All Disks</span>
                </div>
                <div className="disks-list">
                  {systemResources.all_disks.map((disk, idx) => (
                    <div key={idx} className="disk-item">
                      <div className="disk-header">
                        <span className="disk-mountpoint">{disk.mountpoint}</span>
                        <span className="disk-fstype">{disk.fstype}</span>
                      </div>
                      <div className="disk-info">
                        <span className="disk-size">{formatBytes(disk.total_bytes)}</span>
                        <div className="resource-bar" style={{ flex: 1, margin: '0 12px' }}>
                          <div
                            className="resource-bar-fill disk"
                            style={{ width: `${disk.percent}%` }}
                          />
                        </div>
                        <span className="disk-usage">{formatPercent(disk.percent)}</span>
                      </div>
                      <div className="disk-details">
                        <span>Used: {formatBytes(disk.used_bytes)}</span>
                        <span>Free: {formatBytes(disk.free_bytes)}</span>
                      </div>
                    </div>
                  ))}
                </div>
              </div>
            )}

            {systemResources.gpu.available && systemResources.gpu.gpus && systemResources.gpu.gpus.length > 0 && (
              <div className="resource-card gpu-card">
                <div className="resource-header">
                  <span className="resource-icon">🎮</span>
                  <span className="resource-title">GPU ({systemResources.gpu.count})</span>
                </div>
                {systemResources.gpu.gpus.map((gpu, idx) => (
                  <div key={idx} className="gpu-item">
                    <div className="gpu-name">{gpu.name}</div>
                    <div className="resource-bar">
                      <div
                        className="resource-bar-fill gpu"
                        style={{ width: `${gpu.utilization_percent}%` }}
                      />
                    </div>
                    <div className="resource-details">
                      <span>Utilization: {formatPercent(gpu.utilization_percent)}</span>
                      <span>Memory: {gpu.memory_used_mb}MB / {gpu.memory_total_mb}MB</span>
                      <span>Temp: {gpu.temperature_c}°C</span>
                    </div>
                  </div>
                ))}
              </div>
            )}
          </div>
        </div>
      )}

      <div className="instances-metrics">
        <h3>Instance Metrics</h3>
        {instancesMetrics.length === 0 ? (
          <div className="empty-state">No running instances to monitor</div>
        ) : (
          <div className="metrics-grid">
            {instancesMetrics.map((metrics) => {
              if (metrics.status !== 'running' || metrics.error) {
                return (
                  <div key={metrics.instance_id} className="metrics-card">
                    <div className="metrics-card-header">
                      <h4>{metrics.instance_name}</h4>
                      <span className="status-badge status-stopped">Stopped</span>
                    </div>
                    {metrics.error && <div className="error-message">{metrics.error}</div>}
                  </div>
                )
              }

              return (
                <div key={metrics.instance_id} className="metrics-card">
                  <div className="metrics-card-header">
                    <h4>{metrics.instance_name}</h4>
                    <span className="status-badge status-running">Running</span>
                  </div>

                  {metrics.container && (
                    <div className="metrics-content">
                      <div className="metric-item">
                        <span className="metric-label">CPU Usage</span>
                        <div className="metric-bar-container">
                          <div className="metric-bar">
                            <div
                              className="metric-bar-fill cpu"
                              style={{ width: `${Math.min(metrics.container.cpu_percent, 100)}%` }}
                            />
                          </div>
                          <span className="metric-value">{formatPercent(metrics.container.cpu_percent)}</span>
                        </div>
                      </div>

                      <div className="metric-item">
                        <span className="metric-label">Memory Usage</span>
                        <div className="metric-bar-container">
                          <div className="metric-bar">
                            <div
                              className="metric-bar-fill memory"
                              style={{ width: `${Math.min(metrics.container.memory_percent, 100)}%` }}
                            />
                          </div>
                          <span className="metric-value">
                            {formatBytes(metrics.container.memory_usage_bytes)} / {formatBytes(metrics.container.memory_limit_bytes)}
                          </span>
                        </div>
                        <div className="metric-detail">{formatPercent(metrics.container.memory_percent)}</div>
                      </div>

                      <div className="metrics-grid-small">
                        <div className="metric-stat">
                          <span className="stat-label">Network RX</span>
                          <span className="stat-value">{formatBytes(metrics.container.network_rx_bytes)}</span>
                        </div>
                        <div className="metric-stat">
                          <span className="stat-label">Network TX</span>
                          <span className="stat-value">{formatBytes(metrics.container.network_tx_bytes)}</span>
                        </div>
                        <div className="metric-stat">
                          <span className="stat-label">Disk Read</span>
                          <span className="stat-value">{formatBytes(metrics.container.disk_read_bytes)}</span>
                        </div>
                        <div className="metric-stat">
                          <span className="stat-label">Disk Write</span>
                          <span className="stat-value">{formatBytes(metrics.container.disk_write_bytes)}</span>
                        </div>
                        <div className="metric-stat">
                          <span className="stat-label">Processes</span>
                          <span className="stat-value">{metrics.container.pids}</span>
                        </div>
                      </div>

                      {metrics.ollama && (
                        <div className="ollama-info">
                          <span className="info-label">Ollama Version:</span>
                          <span className="info-value">{metrics.ollama.version || 'unknown'}</span>
                        </div>
                      )}

                      {metrics.models && metrics.models.length > 0 && (
                        <div className="models-info">
                          <span className="info-label">Models:</span>
                          <span className="info-value">{metrics.models.length} installed</span>
                          <div className="models-list">
                            {metrics.models.slice(0, 3).map((model, idx) => (
                              <span key={idx} className="model-tag">{model.name}</span>
                            ))}
                            {metrics.models.length > 3 && (
                              <span className="model-tag">+{metrics.models.length - 3} more</span>
                            )}
                          </div>
                        </div>
                      )}
                    </div>
                  )}
                </div>
              )
            })}
          </div>
        )}
      </div>
    </div>
  )
}
