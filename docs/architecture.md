# Code Whisperer CLI - System Architecture

## Overview
The Code Whisperer CLI is a self-hosted tool that analyzes GitHub repositories and provides intelligent code explanations using locally hosted AI models.

## System Components

### 1. CLI Interface Layer
- **Command Parser**: Handles user input and routing
- **Configuration Manager**: Manages settings and API keys
- **Output Formatter**: Structures and displays results

### 2. Repository Management Layer
- **Git Clone Manager**: Downloads and manages repositories
- **File System Scanner**: Traverses project structure
- **Tech Stack Detector**: Identifies project technologies

### 3. Code Analysis Layer
- **AST Parser**: Python code structure analysis
- **Regex Parser**: JavaScript/JSX pattern matching
- **Code Chunker**: Splits large files into manageable pieces
- **Dependency Analyzer**: Maps code relationships

### 4. AI Processing Layer
- **StarCoder Interface**: Local model communication
- **Context Manager**: Maintains conversation context
- **Explanation Generator**: Produces human-readable explanations
- **Quality Assurance**: Validates output quality

### 5. Web Interface Layer (Future)
- **Frontend Server**: React-based UI (Port 3000)
- **Backend API**: FastAPI server (Port 8000)
- **Code Execution Engine**: Sandboxed runtime environment
- **Security Scanner**: Vulnerability detection

### 6. Storage Layer
- **Local Cache**: Temporary file storage
- **Configuration Store**: Settings persistence
- **Analysis Results**: Structured output storage

## Data Flow Architecture

```
GitHub URL → Clone Manager → Tech Stack Detector → Code Extractor → 
AI Processor → Explanation Generator → Output Formatter → User
```

## Technology Stack

### Core Dependencies
- **Python 3.11+**: Primary language
- **PyTorch**: ML model support
- **Transformers**: Hugging Face models
- **GitPython**: Repository management
- **FastAPI**: Web API framework
- **React**: Frontend interface

### AI/ML Components
- **StarCoder B1**: Local code generation model
- **Apple MPS**: GPU acceleration on M1 Pro
- **Sentence Transformers**: Text embeddings
- **Chroma**: Vector database for context

### Development Tools
- **Click**: CLI framework
- **Pydantic**: Data validation
- **Pytest**: Testing framework
- **Black**: Code formatting
- **Pre-commit**: Git hooks

## Security Considerations

### Code Execution Safety
- Sandboxed execution environments
- Resource limits (CPU, memory, time)
- Network isolation
- File system restrictions

### Data Protection
- Local-only processing
- Secure temporary file handling
- API key encryption
- Audit logging

## Performance Optimization

### Model Optimization
- Model quantization for M1 Pro
- Efficient batching strategies
- Smart caching mechanisms
- Async processing pipelines

### Resource Management
- Memory usage monitoring
- CPU utilization limits
- Disk space management
- Network bandwidth control

## Monitoring & Logging

### Application Logging
- Structured logging with JSON format
- Log levels: DEBUG, INFO, WARNING, ERROR
- Rotation and retention policies
- Performance metrics collection

### Error Handling
- Graceful degradation
- Retry mechanisms
- User-friendly error messages
- Diagnostic information collection

## Configuration Management

### Environment Variables
- API keys and tokens
- Model paths and settings
- Resource limits
- Feature flags

### Configuration Files
- YAML-based configuration
- Environment-specific settings
- User preferences
- Model parameters

## Deployment Architecture

### Local Development
- Virtual environment setup
- Model download automation
- Development server configuration
- Hot reload capabilities

### Production Deployment
- Docker containerization
- Resource allocation
- Health checks
- Backup strategies

## Extensibility

### Plugin Architecture
- Language parser plugins
- Custom explanation templates
- Integration connectors
- Analysis rule engines

### API Design
- RESTful endpoints
- GraphQL support
- Webhook integration
- Rate limiting

## Quality Assurance

### Testing Strategy
- Unit tests for all components
- Integration tests for workflows
- Performance benchmarks
- Security testing

### Code Quality
- Static analysis tools
- Code coverage requirements
- Documentation standards
- Review processes
