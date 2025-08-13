import torch
from transformers import AutoTokenizer, AutoModelForCausalLM
import logging
from typing import Tuple, Optional
from pathlib import Path
import os

logger = logging.getLogger(__name__)

class ModelLoader:
    """Handles loading and managing AI models for code explanation."""
    
    def __init__(self, model_id: str = "bigcode/starcoderbase-1b", cache_dir: Optional[str] = None):
        self.model_id = model_id
        self.cache_dir = cache_dir or os.path.expanduser("~/.cache/code-whisperer/models")
        self.model = None
        self.tokenizer = None
        self.device = None
        
    def _get_optimal_device(self) -> torch.device:
        """Select the best available device for inference."""
        if torch.backends.mps.is_available():
            logger.info("Using Apple MPS device")
            return torch.device("mps")
        elif torch.cuda.is_available():
            logger.info("Using CUDA device")
            return torch.device("cuda")
        else:
            logger.info("Using CPU device")
            return torch.device("cpu")
    
    def load_model(self) -> Tuple[AutoModelForCausalLM, AutoTokenizer, torch.device]:
        """Load the model, tokenizer, and determine device."""
        try:
            logger.info(f"🔄 Loading StarCoder model: {self.model_id}")
            
            # Create cache directory if it doesn't exist
            Path(self.cache_dir).mkdir(parents=True, exist_ok=True)
            
            # Load tokenizer
            logger.info("Loading tokenizer...")
            self.tokenizer = AutoTokenizer.from_pretrained(
                self.model_id,
                cache_dir=self.cache_dir,
                trust_remote_code=True
            )
            
            # Handle missing pad token
            if self.tokenizer.pad_token is None:
                self.tokenizer.pad_token = self.tokenizer.eos_token
            
            # Load model
            logger.info("Loading model...")
            self.model = AutoModelForCausalLM.from_pretrained(
                self.model_id,
                cache_dir=self.cache_dir,
                torch_dtype=torch.float16 if torch.cuda.is_available() or torch.backends.mps.is_available() else torch.float32,
                device_map="auto" if torch.cuda.is_available() else None,
                trust_remote_code=True
            )
            
            # Move to optimal device
            self.device = self._get_optimal_device()
            if not torch.cuda.is_available():  # device_map="auto" handles CUDA placement
                self.model.to(self.device)
            
            # Set to evaluation mode
            self.model.eval()
            
            logger.info(f"✅ Model loaded successfully on {self.device}!")
            return self.model, self.tokenizer, self.device
            
        except Exception as e:
            logger.error(f"Failed to load model: {str(e)}")
            raise
    
    def get_model_info(self) -> dict:
        """Get information about the loaded model."""
        if self.model is None:
            return {"status": "not_loaded"}
        
        return {
            "status": "loaded",
            "model_id": self.model_id,
            "device": str(self.device),
            "parameters": sum(p.numel() for p in self.model.parameters()),
            "memory_usage": torch.cuda.memory_allocated() if torch.cuda.is_available() else "N/A"
        }
    
    def generate_text(self, prompt: str, max_new_tokens: int = 150, temperature: float = 0.3) -> str:
        """Generate text using the loaded model."""
        if self.model is None or self.tokenizer is None:
            raise RuntimeError("Model not loaded. Call load_model() first.")
        
        try:
            # Tokenize input
            inputs = self.tokenizer(
                prompt,
                return_tensors="pt",
                padding=True,
                truncation=True,
                max_length=1024
            ).to(self.device)
            
            # Generate
            with torch.no_grad():
                outputs = self.model.generate(
                    **inputs,
                    max_new_tokens=max_new_tokens,
                    temperature=temperature,
                    do_sample=True,
                    pad_token_id=self.tokenizer.eos_token_id,
                    eos_token_id=self.tokenizer.eos_token_id
                )
            
            # Decode output
            generated_text = self.tokenizer.decode(outputs[0], skip_special_tokens=True)
            
            # Return only the generated part
            return generated_text[len(prompt):].strip()
            
        except Exception as e:
            logger.error(f"Error during text generation: {str(e)}")
            raise
    
    def unload_model(self):
        """Unload the model to free memory."""
        if self.model is not None:
            del self.model
            self.model = None
        if self.tokenizer is not None:
            del self.tokenizer
            self.tokenizer = None
        if torch.cuda.is_available():
            torch.cuda.empty_cache()
        logger.info("Model unloaded successfully")

# Backward compatibility function
def load_starcoder_model(model_id: str = "bigcode/starcoderbase-1b") -> Tuple[AutoModelForCausalLM, AutoTokenizer, torch.device]:
    """Load StarCoder model with backward compatibility."""
    loader = ModelLoader(model_id)
    return loader.load_model()

