# Setup Guide

## Prerequisites

- **Python 3.10+**: Required for the backend API
- **Node.js 18+**: Required for the frontend dashboard
- **Docker**: Required for running Ollama containers
- **Docker SDK Access**: The backend needs access to Docker daemon

## Installation

### 1. Backend Setup

```bash
cd backend
python3 -m venv venv
source venv/bin/activate  # On Windows: venv\Scripts\activate
pip install -r requirements.txt
```

### 2. Frontend Setup

```bash
cd frontend
npm install
```

## Running the Application

### Quick Start (Recommended)

Simply run the start script from the project root:

```bash
./start.sh
```

This will:
- Start the backend API server on port 8000
- Start the frontend development server on port 5173
- Display all service URLs and log locations
- Handle cleanup when you press `Ctrl+C`

### Manual Start (Alternative)

#### Start Backend

```bash
cd backend
source venv/bin/activate  # On Windows: venv\Scripts\activate
uvicorn main:app --reload --port 8000
```

The API will be available at `http://localhost:8000`
API documentation: `http://localhost:8000/docs`

#### Start Frontend

```bash
cd frontend
npm run dev
```

The dashboard will be available at `http://localhost:5173`

## Docker Requirements

The orchestrator requires Docker to be running and accessible. Ensure:

1. Docker daemon is running
2. Your user has permissions to access Docker (or run with appropriate permissions)
3. The `ollama/ollama:latest` image is available (will be pulled automatically on first use)

## Configuration

Instance configurations are stored in `~/.ollama-orchestrator/instances.json`

## Usage

1. Open the dashboard at `http://localhost:5173`
2. Click "New Instance" to create an Ollama instance
3. Configure:
   - **Name**: Unique instance identifier
   - **Model**: Ollama model to use (e.g., `llama2`, `mistral`, `codellama`)
   - **Port**: Port for the Ollama API (default: 11434)
   - **GPU**: Enable GPU support if available
   - **Memory Limit**: Optional memory constraint (e.g., `4g`, `8g`)
4. Click "Create" to create the instance
5. Click "Start" to launch the container
6. Monitor status in real-time

## Troubleshooting

### Docker Connection Issues

If you see "Failed to connect to Docker":
- Ensure Docker is running: `docker ps`
- Check Docker permissions
- On Linux, you may need to add your user to the `docker` group

### Port Conflicts

If a port is already in use:
- Choose a different port when creating the instance
- Stop any conflicting services

### Container Issues

- Check Docker logs: `docker logs <container-name>`
- Verify the Ollama image: `docker images | grep ollama`
- Ensure sufficient resources (memory, disk space)
