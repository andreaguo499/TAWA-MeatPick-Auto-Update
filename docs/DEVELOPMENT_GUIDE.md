# 🛠️ TAWA Development Guide

Comprehensive guide for developers working on the TAWA system.

## 📋 Table of Contents

- [Development Setup](#development-setup)
- [Project Architecture](#project-architecture)
- [Development Workflow](#development-workflow)
- [Code Standards](#code-standards)
- [Testing](#testing)
- [Debugging](#debugging)
- [Contributing](#contributing)

## 🚀 Development Setup

### Prerequisites

**Required Software:**
- Python 3.8+ with pip
- Node.js 16+ with npm
- MongoDB (local or cloud)
- Git
- Code editor (VS Code recommended)

**Recommended Tools:**
- MongoDB Compass (GUI for MongoDB)
- Postman (API testing)
- Docker (optional, for containerized development)

### Initial Setup

```bash
# Clone repository
git clone <repo-url>
cd TAWA-main

# Run setup script
./setup.sh  # Linux/macOS
# OR
setup.bat   # Windows

# Activate virtual environment
source .venv/bin/activate  # Linux/macOS
# OR
.venv\Scripts\activate     # Windows

# Verify installation
python --version
npm --version
```

### Development Environment Configuration

1. **Create development .env**:
   ```bash
   cp .env.example .env
   ```

2. **Configure for development**:
   ```bash
   # Development settings
   GOOGLE_API_KEY=your_dev_api_key  # Get from Google Cloud Console
   MONGO_URL=mongodb://localhost:27017/
   DATABASE_NAME=tawa_development
   API_MODE=mock  # Use mock for development to save API calls
   LOG_LEVEL=DEBUG
   ```

3. **Start MongoDB** (if using local installation):
   ```bash
   # Linux/macOS
   sudo systemctl start mongod
   
   # Windows
   net start MongoDB
   
   # Using Docker
   docker run -d -p 27017:27017 --name mongo-dev mongo:5.0
   ```

## 🏗️ Project Architecture

### System Overview

```
┌─────────────────────────────────────────────────┐
│                TAWA Architecture                │
├─────────────────────────────────────────────────┤
│                                                 │
│  Frontend (React)     ←→    Backend (FastAPI)  │
│       ↓                            ↓            │
│  UI Components        ←→    API Routes          │
│       ↓                            ↓            │
│  State Management     ←→    Business Logic     │
│                                    ↓            │
│                              MongoDB Atlas      │
│                                    ↑            │
│  PDF Processing       ←→    Gemini Vision API  │
│       ↓                                         │
│  File System                                    │
│                                                 │
└─────────────────────────────────────────────────┘
```

### Directory Structure

```
TAWA-main/
├── api/                    # Backend FastAPI application
│   ├── main.py             # FastAPI app and routes
│   └── task_review_handler.py  # Task management logic
├── config/                 # Configuration modules
│   ├── database.py         # MongoDB connection
│   └── paths.py            # File path management
├── models/                 # Data models
│   ├── task.py            # Task-related models
│   └── type.py            # Type definitions
├── frontend/               # React frontend application
│   ├── src/
│   │   ├── components/     # React components
│   │   ├── services/       # API client services
│   │   └── App.tsx         # Main application
│   ├── public/            # Static assets
│   └── package.json       # Frontend dependencies
├── scripts/               # Deployment and utility scripts
├── docs/                  # Documentation
├── input_pdfs/            # PDF input directory
├── gemini_output/         # OCR results and images
├── logs/                  # Application logs
├── form_recognizer.py     # Main PDF processing engine
├── run_api.py             # Backend server launcher
├── task_creator.py        # Database task creation
└── requirements.txt       # Python dependencies
```

### Data Flow

1. **PDF Input**: Files dropped in `input_pdfs/`
2. **Processing**: `form_recognizer.py` monitors and processes PDFs
3. **OCR**: Google Gemini Vision API extracts handwritten text
4. **Storage**: Results stored in MongoDB + file system
5. **Review**: Frontend displays tasks for human review
6. **Correction**: Users can correct OCR results
7. **Export**: Final data exported to Excel

## 🔄 Development Workflow

### Starting Development Server

```bash
# Method 1: Use development script (recommended)
./scripts/dev.sh  # Starts both backend and frontend in mock mode

# Method 2: Start services individually
# Terminal 1: Backend
source .venv/bin/activate
export API_MODE=mock
python run_api.py

# Terminal 2: Frontend
cd frontend
npm start

# Terminal 3: Form recognizer (optional for PDF testing)
python form_recognizer.py --use-mock-llm
```

### Development URLs

- **Frontend**: http://localhost:3000
- **Backend API**: http://localhost:8000
- **API Documentation**: http://localhost:8000/docs (Swagger UI)
- **MongoDB**: mongodb://localhost:27017 (use MongoDB Compass)

### Development Modes

**Mock Mode (Recommended for Development):**
- Set `API_MODE=mock` in `.env`
- No real API calls to Gemini
- Uses sample data for testing
- Faster development iteration

**Database Mode:**
- Set `API_MODE=database` in `.env`
- Uses real Gemini API calls
- Requires valid `GOOGLE_API_KEY`
- For testing with real data

### Hot Reload Setup

**Backend** (automatic with FastAPI):
```bash
# FastAPI auto-reloads on file changes
python run_api.py  # Includes --reload flag
```

**Frontend** (automatic with React):
```bash
# React dev server auto-reloads
npm start
```

## 📝 Code Standards

### Python Code Style

**Formatting:**
```bash
# Install development dependencies
pip install black isort flake8 mypy

# Format code
black .
isort .

# Check style
flake8 .
mypy .
```

**Code Structure:**
```python
# Example: New API endpoint
from fastapi import APIRouter, HTTPException
from typing import List
from models.task import Task

router = APIRouter(prefix="/api/v1", tags=["tasks"])

@router.get("/tasks", response_model=List[Task])
async def get_tasks(skip: int = 0, limit: int = 10):
    """Get list of tasks with pagination."""
    try:
        # Implementation
        pass
    except Exception as e:
        logger.error(f"Error getting tasks: {e}")
        raise HTTPException(status_code=500, detail="Internal server error")
```

### TypeScript/React Code Style

**Component Structure:**
```typescript
// Example: New React component
import React, { useState, useEffect } from 'react';
import { Task } from '../types/Task';
import { taskService } from '../services/api';

interface TaskListProps {
  onTaskSelect: (task: Task) => void;
}

const TaskList: React.FC<TaskListProps> = ({ onTaskSelect }) => {
  const [tasks, setTasks] = useState<Task[]>([]);
  const [loading, setLoading] = useState(true);

  useEffect(() => {
    loadTasks();
  }, []);

  const loadTasks = async () => {
    try {
      const taskData = await taskService.getTasks();
      setTasks(taskData);
    } catch (error) {
      console.error('Error loading tasks:', error);
    } finally {
      setLoading(false);
    }
  };

  return (
    <div className="task-list">
      {/* Component JSX */}
    </div>
  );
};

export default TaskList;
```

### File Naming Conventions

- **Python**: `snake_case.py`
- **TypeScript**: `PascalCase.tsx` for components, `camelCase.ts` for utilities
- **Directories**: `kebab-case` or `snake_case`
- **Config files**: `lowercase.config.js`

## 🧪 Testing

### Backend Testing

```bash
# Install testing dependencies
pip install pytest pytest-asyncio httpx

# Create test files
mkdir tests
touch tests/test_api.py
touch tests/test_models.py
```

**Example test:**
```python
# tests/test_api.py
import pytest
from fastapi.testclient import TestClient
from api.main import app

client = TestClient(app)

def test_get_tasks():
    response = client.get("/api/tasks")
    assert response.status_code == 200
    assert isinstance(response.json(), list)

def test_create_task():
    task_data = {
        "name": "Test Task",
        "description": "Test Description"
    }
    response = client.post("/api/tasks", json=task_data)
    assert response.status_code == 201
```

**Run tests:**
```bash
# Run all tests
pytest

# Run with coverage
pytest --cov=.

# Run specific test file
pytest tests/test_api.py
```

### Frontend Testing

```bash
# Frontend tests (included with Create React App)
cd frontend
npm test

# Run tests in watch mode
npm test -- --watch

# Generate coverage report
npm test -- --coverage
```

**Example React test:**
```typescript
// frontend/src/components/__tests__/TaskList.test.tsx
import { render, screen, waitFor } from '@testing-library/react';
import TaskList from '../TaskList';
import { taskService } from '../../services/api';

// Mock the API service
jest.mock('../../services/api');
const mockTaskService = taskService as jest.Mocked<typeof taskService>;

test('renders task list', async () => {
  const mockTasks = [
    { id: '1', name: 'Task 1', status: 'pending' },
    { id: '2', name: 'Task 2', status: 'completed' }
  ];
  
  mockTaskService.getTasks.mockResolvedValue(mockTasks);
  
  render(<TaskList onTaskSelect={() => {}} />);
  
  await waitFor(() => {
    expect(screen.getByText('Task 1')).toBeInTheDocument();
    expect(screen.getByText('Task 2')).toBeInTheDocument();
  });
});
```

## 🐛 Debugging

### Backend Debugging

**Debug Configuration (VS Code):**
```json
// .vscode/launch.json
{
  "version": "0.2.0",
  "configurations": [
    {
      "name": "Debug FastAPI",
      "type": "python",
      "request": "launch",
      "program": "run_api.py",
      "env": {
        "API_MODE": "mock",
        "LOG_LEVEL": "DEBUG"
      },
      "console": "integratedTerminal"
    }
  ]
}
```

**Logging:**
```python
# Use loguru for structured logging
from loguru import logger

# Configure logger
logger.add(
    "logs/debug.log",
    level="DEBUG",
    rotation="1 day",
    retention="7 days"
)

# Usage
logger.info("Processing PDF: {filename}", filename=pdf_name)
logger.error("API call failed: {error}", error=str(e))
logger.debug("Raw API response: {response}", response=api_response)
```

### Frontend Debugging

**React Developer Tools:**
- Install browser extension
- Inspect component state and props
- Profile performance

**Debug Network Requests:**
```typescript
// Add request/response logging to API service
const api = axios.create({
  baseURL: process.env.REACT_APP_API_URL || 'http://localhost:8000'
});

// Request interceptor
api.interceptors.request.use(request => {
  console.log('Starting Request:', request);
  return request;
});

// Response interceptor
api.interceptors.response.use(
  response => {
    console.log('Response:', response);
    return response;
  },
  error => {
    console.error('API Error:', error.response?.data);
    return Promise.reject(error);
  }
);
```

### Common Debugging Scenarios

**PDF Processing Issues:**
```bash
# Test individual PDF
python -c "
from form_recognizer import process_single_pdf
result = process_single_pdf('test.pdf', use_mock=True)
print(result)
"

# Check file permissions
ls -la input_pdfs/

# Monitor file system events
tail -f logs/recognizer.log
```

**Database Connection Issues:**
```bash
# Test MongoDB connection
python -c "
from config.database import db_config
print(db_config.connect())
"

# Check MongoDB logs
tail -f /var/log/mongodb/mongod.log

# Test with MongoDB shell
mongosh
```

**API Authentication Issues:**
```bash
# Test Gemini API key
python -c "
import google.generativeai as genai
import os
from dotenv import load_dotenv
load_dotenv()
genai.configure(api_key=os.getenv('GOOGLE_API_KEY'))
model = genai.GenerativeModel('gemini-pro')
print('API key is valid')
"
```

## 👥 Contributing

### Contribution Workflow

1. **Fork repository** and create feature branch
2. **Set up development environment**
3. **Make changes** following code standards
4. **Add tests** for new functionality
5. **Run all tests** and ensure they pass
6. **Create pull request** with clear description

### Branch Naming

- `feature/description` - New features
- `bugfix/description` - Bug fixes
- `refactor/description` - Code refactoring
- `docs/description` - Documentation updates

### Commit Messages

```bash
# Format: type(scope): description

# Examples:
feat(api): add task filtering endpoint
fix(frontend): resolve PDF viewer loading issue
docs(readme): update installation instructions
refactor(models): simplify task data structure
test(api): add unit tests for task endpoints
```

### Pull Request Template

```markdown
## Description
[Brief description of changes]

## Type of Change
- [ ] Bug fix
- [ ] New feature
- [ ] Documentation update
- [ ] Refactoring

## Testing
- [ ] Unit tests pass
- [ ] Integration tests pass
- [ ] Manual testing completed

## Screenshots (if applicable)
[Add screenshots for UI changes]

## Checklist
- [ ] Code follows project style guidelines
- [ ] Self-review completed
- [ ] Documentation updated
- [ ] Tests added/updated
```

### Code Review Guidelines

**For Reviewers:**
- Check code style and standards
- Verify test coverage
- Test functionality manually
- Review security implications
- Ensure documentation is updated

**For Contributors:**
- Keep pull requests small and focused
- Provide clear descriptions
- Respond promptly to review feedback
- Update documentation as needed

## 🔧 Advanced Development Topics

### Performance Optimization

**Backend:**
```python
# Use async/await for I/O operations
async def process_pdf_async(pdf_path: str):
    async with aiofiles.open(pdf_path, 'rb') as file:
        content = await file.read()
    return await call_gemini_api_async(content)

# Implement caching for expensive operations
from functools import lru_cache

@lru_cache(maxsize=128)
def get_cached_result(pdf_hash: str):
    return expensive_computation(pdf_hash)
```

**Frontend:**
```typescript
// Use React.memo for expensive components
const TaskList = React.memo(({ tasks }) => {
  return (
    <div>
      {tasks.map(task => <TaskItem key={task.id} task={task} />)}
    </div>
  );
});

// Implement virtual scrolling for large lists
import { FixedSizeList as List } from 'react-window';
```

### Custom Development Scripts

```bash
# Create custom npm scripts in package.json
{
  "scripts": {
    "dev:full": "concurrently \"npm run dev:api\" \"npm run dev:frontend\"",
    "dev:api": "cd .. && python run_api.py",
    "dev:frontend": "react-scripts start",
    "build:prod": "npm run build && cd .. && python -m build",
    "test:all": "npm test && cd .. && pytest"
  }
}
```

### Environment-Specific Configuration

```python
# config/settings.py
import os
from enum import Enum

class Environment(Enum):
    DEVELOPMENT = "development"
    TESTING = "testing"
    PRODUCTION = "production"

class Settings:
    def __init__(self):
        self.environment = Environment(os.getenv("ENVIRONMENT", "development"))
        self.debug = self.environment == Environment.DEVELOPMENT
        self.log_level = "DEBUG" if self.debug else "INFO"
        
    @property
    def database_url(self):
        if self.environment == Environment.TESTING:
            return "mongodb://localhost:27017/tawa_test"
        return os.getenv("MONGO_URL", "mongodb://localhost:27017/")

settings = Settings()
```