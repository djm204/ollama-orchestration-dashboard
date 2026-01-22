/**
 * Available Ollama models with brief descriptions
 */
export interface ModelInfo {
  name: string
  description: string
}

export const AVAILABLE_MODELS: ModelInfo[] = [
  { name: 'llama2', description: 'General purpose, balanced performance' },
  { name: 'llama2:13b', description: 'Larger model, better reasoning' },
  { name: 'llama2:70b', description: 'Best quality, requires more resources' },
  { name: 'llama3', description: 'Latest generation, improved capabilities' },
  { name: 'llama3:8b', description: 'Fast, efficient, good balance' },
  { name: 'llama3:70b', description: 'Top performance, high resource needs' },
  { name: 'mistral', description: 'Fast, efficient, multilingual support' },
  { name: 'mistral:7b', description: 'Compact, quick responses' },
  { name: 'mixtral', description: 'Mixture of experts, versatile' },
  { name: 'mixtral:8x7b', description: 'High quality, complex tasks' },
  { name: 'codellama', description: 'Code generation and understanding' },
  { name: 'codellama:13b', description: 'Better code reasoning' },
  { name: 'codellama:34b', description: 'Best code generation quality' },
  { name: 'phi', description: 'Small, fast, efficient' },
  { name: 'phi:2.7b', description: 'Compact model, good performance' },
  { name: 'neural-chat', description: 'Conversational AI, chat focused' },
  { name: 'starling-lm', description: 'Helpful assistant, instruction following' },
  { name: 'orca-mini', description: 'Lightweight, educational use' },
  { name: 'vicuna', description: 'Conversational, fine-tuned llama' },
  { name: 'wizardcoder', description: 'Code generation specialist' },
  { name: 'wizard-vicuna', description: 'Conversational, code capable' },
  { name: 'nous-hermes', description: 'Reasoning, instruction following' },
  { name: 'deepseek-coder', description: 'Advanced code generation' },
  { name: 'gemma', description: 'Google model, efficient' },
  { name: 'gemma:2b', description: 'Ultra compact, fast' },
  { name: 'gemma:7b', description: 'Better quality, balanced' },
]
