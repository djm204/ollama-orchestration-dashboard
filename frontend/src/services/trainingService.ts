import axios from 'axios'
import { TrainingJob, TrainingJobCreate, Dataset, ModelfileCreate, ScrapingRequest } from '../types/training'

const API_BASE = '/api/training'

class TrainingService {
  // Training Jobs
  async listJobs(): Promise<TrainingJob[]> {
    const response = await axios.get<TrainingJob[]>(`${API_BASE}/jobs`)
    return response.data
  }

  async getJob(jobId: string): Promise<TrainingJob> {
    const response = await axios.get<TrainingJob>(`${API_BASE}/jobs/${jobId}`)
    return response.data
  }

  async createJob(data: TrainingJobCreate): Promise<TrainingJob> {
    const response = await axios.post<TrainingJob>(`${API_BASE}/jobs`, data)
    return response.data
  }

  async deleteJob(jobId: string): Promise<void> {
    await axios.delete(`${API_BASE}/jobs/${jobId}`)
  }

  // Datasets
  async listDatasets(): Promise<Dataset[]> {
    const response = await axios.get<Dataset[]>(`${API_BASE}/datasets`)
    return response.data
  }

  async getDataset(datasetId: string): Promise<Dataset> {
    const response = await axios.get<Dataset>(`${API_BASE}/datasets/${datasetId}`)
    return response.data
  }

  async uploadDataset(name: string, file: File, description?: string): Promise<Dataset> {
    const formData = new FormData()
    formData.append('file', file)
    formData.append('name', name)
    if (description) {
      formData.append('description', description)
    }

    const response = await axios.post<Dataset>(`${API_BASE}/datasets`, formData, {
      headers: {
        'Content-Type': 'multipart/form-data',
      },
    })
    return response.data
  }

  async deleteDataset(datasetId: string): Promise<void> {
    await axios.delete(`${API_BASE}/datasets/${datasetId}`)
  }

  // Modelfile
  async createFromModelfile(instanceId: string, data: ModelfileCreate): Promise<any> {
    const response = await axios.post(`${API_BASE}/modelfile/create`, data, {
      params: { instance_id: instanceId }
    })
    return response.data
  }

  // Web Scraping
  async createDatasetFromScraping(data: ScrapingRequest): Promise<Dataset> {
    const response = await axios.post<Dataset>(`${API_BASE}/datasets/scrape`, data)
    return response.data
  }
}

export const trainingService = new TrainingService()
