#!/usr/bin/env python3
"""
Test script for optimized repository cloning performance.
"""

import time
from clone_repo import RepoCloner

def test_clone_performance():
    """Test the performance of optimized cloning."""
    print("🧪 Testing Repository Cloning Performance")
    print("=" * 50)
    
    # Test repositories of different sizes
    test_repos = [
        ("https://github.com/Shaur544/sample_infrabuild", "Small repo"),
        ("https://github.com/twbs/bootstrap", "Medium repo"),
        ("https://github.com/microsoft/vscode", "Large repo (will be slow)")
    ]
    
    cloner = RepoCloner()
    
    for repo_url, description in test_repos:
        print(f"\n📦 Testing {description}: {repo_url}")
        
        start_time = time.time()
        
        try:
            # Clone the repository
            destination = cloner.clone_repo(repo_url)
            
            clone_time = time.time() - start_time
            
            # Get repository info
            repo_info = cloner.get_repo_info()
            
            # Get code files
            code_files = cloner.filter_code_files(max_files=50)
            
            print(f"✅ Clone successful in {clone_time:.2f}s")
            print(f"   Branch: {repo_info.get('branch', 'unknown')}")
            print(f"   Commit: {repo_info.get('commit', 'unknown')}")
            print(f"   Size: {repo_info.get('size_mb', 0):.2f} MB")
            print(f"   Code files found: {len(code_files)}")
            
            # Show sample code files
            if code_files:
                print(f"   Sample files: {', '.join(code_files[:3])}")
            
        except Exception as e:
            print(f"❌ Clone failed: {e}")
        
        print("-" * 30)

if __name__ == "__main__":
    test_clone_performance()
