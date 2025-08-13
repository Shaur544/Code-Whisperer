"""
Output formatting utilities for Code Whisperer CLI
"""
import json
from typing import List, Dict, Any
from datetime import datetime


def format_markdown_output(explanations: List[Dict[str, Any]]) -> str:
    """Format explanations as Markdown."""
    output = ["# Code Whisperer Analysis Report"]
    output.append(f"*Generated on {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}*")
    output.append("")
    
    current_file = None
    for exp in explanations:
        filename = exp.get('filename', 'Unknown')
        entity = exp.get('entity', 'Unknown')
        entity_type = exp.get('type', 'chunk')
        explanation = exp.get('explanation', '')
        
        if filename != current_file:
            current_file = filename
            output.append(f"## 📄 {filename}")
            output.append("")
        
        if entity_type == 'chunk':
            output.append(f"### Code Chunk")
        else:
            output.append(f"### {entity_type.title()}: `{entity}`")
        
        output.append(f"**Explanation:**")
        output.append(explanation)
        output.append("")
    
    return "\n".join(output)


def format_html_output(explanations: List[Dict[str, Any]]) -> str:
    """Format explanations as HTML."""
    html_parts = [
        "<!DOCTYPE html>",
        "<html>",
        "<head>",
        "<title>Code Whisperer Analysis Report</title>",
        "<style>",
        "body { font-family: Arial, sans-serif; margin: 40px; }",
        "h1 { color: #2c3e50; }",
        "h2 { color: #3498db; border-bottom: 2px solid #3498db; }",
        "h3 { color: #e74c3c; }",
        "pre { background-color: #f8f9fa; padding: 10px; border-radius: 5px; }",
        "code { background-color: #f8f9fa; padding: 2px 4px; border-radius: 3px; }",
        ".explanation { margin: 15px 0; padding: 15px; background-color: #ecf0f1; border-radius: 5px; }",
        "</style>",
        "</head>",
        "<body>",
        "<h1>🤖 Code Whisperer Analysis Report</h1>",
        f"<p><em>Generated on {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}</em></p>",
    ]
    
    current_file = None
    for exp in explanations:
        filename = exp.get('filename', 'Unknown')
        entity = exp.get('entity', 'Unknown')
        entity_type = exp.get('type', 'chunk')
        explanation = exp.get('explanation', '')
        
        if filename != current_file:
            current_file = filename
            html_parts.append(f"<h2>📄 {filename}</h2>")
        
        if entity_type == 'chunk':
            html_parts.append("<h3>Code Chunk</h3>")
        else:
            html_parts.append(f"<h3>{entity_type.title()}: <code>{entity}</code></h3>")
        
        html_parts.append(f'<div class="explanation">{explanation}</div>')
    
    html_parts.extend(["</body>", "</html>"])
    return "\n".join(html_parts)


def format_audit_results(audit_results: Dict[str, Any]) -> str:
    """Format code audit results."""
    output = []
    
    # Summary
    output.append("## 📊 Summary")
    output.append(f"- **Files analyzed**: {audit_results.get('files_count', 0)}")
    output.append(f"- **Issues found**: {audit_results.get('issues_count', 0)}")
    output.append(f"- **Security vulnerabilities**: {audit_results.get('security_issues', 0)}")
    output.append(f"- **Code quality score**: {audit_results.get('quality_score', 'N/A')}/100")
    output.append("")
    
    # Issues by category
    issues = audit_results.get('issues', {})
    if issues:
        output.append("## 🔍 Issues by Category")
        for category, category_issues in issues.items():
            output.append(f"### {category.title()}")
            for issue in category_issues:
                output.append(f"- **{issue['file']}:{issue['line']}** - {issue['message']}")
            output.append("")
    
    # Recommendations
    recommendations = audit_results.get('recommendations', [])
    if recommendations:
        output.append("## 💡 Recommendations")
        for rec in recommendations:
            output.append(f"- {rec}")
        output.append("")
    
    return "\n".join(output)


def format_json_output(explanations: List[Dict[str, Any]]) -> str:
    """Format explanations as JSON."""
    output = {
        "timestamp": datetime.now().isoformat(),
        "tool": "Code Whisperer CLI",
        "explanations": explanations
    }
    return json.dumps(output, indent=2, ensure_ascii=False)
