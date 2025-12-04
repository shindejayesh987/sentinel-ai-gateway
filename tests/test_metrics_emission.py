import unittest
from unittest.mock import patch
from app.utils.metrics import record_llm_latency_ms, record_llm_tokens, record_llm_cost_usd

class TestMetrics(unittest.TestCase):
    
    @patch("app.utils.metrics.statsd")
    def test_record_llm_latency_ms(self, mock_statsd):
        tags = ["tenant:t1", "model:m1"]
        record_llm_latency_ms(123.45, tags)
        
        mock_statsd.histogram.assert_called_with(
            "sentinel.llm.latency_ms",
            123.45,
            tags=tags
        )

    @patch("app.utils.metrics.statsd")
    def test_record_llm_tokens(self, mock_statsd):
        tags = ["tenant:t1"]
        record_llm_tokens(10, 20, tags)
        
        # Should call increment twice (once for input, once for output)
        # We can check specific calls
        from unittest.mock import call
        expected_calls = [
            call("sentinel.llm.tokens_input", 10, tags=tags),
            call("sentinel.llm.tokens_output", 20, tags=tags)
        ]
        mock_statsd.count.assert_has_calls(expected_calls, any_order=True)

    @patch("app.utils.metrics.statsd")
    def test_record_llm_cost_usd(self, mock_statsd):
        tags = ["tenant:t1"]
        record_llm_cost_usd(0.005, tags)
        
        mock_statsd.distribution.assert_called_with(
            "sentinel.llm.cost_usd",
            0.005,
            tags=tags
        )
