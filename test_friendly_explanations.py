#!/usr/bin/env python3
"""
Test script for user-friendly code explanations.
"""

import requests
import json
import time

API_BASE_URL = "http://localhost:8000"

def test_explanation_styles():
    """Test different explanation styles for the same repository."""
    print("🧪 Testing User-Friendly Code Explanations")
    print("=" * 50)
    
    # Test repository
    test_repo = "https://github.com/Shaur544/sample_infrabuild"
    
    # Test different explanation styles
    styles = ["beginner", "intermediate", "advanced"]
    
    for style in styles:
        print(f"\n📚 Testing {style} style explanations...")
        print("-" * 30)
        
        start_time = time.time()
        
        try:
            response = requests.post(
                f"{API_BASE_URL}/explain-repo-friendly",
                json={
                    "repo_url": test_repo,
                    "explanation_style": style
                },
                timeout=300
            )
            
            request_time = time.time() - start_time
            
            if response.status_code == 200:
                data = response.json()
                
                print(f"✅ {style.title()} explanations generated!")
                print(f"⏱️  Request time: {request_time:.2f}s")
                print(f"📊 Files processed: {data['files_processed']}")
                print(f"📝 Explanations: {len(data['explanations'])}")
                
                # Show sample explanations
                if data['explanations']:
                    print(f"\n📖 Sample {style} explanation:")
                    sample = data['explanations'][0]
                    print(f"File: {sample['filename']}")
                    print(f"Explanation: {sample['explanation'][:200]}...")
                    
            else:
                print(f"❌ {style.title()} request failed: {response.status_code}")
                print(f"Error: {response.text}")
        
        except Exception as e:
            print(f"❌ Error testing {style} style: {e}")
    
    print("\n🎉 User-friendly explanation testing completed!")

def test_simple_explanation():
    """Test with a simple repository for beginners."""
    print("\n🔰 Testing Simple Explanation for Beginners")
    print("=" * 50)
    
    response = requests.post(
        f"{API_BASE_URL}/explain-repo-friendly",
        json={
            "repo_url": "https://github.com/octocat/Hello-World",
            "explanation_style": "beginner"
        },
        timeout=300
    )
    
    if response.status_code == 200:
        data = response.json()
        print("✅ Simple explanation generated!")
        
        # Show all explanations for beginners
        for i, explanation in enumerate(data['explanations'][:3]):
            print(f"\n📖 Explanation {i+1}:")
            print(f"File: {explanation['filename']}")
            print(f"Simple explanation: {explanation['explanation']}")
            print("-" * 50)
    else:
        print(f"❌ Simple explanation failed: {response.status_code}")

if __name__ == "__main__":
    test_explanation_styles()
    test_simple_explanation()
