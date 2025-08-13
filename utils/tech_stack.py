import os
import json
import logging
from typing import Dict, Any, List

logger = logging.getLogger(__name__)

class TechStackDetector:
    """Detects the tech stack based on common project files."""

    def __init__(self, repo_path: str):
        self.repo_path = repo_path
        self.stack = {}

    def detect_python_stack(self):
        """Detect Python related stacks."""
        if os.path.exists(os.path.join(self.repo_path, 'requirements.txt')) or \
           os.path.exists(os.path.join(self.repo_path, 'pyproject.toml')):
            self.stack['python'] = True
            logger.info("Detected Python stack")

    def detect_node_stack(self):
        """Detect Node.js related stacks."""
        pkg_json = os.path.join(self.repo_path, 'package.json')
        if os.path.exists(pkg_json):
            self.stack['node'] = True
            logger.info("Detected Node.js stack")
            try:
                with open(pkg_json, 'r') as f:
                    pkg = json.load(f)
                    self.stack['node_packages'] = list(pkg.get('dependencies', {}).keys())
            except json.JSONDecodeError as e:
                logger.error(f"Error parsing package.json: {e}")
            except Exception as e:
                logger.error(f"Unknown error reading package.json: {e}")

    def detect_tech_stack(self) -> Dict[str, Any]:
        """Run all detectors and return the tech stack."""
        self.detect_python_stack()
        self.detect_node_stack()
        # Additional detections can be added here
        return self.stack


# Backward compatible detect function
def detect_tech_stack(repo_path: str) -> List[str]:
    detector = TechStackDetector(repo_path)
    stack_dict = detector.detect_tech_stack()
    
    # Convert dictionary to list of technologies
    tech_list = []
    
    if stack_dict.get('python'):
        tech_list.append('Python')
        
        # Detect Python frameworks
        if os.path.exists(os.path.join(repo_path, 'requirements.txt')):
            try:
                with open(os.path.join(repo_path, 'requirements.txt'), 'r') as f:
                    requirements = f.read().lower()
                    if 'fastapi' in requirements:
                        tech_list.append('FastAPI')
                    elif 'django' in requirements:
                        tech_list.append('Django')
                    elif 'flask' in requirements:
                        tech_list.append('Flask')
                    if 'pytorch' in requirements or 'torch' in requirements:
                        tech_list.append('PyTorch')
                    if 'tensorflow' in requirements:
                        tech_list.append('TensorFlow')
                    if 'transformers' in requirements:
                        tech_list.append('Hugging Face Transformers')
            except Exception as e:
                logger.error(f"Error reading requirements.txt: {e}")
    
    if stack_dict.get('node'):
        tech_list.append('Node.js')
        # Add specific node packages if available
        packages = stack_dict.get('node_packages', [])
        if packages:
            # Add major frameworks/libraries
            major_packages = {
                'react': 'React',
                'vue': 'Vue.js',
                'angular': 'Angular',
                'express': 'Express.js',
                'next': 'Next.js',
                'nuxt': 'Nuxt.js',
                'typescript': 'TypeScript',
                'webpack': 'Webpack',
                'babel': 'Babel'
            }
            for pkg in packages:
                if pkg in major_packages:
                    tech_list.append(major_packages[pkg])
    
    # Detect additional technologies based on file extensions
    file_extensions = set()
    try:
        for root, dirs, files in os.walk(repo_path):
            for file in files:
                if '.' in file:
                    ext = file.split('.')[-1].lower()
                    file_extensions.add(ext)
    except Exception as e:
        logger.error(f"Error walking directory: {e}")
    
    # Add technologies based on file extensions
    if 'ts' in file_extensions or 'tsx' in file_extensions:
        if 'TypeScript' not in tech_list:
            tech_list.append('TypeScript')
    
    if 'jsx' in file_extensions and 'React' not in tech_list:
        tech_list.append('React')
    
    if 'scss' in file_extensions or 'sass' in file_extensions:
        tech_list.append('Sass/SCSS')
    
    if 'css' in file_extensions:
        tech_list.append('CSS')
    
    if 'html' in file_extensions:
        tech_list.append('HTML')
    
    if 'dockerfile' in [f.lower() for f in os.listdir(repo_path) if os.path.isfile(os.path.join(repo_path, f))]:
        tech_list.append('Docker')
    
    # Check for specific config files
    config_files = {
        'webpack.config.js': 'Webpack',
        'babel.config.js': 'Babel',
        'tailwind.config.js': 'Tailwind CSS',
        'jest.config.js': 'Jest',
        'cypress.json': 'Cypress',
        'docker-compose.yml': 'Docker Compose',
        'Dockerfile': 'Docker'
    }
    
    for config_file, tech in config_files.items():
        if os.path.exists(os.path.join(repo_path, config_file)):
            if tech not in tech_list:
                tech_list.append(tech)
    
    return tech_list if tech_list else ['Unknown']
