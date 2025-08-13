# extract_files.py
import os

def read_code_files(folder):
    code_chunks = []
    # Define file extensions to extract
    code_extensions = {
        '.py', '.js', '.jsx', '.ts', '.tsx', '.html', '.css', '.scss', '.sass',
        '.json', '.md', '.txt', '.yml', '.yaml', '.xml', '.vue', '.php', '.rb',
        '.java', '.cpp', '.c', '.h', '.hpp', '.cs', '.go', '.rs', '.swift',
        '.kt', '.scala', '.r', '.m', '.mm', '.pl', '.sh', '.bash', '.zsh',
        '.fish', '.ps1', '.bat', '.cmd', '.dockerfile', '.dockerignore'
    }
    
    # Files to exclude
    exclude_patterns = {
        'node_modules', '.git', '.vscode', '.idea', '__pycache__', 
        '.pytest_cache', '.coverage', 'dist', 'build', '.next',
        '.DS_Store', 'Thumbs.db'
    }
    
    # Specific files to exclude
    exclude_files = {
        'package-lock.json', 'yarn.lock', 'pnpm-lock.yaml', 'composer.lock',
        'Gemfile.lock', 'Cargo.lock', 'poetry.lock', 'Pipfile.lock'
    }
    
    for root, dirs, files in os.walk(folder):
        # Skip excluded directories
        dirs[:] = [d for d in dirs if d not in exclude_patterns]
        
        for f in files:
            # Skip excluded files
            if f in exclude_files:
                continue
                
            # Check if file has a code extension
            if any(f.endswith(ext) for ext in code_extensions):
                path = os.path.join(root, f)
                try:
                    with open(path, 'r', encoding='utf-8', errors="ignore") as file:
                        content = file.read()
                        # Only add non-empty files
                        if content.strip():
                            code_chunks.append({"filename": path, "content": content})
                except Exception as e:
                    print(f"Error reading {path}: {e}")
                    continue
    
    return code_chunks
