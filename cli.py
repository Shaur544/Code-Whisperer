import argparse
import os
import sys
import yaml
from pathlib import Path
from typing import Dict, Any

from clone_repo import clone_repo
from extract_files import read_code_files
from utils.tech_stack import detect_tech_stack
from utils.logging import setup_logging
from utils.parser import extract_python_functions_classes, extract_js_functions_classes, chunk_code
from explain import explain_chunks
from load_model import load_starcoder_model
from code_explainer import create_code_qa
from utils.formatters import format_markdown_output, format_html_output, format_audit_results
from utils.audit import run_code_audit

logger = setup_logging()

def load_config(config_path: str = "config/config.yaml") -> Dict[str, Any]:
    """Load configuration from YAML file."""
    try:
        with open(config_path, 'r') as f:
            return yaml.safe_load(f)
    except FileNotFoundError:
        logger.warning(f"Config file {config_path} not found. Using defaults.")
        return {}
    except yaml.YAMLError as e:
        logger.error(f"Error parsing config file: {e}")
        sys.exit(1)

def process_code_files(code_files, model, tokenizer, device):
    explanations = []
    for file in code_files:
        filename = file["filename"]
        content = file["content"]
        logger.info(f"Processing {filename}")
        # Extract functions/classes based on extension
        if filename.endswith('.py'):
            entities = extract_python_functions_classes(content)
            for entity in entities:
                code = entity['code']
                for chunk in chunk_code(code):
                    explanation = explain_chunks([chunk], model, tokenizer, device)[0]
                    explanations.append({"filename": filename, "entity": entity['name'], "type": entity['type'], "explanation": explanation})
        elif filename.endswith(('.js', '.jsx')):
            entities = extract_js_functions_classes(content)
            for entity in entities:
                code = entity['code']
                for chunk in chunk_code(code):
                    explanation = explain_chunks([chunk], model, tokenizer, device)[0]
                    explanations.append({"filename": filename, "entity": entity['name'], "type": entity['type'], "explanation": explanation})
        else:
            # Fallback: chunk the whole file
            for chunk in chunk_code(content):
                explanation = explain_chunks([chunk], model, tokenizer, device)[0]
                explanations.append({"filename": filename, "entity": None, "type": "chunk", "explanation": explanation})
    return explanations

def main():
    parser = argparse.ArgumentParser(
        description="Code Whisperer CLI: Explain code using StarCoder locally.",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="""Examples:
  %(prog)s --repo https://github.com/user/repo
  %(prog)s --file script.py --format json
  %(prog)s --code "def hello(): print('world')" --style concise
  %(prog)s --repo https://github.com/user/repo --enable-qa
        """
    )
    
    # Main action group
    group = parser.add_mutually_exclusive_group(required=True)
    group.add_argument('--code', type=str, help='Raw code string to explain')
    group.add_argument('--file', type=str, help='Path to a code file to explain')
    group.add_argument('--repo', type=str, help='GitHub repo URL to clone and explain')
    
    # Output options
    parser.add_argument('--format', choices=['json', 'markdown', 'html'], 
                       default='markdown', help='Output format')
    parser.add_argument('--style', choices=['concise', 'detailed', 'tutorial'], 
                       default='detailed', help='Explanation style')
    parser.add_argument('--output', type=str, help='Output file path')
    
    # Processing options
    parser.add_argument('--max-files', type=int, default=100, 
                       help='Maximum number of files to process')
    parser.add_argument('--chunk-size', type=int, default=1000, 
                       help='Code chunk size for processing')
    
    # Feature flags
    parser.add_argument('--enable-qa', action='store_true', 
                       help='Enable interactive Q&A mode')
    parser.add_argument('--enable-audit', action='store_true', 
                       help='Enable code quality audit')
    parser.add_argument('--verbose', '-v', action='store_true', 
                       help='Enable verbose logging')
    
    # Configuration
    parser.add_argument('--config', type=str, default='config/config.yaml',
                       help='Configuration file path')
    
    args = parser.parse_args()
    
    # Load configuration
    config = load_config(args.config)
    
    # Update logging level if verbose
    if args.verbose:
        logger.setLevel('DEBUG')

    model, tokenizer, device = load_starcoder_model()

    if args.code:
        logger.info("Explaining raw code input...")
        explanations = explain_chunks([args.code], model, tokenizer, device)
        for explanation in explanations:
            print("\nExplanation:\n", explanation)
    elif args.file:
        logger.info(f"Explaining file: {args.file}")
        with open(args.file, 'r', encoding='utf-8', errors='ignore') as f:
            content = f.read()
        ext = os.path.splitext(args.file)[1]
        if ext == '.py':
            entities = extract_python_functions_classes(content)
            for entity in entities:
                for chunk in chunk_code(entity['code']):
                    explanation = explain_chunks([chunk], model, tokenizer, device)[0]
                    print(f"\n{entity['type']} {entity['name']} Explanation:\n", explanation)
        elif ext in ('.js', '.jsx'):
            entities = extract_js_functions_classes(content)
            for entity in entities:
                for chunk in chunk_code(entity['code']):
                    explanation = explain_chunks([chunk], model, tokenizer, device)[0]
                    print(f"\n{entity['type']} {entity['name']} Explanation:\n", explanation)
        else:
            for chunk in chunk_code(content):
                explanation = explain_chunks([chunk], model, tokenizer, device)[0]
                print("\nChunk Explanation:\n", explanation)
    elif args.repo:
        logger.info(f"Cloning and analyzing repo: {args.repo}")
        clone_repo(args.repo)
        tech_stack = detect_tech_stack('cloned_repo')
        logger.info(f"Detected tech stack: {tech_stack}")
        code_files = read_code_files('cloned_repo')
        
        # Limit files if specified
        if args.max_files and len(code_files) > args.max_files:
            logger.info(f"Limiting analysis to {args.max_files} files")
            code_files = code_files[:args.max_files]
        
        if args.enable_qa:
            # Enable interactive Q&A mode
            logger.info("Enabling interactive Q&A mode")
            qa_system = create_code_qa(code_files)
            
            print("\n🤖 Code Whisperer Q&A Mode")
            print("Ask questions about the codebase (type 'quit' to exit):\n")
            
            while True:
                question = input("❓ Your question: ")
                if question.lower() in ['quit', 'exit', 'q']:
                    break
                
                try:
                    answer = qa_system.ask_question(question)
                    print(f"\n💡 Answer: {answer}\n")
                except Exception as e:
                    logger.error(f"Error processing question: {e}")
                    print(f"❌ Error: {e}\n")
        else:
            # Standard explanation mode
            explanations = process_code_files(code_files, model, tokenizer, device)
            
            # Format and output results
            if args.format == 'json':
                import json
                output = json.dumps(explanations, indent=2)
            elif args.format == 'html':
                output = format_html_output(explanations)
            else:  # markdown
                output = format_markdown_output(explanations)
            
            if args.output:
                with open(args.output, 'w') as f:
                    f.write(output)
                logger.info(f"Results saved to {args.output}")
            else:
                print(output)
        
        if args.enable_audit:
            logger.info("Running code quality audit...")
            audit_results = run_code_audit(code_files)
            print("\n📊 Code Quality Audit Results:")
            print(format_audit_results(audit_results))

if __name__ == "__main__":
    main() 