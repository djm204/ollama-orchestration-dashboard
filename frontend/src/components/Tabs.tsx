import Tooltip from './Tooltip'
import './Tabs.css'

interface TabsProps {
  activeTab: string
  onTabChange: (tab: string) => void
}

export default function Tabs({ activeTab, onTabChange }: TabsProps) {
  const tabs = [
    { 
      id: 'instances', 
      label: 'Instances', 
      icon: '🚀',
      tooltip: 'Manage Ollama instances: create, start, stop, and configure Docker containers running Ollama. Each instance runs independently on its own port.'
    },
    { 
      id: 'models', 
      label: 'Models', 
      icon: '🤖',
      tooltip: 'Manage AI models: pull models from the registry, view installed models, and delete models. Models are stored per-instance.'
    },
    { 
      id: 'training', 
      label: 'Training', 
      icon: '🎓',
      tooltip: 'Training and customization: upload datasets, create custom models via Modelfile, and monitor training jobs. Create models with custom prompts and parameters.'
    },
    { 
      id: 'metrics', 
      label: 'Metrics', 
      icon: '📊',
      tooltip: 'Monitor system resources and Ollama instance metrics: CPU, memory, disk, GPU usage, network stats, and container performance.'
    },
  ]

  return (
    <div className="tabs">
      {tabs.map((tab) => (
        <Tooltip key={tab.id} content={tab.tooltip}>
          <button
            className={`tab ${activeTab === tab.id ? 'active' : ''}`}
            onClick={() => onTabChange(tab.id)}
          >
            <span className="tab-icon">{tab.icon}</span>
            <span className="tab-label">{tab.label}</span>
          </button>
        </Tooltip>
      ))}
    </div>
  )
}
