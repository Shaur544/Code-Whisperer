#!/bin/bash

# Deployment Orchestrator
# Automatically clone GitHub repositories, build and run them in isolated Docker containers
# with resource limits, timeouts, and auto-cleanup

set -euo pipefail

# Script directory
SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"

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

# Cleanup function
cleanup() {
    local repo_name="$1"
    local container_name="deploy-${repo_name}"
    
    log "Cleaning up resources for $repo_name"
    
    # Stop and remove container if it exists
    if docker ps -a --format '{{.Names}}' | grep -q "^${container_name}$"; then
        docker stop "$container_name" 2>/dev/null || true
        docker rm "$container_name" 2>/dev/null || true
    fi
    
    # Remove image if it exists
    if docker images --format '{{.Repository}}:{{.Tag}}' | grep -q "^${container_name}:latest$"; then
        docker rmi "${container_name}:latest" 2>/dev/null || true
    fi
    
    # Clean up temporary directory
    if [[ -d "${TEMP_DIR}/${repo_name}" ]]; then
        rm -rf "${TEMP_DIR}/${repo_name}"
    fi
}

# Generate Dockerfile based on detected language/framework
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
CMD ["npm", "start"]
EOF
        log "Generated Node.js Dockerfile"
    elif [[ -f "${repo_path}/requirements.txt" ]] || [[ -f "${repo_path}/pyproject.toml" ]] || [[ -f "${repo_path}/setup.py" ]]; then
        # Python project
        cat > "$dockerfile_path" << 'EOF'
FROM python:3.11-slim
WORKDIR /app
COPY requirements.txt* pyproject.toml* setup.py* ./
RUN if [ -f requirements.txt ]; then pip install -r requirements.txt; fi
RUN if [ -f pyproject.toml ]; then pip install .; fi
RUN if [ -f setup.py ]; then pip install .; fi
COPY . .
EXPOSE 8000
CMD ["python", "-m", "http.server", "8000"]
EOF
        log "Generated Python Dockerfile"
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
RUN apk --no-cache add ca-certificates
WORKDIR /root/
COPY --from=builder /app/main .
EXPOSE 8080
CMD ["./main"]
EOF
        log "Generated Go Dockerfile"
    elif [[ -f "${repo_path}/pom.xml" ]]; then
        # Java Maven project
        cat > "$dockerfile_path" << 'EOF'
FROM maven:3.9-openjdk-17 AS builder
WORKDIR /app
COPY pom.xml .
RUN mvn dependency:go-offline
COPY . .
RUN mvn clean package -DskipTests

FROM openjdk:17-jre-slim
WORKDIR /app
COPY --from=builder /app/target/*.jar app.jar
EXPOSE 8080
CMD ["java", "-jar", "app.jar"]
EOF
        log "Generated Java Maven Dockerfile"
    elif [[ -f "${repo_path}/Cargo.toml" ]]; then
        # Rust project
        cat > "$dockerfile_path" << 'EOF'
FROM rust:1.75 AS builder
WORKDIR /app
COPY Cargo.toml Cargo.lock ./
RUN mkdir src && echo "fn main() {}" > src/main.rs
RUN cargo build --release
COPY . .
RUN cargo build --release

FROM debian:bookworm-slim
RUN apt-get update && apt-get install -y ca-certificates && rm -rf /var/lib/apt/lists/*
WORKDIR /app
COPY --from=builder /app/target/release/* ./
EXPOSE 8080
CMD ["./main"]
EOF
        log "Generated Rust Dockerfile"
    else
        # Generic/unknown project
        cat > "$dockerfile_path" << 'EOF'
FROM alpine:latest
RUN apk --no-cache add bash curl
WORKDIR /app
COPY . .
RUN chmod +x * 2>/dev/null || true
EXPOSE 8080
CMD ["sh", "-c", "echo 'Application started. Container will run for 10 minutes.' && sleep 600"]
EOF
        warning "Unknown project type, generated generic Dockerfile"
    fi
}

# Main deployment function
deploy_repository() {
    local repo_url="$1"
    local repo_name
    
    # Extract repository name from URL
    repo_name=$(basename "$repo_url" .git)
    
    log "Starting deployment for repository: $repo_name"
    log "Repository URL: $repo_url"
    
    # Set up trap for cleanup on exit
    trap "cleanup '$repo_name'" EXIT
    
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
    
    # Generate Dockerfile if needed
    generate_dockerfile "$repo_path"
    
    # Build Docker image
    local image_name="deploy-${repo_name}"
    log "Building Docker image: $image_name"
    
    if ! docker build -t "$image_name" "$repo_path"; then
        error "Failed to build Docker image"
        return 1
    fi
    
    success "Docker image built successfully"
    
    # Generate intelligent port mappings
    local container_name="deploy-${repo_name}"
    local port_info
    if ! port_info=$(bash "${SCRIPT_DIR}/port-router.sh" generate-mappings "$repo_path" "$container_name" 2>/dev/null); then
        warning "Failed to generate intelligent port mappings, using default"
        port_info='{"tech_stack": "Unknown", "port_mappings": ["3000:3000"], "preview_urls": ["http://localhost:3000"], "detected_ports": ["3000"]}'
    fi
    
    # Extract port mappings from JSON
    local port_mappings=($(echo "$port_info" | grep -o '"port_mappings": \[[^]]*\]' | grep -o '"[^"]*"' | sed 's/"//g'))
    local preview_urls=($(echo "$port_info" | grep -o '"preview_urls": \[[^]]*\]' | grep -o '"[^"]*"' | sed 's/"//g'))
    local tech_stack=$(echo "$port_info" | grep -o '"tech_stack": "[^"]*"' | sed 's/"tech_stack": "//g' | sed 's/"//g')
    
    log "Starting container: $container_name"
    log "Detected tech stack: $tech_stack"
    log "Resource limits: CPU=$CPU_LIMIT, Memory=$MEMORY_LIMIT"
    log "Port mappings: ${port_mappings[*]}"
    log "Preview URLs: ${preview_urls[*]}"
    log "Timeout: ${TIMEOUT_MINUTES} minutes"
    
    # Build Docker run command with intelligent port mappings
    local docker_run_cmd=("docker" "run" "-d" "--name" "$container_name" "--rm" "--memory=$MEMORY_LIMIT" "--cpus=$CPU_LIMIT")
    
    # Add port mappings
    for mapping in "${port_mappings[@]}"; do
        docker_run_cmd+=("-p" "$mapping")
    done
    
    docker_run_cmd+=("$image_name")
    
    # Run container with intelligent port mappings
    if ! "${docker_run_cmd[@]}"; then
        error "Failed to start container"
        return 1
    fi
    
    success "Container started successfully"
    
    # Show container information
    log "Container information:"
    docker ps --filter "name=$container_name" --format "table {{.Names}}\t{{.Status}}\t{{.Ports}}"
    
    # Monitor container with timeout
    log "Monitoring container (timeout: ${TIMEOUT_MINUTES} minutes)..."
    
    local timeout_seconds=$((TIMEOUT_MINUTES * 60))
    local elapsed=0
    local check_interval=5
    
    while [[ $elapsed -lt $timeout_seconds ]]; do
        if ! docker ps --filter "name=$container_name" --format '{{.Names}}' | grep -q "^${container_name}$"; then
            warning "Container stopped unexpectedly"
            break
        fi
        
        # Show container logs every 30 seconds
        if [[ $((elapsed % 30)) -eq 0 ]] && [[ $elapsed -gt 0 ]]; then
            log "Container logs (last 10 lines):"
            docker logs --tail 10 "$container_name" 2>/dev/null || true
        fi
        
        sleep $check_interval
        elapsed=$((elapsed + check_interval))
        
        # Show progress
        local minutes_elapsed=$((elapsed / 60))
        local minutes_remaining=$(((timeout_seconds - elapsed) / 60))
        log "Progress: ${minutes_elapsed}/${TIMEOUT_MINUTES} minutes elapsed, ${minutes_remaining} minutes remaining"
    done
    
    if [[ $elapsed -ge $timeout_seconds ]]; then
        warning "Container reached timeout limit (${TIMEOUT_MINUTES} minutes)"
    fi
    
    # Final container logs
    log "Final container logs:"
    docker logs "$container_name" 2>/dev/null || true
    
    # Generate final API response
    local urls_json=""
    for url in "${preview_urls[@]}"; do
        if [[ -n "$urls_json" ]]; then
            urls_json+=", "
        fi
        urls_json+="\"$url\""
    done
    
    local mappings_json=""
    for mapping in "${port_mappings[@]}"; do
        if [[ -n "$mappings_json" ]]; then
            mappings_json+=", "
        fi
        mappings_json+="\"$mapping\""
    done
    
    local api_response
    api_response=$(cat << EOF
{
  "status": "success",
  "repository": "$repo_name",
  "tech_stack": "$tech_stack",
  "container_name": "$container_name",
  "preview_urls": [$urls_json],
  "port_mappings": [$mappings_json],
  "timeout_minutes": $TIMEOUT_MINUTES,
  "resource_limits": {
    "memory": "$MEMORY_LIMIT",
    "cpu": "$CPU_LIMIT"
  },
  "deployment_time": "$(date -u +%Y-%m-%dT%H:%M:%SZ)"
}
EOF
)
    
    # Save API response to file
    echo "$api_response" > "/tmp/deploy-${repo_name}-response.json"
    
    # Output API response for consumption
    echo "=== API_RESPONSE_START ==="
    echo "$api_response"
    echo "=== API_RESPONSE_END ==="
    
    success "Deployment completed for $repo_name"
}

# Check dependencies
check_dependencies() {
    log "Checking dependencies..."
    
    if ! command -v docker &> /dev/null; then
        error "Docker is not installed or not in PATH"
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
    
    log "=== Deployment Orchestrator Started ==="
    log "Log file: $LOG_FILE"
    
    # Check dependencies
    if ! check_dependencies; then
        error "Dependency check failed"
        exit 1
    fi
    
    # Deploy repository
    if deploy_repository "$repo_url"; then
        success "=== Deployment Orchestrator Completed Successfully ==="
    else
        error "=== Deployment Orchestrator Failed ==="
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
    echo "Configuration:"
    echo "  Timeout: ${TIMEOUT_MINUTES} minutes"
    echo "  Memory limit: ${MEMORY_LIMIT}"
    echo "  CPU limit: ${CPU_LIMIT}"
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
