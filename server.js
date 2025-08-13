const express = require('express');
const { spawn } = require('child_process');
const path = require('path');
const fs = require('fs');

const app = express();
const PORT = process.env.PORT || 3000;

// Middleware
app.use(express.json());
app.use(express.static('.'));

// CORS middleware
app.use((req, res, next) => {
    res.header('Access-Control-Allow-Origin', '*');
    res.header('Access-Control-Allow-Methods', 'GET, POST, PUT, DELETE, OPTIONS');
    res.header('Access-Control-Allow-Headers', 'Origin, X-Requested-With, Content-Type, Accept, Authorization');
    
    if (req.method === 'OPTIONS') {
        res.sendStatus(200);
    } else {
        next();
    }
});

// Helper function to execute shell commands
function execDeploymentAPI(action, param = '') {
    return new Promise((resolve, reject) => {
        const scriptPath = path.join(__dirname, 'deploy-api.sh');
        const args = param ? [action, param] : [action];
        
        const child = spawn('bash', [scriptPath, ...args], {
            stdio: ['pipe', 'pipe', 'pipe'],
            env: process.env
        });
        
        let stdout = '';
        let stderr = '';
        
        child.stdout.on('data', (data) => {
            stdout += data.toString();
        });
        
        child.stderr.on('data', (data) => {
            stderr += data.toString();
        });
        
        child.on('close', (code) => {
            if (code === 0) {
                try {
                    const result = JSON.parse(stdout);
                    resolve(result);
                } catch (error) {
                    resolve({
                        success: false,
                        error: 'Failed to parse response',
                        raw_output: stdout
                    });
                }
            } else {
                resolve({
                    success: false,
                    error: `Command failed with exit code ${code}`,
                    stderr: stderr,
                    stdout: stdout
                });
            }
        });
        
        child.on('error', (error) => {
            resolve({
                success: false,
                error: error.message
            });
        });
    });
}

// API Routes

// Deploy repository
app.post('/api/deploy', async (req, res) => {
    const { repoUrl } = req.body;
    
    if (!repoUrl) {
        return res.status(400).json({
            success: false,
            error: 'Repository URL is required'
        });
    }
    
    try {
        const result = await execDeploymentAPI('deploy', repoUrl);
        res.json(result);
    } catch (error) {
        res.status(500).json({
            success: false,
            error: error.message
        });
    }
});

// Get deployment status
app.get('/api/status/:repoName', async (req, res) => {
    const { repoName } = req.params;
    
    try {
        const result = await execDeploymentAPI('status', repoName);
        res.json(result);
    } catch (error) {
        res.status(500).json({
            success: false,
            error: error.message
        });
    }
});

// Stop deployment
app.post('/api/stop/:repoName', async (req, res) => {
    const { repoName } = req.params;
    
    try {
        const result = await execDeploymentAPI('stop', repoName);
        res.json(result);
    } catch (error) {
        res.status(500).json({
            success: false,
            error: error.message
        });
    }
});

// List all deployments
app.get('/api/deployments', async (req, res) => {
    try {
        const result = await execDeploymentAPI('list');
        res.json(result);
    } catch (error) {
        res.status(500).json({
            success: false,
            error: error.message
        });
    }
});

// Detect tech stack
app.post('/api/detect', async (req, res) => {
    const { repoUrl } = req.body;
    
    if (!repoUrl) {
        return res.status(400).json({
            success: false,
            error: 'Repository URL is required'
        });
    }
    
    try {
        const result = await execDeploymentAPI('detect', repoUrl);
        res.json(result);
    } catch (error) {
        res.status(500).json({
            success: false,
            error: error.message
        });
    }
});

// Health check
app.get('/api/health', async (req, res) => {
    try {
        const result = await execDeploymentAPI('health');
        res.json(result);
    } catch (error) {
        res.status(500).json({
            success: false,
            error: error.message
        });
    }
});

// Serve frontend
app.get('/', (req, res) => {
    res.sendFile(path.join(__dirname, 'frontend-integrator.html'));
});

// WebSocket support for real-time logs (future enhancement)
app.get('/api/logs/:repoName', (req, res) => {
    const { repoName } = req.params;
    const logFile = `/tmp/deploy-${repoName}.log`;
    
    res.setHeader('Content-Type', 'text/plain');
    res.setHeader('Cache-Control', 'no-cache');
    
    if (fs.existsSync(logFile)) {
        const stream = fs.createReadStream(logFile);
        stream.pipe(res);
    } else {
        res.status(404).send('Log file not found');
    }
});

// Error handling middleware
app.use((error, req, res, next) => {
    console.error('Server error:', error);
    res.status(500).json({
        success: false,
        error: 'Internal server error'
    });
});

// Start server
app.listen(PORT, () => {
    console.log(`🚀 Deployment server running on http://localhost:${PORT}`);
    console.log(`📊 API endpoints available at http://localhost:${PORT}/api/`);
    console.log(`🌐 Frontend available at http://localhost:${PORT}`);
});

// Graceful shutdown
process.on('SIGINT', () => {
    console.log('\n🛑 Shutting down deployment server...');
    process.exit(0);
});

process.on('SIGTERM', () => {
    console.log('\n🛑 Shutting down deployment server...');
    process.exit(0);
});

module.exports = app;
