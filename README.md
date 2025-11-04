# Deployment Orchestrator

An automated deployment system that clones GitHub repositories, builds them in isolated Docker containers, and runs them with resource limits, health checks, and automatic cleanup.

## Features

- ✅ **Automatic Project Detection**: Intelligently detects project type (Node.js, Python, Go, Java, Rust, etc.)
- ✅ **Smart Deployment Strategy**: Chooses between simple Docker or Docker Compose based on complexity
- ✅ **Auto-Generated Dockerfiles**: Creates optimized Dockerfiles when none exist
- ✅ **Multi-Service Support**: Automatically sets up databases (PostgreSQL, MySQL, Redis, MongoDB)
- ✅ **Resource Limits**: Enforces CPU and memory limits to prevent runaway processes
- ✅ **Health Checks**: Monitors container health and application status
- ✅ **Timeout Protection**: 10-minute timeout to guard against hanging processes
- ✅ **Automatic Cleanup**: Removes containers and images on exit
- ✅ **Comprehensive Logging**: Detailed logs with timestamps and color coding
- ✅ **Configurable Settings**: Extensive configuration options via environment file

- ## Why Use Deployment Orchestrator?

Deploying GitHub repositories in isolated, reproducible environments can be time-consuming and error-prone — especially when projects span multiple languages or services. This tool abstracts away the complexity and handles it for you — with **zero config** required.

Perfect for:
- 🔁 Rapid testing of open-source projects  
- ⚙️ CI/CD demo deployments  
- 🛠️ Isolated microservice builds  
- 🧪 Sandbox deployments with built-in safety limits  


## Quick Start

1. **Make sure Docker is running**:
   ```bash
   docker --version
   docker info
   ```

2. **Deploy a simple repository**:
   ```bash
   ./deploy.sh https://github.com/user/simple-app.git
   ```

3. **Deploy a complex application**:
   ```bash
   ./deploy.sh https://github.com/user/microservice-app.git
   ```

The orchestrator will automatically:
- Clone the repository
- Analyze project complexity
- Choose appropriate deployment strategy
- Generate necessary configuration files
- Build and run containers
- Monitor the deployment
- Clean up resources after timeout

## File Structure

```
deployment-orchestrator/
├── deploy.sh                          # Main entry point
├── deploy-orchestrator.sh             # Simple Docker deployment
├── deploy-orchestrator-compose.sh     # Docker Compose deployment
├── deploy-config.env                  # Configuration file
└── README.md                         # This file
```

## Configuration

Edit `deploy-config.env` to customize the deployment behavior:

```bash
# Timeout settings
TIMEOUT_MINUTES=10

# Resource limits
MEMORY_LIMIT=512m
CPU_LIMIT=1.0

# Database service limits
DB_MEMORY_LIMIT=256m
DB_CPU_LIMIT=0.5

# Paths
TEMP_DIR=/tmp/deploy-orchestrator
LOG_FILE=/tmp/deploy-orchestrator.log
```

## Supported Project Types

### Automatically Detected Languages/Frameworks

| Language/Framework | Detection Method | Generated Dockerfile |
|-------------------|------------------|---------------------|
| **Node.js** | `package.json` | Multi-stage build with npm ci |
| **Python** | `requirements.txt`, `pyproject.toml`, `setup.py` | Python 3.11 slim with pip install |
| **Go** | `go.mod` | Multi-stage build with Go 1.21 |
| **Java** | `pom.xml` | Maven build with OpenJDK 17 |
| **Rust** | `Cargo.toml` | Multi-stage build with Rust 1.75 |
| **Generic** | Fallback | Alpine Linux with basic tools |

### Database Services (Docker Compose)

The orchestrator automatically detects and sets up these services:

- **PostgreSQL 15** (detected by: `postgres`, `postgresql` keywords)
- **MySQL 8.0** (detected by: `mysql`, `mariadb` keywords)
- **Redis 7** (detected by: `redis` keywords)
- **MongoDB 7** (detected by: `mongo`, `mongodb` keywords)

## Deployment Strategies

### Simple Docker Deployment

Used for simple applications without external dependencies:

```bash
./deploy-orchestrator.sh https://github.com/user/simple-app.git
```

Features:
- Single container deployment
- Basic resource limits
- Port mapping
- Health checks
- Auto-cleanup

### Docker Compose Deployment

Used for complex applications with multiple services:

```bash
./deploy-orchestrator-compose.sh https://github.com/user/complex-app.git
```

Features:
- Multi-container orchestration
- Service dependencies
- Volume management
- Network isolation
- Health checks for all services

### Automatic Strategy Selection

The main script automatically chooses the strategy based on:

- Existing `docker-compose.yml` files
- Database dependency detection
- Microservices structure
- Monorepo indicators
- CI/CD configurations

## Usage Examples

### Basic Usage

```bash
# Deploy a simple Node.js app
./deploy.sh https://github.com/user/express-app.git

# Deploy a Python Flask app
./deploy.sh https://github.com/user/flask-api.git

# Deploy a Go web service
./deploy.sh https://github.com/user/go-service.git
```

### With Custom Configuration

```bash
# Edit configuration first
vim deploy-config.env

# Then deploy
./deploy.sh https://github.com/user/my-app.git
```

### Direct Script Usage

```bash
# Force simple Docker deployment
./deploy-orchestrator.sh https://github.com/user/app.git

# Force Docker Compose deployment
./deploy-orchestrator-compose.sh https://github.com/user/app.git
```

## Monitoring and Logs

### Real-time Monitoring

The orchestrator provides real-time feedback:

```
[2024-01-15 14:30:15] Starting deployment for repository: my-app
[2024-01-15 14:30:20] Repository cloned successfully
[2024-01-15 14:30:25] Generated Node.js Dockerfile
[2024-01-15 14:30:45] Docker image built successfully
[2024-01-15 14:30:50] Container started successfully
[2024-01-15 14:31:00] Progress: 1/10 minutes elapsed, 9 minutes remaining
```

### Log Files

Detailed logs are saved to `/tmp/deploy-orchestrator.log`:

```bash
# View logs in real-time
tail -f /tmp/deploy-orchestrator.log

# View specific deployment
grep "my-app" /tmp/deploy-orchestrator.log
```

### Container Status

Check running containers:

```bash
# List all deployment containers
docker ps --filter "name=deploy-"

# View specific container logs
docker logs deploy-my-app

# Check resource usage
docker stats deploy-my-app
```

## Security Features

### Resource Limits

All containers are constrained by:
- **CPU**: 1.0 core maximum
- **Memory**: 512MB maximum
- **Timeout**: 10 minutes maximum runtime

### Network Isolation

- Containers run in isolated networks
- No access to host network by default
- Database services are not exposed externally

### Image Security

- Uses official base images
- Multi-stage builds for compiled languages
- Minimal attack surface with Alpine Linux
- Regular security updates

## Troubleshooting

### Common Issues

1. **Docker daemon not running**
   ```bash
   # Start Docker Desktop or Docker daemon
   sudo systemctl start docker  # Linux
   # or restart Docker Desktop    # macOS/Windows
   ```

2. **Permission denied**
   ```bash
   chmod +x deploy.sh
   chmod +x deploy-orchestrator.sh
   chmod +x deploy-orchestrator-compose.sh
   ```

3. **Port conflicts**
   ```bash
   # Kill conflicting processes
   lsof -ti:3000 | xargs kill -9
   ```

4. **Out of disk space**
   ```bash
   # Clean up Docker resources
   docker system prune -a
   ```

### Debug Mode

Enable verbose logging:

```bash
# Set debug mode in config
LOG_LEVEL=DEBUG

# Or run with bash debug
bash -x deploy.sh https://github.com/user/app.git
```

### Manual Cleanup

If automatic cleanup fails:

```bash
# Stop all deployment containers
docker ps --filter "name=deploy-" -q | xargs docker stop

# Remove all deployment containers
docker ps -a --filter "name=deploy-" -q | xargs docker rm

# Remove deployment images
docker images --filter "reference=deploy-*" -q | xargs docker rmi

# Clean up temporary files
rm -rf /tmp/deploy-orchestrator
```

## Advanced Configuration

### Custom Dockerfile Templates

Create custom Dockerfile templates in `./templates/`:

```bash
mkdir -p templates
cat > templates/node.Dockerfile << 'EOF'
FROM node:18-alpine
WORKDIR /app
COPY package*.json ./
RUN npm ci --only=production
COPY . .
EXPOSE 3000
CMD ["npm", "start"]
EOF
```

### Custom Docker Compose Templates

Override default docker-compose.yml generation:

```bash
# Place custom docker-compose.yml in repository root
# It will be detected and used automatically
```

### Environment Variables

Override configuration via environment variables:

```bash
export TIMEOUT_MINUTES=20
export MEMORY_LIMIT=1g
export CPU_LIMIT=2.0
./deploy.sh https://github.com/user/app.git
```

### Notification Hooks

Set up notifications in `deploy-config.env`:

```bash
SLACK_WEBHOOK_URL=https://hooks.slack.com/services/...
DISCORD_WEBHOOK_URL=https://discord.com/api/webhooks/...
EMAIL_RECIPIENT=admin@example.com
```

## System Requirements

### Minimum Requirements

- **OS**: macOS, Linux, or Windows with WSL2
- **RAM**: 4GB available memory
- **Storage**: 2GB free disk space
- **Docker**: 20.10.0 or later
- **Git**: 2.0 or later

### Recommended Requirements

- **OS**: macOS 10.15+ or Ubuntu 20.04+
- **RAM**: 8GB available memory
- **Storage**: 10GB free disk space
- **Docker**: 24.0.0 or later
- **Docker Compose**: 2.0.0 or later

## Performance Optimization

### Resource Tuning

Adjust limits based on your system:

```bash
# For powerful machines
MEMORY_LIMIT=2g
CPU_LIMIT=4.0

# For constrained environments
MEMORY_LIMIT=256m
CPU_LIMIT=0.5
```

### Parallel Deployments

The orchestrator supports running multiple deployments:

```bash
# Run multiple deployments in parallel
./deploy.sh https://github.com/user/app1.git &
./deploy.sh https://github.com/user/app2.git &
./deploy.sh https://github.com/user/app3.git &
wait
```

## Contributing

1. Fork the repository
2. Create a feature branch
3. Make your changes
4. Test thoroughly
5. Submit a pull request

## License

This project is licensed under the MIT License.

## Support

For issues and questions:
- Check the troubleshooting section
- Review logs in `/tmp/deploy-orchestrator.log`
- Create an issue in the repository

---

**Happy Deploying! 🚀**
