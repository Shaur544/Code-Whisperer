#!/usr/bin/env python3
"""
Test script for optimized model loading.
"""

import time
import requests
import json

API_BASE_URL = "http://localhost:8000"

def test_model_loading_performance():
    """Test that the model is loaded once and cached."""
    print("🧪 Testing Model Loading Performance")
    print("=" * 50)
    
    # Test 1: Health check
    print("\n1. Testing health check...")
    response = requests.get(f"{API_BASE_URL}/health")
    if response.status_code == 200:
        data = response.json()
        print(f"✅ Health check: {data}")
        print(f"Model loaded: {data['ai_model_loaded']}")
    else:
        print(f"❌ Health check failed: {response.status_code}")
        return
    
    # Test 2: First repo explanation (should load model)
    print("\n2. Testing first repo explanation (should load model)...")
    start_time = time.time()
    
    response = requests.post(
        f"{API_BASE_URL}/explain-repo",
        json={"repo_url": "https://github.com/octocat/Hello-World"},
        timeout=300
    )
    
    first_request_time = time.time() - start_time
    print(f"First request time: {first_request_time:.2f}s")
    
    if response.status_code == 200:
        data = response.json()
        print(f"✅ First request successful!")
        print(f"Model load time: {data.get('ai_model_load_time', 'N/A')}")
        print(f"Clone time: {data.get('clone_time', 'N/A')}")
        print(f"Processing time: {data['processing_time']:.2f}s")
        if data.get('repo_info'):
            repo_info = data['repo_info']
            print(f"Repo size: {repo_info.get('size_mb', 0):.2f} MB")
            print(f"Branch: {repo_info.get('branch', 'unknown')}")
    else:
        print(f"❌ First request failed: {response.status_code}")
        print(f"Error: {response.text}")
        return
    
    # Test 3: Second repo explanation (should use cached model)
    print("\n3. Testing second repo explanation (should use cached model)...")
    start_time = time.time()
    
    response = requests.post(
        f"{API_BASE_URL}/explain-repo",
        json={"repo_url": "https://github.com/octocat/Hello-World"},
        timeout=300
    )
    
    second_request_time = time.time() - start_time
    print(f"Second request time: {second_request_time:.2f}s")
    
    if response.status_code == 200:
        data = response.json()
        print(f"✅ Second request successful!")
        print(f"Model load time: {data.get('ai_model_load_time', 'N/A')} (should be None)")
        print(f"Clone time: {data.get('clone_time', 'N/A')}")
        print(f"Processing time: {data['processing_time']:.2f}s")
        if data.get('repo_info'):
            repo_info = data['repo_info']
            print(f"Repo size: {repo_info.get('size_mb', 0):.2f} MB")
        
        # Calculate speedup
        speedup = first_request_time / second_request_time
        print(f"\n🚀 Speedup: {speedup:.2f}x faster")
        
        if data.get('ai_model_load_time') is None:
            print("✅ Model caching is working - no model reload on second request!")
        else:
            print("❌ Model caching is NOT working - model reloaded on second request!")
    else:
        print(f"❌ Second request failed: {response.status_code}")
        print(f"Error: {response.text}")

if __name__ == "__main__":
    test_model_loading_performance()
