# Ollama Orchestrator Dashboard

A lightweight, elegant dashboard for managing Ollama instances with abstracted configuration management. Built with clean architecture principles, following DRY methodology, and designed for maintainability.

## Features

- **Instance Management**: Create, start, stop, and delete Ollama instances
- **Configuration Abstraction**: Manage all instance settings through an intuitive dashboard
- **Service Orchestration**: Automated Docker container lifecycle management
- **Real-time Status**: Auto-refreshing instance status and health monitoring
- **Clean Architecture**: Separation of concerns with service layer pattern
- **Type Safety**: Full TypeScript frontend and Pydantic backend validation

## Architecture

```
├── backend/              # FastAPI backend services
│   ├── api/              # REST API routes
│   │   ├── instances.py  # Instance management endpoints
│   │   └── health.py     # Health check endpoints
│   ├── services/         # Business logic layer
│   │   ├── config_service.py        # Configuration management
│   │   └── orchestration_service.py # Docker container orchestration
│   ├── models/           # Data models
│   │   └── instance.py   # Instance and config models
│   └── main.py           # FastAPI application entry point
├── frontend/             # React + TypeScript dashboard
│   ├── src/
│   │   ├── components/   # UI components
│   │   │   ├── Header.tsx
│   │   │   ├── InstanceList.tsx
│   │   │   ├── InstanceCard.tsx
│   │   │   └── InstanceForm.tsx
│   │   ├── services/     # API client services
│   │   │   └── instanceService.ts
│   │   ├── types.ts      # TypeScript type definitions
│   │   └── App.tsx       # Main application component
│   └── package.json
└── README.md
```

## Quick Start

### Prerequisites

- **Python 3.10+**: For backend API
- **Node.js 18+**: For frontend dashboard
- **Docker**: For running Ollama containers
- **Docker SDK Access**: Backend needs Docker daemon access

### Installation

1. **Backend Setup**:
```bash
cd backend
python3 -m venv venv
source venv/bin/activate  # On Windows: venv\Scripts\activate
pip install -r requirements.txt
```

2. **Frontend Setup**:
```bash
cd frontend
npm install
```

### Running

**Quick Start** (Recommended):
```bash
./start.sh
```

This will start both backend and frontend services. Press `Ctrl+C` to stop.

**Manual Start** (Alternative):

1. **Start Backend** (Terminal 1):
```bash
cd backend
source venv/bin/activate
uvicorn main:app --reload --port 8000
```

2. **Start Frontend** (Terminal 2):
```bash
cd frontend
npm run dev
```

3. **Access Dashboard**: Open `http://localhost:5173` in your browser

## Usage

1. **Create Instance**: Click "New Instance" and configure:
   - Name (unique identifier)
   - Model (e.g., `llama2`, `mistral`, `codellama`)
   - Port (default: 11434)
   - GPU support (if available)
   - Memory limit (optional)

2. **Manage Instances**: 
   - **Start**: Launch the container
   - **Stop**: Halt the container
   - **Edit**: Modify configuration (when stopped)
   - **Delete**: Remove instance and container

3. **Monitor**: Status updates automatically every 5 seconds

## API Documentation

Once the backend is running, visit:
- **Swagger UI**: `http://localhost:8000/docs`
- **ReDoc**: `http://localhost:8000/redoc`

## Design Principles

- **DRY**: Reusable services, shared types, component composition
- **Separation of Concerns**: Clear layers (API → Services → Models)
- **Maintainability**: Type safety, clear structure, comprehensive documentation
- **Simplicity**: Minimal dependencies, straightforward solutions
- **Human-Readable**: Clear naming, simple logic, well-organized code

## Configuration

Instance configurations are stored in `~/.ollama-orchestrator/instances.json`

## Documentation

- **[SETUP.md](SETUP.md)**: Detailed setup and troubleshooting guide
- **[ARCHITECTURE.md](ARCHITECTURE.md)**: System architecture and design decisions

## Technology Stack

- **Backend**: FastAPI, Pydantic, Docker SDK
- **Frontend**: React, TypeScript, Vite, Axios
- **Orchestration**: Docker containers
- **Storage**: JSON file-based (easily upgradeable to database)

## License

MIT
