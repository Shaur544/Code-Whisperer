"""
FastAPI server for Code Whisperer - GitHub repository code explanation tool.

This server provides endpoints to analyze GitHub repositories and explain code
using a local StarCoder model.
"""

import time
import logging
import torch
from typing import List, Dict, Any, Optional
from pathlib import Path

from fastapi import FastAPI, HTTPException, BackgroundTasks
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse
from pydantic import BaseModel, HttpUrl

# Import existing modules
from clone_repo import RepoCloner
from extract_files import read_code_files
from utils.tech_stack import detect_tech_stack
from utils.parser import extract_python_functions_classes, extract_js_functions_classes, chunk_code
from explain import explain_chunks, summarize_project, generate_ai_project_summary, generate_friendly_project_summary
from load_model import load_starcoder_model
from utils.logging import setup_logging
from config import get_config

# Set up logging
logger = setup_logging()

# Initialize FastAPI app
app = FastAPI(
    title="Code Whisperer API",
    description="API for explaining GitHub repository code using local StarCoder model",
    version="1.0.0",
    docs_url="/docs",
    redoc_url="/redoc"
)

# Add CORS middleware for frontend connectivity
app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:3000"],  # React frontend
    allow_credentials=True,
    allow_methods=["GET", "POST", "PUT", "DELETE"],
    allow_headers=["*"],
)

# Global variables to cache model loading
_model_cache = None
_model_load_time = None
_model_loader = None

# Request/Response models
class RepoRequest(BaseModel):
    repo_url: HttpUrl

class FriendlyRepoRequest(BaseModel):
    repo_url: HttpUrl
    explanation_style: str = "beginner"  # beginner, intermediate, advanced

class RepoResponse(BaseModel):
    status: str
    repo_url: str
    files_processed: int
    tech_stack: List[str]
    explanations: List[Dict[str, Any]]
    processing_time: float
    ai_model_load_time: Optional[float] = None
    clone_time: Optional[float] = None
    repo_info: Optional[Dict[str, Any]] = None

class ErrorResponse(BaseModel):
    status: str
    error: str
    detail: str

class HealthResponse(BaseModel):
    status: str
    ai_model_loaded: bool
    uptime: float

# Startup time tracking
startup_time = time.time()

# Pre-load model on startup (optional)
PRELOAD_MODEL = True

def get_or_load_model():
    """Load model if not already cached, with performance tracking."""
    global _model_cache, _model_load_time, _model_loader
    
    if _model_cache is None:
        start_time = time.time()
        logger.info("Loading StarCoder model...")
        
        try:
            # Create a single model loader instance and reuse it
            if _model_loader is None:
                from load_model import ModelLoader
                _model_loader = ModelLoader()
            
            model, tokenizer, device = _model_loader.load_model()
            _model_cache = (model, tokenizer, device)
            _model_load_time = time.time() - start_time
            logger.info(f"Model loaded successfully in {_model_load_time:.2f}s on {device}")
        except Exception as e:
            logger.error(f"Failed to load model: {e}")
            raise HTTPException(status_code=500, detail=f"Model loading failed: {str(e)}")
    
    return _model_cache

def generate_friendly_prompt(code_chunk: str, style: str = "beginner") -> str:
    """Generate user-friendly prompts based on explanation style."""
    
    if style == "beginner":
        return f"""Explain this code like you're talking to someone who has never programmed before:

{code_chunk}

Explanation:
- What does this code do in simple terms?
- How would you explain it to a 10-year-old?
- What real-world analogy can you use?
- Why might someone write this code?

Use simple language and avoid technical terms:"""
    
    elif style == "intermediate":
        return f"""Explain this code to someone learning programming:

{code_chunk}

Explanation:
- What does this code do?
- How does it work step by step?
- What programming concepts does it demonstrate?
- What are the key parts to understand?

Use clear explanations with some technical terms:"""
    
    else:  # advanced
        return f"""Provide a detailed technical explanation of this code:

{code_chunk}

Explanation:
- What does this code do?
- How does it work technically?
- What patterns or best practices does it use?
- What are potential improvements or concerns?

Provide comprehensive technical analysis:"""

def process_code_files(code_files: List[Dict], model, tokenizer, device) -> List[Dict]:
    """Process code files and generate explanations."""
    explanations = []
    
    for file_data in code_files:
        filename = file_data["filename"]
        content = file_data["content"]
        
        logger.info(f"Processing {filename}")
        
        # Extract functions/classes based on file extension
        if filename.endswith('.py'):
            entities = extract_python_functions_classes(content)
            for entity in entities:
                code = entity['code']
                for chunk in chunk_code(code):
                    explanation = explain_chunks([chunk], model, tokenizer, device)[0]
                    explanations.append({
                        "filename": filename,
                        "entity": entity['name'],
                        "type": entity['type'],
                        "explanation": explanation
                    })
        elif filename.endswith(('.js', '.jsx', '.ts', '.tsx')):
            entities = extract_js_functions_classes(content)
            for entity in entities:
                code = entity['code']
                for chunk in chunk_code(code):
                    explanation = explain_chunks([chunk], model, tokenizer, device)[0]
                    explanations.append({
                        "filename": filename,
                        "entity": entity['name'],
                        "type": entity['type'],
                        "explanation": explanation
                    })
        else:
            # Fallback: chunk the whole file
            for chunk in chunk_code(content):
                explanation = explain_chunks([chunk], model, tokenizer, device)[0]
                explanations.append({
                    "filename": filename,
                    "entity": None,
                    "type": "chunk",
                    "explanation": explanation
                })
    
    return explanations

@app.get("/health", response_model=HealthResponse)
async def health_check():
    """Health check endpoint."""
    return HealthResponse(
        status="healthy",
        ai_model_loaded=_model_cache is not None,
        uptime=time.time() - startup_time
    )

@app.post("/summarize-repo", response_model=RepoResponse)
async def summarize_repo(request: RepoRequest, background_tasks: BackgroundTasks):
    """Generate a project summary for the repository."""
    return await _summarize_repo_internal(request)

@app.post("/explain-repo-friendly", response_model=RepoResponse)
async def explain_repo_friendly(request: FriendlyRepoRequest, background_tasks: BackgroundTasks):
    """User-friendly explanation endpoint for non-technical users."""
    return await _explain_repo_internal(request, request.explanation_style)

async def _summarize_repo_internal(request):
    """
    Summarize code from a GitHub repository into a project-level overview.
    
    This endpoint:
    1. Clones the specified GitHub repository
    2. Detects the technology stack
    3. Processes code files using the StarCoder model
    4. Returns explanations for code entities
    """
    start_time = time.time()
    
    try:
        repo_url = str(request.repo_url)
        logger.info(f"Starting repository analysis for: {repo_url}")
        
        # Step 1: Clone repository with timing
        logger.info("Cloning repository...")
        clone_start = time.time()
        
        cloner = RepoCloner()
        destination = cloner.clone_repo(repo_url)
        
        clone_time = time.time() - clone_start
        logger.info(f"Repository cloned in {clone_time:.2f}s")
        
        # Get repository info
        repo_info = cloner.get_repo_info()
        
        # Step 2: Read code files
        logger.info("Reading code files...")
        code_files = read_code_files("cloned_repo")
        logger.info(f"Found {len(code_files)} code files")
        
        if not code_files:
            raise HTTPException(status_code=400, detail="No code files found in repository")
        
        # Step 3: Detect technology stack
        logger.info("Detecting technology stack...")
        tech_stack = detect_tech_stack("cloned_repo")
        logger.info(f"Detected tech stack: {tech_stack}")
        
        # Step 4: Load model and generate AI-powered project summary
        model, tokenizer, device = get_or_load_model()
        summary = generate_ai_project_summary(code_files, tech_stack, model, tokenizer, device)
        
        processing_time = time.time() - start_time
        
        logger.info(f"Repository analysis completed in {processing_time:.2f}s")
        logger.info("Generated project summary")
        
        return RepoResponse(
            status="success",
            repo_url=repo_url,
            files_processed=len(code_files),
            tech_stack=tech_stack,
            explanations=[{"filename": "Project Summary", "type": "summary", "explanation": summary}],
            processing_time=processing_time,
            ai_model_load_time=_model_load_time,
            clone_time=clone_time,
            repo_info=repo_info
        )
        
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Error during repository analysis: {str(e)}")
        raise HTTPException(
            status_code=500,
            detail=f"Repository analysis failed: {str(e)}"
        )

async def _explain_repo_internal(request, explanation_style: str):
    """
    Explain code from a GitHub repository with user-friendly summaries.
    
    This endpoint:
    1. Clones the specified GitHub repository
    2. Detects the technology stack
    3. Generates a comprehensive project summary based on explanation style
    4. Returns a user-friendly explanation
    """
    start_time = time.time()
    
    try:
        repo_url = str(request.repo_url)
        logger.info(f"Starting repository analysis for: {repo_url} with {explanation_style} style")
        
        # Step 1: Clone repository with timing
        logger.info("Cloning repository...")
        clone_start = time.time()
        
        cloner = RepoCloner()
        destination = cloner.clone_repo(repo_url)
        
        clone_time = time.time() - clone_start
        logger.info(f"Repository cloned in {clone_time:.2f}s")
        
        # Get repository info
        repo_info = cloner.get_repo_info()
        
        # Step 2: Read code files
        logger.info("Reading code files...")
        code_files = read_code_files("cloned_repo")
        logger.info(f"Found {len(code_files)} code files")
        
        if not code_files:
            raise HTTPException(status_code=400, detail="No code files found in repository")
        
        # Step 3: Detect technology stack
        logger.info("Detecting technology stack...")
        tech_stack = detect_tech_stack("cloned_repo")
        logger.info(f"Detected tech stack: {tech_stack}")
        
        # Step 4: Load model and generate style-appropriate project summary
        model, tokenizer, device = get_or_load_model()
        
        if explanation_style == "advanced":
            summary = generate_ai_project_summary(code_files, tech_stack, model, tokenizer, device)
        else:
            summary = generate_friendly_project_summary(code_files, tech_stack, explanation_style, model, tokenizer, device)
        
        processing_time = time.time() - start_time
        
        logger.info(f"Repository analysis completed in {processing_time:.2f}s")
        logger.info(f"Generated {explanation_style} project summary")
        
        return RepoResponse(
            status="success",
            repo_url=repo_url,
            files_processed=len(code_files),
            tech_stack=tech_stack,
            explanations=[{"filename": "Project Summary", "type": "project_summary", "explanation": summary}],
            processing_time=processing_time,
            ai_model_load_time=_model_load_time,
            clone_time=clone_time,
            repo_info=repo_info
        )
        
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Error during repository analysis: {str(e)}")
        raise HTTPException(
            status_code=500,
            detail=f"Repository analysis failed: {str(e)}"
        )

@app.on_event("startup")
async def startup_event():
    """Startup event to pre-load model."""
    if PRELOAD_MODEL:
        logger.info("Pre-loading model on startup...")
        try:
            get_or_load_model()
            logger.info("Model pre-loaded successfully!")
        except Exception as e:
            logger.error(f"Failed to pre-load model: {e}")

@app.get("/")
async def root():
    """Root endpoint with API information."""
    return {
        "message": "Code Whisperer API",
        "version": "1.0.0",
        "docs": "/docs",
        "health": "/health"
    }

if __name__ == "__main__":
    import uvicorn
    
    # Log startup information
    logger.info("Starting Code Whisperer API server...")
    logger.info("API Documentation: http://localhost:8000/docs")
    logger.info("Health Check: http://localhost:8000/health")
    
    # Run the server
    uvicorn.run(
        "server:app",
        host="0.0.0.0",
        port=8000,
        reload=True,
        log_level="info"
    )
