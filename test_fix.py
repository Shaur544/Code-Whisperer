#!/usr/bin/env python3
"""
Quick test to verify the server fix.
"""

import requests
import time

def test_fixed_server():
    """Test the fixed server with user-friendly explanations."""
    print("🧪 Testing Fixed Server")
    print("=" * 30)
    
    # Test the user-friendly endpoint
    print("\n1. Testing user-friendly endpoint...")
    
    try:
        response = requests.post(
            "http://localhost:8000/explain-repo-friendly",
            json={
                "repo_url": "https://github.com/octocat/Hello-World",
                "explanation_style": "beginner"
            },
            timeout=300
        )
        
        if response.status_code == 200:
            data = response.json()
            print("✅ Request successful!")
            print(f"Tech stack: {data['tech_stack']}")
            print(f"Files processed: {data['files_processed']}")
            print(f"Explanations: {len(data['explanations'])}")
            
            if data['explanations']:
                print(f"\nSample explanation:")
                print(f"File: {data['explanations'][0]['filename']}")
                print(f"Explanation: {data['explanations'][0]['explanation'][:200]}...")
        else:
            print(f"❌ Request failed: {response.status_code}")
            print(f"Error: {response.text}")
            
    except Exception as e:
        print(f"❌ Error: {e}")

if __name__ == "__main__":
    test_fixed_server()
