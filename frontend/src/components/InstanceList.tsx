import { Instance } from '../types'
import InstanceCard from './InstanceCard'
import './InstanceList.css'

interface InstanceListProps {
  instances: Instance[]
  loading: boolean
  onEdit: (instance: Instance) => void
  onStart: (id: string) => void
  onStop: (id: string) => void
  onDelete: (id: string) => void
  onViewLogs: (instance: Instance) => void
}

export default function InstanceList({
  instances,
  loading,
  onEdit,
  onStart,
  onStop,
  onDelete,
  onViewLogs,
}: InstanceListProps) {
  if (loading && instances.length === 0) {
    return (
      <div className="instance-list">
        <div className="loading">
          Loading instances...
          <div style={{ marginTop: '12px', fontSize: '12px', color: 'var(--text-light)' }}>
            If this takes too long, check that the backend is running on http://localhost:8000
          </div>
        </div>
      </div>
    )
  }

  if (instances.length === 0) {
    return (
      <div className="instance-list">
        <div className="empty-state">
          <h2>No instances yet</h2>
          <p>Create your first Ollama instance to get started</p>
          <div style={{ marginTop: '16px', padding: '16px', background: 'var(--surface)', borderRadius: '8px', border: '1px solid var(--border)', maxWidth: '600px', margin: '16px auto 0' }}>
            <h3 style={{ fontSize: '14px', fontWeight: 600, marginBottom: '8px' }}>💡 Getting Started</h3>
            <ul style={{ fontSize: '13px', color: 'var(--text-light)', lineHeight: '1.6', textAlign: 'left', margin: 0, paddingLeft: '20px' }}>
              <li>Click "+ New Instance" to create an Ollama container</li>
              <li>Configure the instance (name, model, port, GPU, memory)</li>
              <li>Start the instance to launch the Docker container</li>
              <li>Use the Models tab to pull AI models into your instance</li>
              <li>View logs to monitor instance activity</li>
            </ul>
          </div>
        </div>
      </div>
    )
  }

  return (
    <div className="instance-list">
      <div className="instance-grid">
        {instances.map((instance) => (
          <InstanceCard
            key={instance.id}
            instance={instance}
            onEdit={onEdit}
            onStart={onStart}
            onStop={onStop}
            onDelete={onDelete}
            onViewLogs={onViewLogs}
          />
        ))}
      </div>
    </div>
  )
}
