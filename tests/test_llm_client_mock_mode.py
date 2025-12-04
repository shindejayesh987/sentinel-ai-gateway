import pytest
from unittest.mock import patch
from app.services.llm_client import VertexLLMClient
from app.config import Config

@pytest.mark.asyncio
async def test_generate_reply_mock_mode():
    # Force Mock Mode
    with patch.object(Config, 'MOCK_LLM', True):
        client = VertexLLMClient()
        
        reply, model, input_tokens, output_tokens, cost = await client.generate_reply(
            "Hello", "test-tenant"
        )
        
        assert "MOCK response" in reply
        assert model == Config.GEMINI_MODEL_ID
        assert cost == 0.0
        assert input_tokens > 0
        assert output_tokens > 0

@pytest.mark.asyncio
async def test_estimate_gemini_cost():
    # Test cost estimation logic
    # Input: 1M tokens -> $1.25
    # Output: 1M tokens -> $5.00
    
    cost = Config.estimate_gemini_cost(1_000_000, 1_000_000)
    assert cost == 6.25
    
    cost_small = Config.estimate_gemini_cost(1000, 1000)
    # 1000/1M * 1.25 + 1000/1M * 5.00 = 0.00125 + 0.005 = 0.00625
    assert abs(cost_small - 0.00625) < 0.00001
