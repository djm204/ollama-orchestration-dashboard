export type InstanceStatus = 'running' | 'stopped' | 'starting' | 'stopping' | 'error'

export interface InstanceConfig {
  name: string
  model: string
  port: number
  gpu: boolean
  memory_limit?: string
  environment: Record<string, string>
  volumes: Record<string, string>
  custom_storage_path?: string
}

export interface Instance {
  id: string
  config: InstanceConfig
  status: InstanceStatus
  container_id?: string
  created_at: string
  updated_at: string
}

export interface InstanceCreate {
  config: InstanceConfig
}

export interface InstanceUpdate {
  config?: InstanceConfig
}
