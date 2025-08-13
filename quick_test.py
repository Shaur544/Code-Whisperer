#!/usr/bin/env python3
"""
Quick test to verify model loading performance.
"""

import time
from load_model import ModelLoader

print("🧪 Testing Model Loading Performance")
print("=" * 50)

# Test 1: Load model from cache
print("\n1. Loading model (should use cache)...")
start_time = time.time()

loader = ModelLoader()
model, tokenizer, device = loader.load_model()

load_time = time.time() - start_time
print(f"✅ Model loaded in {load_time:.2f}s")
print(f"Device: {device}")
print(f"Model ID: {loader.model_id}")

# Test 2: Generate text to verify model works
print("\n2. Testing text generation...")
start_time = time.time()

prompt = "def hello_world():"
result = loader.generate_text(prompt, max_new_tokens=50)

gen_time = time.time() - start_time
print(f"✅ Text generated in {gen_time:.2f}s")
print(f"Result: {result}")

# Test 3: Test multiple generations (should be fast)
print("\n3. Testing multiple generations...")
start_time = time.time()

for i in range(3):
    prompt = f"# Function {i+1}:"
    result = loader.generate_text(prompt, max_new_tokens=30)
    print(f"Generation {i+1}: {result[:50]}...")

multi_gen_time = time.time() - start_time
print(f"✅ Multiple generations completed in {multi_gen_time:.2f}s")

print("\n🎉 Model loading test completed!")
