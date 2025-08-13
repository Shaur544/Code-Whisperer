#!/bin/bash

# Intelligent Port Router
# Detects service entry points and maps container ports to available host ports

set -euo pipefail

# Port range for host port allocation
MIN_PORT=3000
MAX_PORT=9000

# Default ports by technology
declare -A DEFAULT_PORTS=(
    ["node"]="3000"
    ["python"]="8000"
    ["go"]="8080"
    ["java"]="8080"
    ["rust"]="8080"
    ["generic"]="8080"
    ["nginx"]="80"
    ["apache"]="80"
)

# Colors for output
RED='\033[0;31m'
GREEN='\033[0;32m'
YELLOW='\033[1;33m'
BLUE='\033[0;34m'
NC='\033[0m' # No Color

log() {
    echo -e "${BLUE}[PORT-ROUTER]${NC} $1" >&2
}

error() {
    echo -e "${RED}[PORT-ROUTER ERROR]${NC} $1" >&2
}

success() {
    echo -e "${GREEN}[PORT-ROUTER SUCCESS]${NC} $1" >&2
}

warning() {
    echo -e "${YELLOW}[PORT-ROUTER WARNING]${NC} $1" >&2
}

# Find next available port
find_available_port() {
    local start_port=${1:-$MIN_PORT}
    
    for ((port=start_port; port<=MAX_PORT; port++)); do
        if ! lsof -i :$port >/dev/null 2>&1; then
            echo $port
            return 0
        fi
    done
    
    error "No available ports found in range $start_port-$MAX_PORT"
    return 1
}

# Detect tech stack and entry points
detect_tech_stack() {
    local repo_path="$1"
    local tech_stack=()
    local entry_points=()
    
    # Node.js detection
    if [[ -f "${repo_path}/package.json" ]]; then
        tech_stack+=("Node.js")
        
        # Check for start script
        if grep -q '"start"' "${repo_path}/package.json"; then
            local start_script=$(grep -A1 '"start"' "${repo_path}/package.json" | tail -1 | sed 's/.*"start"[[:space:]]*:[[:space:]]*"\([^"]*\)".*/\1/')
            log "Found start script: $start_script"
            
            # Extract port from start script
            if [[ "$start_script" =~ --port[[:space:]]*([0-9]+) ]]; then
                entry_points+=("${BASH_REMATCH[1]}")
            elif [[ "$start_script" =~ -p[[:space:]]*([0-9]+) ]]; then
                entry_points+=("${BASH_REMATCH[1]}")
            fi
        fi
        
        # Check for React/Next.js
        if grep -q '"react"' "${repo_path}/package.json"; then
            tech_stack+=("React")
        fi
        if grep -q '"next"' "${repo_path}/package.json"; then
            tech_stack+=("Next.js")
        fi
        if grep -q '"express"' "${repo_path}/package.json"; then
            tech_stack+=("Express")
        fi
        if grep -q '"fastify"' "${repo_path}/package.json"; then
            tech_stack+=("Fastify")
        fi
        
        # Check common entry point files
        for file in server.js app.js index.js main.js; do
            if [[ -f "${repo_path}/$file" ]]; then
                log "Checking $file for port configuration"
                # Look for listen calls
                if grep -E "(listen|port)" "${repo_path}/$file" | grep -oE '[0-9]+' | head -1 | read -r port; then
                    if [[ $port -ge 1024 && $port -le 65535 ]]; then
                        entry_points+=("$port")
                    fi
                fi
            fi
        done
    fi
    
    # Python detection
    if [[ -f "${repo_path}/requirements.txt" ]] || [[ -f "${repo_path}/pyproject.toml" ]] || [[ -f "${repo_path}/setup.py" ]]; then
        tech_stack+=("Python")
        
        # Check for specific frameworks
        if grep -q "flask" "${repo_path}/requirements.txt" 2>/dev/null || grep -q "flask" "${repo_path}/pyproject.toml" 2>/dev/null; then
            tech_stack+=("Flask")
        fi
        if grep -q "django" "${repo_path}/requirements.txt" 2>/dev/null || grep -q "django" "${repo_path}/pyproject.toml" 2>/dev/null; then
            tech_stack+=("Django")
        fi
        if grep -q "fastapi" "${repo_path}/requirements.txt" 2>/dev/null || grep -q "fastapi" "${repo_path}/pyproject.toml" 2>/dev/null; then
            tech_stack+=("FastAPI")
        fi
        if grep -q "uvicorn" "${repo_path}/requirements.txt" 2>/dev/null || grep -q "uvicorn" "${repo_path}/pyproject.toml" 2>/dev/null; then
            tech_stack+=("Uvicorn")
        fi
        
        # Check common Python entry point files
        for file in app.py main.py server.py wsgi.py; do
            if [[ -f "${repo_path}/$file" ]]; then
                log "Checking $file for port configuration"
                # Look for uvicorn.run, app.run, or similar
                if grep -E "(uvicorn\.run|app\.run|run_server)" "${repo_path}/$file" | grep -oE 'port[[:space:]]*=[[:space:]]*[0-9]+' | grep -oE '[0-9]+' | head -1 | read -r port; then
                    if [[ $port -ge 1024 && $port -le 65535 ]]; then
                        entry_points+=("$port")
                    fi
                fi
                
                # Look for Flask app.run()
                if grep -E "app\.run\(" "${repo_path}/$file" | grep -oE 'port[[:space:]]*=[[:space:]]*[0-9]+' | grep -oE '[0-9]+' | head -1 | read -r port; then
                    if [[ $port -ge 1024 && $port -le 65535 ]]; then
                        entry_points+=("$port")
                    fi
                fi
            fi
        done
    fi
    
    # Go detection
    if [[ -f "${repo_path}/go.mod" ]]; then
        tech_stack+=("Go")
        
        # Check for popular Go frameworks
        if grep -q "gin" "${repo_path}/go.mod"; then
            tech_stack+=("Gin")
        fi
        if grep -q "echo" "${repo_path}/go.mod"; then
            tech_stack+=("Echo")
        fi
        if grep -q "fiber" "${repo_path}/go.mod"; then
            tech_stack+=("Fiber")
        fi
        
        # Check Go files for listen calls
        find "${repo_path}" -name "*.go" -type f | while read -r file; do
            if grep -E "(ListenAndServe|Listen)" "$file" | grep -oE ':[0-9]+' | head -1 | sed 's/://' | read -r port; then
                if [[ $port -ge 1024 && $port -le 65535 ]]; then
                    entry_points+=("$port")
                fi
            fi
        done
    fi
    
    # Java detection
    if [[ -f "${repo_path}/pom.xml" ]]; then
        tech_stack+=("Java")
        
        # Check for Spring Boot
        if grep -q "spring-boot" "${repo_path}/pom.xml"; then
            tech_stack+=("Spring Boot")
        fi
        
        # Check application.properties or application.yml
        if [[ -f "${repo_path}/src/main/resources/application.properties" ]]; then
            if grep -E "server\.port" "${repo_path}/src/main/resources/application.properties" | grep -oE '[0-9]+' | head -1 | read -r port; then
                if [[ $port -ge 1024 && $port -le 65535 ]]; then
                    entry_points+=("$port")
                fi
            fi
        fi
        
        if [[ -f "${repo_path}/src/main/resources/application.yml" ]]; then
            if grep -A1 "server:" "${repo_path}/src/main/resources/application.yml" | grep "port:" | grep -oE '[0-9]+' | head -1 | read -r port; then
                if [[ $port -ge 1024 && $port -le 65535 ]]; then
                    entry_points+=("$port")
                fi
            fi
        fi
    fi
    
    # Rust detection
    if [[ -f "${repo_path}/Cargo.toml" ]]; then
        tech_stack+=("Rust")
        
        # Check for popular Rust frameworks
        if grep -q "actix-web" "${repo_path}/Cargo.toml"; then
            tech_stack+=("Actix Web")
        fi
        if grep -q "warp" "${repo_path}/Cargo.toml"; then
            tech_stack+=("Warp")
        fi
        if grep -q "rocket" "${repo_path}/Cargo.toml"; then
            tech_stack+=("Rocket")
        fi
        
        # Check Rust files for bind calls
        find "${repo_path}" -name "*.rs" -type f | while read -r file; do
            if grep -E "(bind|listen)" "$file" | grep -oE '[0-9]+\.[0-9]+\.[0-9]+\.[0-9]+:[0-9]+' | grep -oE '[0-9]+$' | head -1 | read -r port; then
                if [[ $port -ge 1024 && $port -le 65535 ]]; then
                    entry_points+=("$port")
                fi
            fi
        done
    fi
    
    # Frontend detection
    if [[ -f "${repo_path}/package.json" ]]; then
        if grep -q '"react"' "${repo_path}/package.json" && [[ -d "${repo_path}/src" ]]; then
            tech_stack+=("React App")
        fi
        if grep -q '"@angular/core"' "${repo_path}/package.json"; then
            tech_stack+=("Angular")
        fi
        if grep -q '"vue"' "${repo_path}/package.json"; then
            tech_stack+=("Vue.js")
        fi
        if grep -q '"svelte"' "${repo_path}/package.json"; then
            tech_stack+=("Svelte")
        fi
    fi
    
    # Static site detection
    if [[ -f "${repo_path}/index.html" ]] || [[ -d "${repo_path}/public" && -f "${repo_path}/public/index.html" ]]; then
        tech_stack+=("Static Site")
    fi
    
    # Docker detection
    if [[ -f "${repo_path}/Dockerfile" ]]; then
        tech_stack+=("Docker")
    fi
    
    # Database detection
    if [[ -f "${repo_path}/docker-compose.yml" ]]; then
        if grep -q "postgres" "${repo_path}/docker-compose.yml"; then
            tech_stack+=("PostgreSQL")
        fi
        if grep -q "mysql" "${repo_path}/docker-compose.yml"; then
            tech_stack+=("MySQL")
        fi
        if grep -q "redis" "${repo_path}/docker-compose.yml"; then
            tech_stack+=("Redis")
        fi
        if grep -q "mongodb" "${repo_path}/docker-compose.yml"; then
            tech_stack+=("MongoDB")
        fi
    fi
    
    # Remove duplicates and create comma-separated list
    local unique_tech_stack=($(printf "%s\n" "${tech_stack[@]}" | sort -u))
    local tech_stack_str=$(IFS=', '; echo "${unique_tech_stack[*]}")
    
    # Remove duplicates from entry points
    local unique_entry_points=($(printf "%s\n" "${entry_points[@]}" | sort -u -n))
    
    # If no specific ports found, use default based on detected technology
    if [[ ${#unique_entry_points[@]} -eq 0 ]]; then
        if [[ " ${tech_stack[*]} " =~ " Node.js " ]]; then
            unique_entry_points+=("${DEFAULT_PORTS[node]}")
        elif [[ " ${tech_stack[*]} " =~ " Python " ]]; then
            unique_entry_points+=("${DEFAULT_PORTS[python]}")
        elif [[ " ${tech_stack[*]} " =~ " Go " ]]; then
            unique_entry_points+=("${DEFAULT_PORTS[go]}")
        elif [[ " ${tech_stack[*]} " =~ " Java " ]]; then
            unique_entry_points+=("${DEFAULT_PORTS[java]}")
        elif [[ " ${tech_stack[*]} " =~ " Rust " ]]; then
            unique_entry_points+=("${DEFAULT_PORTS[rust]}")
        else
            unique_entry_points+=("${DEFAULT_PORTS[generic]}")
        fi
    fi
    
    # Create JSON output
    local ports_json=""
    for port in "${unique_entry_points[@]}"; do
        if [[ -n "$ports_json" ]]; then
            ports_json+=", "
        fi
        ports_json+="\"$port\""
    done
    
    cat << EOF
{
  "tech_stack": "$tech_stack_str",
  "detected_ports": [$ports_json],
  "entry_points": [${ports_json}]
}
EOF
}

# Generate port mappings for Docker
generate_port_mappings() {
    local repo_path="$1"
    local container_name="$2"
    
    log "Generating port mappings for $container_name"
    
    # Get tech stack info
    local tech_info=$(detect_tech_stack "$repo_path")
    local detected_ports=($(echo "$tech_info" | grep -o '"detected_ports": \[[^]]*\]' | grep -o '[0-9]\+'))
    
    local port_mappings=()
    local preview_urls=()
    
    # Generate mappings for each detected port
    for container_port in "${detected_ports[@]}"; do
        local host_port
        if ! host_port=$(find_available_port); then
            error "Could not find available port for container port $container_port"
            continue
        fi
        
        port_mappings+=("-p" "${host_port}:${container_port}")
        preview_urls+=("http://localhost:${host_port}")
        
        success "Mapped container port $container_port to host port $host_port"
    done
    
    # Create results JSON
    local mappings_json=""
    for mapping in "${port_mappings[@]}"; do
        if [[ "$mapping" != "-p" ]]; then
            if [[ -n "$mappings_json" ]]; then
                mappings_json+=", "
            fi
            mappings_json+="\"$mapping\""
        fi
    done
    
    local urls_json=""
    for url in "${preview_urls[@]}"; do
        if [[ -n "$urls_json" ]]; then
            urls_json+=", "
        fi
        urls_json+="\"$url\""
    done
    
    cat << EOF
{
  "tech_stack": $(echo "$tech_info" | grep -o '"tech_stack": "[^"]*"'),
  "port_mappings": [$mappings_json],
  "preview_urls": [$urls_json],
  "detected_ports": $(echo "$tech_info" | grep -o '"detected_ports": \[[^]]*\]')
}
EOF
}

# Main function
main() {
    local action="$1"
    local repo_path="$2"
    local container_name="${3:-}"
    
    case "$action" in
        "detect")
            detect_tech_stack "$repo_path"
            ;;
        "generate-mappings")
            generate_port_mappings "$repo_path" "$container_name"
            ;;
        *)
            echo "Usage: $0 {detect|generate-mappings} <repo_path> [container_name]"
            exit 1
            ;;
    esac
}

# Run main function if script is executed directly
if [[ "${BASH_SOURCE[0]}" == "${0}" ]]; then
    main "$@"
fi
