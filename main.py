from fastapi import FastAPI, Query, HTTPException
from fastapi.responses import JSONResponse
from pydantic import BaseModel
from clone_repo import clone_repo
from extract_files import read_code_files
from utils.tech_stack import detect_tech_stack
from explain import explain_chunks
from load_model import load_starcoder_model
import logging

# Set up logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

app = FastAPI()

# Model for request body
class RepoRequest(BaseModel):
    repo_url: str

@app.post("/explain-repo")
async def explain_repo(request: RepoRequest):
    try:
        logger.info(f"Cloning repository: {request.repo_url}")
        clone_repo(request.repo_url)

        logger.info("Reading code files...")
        code_files = read_code_files("cloned_repo")
        logger.info(f"Found {len(code_files)} code files")

        model, tokenizer, device = load_starcoder_model()

        logger.info("Explaining code files...")
        explanations = []
        for file in code_files:
            content_chunks = chunk_code(file["content"])
            explanations.extend(explain_chunks(content_chunks, model, tokenizer, device))

        logger.info("Returning explanations")
        return JSONResponse(content={"status": "success", "explanations": explanations})
    except Exception as e:
        logger.error(f"Error during code explanation: {str(e)}")
        return JSONResponse(status_code=500, content={"status": "error", "detail": str(e)})

# main.py
from fastapi import FastAPI, Query, HTTPException
from fastapi.responses import JSONResponse
from clone_repo import clone_repo
from extract_files import read_code_files
from code_explainer import create_code_qa  
from dotenv import load_dotenv
import logging

load_dotenv()

# Set up logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

app = FastAPI()
code_analyzer = None  # global analyzer

@app.post("/analyze/")
def analyze(git_url: str = Query(...)):
    global code_analyzer
    try:
        logger.info(f"Cloning repository: {git_url}")
        clone_repo(git_url)
        
        logger.info("Reading code files...")
        code = read_code_files("cloned_repo")
        logger.info(f"Found {len(code)} code files")
        
        logger.info("Creating code analyzer...")
        code_analyzer = create_code_qa(code)
        logger.info("Code analyzer created successfully")
        
        return {"status": "Repo analyzed", "files_processed": len(code)}
    except Exception as e:
        logger.error(f"Error during analysis: {str(e)}")
        raise HTTPException(status_code=500, detail=f"Analysis failed: {str(e)}")

@app.get("/ask/")
def ask(q: str = Query(...)):
    if code_analyzer is None:
        raise HTTPException(status_code=400, detail="Please run /analyze first.")
    
    try:
        logger.info(f"Processing question: {q}")
        answer = code_analyzer.ask_question(q)
        logger.info("Question answered successfully")
        return {"answer": answer}
    except Exception as e:
        logger.error(f"Error answering question: {str(e)}")
        raise HTTPException(status_code=500, detail=f"Failed to answer question: {str(e)}")
