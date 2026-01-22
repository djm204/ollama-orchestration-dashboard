import axios from 'axios'

const API_BASE = '/api/metrics'

export interface InstanceMetrics {
  instance_id: string
  instance_name: string
  timestamp: string
  status: string
  container?: {
    cpu_percent: number
    memory_usage_bytes: number
    memory_limit_bytes: number
    memory_percent: number
    network_rx_bytes: number
    network_tx_bytes: number
    disk_read_bytes: number
    disk_write_bytes: number
    pids: number
  }
  ollama?: {
    version?: string
    modelfile_version?: string
  }
  models?: Array<{
    name: string
    size_bytes: number
    modified_at: string
  }>
  error?: string
}

export interface SystemResources {
  timestamp: string
  is_wsl2?: boolean
  cpu: {
    percent: number
    count: number
    frequency_mhz?: number
    available_percent: number
  }
  memory: {
    total_bytes: number
    available_bytes: number
    used_bytes: number
    percent: number
    available_percent: number
    wsl2_limit_bytes?: number
  }
  swap: {
    total_bytes: number
    used_bytes: number
    percent: number
    available_bytes: number
  }
  disk: {
    total_bytes: number
    used_bytes: number
    free_bytes: number
    percent: number
    available_percent: number
    mountpoint?: string
  }
  all_disks?: Array<{
    device: string
    mountpoint: string
    fstype: string
    total_bytes: number
    used_bytes: number
    free_bytes: number
    percent: number
  }>
  network: {
    bytes_sent: number
    bytes_recv: number
    packets_sent: number
    packets_recv: number
  }
  gpu: {
    available: boolean
    count: number
    gpus?: Array<{
      name: string
      memory_total_mb: number
      memory_used_mb: number
      memory_free_mb: number
      utilization_percent: number
      temperature_c: number
    }>
  }
}

class MetricsService {
  async getInstanceMetrics(instanceId: string): Promise<InstanceMetrics> {
    const response = await axios.get<InstanceMetrics>(`${API_BASE}/instance/${instanceId}`)
    return response.data
  }

  async getAllInstancesMetrics(): Promise<InstanceMetrics[]> {
    const response = await axios.get<InstanceMetrics[]>(`${API_BASE}/instances`)
    return response.data
  }

  async getSystemResources(): Promise<SystemResources> {
    const response = await axios.get<SystemResources>(`${API_BASE}/system`)
    return response.data
  }
}

export const metricsService = new MetricsService()
