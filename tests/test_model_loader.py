"""
Unit tests for model loader functionality
"""
import pytest
import torch
from unittest.mock import Mock, patch, MagicMock
from load_model import ModelLoader, load_starcoder_model


class TestModelLoader:
    """Test cases for ModelLoader class."""
    
    def test_init_default_params(self):
        """Test ModelLoader initialization with default parameters."""
        loader = ModelLoader()
        assert loader.model_id == "bigcode/starcoderbase-1b"
        assert loader.cache_dir.endswith("code-whisperer/models")
        assert loader.model is None
        assert loader.tokenizer is None
        assert loader.device is None
    
    def test_init_custom_params(self):
        """Test ModelLoader initialization with custom parameters."""
        custom_id = "custom/model"
        custom_cache = "/tmp/custom_cache"
        loader = ModelLoader(model_id=custom_id, cache_dir=custom_cache)
        assert loader.model_id == custom_id
        assert loader.cache_dir == custom_cache
    
    @patch('torch.backends.mps.is_available')
    @patch('torch.cuda.is_available')
    def test_get_optimal_device_mps(self, mock_cuda, mock_mps):
        """Test device selection when MPS is available."""
        mock_mps.return_value = True
        mock_cuda.return_value = False
        
        loader = ModelLoader()
        device = loader._get_optimal_device()
        
        assert device.type == "mps"
    
    @patch('torch.backends.mps.is_available')
    @patch('torch.cuda.is_available')
    def test_get_optimal_device_cuda(self, mock_cuda, mock_mps):
        """Test device selection when CUDA is available."""
        mock_mps.return_value = False
        mock_cuda.return_value = True
        
        loader = ModelLoader()
        device = loader._get_optimal_device()
        
        assert device.type == "cuda"
    
    @patch('torch.backends.mps.is_available')
    @patch('torch.cuda.is_available')
    def test_get_optimal_device_cpu(self, mock_cuda, mock_mps):
        """Test device selection when only CPU is available."""
        mock_mps.return_value = False
        mock_cuda.return_value = False
        
        loader = ModelLoader()
        device = loader._get_optimal_device()
        
        assert device.type == "cpu"
    
    @patch('load_model.AutoTokenizer.from_pretrained')
    @patch('load_model.AutoModelForCausalLM.from_pretrained')
    @patch('load_model.Path.mkdir')
    @patch('torch.backends.mps.is_available')
    @patch('torch.cuda.is_available')
    def test_load_model_success(self, mock_cuda, mock_mps, mock_mkdir, mock_model, mock_tokenizer):
        """Test successful model loading."""
        # Setup mocks
        mock_cuda.return_value = False
        mock_mps.return_value = True
        
        mock_tokenizer_instance = Mock()
        mock_tokenizer_instance.pad_token = None
        mock_tokenizer_instance.eos_token = "<EOS>"
        mock_tokenizer.return_value = mock_tokenizer_instance
        
        mock_model_instance = Mock()
        mock_model_instance.eval.return_value = None
        mock_model_instance.to.return_value = None
        mock_model.return_value = mock_model_instance
        
        # Test
        loader = ModelLoader()
        model, tokenizer, device = loader.load_model()
        
        # Assertions
        assert model == mock_model_instance
        assert tokenizer == mock_tokenizer_instance
        assert device.type == "mps"
        assert tokenizer.pad_token == "<EOS>"
        mock_model_instance.eval.assert_called_once()
    
    @patch('load_model.AutoTokenizer.from_pretrained')
    def test_load_model_failure(self, mock_tokenizer):
        """Test model loading failure."""
        mock_tokenizer.side_effect = Exception("Network error")
        
        loader = ModelLoader()
        
        with pytest.raises(Exception) as exc_info:
            loader.load_model()
        
        assert "Network error" in str(exc_info.value)
    
    def test_get_model_info_not_loaded(self):
        """Test get_model_info when model is not loaded."""
        loader = ModelLoader()
        info = loader.get_model_info()
        
        assert info["status"] == "not_loaded"
    
    def test_get_model_info_loaded(self):
        """Test get_model_info when model is loaded."""
        loader = ModelLoader()
        loader.model = Mock()
        loader.device = torch.device("cpu")
        loader.model.parameters.return_value = [torch.tensor([1, 2, 3])]
        
        info = loader.get_model_info()
        
        assert info["status"] == "loaded"
        assert info["device"] == "cpu"
        assert info["parameters"] == 3
    
    def test_generate_text_model_not_loaded(self):
        """Test generate_text when model is not loaded."""
        loader = ModelLoader()
        
        with pytest.raises(RuntimeError) as exc_info:
            loader.generate_text("test prompt")
        
        assert "Model not loaded" in str(exc_info.value)
    
    @patch('torch.no_grad')
    def test_generate_text_success(self, mock_no_grad):
        """Test successful text generation."""
        # Setup mocks
        loader = ModelLoader()
        
        mock_tokenizer = Mock()
        mock_tokenizer.return_value = {"input_ids": torch.tensor([[1, 2, 3]])}
        mock_tokenizer.decode.return_value = "test prompt generated text"
        mock_tokenizer.eos_token_id = 2
        loader.tokenizer = mock_tokenizer
        
        mock_model = Mock()
        mock_model.generate.return_value = torch.tensor([[1, 2, 3, 4, 5]])
        loader.model = mock_model
        
        loader.device = torch.device("cpu")
        
        # Test
        result = loader.generate_text("test prompt")
        
        # Assertions
        assert result == "generated text"
        mock_model.generate.assert_called_once()
    
    def test_unload_model(self):
        """Test model unloading."""
        loader = ModelLoader()
        loader.model = Mock()
        loader.tokenizer = Mock()
        
        loader.unload_model()
        
        assert loader.model is None
        assert loader.tokenizer is None


class TestBackwardCompatibility:
    """Test backward compatibility functions."""
    
    @patch('load_model.ModelLoader')
    def test_load_starcoder_model(self, mock_loader_class):
        """Test backward compatibility function."""
        mock_loader = Mock()
        mock_loader.load_model.return_value = ("model", "tokenizer", "device")
        mock_loader_class.return_value = mock_loader
        
        result = load_starcoder_model("test/model")
        
        assert result == ("model", "tokenizer", "device")
        mock_loader_class.assert_called_once_with("test/model")
        mock_loader.load_model.assert_called_once()


class TestIntegration:
    """Integration tests for model loader."""
    
    @pytest.mark.integration
    @patch('load_model.AutoTokenizer.from_pretrained')
    @patch('load_model.AutoModelForCausalLM.from_pretrained')
    def test_full_model_loading_flow(self, mock_model, mock_tokenizer):
        """Test full model loading flow with mocked components."""
        # Setup realistic mocks
        mock_tokenizer_instance = Mock()
        mock_tokenizer_instance.pad_token = None
        mock_tokenizer_instance.eos_token = "<|endoftext|>"
        mock_tokenizer_instance.eos_token_id = 50256
        mock_tokenizer.return_value = mock_tokenizer_instance
        
        mock_model_instance = Mock()
        mock_model_instance.eval.return_value = None
        mock_model_instance.to.return_value = None
        mock_model_instance.parameters.return_value = [torch.zeros(1000)]
        mock_model.return_value = mock_model_instance
        
        # Test complete flow
        loader = ModelLoader()
        model, tokenizer, device = loader.load_model()
        
        # Verify setup
        assert model is not None
        assert tokenizer is not None
        assert device is not None
        
        # Test model info
        info = loader.get_model_info()
        assert info["status"] == "loaded"
        assert info["parameters"] == 1000
        
        # Test unload
        loader.unload_model()
        assert loader.model is None
        assert loader.tokenizer is None


if __name__ == "__main__":
    pytest.main([__file__, "-v"])
