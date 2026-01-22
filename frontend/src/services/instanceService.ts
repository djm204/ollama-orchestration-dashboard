import axios from 'axios'
import { Instance, InstanceCreate, InstanceUpdate } from '../types'

const API_BASE = '/api/instances'

class InstanceService {
  async getAll(): Promise<Instance[]> {
    const response = await axios.get<Instance[]>(API_BASE)
    return response.data
  }

  async get(id: string): Promise<Instance> {
    const response = await axios.get<Instance>(`${API_BASE}/${id}`)
    return response.data
  }

  async create(data: InstanceCreate): Promise<Instance> {
    const response = await axios.post<Instance>(API_BASE, data)
    return response.data
  }

  async update(id: string, data: InstanceUpdate): Promise<Instance> {
    const response = await axios.put<Instance>(`${API_BASE}/${id}`, data)
    return response.data
  }

  async start(id: string): Promise<Instance> {
    const response = await axios.post<Instance>(`${API_BASE}/${id}/start`)
    return response.data
  }

  async stop(id: string): Promise<Instance> {
    const response = await axios.post<Instance>(`${API_BASE}/${id}/stop`)
    return response.data
  }

  async delete(id: string): Promise<void> {
    await axios.delete(`${API_BASE}/${id}`)
  }

  async getLogs(id: string, tail: number = 100): Promise<string> {
    const response = await axios.get<{ logs: string }>(`${API_BASE}/${id}/logs`, {
      params: { tail }
    })
    return response.data.logs
  }
}

export const instanceService = new InstanceService()
