import { useState, useEffect } from 'react'
import { Instance } from '../types'
import { ModelInfo } from '../types/training'
import { modelService } from '../services/modelService'
import Tooltip from './Tooltip'
import './ModelManager.css'

interface ModelManagerProps {
  instances: Instance[]
}

export default function ModelManager({ instances }: ModelManagerProps) {
  const [selectedInstance, setSelectedInstance] = useState<Instance | null>(null)
  const [models, setModels] = useState<ModelInfo[]>([])
  const [loading, setLoading] = useState(false)
  const [pullingModel, setPullingModel] = useState<string | null>(null)
  const [pullModelName, setPullModelName] = useState('')
  const [pullProgress, setPullProgress] = useState<{ completed: number; total: number; status: string } | null>(null)

  const runningInstances = instances.filter(i => i.status === 'running')

  useEffect(() => {
    if (runningInstances.length > 0 && !selectedInstance) {
      setSelectedInstance(runningInstances[0])
    }
  }, [instances])

  useEffect(() => {
    if (selectedInstance) {
      loadModels()
    }
  }, [selectedInstance])

  const loadModels = async () => {
    if (!selectedInstance) return

    try {
      setLoading(true)
      const data = await modelService.list(selectedInstance.id)
      setModels(data)
    } catch (error) {
      console.error('Failed to load models:', error)
      alert('Failed to load models')
    } finally {
      setLoading(false)
    }
  }

  const handlePull = async () => {
    if (!selectedInstance || !pullModelName.trim()) return

    try {
      setPullingModel(pullModelName)
      setPullProgress({ completed: 0, total: 100, status: 'starting' })
      
      await modelService.pull(
        selectedInstance.id,
        pullModelName,
        (progress) => {
          // Update progress based on Ollama's progress events
          if (progress.total && progress.completed !== undefined) {
            setPullProgress({
              completed: progress.completed,
              total: progress.total,
              status: progress.status || 'downloading'
            })
          } else if (progress.status) {
            setPullProgress(prev => prev ? { ...prev, status: progress.status } : { completed: 0, total: 100, status: progress.status })
          }
        }
      )
      
      setPullModelName('')
      setPullProgress(null)
      await loadModels()
      alert(`Model ${pullModelName} pulled successfully!`)
    } catch (error: any) {
      alert(error.message || error.response?.data?.detail || 'Failed to pull model')
    } finally {
      setPullingModel(null)
      setPullProgress(null)
    }
  }

  const handleDelete = async (modelName: string) => {
    if (!selectedInstance) return
    if (!confirm(`Are you sure you want to delete model "${modelName}"?`)) return

    try {
      await modelService.delete(selectedInstance.id, modelName)
      await loadModels()
    } catch (error: any) {
      alert(error.response?.data?.detail || 'Failed to delete model')
    }
  }

  const formatSize = (bytes: number) => {
    const gb = bytes / (1024 * 1024 * 1024)
    if (gb >= 1) return `${gb.toFixed(2)} GB`
    const mb = bytes / (1024 * 1024)
    return `${mb.toFixed(2)} MB`
  }

  if (runningInstances.length === 0) {
    return (
      <div className="model-manager">
        <div className="empty-state">
          <h2>No Running Instances</h2>
          <p>Start an instance to manage models</p>
        </div>
      </div>
    )
  }

  return (
    <div className="model-manager">
      <div className="model-manager-header">
        <div>
          <h2 style={{ margin: '0 0 8px 0', fontSize: '20px', fontWeight: 600 }}>Model Management</h2>
          <p className="section-description">
            Manage Ollama models in your running instances. Pull models from the registry, view installed models, 
            and delete models you no longer need. Models are stored per-instance.
          </p>
        </div>
      </div>

      <div className="model-manager-controls">
        <div className="instance-selector">
          <label>
            Instance:
            <Tooltip content="Select which running Ollama instance to manage models for. Only running instances can have models pulled or deleted.">
              <span className="info-icon">?</span>
            </Tooltip>
          </label>
          <select
            value={selectedInstance?.id || ''}
            onChange={(e) => {
              const instance = runningInstances.find(i => i.id === e.target.value)
              setSelectedInstance(instance || null)
            }}
          >
            {runningInstances.map(instance => (
              <option key={instance.id} value={instance.id}>
                {instance.config.name} (:{instance.config.port})
              </option>
            ))}
          </select>
        </div>
        <button className="btn-secondary" onClick={loadModels} disabled={loading}>
          {loading ? 'Loading...' : '↻ Refresh'}
        </button>
      </div>

      <div className="pull-model-section">
        <h3>
          Pull Model
          <Tooltip content="Download a model from the Ollama registry. Enter the model name (e.g., 'llama2', 'mistral:7b', 'codellama'). The model will be downloaded and stored in the selected instance. Large models may take several minutes.">
            <span className="info-icon">?</span>
          </Tooltip>
        </h3>
        <div className="pull-model-form">
          <input
            type="text"
            placeholder="e.g., llama2, mistral, codellama"
            value={pullModelName}
            onChange={(e) => setPullModelName(e.target.value)}
            onKeyPress={(e) => e.key === 'Enter' && handlePull()}
            disabled={!!pullingModel}
          />
          <button
            className="btn-primary"
            onClick={handlePull}
            disabled={!pullModelName.trim() || !!pullingModel}
          >
            {pullingModel ? `Pulling ${pullingModel}...` : 'Pull Model'}
          </button>
        </div>
        {pullingModel && pullProgress && (
          <div className="pull-progress-container">
            <div className="pull-progress-header">
              <span className="pull-progress-status">{pullProgress.status || 'Downloading'}...</span>
              {pullProgress.total > 0 && (
                <span className="pull-progress-percent">
                  {Math.round((pullProgress.completed / pullProgress.total) * 100)}%
                </span>
              )}
            </div>
            <div className="pull-progress-bar">
              <div
                className="pull-progress-fill"
                style={{
                  width: pullProgress.total > 0
                    ? `${(pullProgress.completed / pullProgress.total) * 100}%`
                    : '0%'
                }}
              />
            </div>
            {pullProgress.total > 0 && (
              <div className="pull-progress-details">
                {formatSize(pullProgress.completed)} / {formatSize(pullProgress.total)}
              </div>
            )}
          </div>
        )}
      </div>

      <div className="models-list">
        <h3>Installed Models ({models.length})</h3>
        {loading && models.length === 0 ? (
          <div className="loading">Loading models...</div>
        ) : models.length === 0 ? (
          <div className="empty-state">No models installed</div>
        ) : (
          <div className="models-grid">
            {models.map((model) => (
              <div key={model.name} className="model-card">
                <div className="model-card-header">
                  <h4>{model.name}</h4>
                  {model.is_custom && <span className="custom-badge">Custom</span>}
                </div>
                <div className="model-card-body">
                  <div className="model-info">
                    <span className="info-label">Size:</span>
                    <span className="info-value">{formatSize(model.size)}</span>
                  </div>
                  <div className="model-info">
                    <span className="info-label">Modified:</span>
                    <span className="info-value">
                      {new Date(model.modified_at).toLocaleDateString()}
                    </span>
                  </div>
                </div>
                <div className="model-card-actions">
                  <button
                    className="btn-secondary btn-danger"
                    onClick={() => handleDelete(model.name)}
                  >
                    Delete
                  </button>
                </div>
              </div>
            ))}
          </div>
        )}
      </div>
    </div>
  )
}
