import axios from 'axios'
import { ModelInfo } from '../types/training'

const API_BASE = '/api/instances'

export interface PullProgress {
  status?: string
  digest?: string
  total?: number
  completed?: number
  error?: string
}

class ModelService {
  async list(instanceId: string): Promise<ModelInfo[]> {
    const response = await axios.get<ModelInfo[]>(`/api/models`, {
      params: { instance_id: instanceId }
    })
    return response.data
  }

  async pull(instanceId: string, modelName: string, onProgress?: (progress: PullProgress) => void): Promise<any> {
    const url = `/api/models/pull?instance_id=${instanceId}&model_name=${modelName}`
    
    return new Promise((resolve, reject) => {
      const eventSource = new EventSource(url)
      
      eventSource.onmessage = (event) => {
        try {
          const data = JSON.parse(event.data)
          
          if (data.error) {
            eventSource.close()
            reject(new Error(data.error))
            return
          }
          
          if (onProgress) {
            onProgress(data)
          }
          
          // Check if pull is complete
          if (data.status === 'success' || (data.completed && data.total && data.completed >= data.total)) {
            eventSource.close()
            resolve(data)
          }
        } catch (error) {
          console.error('Failed to parse progress:', error)
        }
      }
      
      eventSource.onerror = (error) => {
        eventSource.close()
        reject(new Error('Failed to pull model'))
      }
      
      // Set a timeout for very long downloads (30 minutes)
      setTimeout(() => {
        eventSource.close()
        reject(new Error('Pull operation timed out'))
      }, 30 * 60 * 1000)
    })
  }

  async delete(instanceId: string, modelName: string): Promise<void> {
    await axios.delete(`/api/models/${modelName}`, {
      params: { instance_id: instanceId }
    })
  }

  async show(instanceId: string, modelName: string): Promise<any> {
    const response = await axios.get(`/api/models/${modelName}/show`, {
      params: { instance_id: instanceId }
    })
    return response.data
  }
}

export const modelService = new ModelService()
