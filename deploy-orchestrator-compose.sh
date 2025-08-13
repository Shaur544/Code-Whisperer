#!/bin/bash

# Enhanced Deployment Orchestrator with Docker Compose support
# Handles complex multi-service applications with databases, Redis, etc.

set -euo pipefail

# Configuration
TIMEOUT_MINUTES=10
MEMORY_LIMIT="512m"
CPU_LIMIT="1.0"
TEMP_DIR="/tmp/deploy-orchestrator"
LOG_FILE="/tmp/deploy-orchestrator.log"

# Colors for output
RED='\033[0;31m'
GREEN='\033[0;32m'
YELLOW='\033[1;33m'
BLUE='\033[0;34m'
NC='\033[0m' # No Color

# Logging function
log() {
    echo -e "${BLUE}[$(date '+%Y-%m-%d %H:%M:%S')]${NC} $1" | tee -a "$LOG_FILE"
}

error() {
    echo -e "${RED}[ERROR]${NC} $1" | tee -a "$LOG_FILE"
}

success() {
    echo -e "${GREEN}[SUCCESS]${NC} $1" | tee -a "$LOG_FILE"
}

warning() {
    echo -e "${YELLOW}[WARNING]${NC} $1" | tee -a "$LOG_FILE"
}

# Cleanup function for Docker Compose
cleanup_compose() {
    local repo_name="$1"
    local repo_path="${TEMP_DIR}/${repo_name}"
    
    log "Cleaning up Docker Compose resources for $repo_name"
    
    # Stop and remove all services
    if [[ -f "${repo_path}/docker-compose.yml" ]]; then
        docker-compose -f "${repo_path}/docker-compose.yml" down --volumes --remove-orphans 2>/dev/null || true
    fi
    
    # Clean up temporary directory
    if [[ -d "${repo_path}" ]]; then
        rm -rf "${repo_path}"
    fi
}

# Generate docker-compose.yml based on detected services
generate_docker_compose() {
    local repo_path="$1"
    local compose_path="${repo_path}/docker-compose.yml"
    
    if [[ -f "$compose_path" ]]; then
        log "Existing docker-compose.yml found, using it"
        return 0
    fi
    
    log "No docker-compose.yml found, generating one based on project structure"
    
    # Detect if we need database services
    local needs_postgres=false
    local needs_mysql=false
    local needs_redis=false
    local needs_mongodb=false
    
    # Check for database dependencies
    if grep -r -i "postgres\|postgresql" "${repo_path}" --include="*.json" --include="*.py" --include="*.js" --include="*.ts" --include="*.go" --include="*.java" --include="*.rs" 2>/dev/null; then
        needs_postgres=true
    fi
    
    if grep -r -i "mysql\|mariadb" "${repo_path}" --include="*.json" --include="*.py" --include="*.js" --include="*.ts" --include="*.go" --include="*.java" --include="*.rs" 2>/dev/null; then
        needs_mysql=true
    fi
    
    if grep -r -i "redis" "${repo_path}" --include="*.json" --include="*.py" --include="*.js" --include="*.ts" --include="*.go" --include="*.java" --include="*.rs" 2>/dev/null; then
        needs_redis=true
    fi
    
    if grep -r -i "mongo" "${repo_path}" --include="*.json" --include="*.py" --include="*.js" --include="*.ts" --include="*.go" --include="*.java" --include="*.rs" 2>/dev/null; then
        needs_mongodb=true
    fi
    
    # Generate docker-compose.yml
    cat > "$compose_path" << 'EOF'
version: '3.8'

services:
  app:
    build: .
    ports:
      - "8080:8080"
      - "3000:3000"
      - "8000:8000"
    environment:
      - NODE_ENV=production
      - FLASK_ENV=production
      - GO_ENV=production
    depends_on:
EOF
    
    # Add database dependencies
    if [[ "$needs_postgres" == true ]]; then
        cat >> "$compose_path" << 'EOF'
      - postgres
EOF
    fi
    
    if [[ "$needs_mysql" == true ]]; then
        cat >> "$compose_path" << 'EOF'
      - mysql
EOF
    fi
    
    if [[ "$needs_redis" == true ]]; then
        cat >> "$compose_path" << 'EOF'
      - redis
EOF
    fi
    
    if [[ "$needs_mongodb" == true ]]; then
        cat >> "$compose_path" << 'EOF'
      - mongodb
EOF
    fi
    
    cat >> "$compose_path" << 'EOF'
    deploy:
      resources:
        limits:
          cpus: '1.0'
          memory: 512M
        reservations:
          cpus: '0.5'
          memory: 256M
    restart: unless-stopped
    healthcheck:
      test: ["CMD", "curl", "-f", "http://localhost:8080/health", "||", "exit", "1"]
      interval: 30s
      timeout: 10s
      retries: 3
      start_period: 30s

EOF
    
    # Add PostgreSQL service if needed
    if [[ "$needs_postgres" == true ]]; then
        cat >> "$compose_path" << 'EOF'
  postgres:
    image: postgres:15-alpine
    environment:
      POSTGRES_DB: appdb
      POSTGRES_USER: appuser
      POSTGRES_PASSWORD: apppass
    volumes:
      - postgres_data:/var/lib/postgresql/data
    deploy:
      resources:
        limits:
          cpus: '0.5'
          memory: 256M
    restart: unless-stopped
    healthcheck:
      test: ["CMD-SHELL", "pg_isready -U appuser -d appdb"]
      interval: 30s
      timeout: 10s
      retries: 3

EOF
    fi
    
    # Add MySQL service if needed
    if [[ "$needs_mysql" == true ]]; then
        cat >> "$compose_path" << 'EOF'
  mysql:
    image: mysql:8.0
    environment:
      MYSQL_ROOT_PASSWORD: rootpass
      MYSQL_DATABASE: appdb
      MYSQL_USER: appuser
      MYSQL_PASSWORD: apppass
    volumes:
      - mysql_data:/var/lib/mysql
    deploy:
      resources:
        limits:
          cpus: '0.5'
          memory: 256M
    restart: unless-stopped
    healthcheck:
      test: ["CMD", "mysqladmin", "ping", "-h", "localhost"]
      interval: 30s
      timeout: 10s
      retries: 3

EOF
    fi
    
    # Add Redis service if needed
    if [[ "$needs_redis" == true ]]; then
        cat >> "$compose_path" << 'EOF'
  redis:
    image: redis:7-alpine
    command: redis-server --appendonly yes
    volumes:
      - redis_data:/data
    deploy:
      resources:
        limits:
          cpus: '0.25'
          memory: 128M
    restart: unless-stopped
    healthcheck:
      test: ["CMD", "redis-cli", "ping"]
      interval: 30s
      timeout: 10s
      retries: 3

EOF
    fi
    
    # Add MongoDB service if needed
    if [[ "$needs_mongodb" == true ]]; then
        cat >> "$compose_path" << 'EOF'
  mongodb:
    image: mongo:7
    environment:
      MONGO_INITDB_ROOT_USERNAME: admin
      MONGO_INITDB_ROOT_PASSWORD: password
      MONGO_INITDB_DATABASE: appdb
    volumes:
      - mongodb_data:/data/db
    deploy:
      resources:
        limits:
          cpus: '0.5'
          memory: 256M
    restart: unless-stopped
    healthcheck:
      test: ["CMD", "mongo", "--eval", "db.adminCommand('ping')"]
      interval: 30s
      timeout: 10s
      retries: 3

EOF
    fi
    
    # Add volumes section
    cat >> "$compose_path" << 'EOF'
volumes:
EOF
    
    if [[ "$needs_postgres" == true ]]; then
        cat >> "$compose_path" << 'EOF'
  postgres_data:
EOF
    fi
    
    if [[ "$needs_mysql" == true ]]; then
        cat >> "$compose_path" << 'EOF'
  mysql_data:
EOF
    fi
    
    if [[ "$needs_redis" == true ]]; then
        cat >> "$compose_path" << 'EOF'
  redis_data:
EOF
    fi
    
    if [[ "$needs_mongodb" == true ]]; then
        cat >> "$compose_path" << 'EOF'
  mongodb_data:
EOF
    fi
    
    log "Generated docker-compose.yml with services: app$([ "$needs_postgres" == true ] && echo ", postgres")$([ "$needs_mysql" == true ] && echo ", mysql")$([ "$needs_redis" == true ] && echo ", redis")$([ "$needs_mongodb" == true ] && echo ", mongodb")"
}

# Deploy with Docker Compose
deploy_with_compose() {
    local repo_url="$1"
    local repo_name
    
    # Extract repository name from URL
    repo_name=$(basename "$repo_url" .git)
    
    log "Starting Docker Compose deployment for repository: $repo_name"
    log "Repository URL: $repo_url"
    
    # Set up trap for cleanup on exit
    trap "cleanup_compose '$repo_name'" EXIT
    
    # Create temporary directory
    mkdir -p "$TEMP_DIR"
    local repo_path="${TEMP_DIR}/${repo_name}"
    
    # Clone repository
    log "Cloning repository..."
    if ! git clone --depth 1 "$repo_url" "$repo_path"; then
        error "Failed to clone repository"
        return 1
    fi
    
    success "Repository cloned successfully"
    
    # Generate Dockerfile if needed (reuse from main script)
    generate_dockerfile "$repo_path"
    
    # Generate docker-compose.yml if needed
    generate_docker_compose "$repo_path"
    
    # Build and start services
    log "Building and starting services with Docker Compose..."
    
    cd "$repo_path"
    
    if ! docker-compose build --no-cache; then
        error "Failed to build Docker Compose services"
        return 1
    fi
    
    if ! docker-compose up -d; then
        error "Failed to start Docker Compose services"
        return 1
    fi
    
    success "Docker Compose services started successfully"
    
    # Show running services
    log "Running services:"
    docker-compose ps
    
    # Monitor services with timeout
    log "Monitoring services (timeout: ${TIMEOUT_MINUTES} minutes)..."
    
    local timeout_seconds=$((TIMEOUT_MINUTES * 60))
    local elapsed=0
    local check_interval=10
    
    while [[ $elapsed -lt $timeout_seconds ]]; do
        # Check if any services are still running
        if ! docker-compose ps -q | xargs docker inspect --format '{{.State.Running}}' | grep -q true; then
            warning "All services stopped unexpectedly"
            break
        fi
        
        # Show service status every 60 seconds
        if [[ $((elapsed % 60)) -eq 0 ]] && [[ $elapsed -gt 0 ]]; then
            log "Service status:"
            docker-compose ps
            
            log "Service logs (last 10 lines each):"
            docker-compose logs --tail 10
        fi
        
        sleep $check_interval
        elapsed=$((elapsed + check_interval))
        
        # Show progress
        local minutes_elapsed=$((elapsed / 60))
        local minutes_remaining=$(((timeout_seconds - elapsed) / 60))
        log "Progress: ${minutes_elapsed}/${TIMEOUT_MINUTES} minutes elapsed, ${minutes_remaining} minutes remaining"
    done
    
    if [[ $elapsed -ge $timeout_seconds ]]; then
        warning "Services reached timeout limit (${TIMEOUT_MINUTES} minutes)"
    fi
    
    # Final service logs
    log "Final service logs:"
    docker-compose logs
    
    success "Docker Compose deployment completed for $repo_name"
    
    cd - > /dev/null
}

# Generate Dockerfile (reuse from main script)
generate_dockerfile() {
    local repo_path="$1"
    local dockerfile_path="${repo_path}/Dockerfile"
    
    if [[ -f "$dockerfile_path" ]]; then
        log "Existing Dockerfile found, using it"
        return 0
    fi
    
    log "No Dockerfile found, generating one based on project structure"
    
    # Detect project type and generate appropriate Dockerfile
    if [[ -f "${repo_path}/package.json" ]]; then
        # Node.js project
        cat > "$dockerfile_path" << 'EOF'
FROM node:18-alpine
WORKDIR /app
COPY package*.json ./
RUN npm ci --only=production
COPY . .
EXPOSE 3000
HEALTHCHECK --interval=30s --timeout=10s --start-period=30s --retries=3 \
  CMD curl -f http://localhost:3000/health || exit 1
CMD ["npm", "start"]
EOF
        log "Generated Node.js Dockerfile with health check"
    elif [[ -f "${repo_path}/requirements.txt" ]] || [[ -f "${repo_path}/pyproject.toml" ]] || [[ -f "${repo_path}/setup.py" ]]; then
        # Python project
        cat > "$dockerfile_path" << 'EOF'
FROM python:3.11-slim
RUN apt-get update && apt-get install -y curl && rm -rf /var/lib/apt/lists/*
WORKDIR /app
COPY requirements.txt* pyproject.toml* setup.py* ./
RUN if [ -f requirements.txt ]; then pip install -r requirements.txt; fi
RUN if [ -f pyproject.toml ]; then pip install .; fi
RUN if [ -f setup.py ]; then pip install .; fi
COPY . .
EXPOSE 8000
HEALTHCHECK --interval=30s --timeout=10s --start-period=30s --retries=3 \
  CMD curl -f http://localhost:8000/health || exit 1
CMD ["python", "-m", "http.server", "8000"]
EOF
        log "Generated Python Dockerfile with health check"
    elif [[ -f "${repo_path}/go.mod" ]]; then
        # Go project
        cat > "$dockerfile_path" << 'EOF'
FROM golang:1.21-alpine AS builder
WORKDIR /app
COPY go.mod go.sum ./
RUN go mod download
COPY . .
RUN go build -o main .

FROM alpine:latest
RUN apk --no-cache add ca-certificates curl
WORKDIR /root/
COPY --from=builder /app/main .
EXPOSE 8080
HEALTHCHECK --interval=30s --timeout=10s --start-period=30s --retries=3 \
  CMD curl -f http://localhost:8080/health || exit 1
CMD ["./main"]
EOF
        log "Generated Go Dockerfile with health check"
    else
        # Generic/unknown project
        cat > "$dockerfile_path" << 'EOF'
FROM alpine:latest
RUN apk --no-cache add bash curl
WORKDIR /app
COPY . .
RUN chmod +x * 2>/dev/null || true
EXPOSE 8080
HEALTHCHECK --interval=30s --timeout=10s --start-period=30s --retries=3 \
  CMD curl -f http://localhost:8080/health || exit 1
CMD ["sh", "-c", "echo 'Application started. Container will run for 10 minutes.' && sleep 600"]
EOF
        warning "Unknown project type, generated generic Dockerfile"
    fi
}

# Check dependencies
check_dependencies() {
    log "Checking dependencies..."
    
    if ! command -v docker &> /dev/null; then
        error "Docker is not installed or not in PATH"
        return 1
    fi
    
    if ! command -v docker-compose &> /dev/null; then
        error "Docker Compose is not installed or not in PATH"
        return 1
    fi
    
    if ! command -v git &> /dev/null; then
        error "Git is not installed or not in PATH"
        return 1
    fi
    
    if ! docker info &> /dev/null; then
        error "Docker daemon is not running"
        return 1
    fi
    
    success "All dependencies are available"
}

# Main function
main() {
    local repo_url="$1"
    
    log "=== Enhanced Deployment Orchestrator (Docker Compose) Started ==="
    log "Log file: $LOG_FILE"
    
    # Check dependencies
    if ! check_dependencies; then
        error "Dependency check failed"
        exit 1
    fi
    
    # Deploy with Docker Compose
    if deploy_with_compose "$repo_url"; then
        success "=== Enhanced Deployment Orchestrator Completed Successfully ==="
    else
        error "=== Enhanced Deployment Orchestrator Failed ==="
        exit 1
    fi
}

# Script usage
usage() {
    echo "Usage: $0 <github-repository-url>"
    echo ""
    echo "Examples:"
    echo "  $0 https://github.com/user/repo.git"
    echo "  $0 https://github.com/user/repo"
    echo ""
    echo "Features:"
    echo "  - Auto-detects and sets up database services (PostgreSQL, MySQL, Redis, MongoDB)"
    echo "  - Uses Docker Compose for multi-service applications"
    echo "  - Includes health checks and resource limits"
    echo "  - Automatic cleanup on exit"
    echo ""
    echo "Configuration:"
    echo "  Timeout: ${TIMEOUT_MINUTES} minutes"
    echo "  Memory limit: ${MEMORY_LIMIT} per service"
    echo "  CPU limit: ${CPU_LIMIT} per service"
    echo "  Temp directory: ${TEMP_DIR}"
    echo "  Log file: ${LOG_FILE}"
}

# Check if URL is provided
if [[ $# -eq 0 ]]; then
    usage
    exit 1
fi

# Run main function
main "$1"
