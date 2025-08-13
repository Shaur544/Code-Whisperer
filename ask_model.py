import torch
from transformers import AutoModelForCausalLM, AutoTokenizer

# Load model and tokenizer
model_id = "bigcode/starcoderbase-1b"
tokenizer = AutoTokenizer.from_pretrained(model_id)
model = AutoModelForCausalLM.from_pretrained(model_id)
model.eval()

# Use Apple GPU if available
device = torch.device("mps" if torch.backends.mps.is_available() else "cpu")
model.to(device)

# Ask the user for code input
code_input = input("Paste code you'd like explained:\n")

# Prompt engineering
prompt = f"""# Code:
{code_input}

# Explanation:"""

# Tokenize + move to device
inputs = tokenizer(prompt, return_tensors="pt").to(device)

# Generate response
with torch.no_grad():
    outputs = model.generate(**inputs, max_new_tokens=150, temperature=0.3)

# Decode output
response = tokenizer.decode(outputs[0], skip_special_tokens=True)
print("\n🧠 StarCoder's Explanation:\n")
print(response[len(prompt):])
