#!/bin/bash

# Deployment API Wrapper
# Provides a simple API interface for the deployment orchestrator

set -euo pipefail

# Script directory
SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"

# API response helpers
api_success() {
    local message="$1"
    local data="${2:-{}}"
    cat << EOF
{
  "success": true,
  "message": "$message",
  "data": $data,
  "timestamp": "$(date -u +%Y-%m-%dT%H:%M:%SZ)"
}
EOF
}

api_error() {
    local message="$1"
    local error_code="${2:-500}"
    cat << EOF
{
  "success": false,
  "error": "$message",
  "error_code": $error_code,
  "timestamp": "$(date -u +%Y-%m-%dT%H:%M:%SZ)"
}
EOF
}

# Deploy repository endpoint
deploy_repository() {
    local repo_url="$1"
    local repo_name
    
    # Extract repository name from URL
    repo_name=$(basename "$repo_url" .git)
    
    # Validate GitHub URL
    if [[ ! "$repo_url" =~ ^https://github\.com/ ]]; then
        api_error "Invalid GitHub URL. Please provide a valid GitHub repository URL." 400
        return 1
    fi
    
    # Check if deployment is already running
    if docker ps --filter "name=deploy-$repo_name" --format '{{.Names}}' | grep -q "^deploy-$repo_name$"; then
        api_error "Deployment already running for repository: $repo_name" 409
        return 1
    fi
    
    # Create temporary log file for this deployment
    local deploy_log="/tmp/deploy-${repo_name}-$(date +%s).log"
    
    # Run deployment and capture output
    local deployment_output
    local exit_code=0
    
    # Redirect all deployment output to log file
    if ! deployment_output=$("${SCRIPT_DIR}/deploy.sh" "$repo_url" 2>&1 | tee "$deploy_log"); then
        exit_code=$?
    fi
    
    # Extract API response from deployment output
    local api_response
    if api_response=$(echo "$deployment_output" | sed -n '/=== API_RESPONSE_START ===/,/=== API_RESPONSE_END ===/p' | sed '1d;$d'); then
        if [[ -n "$api_response" ]]; then
            echo "$api_response"
            return 0
        fi
    fi
    
    # If no API response found, generate error response
    if [[ $exit_code -ne 0 ]]; then
        local error_msg="Deployment failed"
        if [[ -n "$deployment_output" ]]; then
            error_msg=$(echo "$deployment_output" | tail -5 | tr '\n' ' ')
        fi
        api_error "$error_msg" 500
        return 1
    fi
    
    # Fallback success response
    api_success "Deployment completed but no detailed response available" '{}'
}

# Get deployment status
get_deployment_status() {
    local repo_name="$1"
    local container_name="deploy-$repo_name"
    
    # Check if container exists and is running
    if docker ps --filter "name=$container_name" --format '{{.Names}}' | grep -q "^$container_name$"; then
        # Container is running
        local container_info
        container_info=$(docker ps --filter "name=$container_name" --format '{{.Status}}\t{{.Ports}}')
        
        local status=$(echo "$container_info" | cut -f1)
        local ports=$(echo "$container_info" | cut -f2)
        
        api_success "Deployment is running" "$(cat << EOF
{
  "repository": "$repo_name",
  "container_name": "$container_name",
  "status": "running",
  "container_status": "$status",
  "ports": "$ports"
}
EOF
)"
    elif docker ps -a --filter "name=$container_name" --format '{{.Names}}' | grep -q "^$container_name$"; then
        # Container exists but is not running
        local container_info
        container_info=$(docker ps -a --filter "name=$container_name" --format '{{.Status}}')
        
        api_success "Deployment container exists but is not running" "$(cat << EOF
{
  "repository": "$repo_name",
  "container_name": "$container_name",
  "status": "stopped",
  "container_status": "$container_info"
}
EOF
)"
    else
        # No container found
        api_error "No deployment found for repository: $repo_name" 404
        return 1
    fi
}

# Stop deployment
stop_deployment() {
    local repo_name="$1"
    local container_name="deploy-$repo_name"
    
    if docker ps --filter "name=$container_name" --format '{{.Names}}' | grep -q "^$container_name$"; then
        if docker stop "$container_name" >/dev/null 2>&1; then
            api_success "Deployment stopped successfully" "$(cat << EOF
{
  "repository": "$repo_name",
  "container_name": "$container_name",
  "action": "stopped"
}
EOF
)"
        else
            api_error "Failed to stop deployment for repository: $repo_name" 500
            return 1
        fi
    else
        api_error "No running deployment found for repository: $repo_name" 404
        return 1
    fi
}

# List all deployments
list_deployments() {
    local containers
    containers=$(docker ps --filter "name=deploy-" --format '{{.Names}}\t{{.Status}}\t{{.Ports}}')
    
    if [[ -z "$containers" ]]; then
        api_success "No active deployments found" "[]"
        return 0
    fi
    
    local deployments_json="["
    local first=true
    
    while IFS=$'\t' read -r name status ports; do
        local repo_name=${name#deploy-}
        
        if [[ "$first" == true ]]; then
            first=false
        else
            deployments_json+=","
        fi
        
        deployments_json+="$(cat << EOF
{
  "repository": "$repo_name",
  "container_name": "$name",
  "status": "running",
  "container_status": "$status",
  "ports": "$ports"
}
EOF
)"
    done <<< "$containers"
    
    deployments_json+="]"
    
    api_success "Active deployments retrieved" "$deployments_json"
}

# Detect tech stack for a repository
detect_tech_stack() {
    local repo_url="$1"
    local repo_name
    
    # Extract repository name from URL
    repo_name=$(basename "$repo_url" .git)
    
    # Validate GitHub URL
    if [[ ! "$repo_url" =~ ^https://github\.com/ ]]; then
        api_error "Invalid GitHub URL. Please provide a valid GitHub repository URL." 400
        return 1
    fi
    
    # Create temporary directory for analysis
    local temp_dir="/tmp/tech-stack-${repo_name}-$(date +%s)"
    mkdir -p "$temp_dir"
    
    # Clone repository for analysis
    if ! git clone --depth 1 "$repo_url" "$temp_dir" >/dev/null 2>&1; then
        api_error "Failed to clone repository for analysis" 500
        rm -rf "$temp_dir"
        return 1
    fi
    
    # Run tech stack detection
    local tech_info
    if tech_info=$("${SCRIPT_DIR}/port-router.sh" detect "$temp_dir" 2>/dev/null); then
        # Clean up
        rm -rf "$temp_dir"
        
        api_success "Tech stack detected successfully" "$tech_info"
    else
        # Clean up
        rm -rf "$temp_dir"
        
        api_error "Failed to detect tech stack" 500
        return 1
    fi
}

# Health check endpoint
health_check() {
    local docker_status="unknown"
    local git_status="unknown"
    
    if command -v docker >/dev/null 2>&1; then
        if docker info >/dev/null 2>&1; then
            docker_status="running"
        else
            docker_status="not_running"
        fi
    else
        docker_status="not_installed"
    fi
    
    if command -v git >/dev/null 2>&1; then
        git_status="installed"
    else
        git_status="not_installed"
    fi
    
    local overall_status="healthy"
    if [[ "$docker_status" != "running" ]] || [[ "$git_status" != "installed" ]]; then
        overall_status="unhealthy"
    fi
    
    api_success "Health check completed" "$(cat << EOF
{
  "status": "$overall_status",
  "docker": "$docker_status",
  "git": "$git_status",
  "version": "1.0.0"
}
EOF
)"
}

# Main API handler
main() {
    local action="$1"
    local param="${2:-}"
    
    case "$action" in
        "deploy")
            if [[ -z "$param" ]]; then
                api_error "Repository URL is required" 400
                exit 1
            fi
            deploy_repository "$param"
            ;;
        "status")
            if [[ -z "$param" ]]; then
                api_error "Repository name is required" 400
                exit 1
            fi
            get_deployment_status "$param"
            ;;
        "stop")
            if [[ -z "$param" ]]; then
                api_error "Repository name is required" 400
                exit 1
            fi
            stop_deployment "$param"
            ;;
        "list")
            list_deployments
            ;;
        "detect")
            if [[ -z "$param" ]]; then
                api_error "Repository URL is required" 400
                exit 1
            fi
            detect_tech_stack "$param"
            ;;
        "health")
            health_check
            ;;
        *)
            api_error "Invalid action. Available actions: deploy, status, stop, list, detect, health" 400
            exit 1
            ;;
    esac
}

# Usage information
usage() {
    cat << EOF
Deployment API - JSON API for GitHub repository deployment

Usage: $0 <action> [parameter]

Actions:
  deploy <repo_url>     - Deploy a GitHub repository
  status <repo_name>    - Get deployment status
  stop <repo_name>      - Stop a deployment
  list                  - List all active deployments
  detect <repo_url>     - Detect tech stack of a repository
  health               - Check system health

Examples:
  $0 deploy https://github.com/user/repo.git
  $0 status repo
  $0 stop repo
  $0 list
  $0 detect https://github.com/user/repo.git
  $0 health

All responses are in JSON format.
EOF
}

# Handle command line arguments
if [[ $# -eq 0 ]]; then
    usage
    exit 1
fi

if [[ "$1" == "-h" ]] || [[ "$1" == "--help" ]]; then
    usage
    exit 0
fi

# Run main function
main "$@"
