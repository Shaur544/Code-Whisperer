from load_model import ModelLoader
from utils.parser import CodeParser, IntelligentChunker
import logging
import torch
from dataclasses import dataclass
from typing import List, Tuple, Optional, Dict

logger = logging.getLogger(__name__)

@dataclass
class Explanation:
    """Represents an explanation with context."""
    filename: Optional[str]
    type: str
    name: Optional[str]
    explanation: str
    code: str
    dependencies: List[str]

class ExplanationEngine:
    """Engine to generate explanations for code entities."""

    def __init__(self, model_id: str = "bigcode/starcoderbase-1b"):
        self.loader = ModelLoader(model_id=model_id)
        self.model, self.tokenizer, self.device = self.loader.load_model()

    def explain_code_entity(self, entity: CodeParser, filename: Optional[str] = None) -> Explanation:
        """Explain a single code entity."""
        prompt = self._build_prompt(entity, filename)
        
        logger.debug(f"Prompt for {entity.name}: {prompt}")
        explanation_text = self.loader.generate_text(prompt)

        return Explanation(
            filename=filename,
            type=entity.type,
            name=entity.name,
            explanation=explanation_text,
            code=entity.code,
            dependencies=entity.dependencies
        )

    def _build_prompt(self, entity: CodeParser, filename: Optional[str]) -> str:
        """Builds a detailed prompt including context and entity details."""
        header = """
# Code Analysis

- **File**: {filename}
- **Type**: {type}
- **Name**: {name}
- **Dependencies**: {deps}

## Code:

{code}

## Explanation:

"""
        return header.format(
            filename=filename or "N/A",
            type=entity.type,
            name=entity.name or "unnamed",
            deps=", ".join(entity.dependencies) or "None",
            code=entity.code
        )

    def explain_entities(self, entities: List[CodeParser], filename: Optional[str] = None) -> List[Explanation]:
        """Explain multiple code entities."""
        return [self.explain_code_entity(entity, filename) for entity in entities]
    
    def unload(self):
        """Unload any resources held by the engine."""
        self.loader.unload_model()


# Backward compatibility functions
def analyze_project_structure(code_files: List[Dict], tech_stack: List[str]) -> Dict[str, str]:
    """Analyze project structure and generate comprehensive technical summary."""
    
    # Determine project type based on tech stack and file patterns
    project_type = "Unknown"
    if "react" in tech_stack or "vue" in tech_stack or "angular" in tech_stack:
        project_type = "Frontend Web Application"
    elif "express" in tech_stack or "fastapi" in [t.lower() for t in tech_stack] or "django" in tech_stack:
        project_type = "Backend API/Web Service"
    elif "python" in tech_stack and any("test" in f["filename"] for f in code_files):
        project_type = "Python Library/Framework"
    elif "node.js" in tech_stack:
        project_type = "Node.js Application"
    elif "python" in tech_stack:
        project_type = "Python Application"
    
    # Analyze main functionality based on file names and imports
    main_functionality = "Code analysis and explanation tool"
    if any("auth" in f["filename"].lower() for f in code_files):
        main_functionality += " with authentication features"
    if any("database" in f["filename"].lower() or "db" in f["filename"].lower() for f in code_files):
        main_functionality += " with database integration"
    if any("api" in f["filename"].lower() for f in code_files):
        main_functionality += " providing REST API endpoints"
    
    # Identify key components
    key_components = []
    component_patterns = {
        "Authentication": ["auth", "login", "user", "session"],
        "Database": ["db", "database", "model", "schema"],
        "API": ["api", "endpoint", "route", "controller"],
        "Frontend": ["component", "view", "template", "ui"],
        "Testing": ["test", "spec", "__test__"],
        "Configuration": ["config", "settings", "env"],
        "Utilities": ["util", "helper", "tool"]
    }
    
    for component, patterns in component_patterns.items():
        if any(pattern in f["filename"].lower() for f in code_files for pattern in patterns):
            key_components.append(component)
    
    # Identify unique features
    unique_features = []
    if "AI" in str(tech_stack) or "model" in str(tech_stack).lower():
        unique_features.append("AI/ML integration")
    if "websocket" in str(tech_stack).lower():
        unique_features.append("Real-time communication")
    if "docker" in str(tech_stack).lower():
        unique_features.append("Containerized deployment")
    if len(tech_stack) > 3:
        unique_features.append("Multi-technology stack")
    
    # Determine typical use case
    typical_use_case = "Software development tool"
    if "api" in project_type.lower():
        typical_use_case = "Backend service for web/mobile applications"
    elif "frontend" in project_type.lower():
        typical_use_case = "User interface for web applications"
    elif "library" in project_type.lower():
        typical_use_case = "Reusable code library for developers"
    
    return {
        "project_type": project_type,
        "tech_stack": ", ".join(tech_stack) if tech_stack else "Not detected",
        "main_functionality": main_functionality,
        "key_components": ", ".join(key_components) if key_components else "Standard application structure",
        "unique_features": ", ".join(unique_features) if unique_features else "Standard implementation",
        "typical_use_case": typical_use_case,
        "file_count": str(len(code_files))
    }

def generate_ai_project_summary(code_files: List[Dict], tech_stack: List[str], model=None, tokenizer=None, device=None) -> str:
    """Generate an AI-powered comprehensive project summary."""
    
    # Get structural analysis
    analysis = analyze_project_structure(code_files, tech_stack)
    
    # Prepare code samples for AI analysis
    code_samples = []
    for file_data in code_files[:5]:  # Limit to first 5 files
        content = file_data["content"]
        if len(content) > 1000:  # Truncate large files
            content = content[:1000] + "..."
        code_samples.append(f"File: {file_data['filename']}\n{content}")
    
    # Create AI prompt for comprehensive analysis
    prompt = f"""Analyze this codebase and provide a comprehensive technical summary.

Detected Information:
- Project Type: {analysis['project_type']}
- Tech Stack: {analysis['tech_stack']}
- Files: {analysis['file_count']}
- Key Components: {analysis['key_components']}

Code Samples:
{chr(10).join(code_samples[:3])}

Based on the code structure, files, and logic, provide a single, professional-level technical summary including:

1. What kind of project this is (e.g., mobile app, web app, backend API, etc.)
2. The main functionality it offers
3. Key components or modules and how they work together
4. Any unique or notable features or design patterns
5. The overall purpose and typical use case

Write for a software engineer who wants to quickly understand what this project does. Be concise and technical:"""
    
    # Generate AI summary if model is available
    if model and tokenizer and device:
        try:
            inputs = tokenizer(
                prompt,
                return_tensors="pt",
                padding=True,
                truncation=True,
                max_length=2048
            ).to(device)
            
            with torch.no_grad():
                outputs = model.generate(
                    **inputs,
                    max_new_tokens=300,
                    temperature=0.3,
                    do_sample=True,
                    pad_token_id=tokenizer.eos_token_id,
                    eos_token_id=tokenizer.eos_token_id
                )
            
            generated_text = tokenizer.decode(outputs[0], skip_special_tokens=True)
            ai_summary = generated_text[len(prompt):].strip()
            
            if ai_summary:
                return ai_summary
        except Exception as e:
            logger.error(f"Error generating AI summary: {e}")
    
    # Fallback to structured summary
    return f"""## Technical Project Summary

**Project Type:** {analysis['project_type']}

**Tech Stack:** {analysis['tech_stack']}

**Main Functionality:** {analysis['main_functionality']}

**Key Components:** {analysis['key_components']}

**Architecture:** This project follows a {analysis['project_type'].lower()} architecture with {analysis['file_count']} source files organized into logical modules.

**Notable Features:** {analysis['unique_features']}

**Purpose & Use Case:** {analysis['typical_use_case']}

**For Developers:** This codebase is designed for {analysis['typical_use_case'].lower()} and can be understood by examining the main entry points and following the data flow through the key components."""

def generate_friendly_project_summary(code_files: List[Dict], tech_stack: List[str], explanation_style: str, model=None, tokenizer=None, device=None) -> str:
    """Generate a user-friendly project summary based on explanation style."""
    
    # Get structural analysis
    analysis = analyze_project_structure(code_files, tech_stack)
    
    # Create style-specific prompts
    if explanation_style == "beginner":
        prompt = f"""Explain this software project in simple terms that anyone can understand:

Project Details:
- Type: {analysis['project_type']}
- Technologies: {analysis['tech_stack']}
- Number of files: {analysis['file_count']}
- Main purpose: {analysis['main_functionality']}

Explain this like you're talking to someone who has never programmed before:
1. What does this software do in everyday terms?
2. What kind of app/website/tool is this?
3. Who would use this and why?
4. What makes it special or useful?

Use simple language and real-world analogies. Avoid technical jargon:"""
    
    elif explanation_style == "intermediate":
        prompt = f"""Explain this software project to someone learning programming:

Project Details:
- Type: {analysis['project_type']}
- Technologies: {analysis['tech_stack']}
- Components: {analysis['key_components']}
- Purpose: {analysis['main_functionality']}

Provide a clear explanation covering:
1. What type of application this is
2. How the main components work together
3. What programming concepts it demonstrates
4. What someone could learn from studying this code

Use clear explanations with some technical terms for learning:"""
    
    else:  # advanced
        return generate_ai_project_summary(code_files, tech_stack, model, tokenizer, device)
    
    # Generate AI summary if model is available
    if model and tokenizer and device:
        try:
            inputs = tokenizer(
                prompt,
                return_tensors="pt",
                padding=True,
                truncation=True,
                max_length=1024
            ).to(device)
            
            with torch.no_grad():
                outputs = model.generate(
                    **inputs,
                    max_new_tokens=250,
                    temperature=0.3,
                    do_sample=True,
                    pad_token_id=tokenizer.eos_token_id,
                    eos_token_id=tokenizer.eos_token_id
                )
            
            generated_text = tokenizer.decode(outputs[0], skip_special_tokens=True)
            ai_summary = generated_text[len(prompt):].strip()
            
            if ai_summary:
                return ai_summary
        except Exception as e:
            logger.error(f"Error generating friendly summary: {e}")
    
    # Fallback to structured friendly summary
    if explanation_style == "beginner":
        return f"""## What This Software Does (In Simple Terms)

🔧 **Type of Software:** {analysis['project_type']}

📋 **What It Does:** {analysis['main_functionality']}

🛠️ **Built With:** {analysis['tech_stack']}

✨ **Special Features:** {analysis['unique_features']}

👥 **Who Uses It:** {analysis['typical_use_case']}

📁 **Project Size:** {analysis['file_count']} files

**Think of it like this:** This software is like a digital tool that helps developers understand code better. Just like how a translator helps you understand a foreign language, this tool helps explain what computer code does in plain English!"""
    
    else:  # intermediate
        return f"""## Project Overview (Learning-Friendly)

**Project Type:** {analysis['project_type']}

**Main Purpose:** {analysis['main_functionality']}

**Technology Stack:** {analysis['tech_stack']}

**Key Components:** {analysis['key_components']}

**Architecture:** This project demonstrates {analysis['project_type'].lower()} patterns with {analysis['file_count']} source files organized into logical modules.

**Learning Opportunities:** 
- Understanding {analysis['project_type'].lower()} development
- Working with {analysis['tech_stack']}
- Code organization and structure
- {analysis['unique_features']}

**Use Case:** {analysis['typical_use_case']}

**Getting Started:** To understand this codebase, start by looking at the main entry points and follow the data flow through the key components."""

# Backward compatibility
def summarize_project(code_files: List[Dict], tech_stack: List[str]) -> str:
    """Generate a comprehensive summary of the project from code files and tech stack."""
    return generate_ai_project_summary(code_files, tech_stack)


def explain_chunks(chunks, model=None, tokenizer=None, device=None):
    """Explain chunks with backward compatibility."""
    if model is None or tokenizer is None or device is None:
        # Fallback to loading new model if not provided
        engine = ExplanationEngine()
        explanations = []
        for chunk in chunks:
            # Create user-friendly prompt for non-technical explanations
            prompt = f"""Explain this code in simple, everyday language that anyone can understand:

{chunk}

Explanation (in simple terms):
- What does this code do?
- How does it work?
- Why is it important?

Answer in plain English without technical jargon:"""
            explanation = engine.loader.generate_text(prompt)
            explanations.append(explanation)
        engine.unload()
        return explanations
    else:
        # Use provided model for faster processing
        explanations = []
        for chunk in chunks:
            # Create user-friendly prompt for non-technical explanations
            prompt = f"""Explain this code in simple, everyday language that anyone can understand:

{chunk}

Explanation (in simple terms):
- What does this code do?
- How does it work?
- Why is it important?

Answer in plain English without technical jargon:"""
            
            # Use provided model directly
            inputs = tokenizer(
                prompt,
                return_tensors="pt",
                padding=True,
                truncation=True,
                max_length=1024
            ).to(device)
            
            with torch.no_grad():
                outputs = model.generate(
                    **inputs,
                    max_new_tokens=150,
                    temperature=0.3,
                    do_sample=True,
                    pad_token_id=tokenizer.eos_token_id,
                    eos_token_id=tokenizer.eos_token_id
                )
            
            generated_text = tokenizer.decode(outputs[0], skip_special_tokens=True)
            explanation = generated_text[len(prompt):].strip()
            explanations.append(explanation)
        
        return explanations


__all__ = ['ExplanationEngine', 'explain_code', 'explain_chunks']
