export type TrainingJobStatus = 'pending' | 'running' | 'completed' | 'failed' | 'cancelled'

export interface ModelInfo {
  name: string
  size: number
  modified_at: string
  digest: string
  is_custom?: boolean
}

export interface TrainingJob {
  id: string
  name: string
  instance_id: string
  base_model: string
  dataset_id?: string
  modelfile_content?: string
  status: TrainingJobStatus
  progress: number
  created_at: string
  updated_at: string
  error_message?: string
  output_model?: string
}

export interface Dataset {
  id: string
  name: string
  filename: string
  size: number
  format: string
  created_at: string
  description?: string
}

export interface ModelfileCreate {
  name: string
  base_model?: string
  system_prompt?: string
  temperature?: number
  top_p?: number
  top_k?: number
  num_ctx?: number
  custom_parameters?: Record<string, any>
}

export interface TrainingJobCreate {
  name: string
  instance_id: string
  base_model: string
  dataset_id?: string
  modelfile_content?: string
}

export interface ScrapingRequest {
  instance_id: string
  instructions: string
  dataset_name: string
  model_name?: string
  description?: string
}
