import { useState, useEffect } from 'react'
import { Instance } from '../types'
import { TrainingJob, Dataset, ModelfileCreate, ModelInfo } from '../types/training'
import { trainingService } from '../services/trainingService'
import { modelService } from '../services/modelService'
import { AVAILABLE_MODELS } from '../utils/models'
import Tooltip from './Tooltip'
import './TrainingManager.css'

interface TrainingManagerProps {
  instances: Instance[]
}

export default function TrainingManager({ instances }: TrainingManagerProps) {
  const [activeSection, setActiveSection] = useState<'datasets' | 'jobs' | 'modelfile'>('datasets')
  const [datasets, setDatasets] = useState<Dataset[]>([])
  const [jobs, setJobs] = useState<TrainingJob[]>([])
  const [loading, setLoading] = useState(false)
  const [showModelfileForm, setShowModelfileForm] = useState(false)
  const [showTrainingForm, setShowTrainingForm] = useState(false)
  const [modelfileData, setModelfileData] = useState<ModelfileCreate>({
    name: '',
    base_model: '',
  })
  const [trainingJobData, setTrainingJobData] = useState({
    name: '',
    instance_id: '',
    base_model: '',
    dataset_id: '',
  })
  const [selectedModelfileInstance, setSelectedModelfileInstance] = useState<Instance | null>(null)
  const [availableModels, setAvailableModels] = useState<ModelInfo[]>([])
  const [loadingModels, setLoadingModels] = useState(false)
  const [showScrapingForm, setShowScrapingForm] = useState(false)
  const [scrapingData, setScrapingData] = useState({
    instance_id: '',
    instructions: '',
    dataset_name: '',
    model_name: 'llama3.2',
    description: '',
  })
  const [scrapingLoading, setScrapingLoading] = useState(false)

  const runningInstances = instances.filter(i => i.status === 'running')

  useEffect(() => {
    loadDatasets()
    loadJobs()
  }, [])

  useEffect(() => {
    if (runningInstances.length > 0 && !selectedModelfileInstance) {
      setSelectedModelfileInstance(runningInstances[0])
    }
  }, [instances])

  useEffect(() => {
    if (selectedModelfileInstance && activeSection === 'modelfile') {
      loadAvailableModels()
    }
  }, [selectedModelfileInstance, activeSection])

  const loadAvailableModels = async () => {
    if (!selectedModelfileInstance) return

    try {
      setLoadingModels(true)
      const models = await modelService.list(selectedModelfileInstance.id)
      setAvailableModels(models)
    } catch (error) {
      console.error('Failed to load models:', error)
      setAvailableModels([])
    } finally {
      setLoadingModels(false)
    }
  }

  const getModelDescription = (modelName: string): string => {
    // Fallback to predefined descriptions
    const predefined = AVAILABLE_MODELS.find(m => m.name === modelName)
    if (predefined) return predefined.description
    
    // Try to match base name (e.g., "llama2:7b" -> "llama2")
    const baseName = modelName.split(':')[0]
    const baseModel = AVAILABLE_MODELS.find(m => m.name === baseName)
    if (baseModel) return baseModel.description
    
    return 'Custom model'
  }

  const loadDatasets = async () => {
    try {
      setLoading(true)
      const data = await trainingService.listDatasets()
      setDatasets(data)
    } catch (error) {
      console.error('Failed to load datasets:', error)
    } finally {
      setLoading(false)
    }
  }

  const loadJobs = async () => {
    try {
      const data = await trainingService.listJobs()
      setJobs(data)
    } catch (error) {
      console.error('Failed to load jobs:', error)
    }
  }

  const handleUploadDataset = async (e: React.ChangeEvent<HTMLInputElement>) => {
    const file = e.target.files?.[0]
    if (!file) return

    const name = prompt('Dataset name:', file.name.split('.')[0])
    if (!name) return

    const description = prompt('Description (optional):') || undefined

    try {
      await trainingService.uploadDataset(name, file, description)
      await loadDatasets()
      alert('Dataset uploaded successfully')
    } catch (error: any) {
      alert(error.response?.data?.detail || 'Failed to upload dataset')
    }
  }

  const handleDeleteDataset = async (datasetId: string) => {
    if (!confirm('Are you sure you want to delete this dataset?')) return

    try {
      await trainingService.deleteDataset(datasetId)
      await loadDatasets()
    } catch (error: any) {
      alert(error.response?.data?.detail || 'Failed to delete dataset')
    }
  }

  const handleStartTraining = async () => {
    if (!trainingJobData.name || !trainingJobData.instance_id || !trainingJobData.base_model) {
      alert('Please fill in all required fields')
      return
    }

    try {
      const job = await trainingService.createJob({
        name: trainingJobData.name,
        instance_id: trainingJobData.instance_id,
        base_model: trainingJobData.base_model,
        dataset_id: trainingJobData.dataset_id || undefined,
      })
      
      // If no dataset, suggest using Create Model tab instead
      if (!trainingJobData.dataset_id) {
        alert('Training job created! 💡 Tip: For Modelfile-based models (no dataset), use the "Create Model" tab for instant model creation.')
      } else {
        alert('Training job created! 📝 Note: Full dataset fine-tuning requires external tools (HuggingFace, PyTorch). Your dataset is prepared and ready. For quick customization, use the "Create Model" tab.')
      }
      
      setShowTrainingForm(false)
      setTrainingJobData({ name: '', instance_id: '', base_model: '', dataset_id: '' })
      await loadJobs()
    } catch (error: any) {
      alert(error.response?.data?.detail || 'Failed to create training job')
    }
  }

  const handleCreateModelfile = async () => {
    if (!modelfileData.name || !selectedModelfileInstance || !modelfileData.base_model) {
      alert('Please provide a model name, select an instance, and choose a base model')
      return
    }

    try {
      await trainingService.createFromModelfile(selectedModelfileInstance.id, modelfileData)
      alert('Model created successfully!')
      setModelfileData({ name: '', base_model: '' })
      await loadAvailableModels() // Refresh to show the new model
    } catch (error: any) {
      alert(error.response?.data?.detail || 'Failed to create model')
    }
  }

  const handleCreateDatasetFromScraping = async () => {
    if (!scrapingData.instance_id || !scrapingData.instructions || !scrapingData.dataset_name) {
      alert('Please fill in all required fields: instance, instructions, and dataset name')
      return
    }

    try {
      setScrapingLoading(true)
      const dataset = await trainingService.createDatasetFromScraping({
        instance_id: scrapingData.instance_id,
        instructions: scrapingData.instructions,
        dataset_name: scrapingData.dataset_name,
        model_name: scrapingData.model_name || 'llama3.2',
        description: scrapingData.description || undefined,
      })
      
      alert(`Dataset "${dataset.name}" created successfully! Scraped data is ready for training.`)
      setShowScrapingForm(false)
      setScrapingData({
        instance_id: '',
        instructions: '',
        dataset_name: '',
        model_name: 'llama3.2',
        description: '',
      })
      await loadDatasets()
    } catch (error: any) {
      alert(error.response?.data?.detail || 'Failed to create dataset from scraping')
    } finally {
      setScrapingLoading(false)
    }
  }

  const formatSize = (bytes: number) => {
    const mb = bytes / (1024 * 1024)
    if (mb >= 1) return `${mb.toFixed(2)} MB`
    const kb = bytes / 1024
    return `${kb.toFixed(2)} KB`
  }

  return (
    <div className="training-manager">
      <div className="training-tabs">
        <button
          className={`training-tab ${activeSection === 'datasets' ? 'active' : ''}`}
          onClick={() => setActiveSection('datasets')}
        >
          📁 Datasets
        </button>
        <button
          className={`training-tab ${activeSection === 'jobs' ? 'active' : ''}`}
          onClick={() => setActiveSection('jobs')}
        >
          🎓 Training Jobs
        </button>
        <button
          className={`training-tab ${activeSection === 'modelfile' ? 'active' : ''}`}
          onClick={() => setActiveSection('modelfile')}
        >
          ⚙️ Create Model
        </button>
      </div>

      {activeSection === 'datasets' && (
        <div className="datasets-section">
          <div className="section-header">
            <div>
              <h2>Datasets</h2>
              <p className="section-description">
                Upload training datasets or create them automatically by scraping public web data using natural language instructions. 
                Supported formats: JSONL (one JSON object per line), TXT (plain text), CSV, and JSON. 
                Datasets are stored locally and can be used for training jobs.
              </p>
            </div>
            <div style={{ display: 'flex', gap: '12px' }}>
              <button className="btn-secondary" onClick={() => setShowScrapingForm(true)}>
                🌐 Create from Web Scraping
              </button>
              <label className="btn-primary">
                📤 Upload Dataset
                <input
                  type="file"
                  accept=".jsonl,.txt,.csv,.json"
                  onChange={handleUploadDataset}
                  style={{ display: 'none' }}
                />
              </label>
            </div>
          </div>

          {showScrapingForm && (
            <div className="scraping-form-panel">
              <div className="form-header">
                <h3>Create Dataset from Web Scraping</h3>
                <button className="modal-close" onClick={() => setShowScrapingForm(false)}>×</button>
              </div>
              <div className="scraping-form-content">
                <div className="info-box" style={{ marginBottom: '20px' }}>
                  <strong>🤖 AI-Powered Web Scraping:</strong>
                  <p>
                    Describe what data you want to collect in natural language. The AI will interpret your instructions, 
                    identify relevant websites, extract the data, and create a formatted dataset ready for training.
                  </p>
                  <p style={{ marginTop: '8px', fontSize: '13px' }}>
                    <strong>Example:</strong> "Scrape product reviews from Amazon for laptops, extract the review text, 
                    rating, and product name. Get at least 50 reviews."
                  </p>
                </div>

                <div className="form-group">
                  <label>
                    Instance *
                    <Tooltip content="Select which running Ollama instance to use for interpreting your scraping instructions. The instance must be running.">
                      <span className="info-icon">?</span>
                    </Tooltip>
                  </label>
                  <select
                    value={scrapingData.instance_id}
                    onChange={(e) => setScrapingData({ ...scrapingData, instance_id: e.target.value })}
                  >
                    <option value="">Select instance...</option>
                    {runningInstances.map(instance => (
                      <option key={instance.id} value={instance.id}>
                        {instance.config.name} (:{instance.config.port})
                      </option>
                    ))}
                  </select>
                </div>

                <div className="form-group">
                  <label>
                    Dataset Name *
                    <Tooltip content="A descriptive name for your dataset (e.g., 'amazon-laptop-reviews', 'news-articles-tech').">
                      <span className="info-icon">?</span>
                    </Tooltip>
                  </label>
                  <input
                    type="text"
                    value={scrapingData.dataset_name}
                    onChange={(e) => setScrapingData({ ...scrapingData, dataset_name: e.target.value })}
                    placeholder="my-scraped-dataset"
                  />
                </div>

                <div className="form-group">
                  <label>
                    Scraping Instructions *
                    <Tooltip content="Describe in natural language what data you want to scrape. Be specific about URLs, what to extract, and any filters (e.g., 'Scrape news articles from example.com/news, extract title, content, and date. Only include articles from 2024.')">
                      <span className="info-icon">?</span>
                    </Tooltip>
                  </label>
                  <textarea
                    value={scrapingData.instructions}
                    onChange={(e) => setScrapingData({ ...scrapingData, instructions: e.target.value })}
                    placeholder="Example: Scrape product reviews from https://example.com/products, extract the review text, rating (1-5 stars), and reviewer name. Get at least 100 reviews."
                    rows={6}
                    style={{ width: '100%', padding: '10px', border: '1px solid var(--border)', borderRadius: '6px', fontFamily: 'inherit', fontSize: '14px' }}
                  />
                </div>

                <div className="form-group">
                  <label>
                    Model for Interpretation
                    <Tooltip content="The Ollama model to use for interpreting your natural language instructions. Default is llama3.2.">
                      <span className="info-icon">?</span>
                    </Tooltip>
                  </label>
                  <input
                    type="text"
                    value={scrapingData.model_name}
                    onChange={(e) => setScrapingData({ ...scrapingData, model_name: e.target.value })}
                    placeholder="llama3.2"
                  />
                </div>

                <div className="form-group">
                  <label>
                    Description (Optional)
                    <Tooltip content="Optional description for your dataset to help you remember what it contains.">
                      <span className="info-icon">?</span>
                    </Tooltip>
                  </label>
                  <input
                    type="text"
                    value={scrapingData.description}
                    onChange={(e) => setScrapingData({ ...scrapingData, description: e.target.value })}
                    placeholder="Dataset description..."
                  />
                </div>

                <div className="form-actions">
                  <button className="btn-secondary" onClick={() => setShowScrapingForm(false)}>
                    Cancel
                  </button>
                  <button 
                    className="btn-primary" 
                    onClick={handleCreateDatasetFromScraping}
                    disabled={!scrapingData.instance_id || !scrapingData.instructions || !scrapingData.dataset_name || scrapingLoading}
                  >
                    {scrapingLoading ? 'Scraping...' : 'Start Scraping'}
                  </button>
                </div>
              </div>
            </div>
          )}

          <div className="info-panel">
            <h3>📚 What are Datasets?</h3>
            <p>
              Datasets are collections of training data used to customize AI models. They teach the model 
              new patterns, behaviors, or knowledge through examples. Think of them as textbooks for your AI model.
            </p>
            
            <h4>How to Use Datasets:</h4>
            <ol>
              <li><strong>Upload:</strong> Click "Upload Dataset" and select your training data file</li>
              <li><strong>Format:</strong> Ensure your data is in a supported format (JSONL recommended for best results)</li>
              <li><strong>Create Training Job:</strong> Go to "Training Jobs" tab and click "Start Training Job"</li>
              <li><strong>Select Dataset:</strong> Choose your uploaded dataset when creating the training job</li>
              <li><strong>Train:</strong> The system will prepare your dataset for training (full fine-tuning requires external tools)</li>
              <li><strong>Use:</strong> Once complete, your trained model will be available in the Models tab</li>
            </ol>

            <h4>Dataset Formats:</h4>
            <div className="format-examples">
              <div className="format-example">
                <strong>JSONL (Recommended):</strong> One JSON object per line
                <pre>{`{"prompt": "What is AI?", "response": "AI is artificial intelligence..."}
{"prompt": "Explain machine learning", "response": "Machine learning is..."}`}</pre>
              </div>
              <div className="format-example">
                <strong>TXT:</strong> Plain text, question-answer pairs
                <pre>{`Question: What is AI?
Answer: AI is artificial intelligence...

Question: Explain ML?
Answer: Machine learning is a subset of AI...`}</pre>
              </div>
              <div className="format-example">
                <strong>JSON:</strong> Array of objects
                <pre>{`[
  {"prompt": "What is AI?", "response": "AI is..."},
  {"prompt": "Explain ML", "response": "ML is..."}
]`}</pre>
              </div>
            </div>

            <div className="note-box">
              <strong>💡 Important Note:</strong> Ollama's native Modelfile approach (see "Create Model" tab) allows 
              customization without full dataset training. For true dataset-based fine-tuning, you'll need external 
              tools like HuggingFace Transformers or PyTorch. This dashboard prepares and manages your datasets - 
              you can export them for use with external training tools, or use the Modelfile approach for quick customization.
            </div>
          </div>

          {loading && datasets.length === 0 ? (
            <div className="loading">Loading datasets...</div>
          ) : datasets.length === 0 ? (
            <div className="empty-state">
              <h3>No datasets uploaded</h3>
              <p>Upload your first dataset to get started with training</p>
            </div>
          ) : (
            <>
              <h3 style={{ marginBottom: '16px', fontSize: '18px', fontWeight: 600 }}>Your Datasets</h3>
              <div className="datasets-grid">
                {datasets.map((dataset) => (
                  <div key={dataset.id} className="dataset-card">
                    <h3>{dataset.name}</h3>
                    <p className="dataset-filename">{dataset.filename}</p>
                    {dataset.description && <p className="dataset-description">{dataset.description}</p>}
                    <div className="dataset-info">
                      <span>Size: {formatSize(dataset.size)}</span>
                      <span>Format: {dataset.format}</span>
                    </div>
                    <button
                      className="btn-secondary btn-danger"
                      onClick={() => handleDeleteDataset(dataset.id)}
                    >
                      Delete
                    </button>
                  </div>
                ))}
              </div>
            </>
          )}
        </div>
      )}

      {activeSection === 'jobs' && (
        <div className="jobs-section">
          <div className="section-header">
            <div>
              <h2>Training Jobs</h2>
              <p className="section-description">
                Create and monitor training jobs. Training jobs fine-tune base models with your datasets to create 
                custom models. Start a new job to begin training, or monitor existing jobs.
              </p>
            </div>
            <div style={{ display: 'flex', gap: '12px' }}>
              <button className="btn-primary" onClick={() => setShowTrainingForm(true)}>
                + Start Training Job
              </button>
              <button className="btn-secondary" onClick={loadJobs}>
                ↻ Refresh
              </button>
            </div>
          </div>

          {showTrainingForm && (
            <div className="training-form-panel">
              <div className="form-header">
                <h3>Start New Training Job</h3>
                <button className="modal-close" onClick={() => setShowTrainingForm(false)}>×</button>
              </div>
              <div className="training-form-content">
                <div className="form-group">
                  <label>
                    Job Name *
                    <Tooltip content="A descriptive name for this training job (e.g., 'fine-tune-llama2-custom').">
                      <span className="info-icon">?</span>
                    </Tooltip>
                  </label>
                  <input
                    type="text"
                    value={trainingJobData.name}
                    onChange={(e) => setTrainingJobData({ ...trainingJobData, name: e.target.value })}
                    placeholder="my-training-job"
                  />
                </div>
                <div className="form-group">
                  <label>
                    Instance *
                    <Tooltip content="Select which running Ollama instance to use for training. The instance must be running.">
                      <span className="info-icon">?</span>
                    </Tooltip>
                  </label>
                  <select
                    value={trainingJobData.instance_id}
                    onChange={(e) => setTrainingJobData({ ...trainingJobData, instance_id: e.target.value })}
                  >
                    <option value="">Select instance...</option>
                    {runningInstances.map(instance => (
                      <option key={instance.id} value={instance.id}>
                        {instance.config.name} (:{instance.config.port})
                      </option>
                    ))}
                  </select>
                </div>
                <div className="form-group">
                  <label>
                    Base Model *
                    <Tooltip content="The base model to fine-tune (e.g., 'llama2', 'mistral'). This model must be available in the selected instance. Pull it from the Models tab first.">
                      <span className="info-icon">?</span>
                    </Tooltip>
                  </label>
                  <input
                    type="text"
                    value={trainingJobData.base_model}
                    onChange={(e) => setTrainingJobData({ ...trainingJobData, base_model: e.target.value })}
                    placeholder="llama2"
                  />
                </div>
                <div className="form-group">
                  <label>
                    Dataset
                    <Tooltip content="Optional: Select a dataset to use for training. Upload datasets in the Datasets tab first. If not provided, you can create a model using Modelfile only.">
                      <span className="info-icon">?</span>
                    </Tooltip>
                  </label>
                  <select
                    value={trainingJobData.dataset_id}
                    onChange={(e) => setTrainingJobData({ ...trainingJobData, dataset_id: e.target.value })}
                  >
                    <option value="">No dataset (Modelfile only)</option>
                    {datasets.map(dataset => (
                      <option key={dataset.id} value={dataset.id}>
                        {dataset.name} ({dataset.format})
                      </option>
                    ))}
                  </select>
                </div>
                <div className="info-box">
                  <strong>📝 How Training Works:</strong>
                  <ul>
                    <li><strong>Modelfile Approach (Recommended):</strong> Creates a custom model instantly with your system prompt and parameters. No dataset needed - perfect for customizing behavior, tone, and responses. Use the "Create Model" tab for this.</li>
                    <li><strong>Dataset-Based Training:</strong> For true fine-tuning with datasets, you'll need external tools (HuggingFace, PyTorch, etc.). This dashboard prepares and manages your datasets - they're ready to export for external training.</li>
                    <li><strong>Quick Start:</strong> For most use cases, use "Create Model" tab to customize models with Modelfile. It's fast, requires no training, and works immediately.</li>
                  </ul>
                  <div style={{ marginTop: '12px', padding: '12px', background: '#dbeafe', borderRadius: '4px', fontSize: '12px' }}>
                    <strong>💡 Tip:</strong> Start with the "Create Model" tab to customize models quickly. Use datasets when you need to teach the model specific knowledge or patterns that require fine-tuning.
                  </div>
                </div>
                <div className="form-actions">
                  <button className="btn-secondary" onClick={() => setShowTrainingForm(false)}>
                    Cancel
                  </button>
                  <button 
                    className="btn-primary" 
                    onClick={handleStartTraining}
                    disabled={!trainingJobData.name || !trainingJobData.instance_id || !trainingJobData.base_model}
                  >
                    Start Training
                  </button>
                </div>
              </div>
            </div>
          )}

          {jobs.length === 0 ? (
            <div className="empty-state">
              <h3>No training jobs yet</h3>
              <p>Click "Start Training Job" to create your first training job</p>
            </div>
          ) : (
            <div className="jobs-list">
              {jobs.map((job) => (
                <div key={job.id} className="job-card">
                  <div className="job-header">
                    <h3>{job.name}</h3>
                    <span className={`status-badge status-${job.status}`}>
                      {job.status}
                    </span>
                  </div>
                  <div className="job-info">
                    <p><strong>Base Model:</strong> {job.base_model}</p>
                    {job.dataset_id && (
                      <p><strong>Dataset:</strong> {datasets.find(d => d.id === job.dataset_id)?.name || job.dataset_id}</p>
                    )}
                    {job.progress > 0 && (
                      <div className="progress-container">
                        <div className="progress-label">Progress: {job.progress.toFixed(1)}%</div>
                        <div className="progress-bar">
                          <div
                            className="progress-fill"
                            style={{ width: `${job.progress}%` }}
                          />
                        </div>
                      </div>
                    )}
                    {job.output_model && (
                      <p className="success-message"><strong>Output Model:</strong> {job.output_model}</p>
                    )}
                    {job.error_message && (
                      <p className="error-message"><strong>Error:</strong> {job.error_message}</p>
                    )}
                    <div className="job-meta">
                      <span>Created: {new Date(job.created_at).toLocaleString()}</span>
                    </div>
                  </div>
                </div>
              ))}
            </div>
          )}
        </div>
      )}

      {activeSection === 'modelfile' && (
        <div className="modelfile-section">
          <div className="section-header">
            <div>
              <h2>Create Custom Model</h2>
              <p className="section-description">
                Create a custom Ollama model instantly using Modelfile. This is the fastest way to customize models - 
                no training required! Configure system prompts, parameters, and behavior to create models tailored to your needs.
              </p>
            </div>
          </div>
          
          <div className="info-panel" style={{ marginBottom: '24px' }}>
            <h3>⚡ Quick Customization (No Training Required)</h3>
            <p>
              The Modelfile approach lets you create custom models <strong>instantly</strong> without any training. 
              Perfect for:
            </p>
            <ul>
              <li>Customizing model behavior and personality</li>
              <li>Setting default system prompts</li>
              <li>Adjusting temperature, top_p, and other parameters</li>
              <li>Creating specialized assistants (coding, writing, analysis, etc.)</li>
            </ul>
            <p style={{ marginTop: '12px' }}>
              <strong>How it works:</strong> You select a base model (like llama2), customize its behavior with a system prompt 
              and parameters, and create a new model name. The new model inherits the base model's capabilities but with your 
              customizations. It's ready to use immediately - no waiting for training!
            </p>
          </div>
          
          {runningInstances.length === 0 ? (
            <div className="empty-state">Start an instance to create models</div>
          ) : (
            <div className="modelfile-form">
              <div className="form-group">
                <label>
                  Instance *
                  <Tooltip content="Select which running Ollama instance to create the model in. Models must be available in the selected instance.">
                    <span className="info-icon">?</span>
                  </Tooltip>
                </label>
                <select
                  value={selectedModelfileInstance?.id || ''}
                  onChange={(e) => {
                    const instance = runningInstances.find(i => i.id === e.target.value)
                    setSelectedModelfileInstance(instance || null)
                    setModelfileData({ ...modelfileData, base_model: '' })
                  }}
                >
                  {runningInstances.map(instance => (
                    <option key={instance.id} value={instance.id}>
                      {instance.config.name} (:{instance.config.port})
                    </option>
                  ))}
                </select>
              </div>
              <div className="form-group">
                <label>
                  Model Name *
                  <Tooltip content="A unique name for your custom model. This will be the name you use to run the model (e.g., 'ollama run my-custom-model').">
                    <span className="info-icon">?</span>
                  </Tooltip>
                </label>
                <input
                  type="text"
                  value={modelfileData.name}
                  onChange={(e) => setModelfileData({ ...modelfileData, name: e.target.value })}
                  placeholder="my-custom-model"
                />
              </div>
              <div className="form-group">
                <label>
                  Base Model *
                  <Tooltip content="Select a base model from the available models in your instance. The custom model will inherit capabilities from the base model. Pull models from the Models tab if needed.">
                    <span className="info-icon">?</span>
                  </Tooltip>
                </label>
                {loadingModels ? (
                  <div style={{ padding: '8px', color: 'var(--text-light)', fontSize: '14px' }}>
                    Loading available models...
                  </div>
                ) : availableModels.length === 0 ? (
                  <div style={{ padding: '8px', background: '#fef3c7', borderRadius: '4px', fontSize: '13px', color: '#92400e' }}>
                    No models found. Pull models from the Models tab first.
                  </div>
                ) : (
                  <select
                    value={modelfileData.base_model || ''}
                    onChange={(e) => setModelfileData({ ...modelfileData, base_model: e.target.value })}
                    className="model-select"
                  >
                    <option value="">Select a base model...</option>
                    {availableModels.map((model) => {
                      const description = getModelDescription(model.name)
                      return (
                        <option key={model.name} value={model.name}>
                          {model.name} - {description}
                        </option>
                      )
                    })}
                  </select>
                )}
                {modelfileData.base_model && (
                  <div className="model-description" style={{ marginTop: '8px', fontSize: '13px', color: 'var(--text-light)' }}>
                    {getModelDescription(modelfileData.base_model)}
                  </div>
                )}
              </div>
              <div className="form-group">
                <label>
                  System Prompt
                  <Tooltip content="The system message that defines the model's behavior and personality. This is sent before each conversation to set context. Use this to customize how the model responds (e.g., 'You are a helpful coding assistant' or 'You are a creative storyteller').">
                    <span className="info-icon">?</span>
                  </Tooltip>
                </label>
                <textarea
                  value={modelfileData.system_prompt || ''}
                  onChange={(e) => setModelfileData({ ...modelfileData, system_prompt: e.target.value })}
                  placeholder="You are a helpful assistant..."
                  rows={4}
                />
              </div>
              <div className="form-row">
                <div className="form-group">
                  <label>
                    Temperature
                    <Tooltip content="Controls randomness in responses (0.0-2.0). Lower values (0.1-0.5) make output more deterministic and focused. Higher values (0.7-1.5) make output more creative and varied. Default is usually around 0.7-0.9.">
                      <span className="info-icon">?</span>
                    </Tooltip>
                  </label>
                  <input
                    type="number"
                    step="0.1"
                    min="0"
                    max="2"
                    value={modelfileData.temperature || ''}
                    onChange={(e) => setModelfileData({ ...modelfileData, temperature: parseFloat(e.target.value) || undefined })}
                    placeholder="0.7"
                  />
                </div>
                <div className="form-group">
                  <label>
                    Top P
                    <Tooltip content="Nucleus sampling parameter (0.0-1.0). Controls diversity by considering only tokens with cumulative probability up to this value. Lower values (0.1-0.5) = more focused, higher values (0.8-0.95) = more diverse. Typically used with temperature.">
                      <span className="info-icon">?</span>
                    </Tooltip>
                  </label>
                  <input
                    type="number"
                    step="0.1"
                    min="0"
                    max="1"
                    value={modelfileData.top_p || ''}
                    onChange={(e) => setModelfileData({ ...modelfileData, top_p: parseFloat(e.target.value) || undefined })}
                    placeholder="0.9"
                  />
                </div>
              </div>
              <div className="form-row">
                <div className="form-group">
                  <label>
                    Top K
                    <Tooltip content="Limits sampling to the top K most likely tokens. Lower values (10-40) = more focused, higher values (50-100) = more diverse. Set to 0 to disable. Often used with temperature and top_p.">
                      <span className="info-icon">?</span>
                    </Tooltip>
                  </label>
                  <input
                    type="number"
                    min="0"
                    value={modelfileData.top_k || ''}
                    onChange={(e) => setModelfileData({ ...modelfileData, top_k: parseInt(e.target.value) || undefined })}
                    placeholder="40"
                  />
                </div>
                <div className="form-group">
                  <label>
                    Context Window
                    <Tooltip content="Maximum number of tokens the model can consider in context (e.g., 2048, 4096). Larger values allow longer conversations but use more memory. Most models have a default context size.">
                      <span className="info-icon">?</span>
                    </Tooltip>
                  </label>
                  <input
                    type="number"
                    min="512"
                    step="512"
                    value={modelfileData.num_ctx || ''}
                    onChange={(e) => setModelfileData({ ...modelfileData, num_ctx: parseInt(e.target.value) || undefined })}
                    placeholder="2048"
                  />
                </div>
              </div>
              <button className="btn-primary" onClick={handleCreateModelfile}>
                Create Model
              </button>
            </div>
          )}
        </div>
      )}
    </div>
  )
}
