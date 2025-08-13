from git import Repo, GitCommandError
import os
import shutil
import logging
import time
from pathlib import Path
from typing import Optional, List
import subprocess

logger = logging.getLogger(__name__)

class RepoCloner:
    """Handles cloning and managing GitHub repositories locally."""

    def __init__(self, destination: str = "cloned_repo"):
        self.destination = destination

    def clone_repo(self, git_url: str, branch: Optional[str] = "main") -> str:
        """Clone GitHub repository to a specified path with optimizations."""
        start_time = time.time()
        
        try:
            # Remove existing directory
            if os.path.exists(self.destination):
                shutil.rmtree(self.destination)
                logger.info(f"Removed existing directory: {self.destination}")

            # Create destination directory
            Path(self.destination).mkdir(parents=True, exist_ok=True)
            logger.info(f"🔄 Cloning {git_url} (shallow clone for speed)...")

            # First try to clone with the specified branch
            try:
                self._fast_clone(git_url, branch)
            except GitCommandError as e:
                if "does not exist" in str(e) or "couldn't find remote ref" in str(e):
                    logger.warning(f"Branch '{branch}' not found, trying 'main'...")
                    try:
                        self._fast_clone(git_url, "main")
                    except GitCommandError:
                        logger.warning("Branch 'main' not found, trying 'master'...")
                        self._fast_clone(git_url, "master")
                else:
                    raise e

            clone_time = time.time() - start_time
            logger.info(f"✅ Successfully cloned {git_url} in {clone_time:.2f}s")
            return self.destination

        except GitCommandError as e:
            logger.error(f"Error cloning repository: {str(e)}")
            raise e
        except Exception as e:
            logger.error(f"Unexpected error during cloning: {str(e)}")
            raise e
    
    def _fast_clone(self, git_url: str, branch: str) -> None:
        """Perform fast shallow clone with optimizations."""
        # Use subprocess for more control over git clone
        cmd = [
            "git", "clone",
            "--depth", "1",  # Shallow clone (only latest commit)
            "--single-branch",  # Only clone the specific branch
            "--branch", branch,
            "--recurse-submodules", "--shallow-submodules",  # Handle submodules efficiently
            git_url,
            self.destination
        ]
        
        logger.debug(f"Running command: {' '.join(cmd)}")
        
        result = subprocess.run(
            cmd,
            capture_output=True,
            text=True,
            timeout=300  # 5 minute timeout
        )
        
        if result.returncode != 0:
            error_msg = result.stderr or result.stdout
            raise GitCommandError(cmd, result.returncode, error_msg)
    
    def get_repo_info(self) -> dict:
        """Get information about the cloned repository."""
        if not os.path.exists(self.destination):
            return {"status": "not_cloned"}
        
        try:
            repo = Repo(self.destination)
            return {
                "status": "cloned",
                "branch": repo.active_branch.name,
                "commit": repo.head.commit.hexsha[:8],
                "commit_message": repo.head.commit.message.strip(),
                "author": str(repo.head.commit.author),
                "size_mb": self._get_directory_size() / (1024 * 1024)
            }
        except Exception as e:
            return {"status": "error", "error": str(e)}
    
    def _get_directory_size(self) -> int:
        """Get the size of the cloned directory in bytes."""
        total_size = 0
        for dirpath, dirnames, filenames in os.walk(self.destination):
            for filename in filenames:
                filepath = os.path.join(dirpath, filename)
                if os.path.exists(filepath):
                    total_size += os.path.getsize(filepath)
        return total_size
    
    def filter_code_files(self, max_files: int = 100) -> List[str]:
        """Filter and return only code files from the cloned repository."""
        code_extensions = {
            '.py', '.js', '.jsx', '.ts', '.tsx', '.java', '.cpp', '.c', '.h',
            '.cs', '.go', '.rs', '.rb', '.php', '.swift', '.kt', '.scala',
            '.html', '.css', '.scss', '.sass', '.vue', '.svelte'
        }
        
        code_files = []
        for root, dirs, files in os.walk(self.destination):
            # Skip common non-code directories
            dirs[:] = [d for d in dirs if d not in {
                '.git', 'node_modules', '.vscode', '.idea', '__pycache__',
                '.pytest_cache', 'dist', 'build', '.next', 'coverage',
                'vendor', 'target', '.gradle'
            }]
            
            for file in files:
                if any(file.endswith(ext) for ext in code_extensions):
                    code_files.append(os.path.join(root, file))
                    
                    if len(code_files) >= max_files:
                        logger.info(f"Reached maximum file limit ({max_files}), stopping scan")
                        return code_files
        
        return code_files


def clone_repo(git_url, repo_path="cloned_repo"):
    """Backward compatible function for cloning repos."""
    cloner = RepoCloner(destination=repo_path)
    return cloner.clone_repo(git_url)
