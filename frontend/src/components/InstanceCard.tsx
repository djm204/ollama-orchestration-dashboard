import { Instance } from '../types'
import './InstanceCard.css'

interface InstanceCardProps {
  instance: Instance
  onEdit: (instance: Instance) => void
  onStart: (id: string) => void
  onStop: (id: string) => void
  onDelete: (id: string) => void
  onViewLogs: (instance: Instance) => void
}

export default function InstanceCard({
  instance,
  onEdit,
  onStart,
  onStop,
  onDelete,
  onViewLogs,
}: InstanceCardProps) {
  const isRunning = instance.status === 'running'
  const isStopped = instance.status === 'stopped'
  const isTransitioning = instance.status === 'starting' || instance.status === 'stopping'

  const getStatusColor = () => {
    switch (instance.status) {
      case 'running':
        return 'status-success'
      case 'stopped':
        return 'status-neutral'
      case 'error':
        return 'status-error'
      default:
        return 'status-warning'
    }
  }

  return (
    <div className="instance-card">
      <div className="card-header">
        <div>
          <h3 className="card-title">{instance.config.name}</h3>
          <p className="card-subtitle">Model: {instance.config.model}</p>
        </div>
        <span className={`status-badge ${getStatusColor()}`}>
          {instance.status}
        </span>
      </div>

      <div className="card-body">
        <div className="card-info">
          <div className="info-item">
            <span className="info-label">Port:</span>
            <span className="info-value">{instance.config.port}</span>
          </div>
          <div className="info-item">
            <span className="info-label">GPU:</span>
            <span className="info-value">{instance.config.gpu ? 'Yes' : 'No'}</span>
          </div>
          {instance.config.memory_limit && (
            <div className="info-item">
              <span className="info-label">Memory:</span>
              <span className="info-value">{instance.config.memory_limit}</span>
            </div>
          )}
        </div>
      </div>

      <div className="card-actions">
        {isRunning && (
          <>
            <button
              className="btn-secondary btn-info"
              onClick={() => onViewLogs(instance)}
              disabled={isTransitioning}
              title="View Logs"
            >
              📋 Logs
            </button>
            <button
              className="btn-secondary btn-warning"
              onClick={() => onStop(instance.id)}
              disabled={isTransitioning}
            >
              Stop
            </button>
          </>
        )}
        {isStopped && (
          <button
            className="btn-secondary btn-success"
            onClick={() => onStart(instance.id)}
            disabled={isTransitioning}
          >
            Start
          </button>
        )}
        <button
          className="btn-secondary"
          onClick={() => onEdit(instance)}
          disabled={isTransitioning || isRunning}
        >
          Edit
        </button>
        <button
          className="btn-secondary btn-danger"
          onClick={() => onDelete(instance.id)}
          disabled={isTransitioning}
        >
          Delete
        </button>
      </div>
    </div>
  )
}
