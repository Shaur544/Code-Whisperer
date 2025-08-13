#!/bin/bash

# Main Deployment Orchestrator Wrapper
# Automatically chooses between simple Docker deployment or Docker Compose
# based on project complexity and requirements

set -euo pipefail

# Script directory
SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"

# Load configuration
CONFIG_FILE="${SCRIPT_DIR}/deploy-config.env"
if [[ -f "$CONFIG_FILE" ]]; then
    source "$CONFIG_FILE"
else
    echo "Warning: Configuration file not found at $CONFIG_FILE"
    echo "Using default settings..."
fi

# Default configuration if not loaded from file
TIMEOUT_MINUTES="${TIMEOUT_MINUTES:-10}"
MEMORY_LIMIT="${MEMORY_LIMIT:-512m}"
CPU_LIMIT="${CPU_LIMIT:-1.0}"
TEMP_DIR="${TEMP_DIR:-/tmp/deploy-orchestrator}"
LOG_FILE="${LOG_FILE:-/tmp/deploy-orchestrator.log}"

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

# Check if project requires Docker Compose
requires_compose() {
    local repo_path="$1"
    local complexity_score=0
    
    # Check for existing docker-compose.yml
    if [[ -f "${repo_path}/docker-compose.yml" ]] || [[ -f "${repo_path}/docker-compose.yaml" ]]; then
        log "Found existing docker-compose.yml - using Docker Compose"
        return 0
    fi
    
    # Check for database dependencies
    if grep -r -i "postgres\|postgresql\|mysql\|mariadb\|redis\|mongodb\|cassandra\|elasticsearch" "${repo_path}" \
        --include="*.json" --include="*.py" --include="*.js" --include="*.ts" --include="*.go" \
        --include="*.java" --include="*.rs" --include="*.yml" --include="*.yaml" \
        --include="*.toml" --include="*.cfg" --include="*.ini" 2>/dev/null | head -5 | wc -l | xargs test 3 -lt; then
        complexity_score=$((complexity_score + 2))
        log "Detected database dependencies - increasing complexity score"
    fi
    
    # Check for microservices indicators
    if [[ -d "${repo_path}/services" ]] || [[ -d "${repo_path}/microservices" ]] || [[ -d "${repo_path}/apps" ]]; then
        complexity_score=$((complexity_score + 2))
        log "Detected microservices structure - increasing complexity score"
    fi
    
    # Check for multiple package.json files (monorepo)
    if find "${repo_path}" -name "package.json" -type f | wc -l | xargs test 1 -lt; then
        complexity_score=$((complexity_score + 1))
        log "Detected monorepo structure - increasing complexity score"
    fi
    
    # Check for Kubernetes manifests
    if find "${repo_path}" -name "*.yaml" -o -name "*.yml" | xargs grep -l "apiVersion\|kind:" 2>/dev/null | head -1 | wc -l | xargs test 0 -lt; then
        complexity_score=$((complexity_score + 1))
        log "Detected Kubernetes manifests - increasing complexity score"
    fi
    
    # Check for environment-specific configs
    if [[ -f "${repo_path}/.env" ]] || [[ -f "${repo_path}/.env.example" ]] || [[ -f "${repo_path}/config/database.yml" ]]; then
        complexity_score=$((complexity_score + 1))
        log "Detected environment configurations - increasing complexity score"
    fi
    
    # Check for testing/CI configurations that might need services
    if [[ -f "${repo_path}/.github/workflows/ci.yml" ]] || [[ -f "${repo_path}/.gitlab-ci.yml" ]] || [[ -f "${repo_path}/Jenkinsfile" ]]; then
        if grep -i "postgres\|mysql\|redis\|mongodb" "${repo_path}/.github/workflows"/*.yml "${repo_path}/.gitlab-ci.yml" "${repo_path}/Jenkinsfile" 2>/dev/null; then
            complexity_score=$((complexity_score + 1))
            log "Detected CI configurations with services - increasing complexity score"
        fi
    fi
    
    log "Project complexity score: $complexity_score"
    
    # Use Docker Compose if complexity score is 2 or higher
    if [[ $complexity_score -ge 2 ]]; then
        log "Project complexity requires Docker Compose deployment"
        return 0
    else
        log "Project suitable for simple Docker deployment"
        return 1
    fi
}

# Analyze repository and determine deployment strategy
analyze_repository() {
    local repo_url="$1"
    local repo_name
    
    # Extract repository name from URL
    repo_name=$(basename "$repo_url" .git)
    
    log "Analyzing repository: $repo_name"
    log "Repository URL: $repo_url"
    
    # Create temporary directory for analysis
    mkdir -p "$TEMP_DIR"
    local repo_path="${TEMP_DIR}/${repo_name}-analysis"
    
    # Clone repository for analysis (shallow clone)
    log "Cloning repository for analysis..."
    if ! git clone --depth 1 "$repo_url" "$repo_path" 2>/dev/null; then
        error "Failed to clone repository for analysis"
        return 1
    fi
    
    # Determine deployment strategy
    local deployment_strategy
    if requires_compose "$repo_path"; then
        deployment_strategy="compose"
        log "Selected deployment strategy: Docker Compose"
    else
        deployment_strategy="simple"
        log "Selected deployment strategy: Simple Docker"
    fi
    
    # Clean up analysis directory
    rm -rf "$repo_path"
    
    echo "$deployment_strategy"
}

# Deploy repository using appropriate strategy
deploy_repository() {
    local repo_url="$1"
    local strategy="$2"
    
    local deploy_script
    case "$strategy" in
        "compose")
            deploy_script="${SCRIPT_DIR}/deploy-orchestrator-compose.sh"
            ;;
        "simple")
            deploy_script="${SCRIPT_DIR}/deploy-orchestrator.sh"
            ;;
        *)
            error "Unknown deployment strategy: $strategy"
            return 1
            ;;
    esac
    
    if [[ ! -f "$deploy_script" ]]; then
        error "Deployment script not found: $deploy_script"
        return 1
    fi
    
    log "Executing deployment with strategy: $strategy"
    log "Using script: $deploy_script"
    
    # Execute the appropriate deployment script
    if bash "$deploy_script" "$repo_url"; then
        success "Deployment completed successfully"
        return 0
    else
        error "Deployment failed"
        return 1
    fi
}

# Pre-deployment checks
pre_deployment_checks() {
    log "Running pre-deployment checks..."
    
    # Check required tools
    local missing_tools=()
    
    if ! command -v docker &> /dev/null; then
        missing_tools+=("docker")
    fi
    
    if ! command -v git &> /dev/null; then
        missing_tools+=("git")
    fi
    
    if ! command -v curl &> /dev/null; then
        missing_tools+=("curl")
    fi
    
    if [[ ${#missing_tools[@]} -gt 0 ]]; then
        error "Missing required tools: ${missing_tools[*]}"
        log "Please install the missing tools and try again"
        return 1
    fi
    
    # Check Docker daemon
    if ! docker info &> /dev/null; then
        error "Docker daemon is not running"
        log "Please start Docker and try again"
        return 1
    fi
    
    # Check Docker Compose (optional but recommended)
    if ! command -v docker-compose &> /dev/null; then
        warning "Docker Compose is not installed - complex applications may not deploy correctly"
        log "Consider installing Docker Compose for full functionality"
    fi
    
    # Check available disk space
    local available_space
    available_space=$(df "${TEMP_DIR%/*}" 2>/dev/null | tail -1 | awk '{print $4}' || echo "0")
    if [[ $available_space -lt 1048576 ]]; then  # Less than 1GB available
        warning "Low disk space available (less than 1GB)"
        log "Consider freeing up disk space for optimal performance"
    fi
    
    # Check if temp directory is writable
    if ! touch "${TEMP_DIR}/test" 2>/dev/null; then
        error "Cannot write to temporary directory: $TEMP_DIR"
        return 1
    fi
    rm -f "${TEMP_DIR}/test"
    
    success "Pre-deployment checks passed"
    return 0
}

# Post-deployment summary
post_deployment_summary() {
    local repo_url="$1"
    local strategy="$2"
    local repo_name
    
    repo_name=$(basename "$repo_url" .git)
    
    log "=== Deployment Summary ==="
    log "Repository: $repo_name"
    log "URL: $repo_url"
    log "Strategy: $strategy"
    log "Timeout: ${TIMEOUT_MINUTES} minutes"
    log "Resource limits: CPU=${CPU_LIMIT}, Memory=${MEMORY_LIMIT}"
    log "Log file: $LOG_FILE"
    
    # Show running containers
    log "Currently running containers:"
    docker ps --filter "name=deploy-" --format "table {{.Names}}\t{{.Status}}\t{{.Ports}}" || true
    
    # Show Docker Compose services if applicable
    if [[ "$strategy" == "compose" ]]; then
        log "Docker Compose services:"
        local repo_path="${TEMP_DIR}/${repo_name}"
        if [[ -f "${repo_path}/docker-compose.yml" ]]; then
            (cd "$repo_path" && docker-compose ps 2>/dev/null) || true
        fi
    fi
    
    log "=== End of Deployment Summary ==="
}

# Main function
main() {
    local repo_url="$1"
    
    log "=== Deployment Orchestrator Started ==="
    log "Version: 1.0.0"
    log "Configuration: $CONFIG_FILE"
    
    # Run pre-deployment checks
    if ! pre_deployment_checks; then
        error "Pre-deployment checks failed"
        exit 1
    fi
    
    # Analyze repository to determine deployment strategy
    log "Analyzing repository to determine deployment strategy..."
    local strategy
    if ! strategy=$(analyze_repository "$repo_url"); then
        error "Failed to analyze repository"
        exit 1
    fi
    
    # Deploy repository
    log "Starting deployment..."
    if deploy_repository "$repo_url" "$strategy"; then
        success "Deployment orchestrator completed successfully"
        post_deployment_summary "$repo_url" "$strategy"
    else
        error "Deployment orchestrator failed"
        exit 1
    fi
    
    log "=== Deployment Orchestrator Finished ==="
}

# Script usage
usage() {
    echo "Deployment Orchestrator - Automatically deploy GitHub repositories in Docker"
    echo ""
    echo "Usage: $0 <github-repository-url>"
    echo ""
    echo "Examples:"
    echo "  $0 https://github.com/user/simple-app.git"
    echo "  $0 https://github.com/user/complex-microservice.git"
    echo ""
    echo "Features:"
    echo "  - Automatic detection of project complexity"
    echo "  - Chooses between simple Docker or Docker Compose deployment"
    echo "  - Supports Node.js, Python, Go, Java, Rust, and generic projects"
    echo "  - Auto-generates Dockerfiles and docker-compose.yml files"
    echo "  - Includes resource limits, health checks, and timeouts"
    echo "  - Automatic cleanup on exit"
    echo ""
    echo "Configuration:"
    echo "  Edit $CONFIG_FILE to customize settings"
    echo ""
    echo "Current settings:"
    echo "  Timeout: ${TIMEOUT_MINUTES} minutes"
    echo "  Memory limit: ${MEMORY_LIMIT}"
    echo "  CPU limit: ${CPU_LIMIT}"
    echo "  Temp directory: ${TEMP_DIR}"
    echo "  Log file: ${LOG_FILE}"
}

# Validate input
if [[ $# -eq 0 ]]; then
    usage
    exit 1
fi

if [[ "$1" == "-h" ]] || [[ "$1" == "--help" ]]; then
    usage
    exit 0
fi

# Validate GitHub URL
if [[ ! "$1" =~ ^https://github\.com/ ]]; then
    error "Invalid GitHub URL. Please provide a valid GitHub repository URL."
    usage
    exit 1
fi

# Run main function
main "$1"
