#!/usr/bin/env python3
"""
Test script for Code Whisperer FastAPI API.
"""

import requests
import json
import time
import argparse
from typing import Dict, Any

# Test configuration
API_BASE_URL = "http://localhost:8000"
TEST_REPOS = [
    "https://github.com/twbs/bootstrap",
    "https://github.com/python/cpython",
    "https://github.com/microsoft/vscode",
    "https://github.com/facebook/react"
]

def test_health_check() -> bool:
    """Test the health check endpoint."""
    try:
        response = requests.get(f"{API_BASE_URL}/health")
        if response.status_code == 200:
            data = response.json()
            print(f"✅ Health check passed: {data}")
            return True
        else:
            print(f"❌ Health check failed: {response.status_code}")
            return False
    except Exception as e:
        print(f"❌ Health check error: {e}")
        return False

def test_explain_repo(repo_url: str) -> Dict[str, Any]:
    """Test the explain-repo endpoint."""
    try:
        print(f"🔍 Testing repository: {repo_url}")
        
        start_time = time.time()
        
        # Make the API request
        response = requests.post(
            f"{API_BASE_URL}/explain-repo",
            json={"repo_url": repo_url},
            timeout=300  # 5 minute timeout
        )
        
        end_time = time.time()
        
        if response.status_code == 200:
            data = response.json()
            
            print(f"✅ Repository explained successfully!")
            print(f"📊 Files processed: {data['files_processed']}")
            print(f"🛠️ Tech stack: {', '.join(data['tech_stack'])}")
            print(f"📝 Explanations generated: {len(data['explanations'])}")
            print(f"⏱️ Processing time: {data['processing_time']:.2f}s")
            print(f"🤖 Model load time: {data.get('model_load_time', 'N/A')}")
            print(f"🕐 Total time: {end_time - start_time:.2f}s")
            
            return data
        else:
            print(f"❌ Repository explanation failed: {response.status_code}")
            print(f"Error: {response.text}")
            return {"error": response.text}
            
    except Exception as e:
        print(f"❌ Repository explanation error: {e}")
        return {"error": str(e)}

def test_root_endpoint() -> bool:
    """Test the root endpoint."""
    try:
        response = requests.get(f"{API_BASE_URL}/")
        if response.status_code == 200:
            data = response.json()
            print(f"✅ Root endpoint: {data}")
            return True
        else:
            print(f"❌ Root endpoint failed: {response.status_code}")
            return False
    except Exception as e:
        print(f"❌ Root endpoint error: {e}")
        return False

def main():
    """Main test function."""
    parser = argparse.ArgumentParser(description="Test Code Whisperer API")
    parser.add_argument("--repo", type=str, help="Specific repository URL to test")
    parser.add_argument("--all", action="store_true", help="Test all predefined repositories")
    args = parser.parse_args()
    
    print("🧪 Code Whisperer API Tests")
    print("=" * 50)
    
    # Test 1: Health check
    print("\\n1. Testing health check...")
    if not test_health_check():
        print("❌ Health check failed. Make sure the server is running.")
        return
    
    # Test 2: Root endpoint
    print("\\n2. Testing root endpoint...")
    test_root_endpoint()
    
    # Test 3: Repository explanation
    print("\\n3. Testing repository explanation...")
    
    repos_to_test = []
    if args.repo:
        repos_to_test = [args.repo]
    elif args.all:
        repos_to_test = TEST_REPOS
    else:
        # Default to a small test repo
        repos_to_test = ["https://github.com/octocat/Hello-World"]
    
    for repo_url in repos_to_test:
        result = test_explain_repo(repo_url)
        
        if "error" not in result:
            print(f"\\n📋 Sample explanation (first 3):")
            for i, explanation in enumerate(result.get("explanations", [])[:3]):
                print(f"  {i+1}. {explanation.get('filename', 'Unknown')} - {explanation.get('type', 'Unknown')}")
                print(f"     {explanation.get('explanation', '')[:100]}...")
        
        print("\\n" + "-" * 50)
    
    print("\\n🎉 Testing completed!")

if __name__ == "__main__":
    main()
