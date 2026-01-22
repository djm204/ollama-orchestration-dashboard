import { useState, useEffect } from 'react'
import { Instance, InstanceConfig } from '../types'
import { instanceService } from '../services/instanceService'
import { AVAILABLE_MODELS } from '../utils/models'
import Tooltip from './Tooltip'
import './InstanceForm.css'

interface InstanceFormProps {
  instance: Instance | null
  onClose: () => void
  onSubmit: () => void
}

export default function InstanceForm({ instance, onClose, onSubmit }: InstanceFormProps) {
  const [loading, setLoading] = useState(false)
  const [config, setConfig] = useState<InstanceConfig>({
    name: '',
    model: 'llama2',
    port: 11434,
    gpu: false,
    memory_limit: '',
    environment: {},
    volumes: {},
    custom_storage_path: '',
  })

  useEffect(() => {
    if (instance) {
      setConfig(instance.config)
    }
  }, [instance])

  const handleSubmit = async (e: React.FormEvent) => {
    e.preventDefault()
    setLoading(true)

    try {
      if (instance) {
        await instanceService.update(instance.id, { config })
      } else {
        await instanceService.create({ config })
      }
      onSubmit()
    } catch (error: any) {
      alert(error.response?.data?.detail || 'Failed to save instance')
    } finally {
      setLoading(false)
    }
  }

  const handleEnvChange = (key: string, value: string) => {
    const newEnv = { ...config.environment }
    if (value) {
      newEnv[key] = value
    } else {
      delete newEnv[key]
    }
    setConfig({ ...config, environment: newEnv })
  }

  const handleVolumeChange = (key: string, value: string) => {
    const newVolumes = { ...config.volumes }
    if (value) {
      newVolumes[key] = value
    } else {
      delete newVolumes[key]
    }
    setConfig({ ...config, volumes: newVolumes })
  }

  return (
    <div className="modal-overlay" onClick={onClose}>
      <div className="modal-content" onClick={(e) => e.stopPropagation()}>
        <div className="modal-header">
          <h2>{instance ? 'Edit Instance' : 'Create Instance'}</h2>
          <button className="modal-close" onClick={onClose}>×</button>
        </div>

        <form onSubmit={handleSubmit} className="instance-form">
          <div className="form-group">
            <label htmlFor="name">
              Instance Name *
              <Tooltip content="A unique identifier for this Ollama instance. Used to name the Docker container. Must be lowercase, alphanumeric with hyphens (e.g., 'my-ollama-instance').">
                <span className="info-icon">?</span>
              </Tooltip>
            </label>
            <input
              id="name"
              type="text"
              value={config.name}
              onChange={(e) => setConfig({ ...config, name: e.target.value })}
              required
              placeholder="my-ollama-instance"
            />
          </div>

          <div className="form-group">
            <label htmlFor="model">
              Model *
              <Tooltip content="The Ollama model to use for this instance. The model must be available in the instance (pull it from the Models tab). This determines which AI model will run in the container.">
                <span className="info-icon">?</span>
              </Tooltip>
            </label>
            <select
              id="model"
              value={config.model}
              onChange={(e) => setConfig({ ...config, model: e.target.value })}
              required
              className="model-select"
            >
              {AVAILABLE_MODELS.map((model) => (
                <option key={model.name} value={model.name}>
                  {model.name}
                </option>
              ))}
            </select>
            {config.model && (
              <div className="model-description">
                {AVAILABLE_MODELS.find(m => m.name === config.model)?.description || ''}
              </div>
            )}
          </div>

          <div className="form-row">
            <div className="form-group">
              <label htmlFor="port">
                Port *
                <Tooltip content="The port number where the Ollama API will be accessible (1024-65535). Default is 11434. Each instance needs a unique port. Access the API at http://localhost:PORT.">
                  <span className="info-icon">?</span>
                </Tooltip>
              </label>
              <input
                id="port"
                type="number"
                value={config.port}
                onChange={(e) => setConfig({ ...config, port: parseInt(e.target.value) })}
                required
                min="1024"
                max="65535"
              />
            </div>

            <div className="form-group">
              <label htmlFor="memory_limit">
                Memory Limit
                <Tooltip content="Optional memory constraint for the container (e.g., '4g' for 4GB, '8g' for 8GB). Limits how much RAM the Ollama instance can use. Leave empty for no limit.">
                  <span className="info-icon">?</span>
                </Tooltip>
              </label>
              <input
                id="memory_limit"
                type="text"
                value={config.memory_limit || ''}
                onChange={(e) => setConfig({ ...config, memory_limit: e.target.value || undefined })}
                placeholder="4g"
              />
            </div>
          </div>

          <div className="form-group">
            <label className="checkbox-label">
              <input
                type="checkbox"
                checked={config.gpu}
                onChange={(e) => setConfig({ ...config, gpu: e.target.checked })}
              />
              Enable GPU Support
              <Tooltip content="Enable GPU acceleration if you have NVIDIA GPUs available. Requires NVIDIA Docker runtime (nvidia-docker2). GPU support significantly speeds up model inference.">
                <span className="info-icon">?</span>
              </Tooltip>
            </label>
          </div>

          <div className="form-group">
            <label htmlFor="custom_storage_path">
              Custom Storage Path
              <Tooltip content="Optional custom path on your host machine where Ollama models will be stored. If empty, models are stored in ~/.ollama-orchestrator/models/{instance-name}/. Use absolute paths (e.g., /mnt/storage/ollama-models or ~/my-models).">
                <span className="info-icon">?</span>
              </Tooltip>
            </label>
            <input
              id="custom_storage_path"
              type="text"
              value={config.custom_storage_path || ''}
              onChange={(e) => setConfig({ ...config, custom_storage_path: e.target.value || undefined })}
              placeholder="Leave empty for default: ~/.ollama-orchestrator/models/{name}/"
            />
            <div className="field-hint">
              Default: ~/.ollama-orchestrator/models/{config.name || 'instance-name'}/
            </div>
          </div>

          <div className="form-actions">
            <button type="button" className="btn-secondary" onClick={onClose} disabled={loading}>
              Cancel
            </button>
            <button type="submit" className="btn-primary" disabled={loading}>
              {loading ? 'Saving...' : instance ? 'Update' : 'Create'}
            </button>
          </div>
        </form>
      </div>
    </div>
  )
}
