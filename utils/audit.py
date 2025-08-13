"""
Code audit system for quality assurance
"""
import ast
import re
import os
from typing import List, Dict, Any
from collections import defaultdict


def run_code_audit(code_files: List[Dict[str, str]]) -> Dict[str, Any]:
    """Run comprehensive code audit on files."""
    audit_results = {
        'files_count': len(code_files),
        'issues_count': 0,
        'security_issues': 0,
        'quality_score': 0,
        'issues': defaultdict(list),
        'recommendations': []
    }
    
    total_score = 0
    
    for file_info in code_files:
        filename = file_info['filename']
        content = file_info['content']
        
        # Determine file type and run appropriate checks
        if filename.endswith('.py'):
            file_score = audit_python_file(filename, content, audit_results)
        elif filename.endswith(('.js', '.jsx', '.ts', '.tsx')):
            file_score = audit_javascript_file(filename, content, audit_results)
        else:
            file_score = audit_generic_file(filename, content, audit_results)
        
        total_score += file_score
    
    # Calculate average quality score
    if code_files:
        audit_results['quality_score'] = round(total_score / len(code_files), 2)
    
    # Generate recommendations
    audit_results['recommendations'] = generate_recommendations(audit_results)
    
    return dict(audit_results)


def audit_python_file(filename: str, content: str, audit_results: Dict) -> float:
    """Audit Python file for common issues."""
    issues = []
    score = 100
    
    lines = content.split('\n')
    
    try:
        # Parse AST for structure analysis
        tree = ast.parse(content)
        
        # Check for complexity issues
        complexity_issues = check_complexity(tree, filename)
        issues.extend(complexity_issues)
        
        # Check for security issues
        security_issues = check_python_security(tree, filename)
        issues.extend(security_issues)
        audit_results['security_issues'] += len(security_issues)
        
    except SyntaxError as e:
        issues.append({
            'file': filename,
            'line': e.lineno or 1,
            'message': f"Syntax error: {e.msg}",
            'severity': 'error'
        })
        score -= 50
    
    # Check for style issues
    style_issues = check_python_style(lines, filename)
    issues.extend(style_issues)
    
    # Update audit results
    audit_results['issues']['python'].extend(issues)
    audit_results['issues_count'] += len(issues)
    
    # Calculate score deduction
    for issue in issues:
        if issue['severity'] == 'error':
            score -= 20
        elif issue['severity'] == 'warning':
            score -= 10
        else:
            score -= 5
    
    return max(0, score)


def audit_javascript_file(filename: str, content: str, audit_results: Dict) -> float:
    """Audit JavaScript/TypeScript file for common issues."""
    issues = []
    score = 100
    
    lines = content.split('\n')
    
    # Check for common JavaScript issues
    js_issues = check_javascript_issues(lines, filename)
    issues.extend(js_issues)
    
    # Check for security issues
    security_issues = check_javascript_security(lines, filename)
    issues.extend(security_issues)
    audit_results['security_issues'] += len(security_issues)
    
    # Update audit results
    audit_results['issues']['javascript'].extend(issues)
    audit_results['issues_count'] += len(issues)
    
    # Calculate score deduction
    for issue in issues:
        if issue['severity'] == 'error':
            score -= 20
        elif issue['severity'] == 'warning':
            score -= 10
        else:
            score -= 5
    
    return max(0, score)


def audit_generic_file(filename: str, content: str, audit_results: Dict) -> float:
    """Audit generic file for basic issues."""
    issues = []
    score = 100
    
    lines = content.split('\n')
    
    # Check for common issues
    for i, line in enumerate(lines, 1):
        # Check for trailing whitespace
        if line.endswith(' ') or line.endswith('\t'):
            issues.append({
                'file': filename,
                'line': i,
                'message': "Trailing whitespace",
                'severity': 'info'
            })
        
        # Check for very long lines
        if len(line) > 120:
            issues.append({
                'file': filename,
                'line': i,
                'message': f"Line too long ({len(line)} characters)",
                'severity': 'warning'
            })
    
    # Update audit results
    audit_results['issues']['generic'].extend(issues)
    audit_results['issues_count'] += len(issues)
    
    # Calculate score deduction
    for issue in issues:
        if issue['severity'] == 'warning':
            score -= 5
        else:
            score -= 2
    
    return max(0, score)


def check_complexity(tree: ast.AST, filename: str) -> List[Dict[str, Any]]:
    """Check for cyclomatic complexity issues."""
    issues = []
    
    class ComplexityVisitor(ast.NodeVisitor):
        def __init__(self):
            self.complexity = 1
            self.function_name = None
            self.line_number = 1
        
        def visit_FunctionDef(self, node):
            old_complexity = self.complexity
            old_function = self.function_name
            old_line = self.line_number
            
            self.complexity = 1
            self.function_name = node.name
            self.line_number = node.lineno
            
            self.generic_visit(node)
            
            if self.complexity > 10:
                issues.append({
                    'file': filename,
                    'line': self.line_number,
                    'message': f"Function '{self.function_name}' has high complexity ({self.complexity})",
                    'severity': 'warning'
                })
            
            self.complexity = old_complexity
            self.function_name = old_function
            self.line_number = old_line
        
        def visit_If(self, node):
            self.complexity += 1
            self.generic_visit(node)
        
        def visit_For(self, node):
            self.complexity += 1
            self.generic_visit(node)
        
        def visit_While(self, node):
            self.complexity += 1
            self.generic_visit(node)
        
        def visit_Try(self, node):
            self.complexity += 1
            self.generic_visit(node)
    
    visitor = ComplexityVisitor()
    visitor.visit(tree)
    
    return issues


def check_python_security(tree: ast.AST, filename: str) -> List[Dict[str, Any]]:
    """Check for common Python security issues."""
    issues = []
    
    class SecurityVisitor(ast.NodeVisitor):
        def visit_Call(self, node):
            # Check for dangerous functions
            if isinstance(node.func, ast.Name):
                if node.func.id in ['eval', 'exec']:
                    issues.append({
                        'file': filename,
                        'line': node.lineno,
                        'message': f"Dangerous function '{node.func.id}' used",
                        'severity': 'error'
                    })
                elif node.func.id in ['input', 'raw_input']:
                    issues.append({
                        'file': filename,
                        'line': node.lineno,
                        'message': f"User input function '{node.func.id}' - validate input",
                        'severity': 'warning'
                    })
            
            self.generic_visit(node)
        
        def visit_Import(self, node):
            for alias in node.names:
                if alias.name in ['pickle', 'cPickle']:
                    issues.append({
                        'file': filename,
                        'line': node.lineno,
                        'message': f"Potentially unsafe module '{alias.name}' imported",
                        'severity': 'warning'
                    })
            
            self.generic_visit(node)
    
    visitor = SecurityVisitor()
    visitor.visit(tree)
    
    return issues


def check_python_style(lines: List[str], filename: str) -> List[Dict[str, Any]]:
    """Check for Python style issues."""
    issues = []
    
    for i, line in enumerate(lines, 1):
        # Check for line length
        if len(line) > 88:
            issues.append({
                'file': filename,
                'line': i,
                'message': f"Line too long ({len(line)} characters)",
                'severity': 'warning'
            })
        
        # Check for missing docstrings (simplified)
        if line.strip().startswith(('def ', 'class ')) and not line.strip().endswith(':'):
            issues.append({
                'file': filename,
                'line': i,
                'message': "Missing docstring",
                'severity': 'info'
            })
    
    return issues


def check_javascript_issues(lines: List[str], filename: str) -> List[Dict[str, Any]]:
    """Check for common JavaScript issues."""
    issues = []
    
    for i, line in enumerate(lines, 1):
        # Check for console.log statements
        if 'console.log' in line:
            issues.append({
                'file': filename,
                'line': i,
                'message': "Remove console.log statement",
                'severity': 'warning'
            })
        
        # Check for == instead of ===
        if re.search(r'(?<![=!])={2}(?!=)', line):
            issues.append({
                'file': filename,
                'line': i,
                'message': "Use === instead of ==",
                'severity': 'warning'
            })
        
        # Check for var declarations
        if re.search(r'\bvar\s+', line):
            issues.append({
                'file': filename,
                'line': i,
                'message': "Use let or const instead of var",
                'severity': 'info'
            })
    
    return issues


def check_javascript_security(lines: List[str], filename: str) -> List[Dict[str, Any]]:
    """Check for JavaScript security issues."""
    issues = []
    
    for i, line in enumerate(lines, 1):
        # Check for eval usage
        if 'eval(' in line:
            issues.append({
                'file': filename,
                'line': i,
                'message': "Avoid using eval() - security risk",
                'severity': 'error'
            })
        
        # Check for innerHTML usage
        if 'innerHTML' in line:
            issues.append({
                'file': filename,
                'line': i,
                'message': "innerHTML can be unsafe - consider textContent",
                'severity': 'warning'
            })
    
    return issues


def generate_recommendations(audit_results: Dict[str, Any]) -> List[str]:
    """Generate recommendations based on audit results."""
    recommendations = []
    
    if audit_results['security_issues'] > 0:
        recommendations.append("Review and fix security vulnerabilities")
    
    if audit_results['quality_score'] < 70:
        recommendations.append("Improve code quality and maintainability")
    
    if audit_results['issues_count'] > 20:
        recommendations.append("Consider refactoring to reduce issues")
    
    if not recommendations:
        recommendations.append("Code quality looks good! Keep up the good work.")
    
    return recommendations
