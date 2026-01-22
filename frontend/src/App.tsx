import { useState, useEffect } from 'react'
import { Instance } from './types'
import { instanceService } from './services/instanceService'
import Header from './components/Header'
import Tabs from './components/Tabs'
import InstanceList from './components/InstanceList'
import InstanceForm from './components/InstanceForm'
import ModelManager from './components/ModelManager'
import TrainingManager from './components/TrainingManager'
import MetricsDashboard from './components/MetricsDashboard'
import LogViewer from './components/LogViewer'
import './App.css'

function App() {
  const [activeTab, setActiveTab] = useState('instances')
  const [instances, setInstances] = useState<Instance[]>([])
  const [loading, setLoading] = useState(true)
  const [showForm, setShowForm] = useState(false)
  const [editingInstance, setEditingInstance] = useState<Instance | null>(null)
  const [viewingLogs, setViewingLogs] = useState<Instance | null>(null)

  const loadInstances = async () => {
    try {
      setLoading(true)
      const data = await instanceService.getAll()
      setInstances(data)
    } catch (error: any) {
      console.error('Failed to load instances:', error)
      // Show error message to user
      if (error.code === 'ECONNREFUSED' || error.message?.includes('Network Error')) {
        console.error('Backend server is not reachable. Make sure it is running on http://localhost:8000')
      }
    } finally {
      setLoading(false)
    }
  }

  useEffect(() => {
    loadInstances()
    // Refresh every 5 seconds
    const interval = setInterval(loadInstances, 5000)
    return () => clearInterval(interval)
  }, [])

  const handleCreate = () => {
    setEditingInstance(null)
    setShowForm(true)
  }

  const handleEdit = (instance: Instance) => {
    setEditingInstance(instance)
    setShowForm(true)
  }

  const handleFormClose = () => {
    setShowForm(false)
    setEditingInstance(null)
  }

  const handleFormSubmit = async () => {
    await loadInstances()
    handleFormClose()
  }

  const handleStart = async (id: string) => {
    try {
      await instanceService.start(id)
      // Immediate refresh to show updated status
      await loadInstances()
      // Also refresh after a short delay to catch any async container startup
      setTimeout(() => loadInstances(), 2000)
    } catch (error) {
      console.error('Failed to start instance:', error)
      alert('Failed to start instance')
      await loadInstances() // Refresh even on error to show current state
    }
  }

  const handleStop = async (id: string) => {
    try {
      await instanceService.stop(id)
      // Immediate refresh to show updated status
      await loadInstances()
      // Also refresh after a short delay to ensure status is synced
      setTimeout(() => loadInstances(), 1000)
    } catch (error) {
      console.error('Failed to stop instance:', error)
      alert('Failed to stop instance')
      await loadInstances() // Refresh even on error to show current state
    }
  }

  const handleDelete = async (id: string) => {
    if (!confirm('Are you sure you want to delete this instance?')) {
      return
    }

    try {
      await instanceService.delete(id)
      await loadInstances()
    } catch (error) {
      console.error('Failed to delete instance:', error)
      alert('Failed to delete instance')
    }
  }

  const handleViewLogs = (instance: Instance) => {
    setViewingLogs(instance)
  }

  const handleCloseLogs = () => {
    setViewingLogs(null)
  }

  return (
    <div className="app">
      <Header onCreate={activeTab === 'instances' ? handleCreate : undefined} />
      <Tabs activeTab={activeTab} onTabChange={setActiveTab} />
      <main className="main-content">
        {showForm && (
          <InstanceForm
            instance={editingInstance}
            onClose={handleFormClose}
            onSubmit={handleFormSubmit}
          />
        )}
        {activeTab === 'instances' && (
          <InstanceList
            instances={instances}
            loading={loading}
            onEdit={handleEdit}
            onStart={handleStart}
            onStop={handleStop}
            onDelete={handleDelete}
            onViewLogs={handleViewLogs}
          />
        )}
        {activeTab === 'models' && (
          <ModelManager instances={instances} />
        )}
        {activeTab === 'training' && (
          <TrainingManager instances={instances} />
        )}
        {activeTab === 'metrics' && (
          <MetricsDashboard instances={instances} />
        )}
        {viewingLogs && (
          <LogViewer
            instanceId={viewingLogs.id}
            instanceName={viewingLogs.config.name}
            onClose={handleCloseLogs}
          />
        )}
      </main>
    </div>
  )
}

export default App
