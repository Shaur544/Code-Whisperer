"""
Configuration settings for Code Whisperer API.
"""

import os
from dataclasses import dataclass
from typing import Optional

@dataclass
class ProcessingConfig:
    """Configuration for code processing limits."""
    
    # File processing limits
    MAX_FILES: int = 10  # Maximum files to process
    MAX_CHUNKS_PER_FILE: int = 2  # Maximum chunks per file
    MAX_FILE_SIZE: int = 5000  # Skip files larger than this (chars)
    
    # Model generation settings
    MAX_NEW_TOKENS: int = 100  # Reduced for faster processing
    TEMPERATURE: float = 0.3
    
    # Timeout settings
    GENERATION_TIMEOUT: int = 30  # Seconds per chunk
    
    # Performance modes
    PERFORMANCE_MODE: str = "fast"  # "fast", "balanced", "quality"
    
    def __post_init__(self):
        """Adjust settings based on performance mode."""
        if self.PERFORMANCE_MODE == "fast":
            self.MAX_FILES = 5
            self.MAX_CHUNKS_PER_FILE = 1
            self.MAX_NEW_TOKENS = 50
        elif self.PERFORMANCE_MODE == "balanced":
            self.MAX_FILES = 10
            self.MAX_CHUNKS_PER_FILE = 2
            self.MAX_NEW_TOKENS = 100
        elif self.PERFORMANCE_MODE == "quality":
            self.MAX_FILES = 20
            self.MAX_CHUNKS_PER_FILE = 3
            self.MAX_NEW_TOKENS = 200

# Global configuration instance
config = ProcessingConfig()

def get_performance_mode() -> str:
    """Get current performance mode."""
    return config.PERFORMANCE_MODE

def set_performance_mode(mode: str) -> None:
    """Set performance mode and update configuration."""
    global config
    config.PERFORMANCE_MODE = mode
    config.__post_init__()

def get_config() -> ProcessingConfig:
    """Get current configuration."""
    return config

# Environment variable overrides
if os.getenv("PERFORMANCE_MODE"):
    set_performance_mode(os.getenv("PERFORMANCE_MODE"))

if os.getenv("MAX_FILES"):
    config.MAX_FILES = int(os.getenv("MAX_FILES"))

if os.getenv("MAX_CHUNKS_PER_FILE"):
    config.MAX_CHUNKS_PER_FILE = int(os.getenv("MAX_CHUNKS_PER_FILE"))
