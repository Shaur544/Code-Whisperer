#!/bin/bash

# Test script for Code Whisperer API using cURL

echo "🧪 Testing Code Whisperer API with cURL"
echo "======================================="

# Test 1: Health Check
echo -e "\n1. Testing health check..."
curl -s "http://localhost:8000/health" | jq '.'

# Test 2: Root endpoint
echo -e "\n2. Testing root endpoint..."
curl -s "http://localhost:8000/" | jq '.'

# Test 3: Explain Repository (Technical)
echo -e "\n3. Testing explain-repo endpoint (technical)..."
echo "   Repository: https://github.com/octocat/Hello-World"

curl -s -X POST "http://localhost:8000/explain-repo" \
  -H "Content-Type: application/json" \
  -d '{"repo_url": "https://github.com/octocat/Hello-World"}' \
  | jq '{
    status: .status,
    repo_url: .repo_url,
    files_processed: .files_processed,
    tech_stack: .tech_stack,
    clone_time: .clone_time,
    processing_time: .processing_time,
    ai_model_load_time: .ai_model_load_time,
    repo_info: .repo_info,
    explanations_count: (.explanations | length)
  }'

# Test 4: Explain Repository (User-Friendly)
echo -e "\n4. Testing explain-repo-friendly endpoint (for beginners)..."
echo "   Repository: https://github.com/octocat/Hello-World"
echo "   Style: beginner"

curl -s -X POST "http://localhost:8000/explain-repo-friendly" \
  -H "Content-Type: application/json" \
  -d '{"repo_url": "https://github.com/octocat/Hello-World", "explanation_style": "beginner"}' \
  | jq '{
    status: .status,
    repo_url: .repo_url,
    files_processed: .files_processed,
    tech_stack: .tech_stack,
    clone_time: .clone_time,
    processing_time: .processing_time,
    explanations_count: (.explanations | length),
    sample_explanation: .explanations[0].explanation
  }'

echo -e "\n✅ cURL tests completed!"
