# Architecture Overview

## System Design

The Ollama Orchestrator follows a clean, layered architecture with clear separation of concerns:

```
┌─────────────────────────────────────────┐
│         Frontend Dashboard              │
│         (React + TypeScript)            │
└──────────────┬──────────────────────────┘
               │ HTTP/REST
┌──────────────▼──────────────────────────┐
│         Backend API                      │
│         (FastAPI)                        │
│  ┌──────────────────────────────────┐   │
│  │  API Layer (Routes/Endpoints)     │   │
│  └──────────┬───────────────────────┘   │
│             │                            │
│  ┌──────────▼───────────────────────┐   │
│  │  Service Layer                   │   │
│  │  - ConfigService                 │   │
│  │  - OrchestrationService          │   │
│  └──────────┬───────────────────────┘   │
│             │                            │
│  ┌──────────▼───────────────────────┐   │
│  │  Models Layer                    │   │
│  │  - Instance                      │   │
│  │  - InstanceConfig                │   │
│  └──────────────────────────────────┘   │
└──────────────┬──────────────────────────┘
               │
┌──────────────▼──────────────────────────┐
│         Docker Engine                    │
│         (Container Management)           │
└─────────────────────────────────────────┘
```

## Components

### Frontend (`frontend/`)

- **React + TypeScript**: Modern, type-safe UI
- **Vite**: Fast build tool and dev server
- **Components**: Modular, reusable UI components
- **Services**: API client abstraction

**Key Files:**
- `src/App.tsx`: Main application component
- `src/components/`: UI components (Header, InstanceList, InstanceCard, InstanceForm)
- `src/services/instanceService.ts`: API client
- `src/types.ts`: TypeScript type definitions

### Backend (`backend/`)

#### API Layer (`api/`)

- **RESTful endpoints**: Standard HTTP methods
- **Request/Response models**: Pydantic validation
- **Error handling**: Consistent error responses

**Endpoints:**
- `GET /api/instances`: List all instances
- `GET /api/instances/{id}`: Get instance details
- `POST /api/instances`: Create new instance
- `PUT /api/instances/{id}`: Update instance
- `POST /api/instances/{id}/start`: Start instance
- `POST /api/instances/{id}/stop`: Stop instance
- `DELETE /api/instances/{id}`: Delete instance
- `GET /api/health`: Health check

#### Service Layer (`services/`)

**ConfigService**: Manages instance configurations
- Persistence: JSON file storage (`~/.ollama-orchestrator/instances.json`)
- CRUD operations: Create, read, update, delete
- Validation: Name uniqueness, data integrity

**OrchestrationService**: Handles Docker container lifecycle
- Container creation: Builds Docker config from instance settings
- Lifecycle management: Start, stop, delete containers
- Status synchronization: Syncs instance status with container state
- Error handling: Graceful failure handling

#### Models Layer (`models/`)

- **Instance**: Full instance model with status
- **InstanceConfig**: Configuration model
- **InstanceStatus**: Status enumeration
- **Request/Response models**: API input/output types

## Design Principles

### DRY (Don't Repeat Yourself)

- **Shared types**: TypeScript types mirror Pydantic models
- **Reusable services**: Single source of truth for business logic
- **Component composition**: Reusable React components
- **Centralized configuration**: Single config service

### Separation of Concerns

- **API routes**: Handle HTTP only, delegate to services
- **Services**: Business logic, no HTTP concerns
- **Models**: Data structures, validation rules
- **Frontend**: Presentation, user interaction

### Maintainability

- **Clear structure**: Logical file organization
- **Type safety**: TypeScript + Pydantic validation
- **Error handling**: Consistent error patterns
- **Documentation**: Inline comments and docstrings

### Simplicity

- **Minimal dependencies**: Only essential packages
- **No over-engineering**: Straightforward solutions
- **Lightweight**: Fast startup, low overhead
- **Human-readable**: Clear naming, simple logic

## Data Flow

### Creating an Instance

1. User fills form in dashboard
2. Frontend sends `POST /api/instances` with config
3. API validates request (Pydantic)
4. ConfigService creates instance record
5. Instance stored in JSON file
6. Response returned to frontend
7. Instance appears in list (status: stopped)

### Starting an Instance

1. User clicks "Start" on instance card
2. Frontend sends `POST /api/instances/{id}/start`
3. API retrieves instance from ConfigService
4. OrchestrationService creates/starts Docker container
5. Instance status updated to "running"
6. ConfigService persists updated status
7. Frontend refreshes to show running status

### Status Synchronization

- Frontend polls every 5 seconds
- On each poll, backend syncs status with Docker
- Ensures UI reflects actual container state
- Handles cases where containers are stopped externally

## Configuration Storage

- **Location**: `~/.ollama-orchestrator/instances.json`
- **Format**: JSON with human-readable structure
- **Backup**: Simple file-based, easy to backup/restore
- **Migration**: Can be upgraded to database later if needed

## Error Handling

- **API errors**: HTTP status codes + error messages
- **Service errors**: Exceptions caught and converted to HTTP errors
- **Frontend errors**: User-friendly error messages
- **Docker errors**: Graceful degradation, error status

## Security Considerations

- **Input validation**: Pydantic models validate all inputs
- **Name uniqueness**: Enforced at service layer
- **Port conflicts**: Handled by Docker
- **Resource limits**: Configurable memory limits
- **CORS**: Configured for development (should be restricted in production)

## Future Enhancements

Potential improvements while maintaining simplicity:

- Database backend (PostgreSQL/SQLite) for config storage
- Authentication/authorization
- Instance metrics and monitoring
- Log aggregation
- Multi-host orchestration
- Instance templates/presets
- Bulk operations
