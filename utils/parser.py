import ast
import re
import logging
from typing import List, Dict, Optional, Tuple, Any
from dataclasses import dataclass

logger = logging.getLogger(__name__)

@dataclass
class CodeEntity:
    """Represents a code entity (function, class, etc.)."""
    type: str
    name: str
    code: str
    start_line: int
    end_line: int
    docstring: Optional[str] = None
    dependencies: List[str] = None
    file_path: Optional[str] = None

    def __post_init__(self):
        if self.dependencies is None:
            self.dependencies = []

class CodeParser:
    """Advanced code parser with cross-reference support."""
    
    def __init__(self, file_path: Optional[str] = None):
        self.file_path = file_path
        self.entities = []
        self.imports = []
        self.dependencies = set()
    
    def extract_python_entities(self, code: str) -> List[CodeEntity]:
        """Extract functions and classes from Python code with enhanced metadata."""
        results = []
        try:
            tree = ast.parse(code)
            lines = code.splitlines()
            
            # Extract imports
            for node in ast.walk(tree):
                if isinstance(node, ast.Import):
                    for alias in node.names:
                        self.imports.append(alias.name)
                elif isinstance(node, ast.ImportFrom):
                    if node.module:
                        self.imports.append(node.module)
            
            # Extract functions and classes
            for node in ast.walk(tree):
                if isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef, ast.ClassDef)):
                    start_line = node.lineno - 1
                    end_line = node.end_lineno if hasattr(node, 'end_lineno') else start_line + 1
                    
                    # Extract code
                    entity_lines = lines[start_line:end_line]
                    code_content = '\n'.join(entity_lines)
                    
                    # Extract docstring
                    docstring = None
                    if (node.body and isinstance(node.body[0], ast.Expr) and 
                        isinstance(node.body[0].value, ast.Str)):
                        docstring = node.body[0].value.s
                    elif (node.body and isinstance(node.body[0], ast.Expr) and 
                          isinstance(node.body[0].value, ast.Constant) and 
                          isinstance(node.body[0].value.value, str)):
                        docstring = node.body[0].value.value
                    
                    # Extract dependencies (function calls)
                    dependencies = self._extract_dependencies(node)
                    
                    entity = CodeEntity(
                        type=type(node).__name__,
                        name=getattr(node, 'name', 'unnamed'),
                        code=code_content,
                        start_line=start_line + 1,
                        end_line=end_line,
                        docstring=docstring,
                        dependencies=dependencies,
                        file_path=self.file_path
                    )
                    results.append(entity)
                    
        except SyntaxError as e:
            logger.error(f"Syntax error in Python code: {e}")
        except Exception as e:
            logger.error(f"Error parsing Python code: {e}")
        
        return results
    
    def _extract_dependencies(self, node: ast.AST) -> List[str]:
        """Extract function calls and dependencies from AST node."""
        dependencies = []
        
        class DependencyVisitor(ast.NodeVisitor):
            def visit_Call(self, node):
                if isinstance(node.func, ast.Name):
                    dependencies.append(node.func.id)
                elif isinstance(node.func, ast.Attribute):
                    if isinstance(node.func.value, ast.Name):
                        dependencies.append(f"{node.func.value.id}.{node.func.attr}")
                self.generic_visit(node)
        
        visitor = DependencyVisitor()
        visitor.visit(node)
        return list(set(dependencies))
    
    def extract_js_entities(self, code: str) -> List[CodeEntity]:
        """Extract functions and classes from JS/JSX code using enhanced regex."""
        results = []
        lines = code.splitlines()
        
        # Function declarations
        for match in re.finditer(r'function\s+(\w+)\s*\([^)]*\)\s*\{', code, re.MULTILINE):
            name = match.group(1)
            start_line = code[:match.start()].count('\n') + 1
            
            # Try to find the end of the function
            brace_count = 0
            pos = match.end() - 1
            end_pos = match.end()
            
            for i, char in enumerate(code[pos:]):
                if char == '{':
                    brace_count += 1
                elif char == '}':
                    brace_count -= 1
                    if brace_count == 0:
                        end_pos = pos + i + 1
                        break
            
            end_line = code[:end_pos].count('\n') + 1
            function_code = code[match.start():end_pos]
            
            entity = CodeEntity(
                type='Function',
                name=name,
                code=function_code,
                start_line=start_line,
                end_line=end_line,
                file_path=self.file_path
            )
            results.append(entity)
        
        # Arrow functions
        for match in re.finditer(r'const\s+(\w+)\s*=\s*\([^)]*\)\s*=>', code, re.MULTILINE):
            name = match.group(1)
            start_line = code[:match.start()].count('\n') + 1
            
            # Find end of arrow function (simplified)
            end_pos = match.end()
            for i, char in enumerate(code[match.end():]):
                if char == ';' or char == '\n':
                    end_pos = match.end() + i
                    break
            
            end_line = code[:end_pos].count('\n') + 1
            function_code = code[match.start():end_pos]
            
            entity = CodeEntity(
                type='ArrowFunction',
                name=name,
                code=function_code,
                start_line=start_line,
                end_line=end_line,
                file_path=self.file_path
            )
            results.append(entity)
        
        # Class declarations
        for match in re.finditer(r'class\s+(\w+)', code):
            name = match.group(1)
            start_line = code[:match.start()].count('\n') + 1
            
            # Find end of class (simplified)
            brace_count = 0
            pos = match.end()
            end_pos = len(code)
            
            for i, char in enumerate(code[pos:]):
                if char == '{':
                    brace_count += 1
                elif char == '}':
                    brace_count -= 1
                    if brace_count == 0:
                        end_pos = pos + i + 1
                        break
            
            end_line = code[:end_pos].count('\n') + 1
            class_code = code[match.start():end_pos]
            
            entity = CodeEntity(
                type='Class',
                name=name,
                code=class_code,
                start_line=start_line,
                end_line=end_line,
                file_path=self.file_path
            )
            results.append(entity)
        
        return results

class IntelligentChunker:
    """Intelligent code chunking that respects structure and context."""
    
    def __init__(self, max_chunk_size: int = 1000, overlap: int = 100):
        self.max_chunk_size = max_chunk_size
        self.overlap = overlap
    
    def chunk_code(self, code: str, preserve_structure: bool = True) -> List[Dict[str, Any]]:
        """Chunk code intelligently, preserving logical structure."""
        if not preserve_structure or len(code) <= self.max_chunk_size:
            return self._simple_chunk(code)
        
        # Try to chunk by logical boundaries
        chunks = []
        lines = code.splitlines()
        current_chunk = []
        current_size = 0
        
        for i, line in enumerate(lines):
            line_size = len(line) + 1  # +1 for newline
            
            # Check if adding this line would exceed chunk size
            if current_size + line_size > self.max_chunk_size and current_chunk:
                # Look for good breaking points
                if self._is_good_break_point(line, i, lines):
                    # Create chunk
                    chunk_content = '\n'.join(current_chunk)
                    chunks.append({
                        'content': chunk_content,
                        'start_line': i - len(current_chunk) + 1,
                        'end_line': i,
                        'size': current_size
                    })
                    
                    # Start new chunk with overlap
                    overlap_lines = current_chunk[-self.overlap:] if len(current_chunk) > self.overlap else current_chunk
                    current_chunk = overlap_lines + [line]
                    current_size = sum(len(l) + 1 for l in current_chunk)
                else:
                    current_chunk.append(line)
                    current_size += line_size
            else:
                current_chunk.append(line)
                current_size += line_size
        
        # Add remaining chunk
        if current_chunk:
            chunk_content = '\n'.join(current_chunk)
            chunks.append({
                'content': chunk_content,
                'start_line': len(lines) - len(current_chunk) + 1,
                'end_line': len(lines),
                'size': current_size
            })
        
        return chunks
    
    def _simple_chunk(self, code: str) -> List[Dict[str, Any]]:
        """Simple character-based chunking."""
        chunks = []
        for i in range(0, len(code), self.max_chunk_size):
            chunk = code[i:i + self.max_chunk_size]
            chunks.append({
                'content': chunk,
                'start_pos': i,
                'end_pos': i + len(chunk),
                'size': len(chunk)
            })
        return chunks
    
    def _is_good_break_point(self, line: str, line_num: int, lines: List[str]) -> bool:
        """Determine if this is a good point to break the chunk."""
        # Empty line
        if not line.strip():
            return True
        
        # Function or class definition
        if re.match(r'^\s*(def|class|function)\s+', line):
            return True
        
        # Import statements
        if re.match(r'^\s*(import|from)\s+', line):
            return True
        
        # Comments
        if re.match(r'^\s*#', line) or re.match(r'^\s*/[/*]', line):
            return True
        
        # End of block (closing brace)
        if re.match(r'^\s*}\s*$', line):
            return True
        
        return False

# Backward compatibility functions
def extract_python_functions_classes(code: str) -> List[Dict]:
    """Extract functions and classes from Python code (backward compatible)."""
    parser = CodeParser()
    entities = parser.extract_python_entities(code)
    return [{
        'type': entity.type,
        'name': entity.name,
        'code': entity.code
    } for entity in entities]

def extract_js_functions_classes(code: str) -> List[Dict]:
    """Extract functions and classes from JS/JSX code (backward compatible)."""
    parser = CodeParser()
    entities = parser.extract_js_entities(code)
    return [{
        'type': entity.type,
        'name': entity.name,
        'code': entity.code
    } for entity in entities]

def chunk_code(code: str, max_length: int = 1000) -> List[str]:
    """Chunk code into pieces (backward compatible)."""
    chunker = IntelligentChunker(max_chunk_size=max_length)
    chunks = chunker.chunk_code(code, preserve_structure=False)
    return [chunk['content'] for chunk in chunks]
