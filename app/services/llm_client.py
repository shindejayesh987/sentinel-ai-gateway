import vertexai
from vertexai.generative_models import GenerativeModel
import logging
from app.config import Config

logger = logging.getLogger(__name__)

import time
from ddtrace import tracer
from app.utils.logging import mask_pii
from app.utils.metrics import record_llm_latency_ms, record_llm_tokens, record_llm_cost_usd

"""
LLM Client Service
------------------
Handles interactions with Google Vertex AI (Gemini).
Includes:
- Initialization of Vertex AI client.
- Mock mode support.
- Automatic PII masking of responses.
- Datadog tracing and metric recording for every call.
"""

class VertexLLMClient:
    def __init__(self):
        self.project_id = Config.GCP_PROJECT_ID
        self.location = Config.GCP_LOCATION
        self.model_id = Config.GEMINI_MODEL_ID
        self._model = None

        if self.project_id and self.location:
            try:
                vertexai.init(project=self.project_id, location=self.location)
                self._model = GenerativeModel(self.model_id)
                logger.info(f"Vertex AI initialized with project={self.project_id}, location={self.location}, model={self.model_id}")
            except Exception as e:
                logger.error(f"Failed to initialize Vertex AI: {e}")
                # We don't raise here to allow app startup, but generation will fail
        else:
            logger.warning("Vertex AI not initialized: Missing GCP_PROJECT_ID or GCP_LOCATION")

    async def generate_reply(self, message: str, tenant_id: str, model_id: str = None, request_id: str = None) -> tuple[str, str, int, int, float]:
        """
        Generates a reply from the LLM.
        
        Args:
            message: The user's message.
            tenant_id: The tenant ID for context/logging.
            model_id: Optional specific model to use. Defaults to config if None.
            request_id: Optional request ID for tracing/logging.
            
        Returns:
            tuple: (reply_text, model_used, input_tokens, output_tokens, cost_usd)
        """
        target_model_id = model_id or Config.GEMINI_MODEL_ID
        
        # Trace the LLM call
        with tracer.trace("llm.vertex_ai.generate", service="sentinel-gateway") as span:
            span.set_tag("tenant.id", tenant_id)
            span.set_tag("llm.model_name", target_model_id)
            span.set_tag("llm.provider", "google_vertex_ai")
            
            logger.info(f"LLM Request | tenant={tenant_id} | len={len(message)} | preview={message[:20]}", 
                        extra={"tenant_id": tenant_id, "model": target_model_id})
            
            start_time = time.time()
            
            reply_text = ""
            input_tokens = 0
            output_tokens = 0
            cost_usd = 0.0
            
            try:
                if Config.MOCK_LLM:
                    # Simulate network latency
                    import asyncio
                    await asyncio.sleep(0.5)
                    reply_text = f"This is a MOCK response from Sentinel. Your message was: {message[:50]}..."
                    span.set_tag("mock_mode", "true")
                    
                    # Mock metrics
                    input_tokens = len(message.split())
                    output_tokens = len(reply_text.split())
                    cost_usd = 0.0
                else:
                    if not self._model:
                         # Lazy init or re-init if needed, but self._model should be set in __init__
                         # For dynamic model switching, we instantiate per request if model differs
                         from vertexai.generative_models import GenerativeModel
                         model = GenerativeModel(target_model_id)
                    else:
                         # If target_model_id matches self.model_id, use self._model, else new instance
                         if target_model_id == self.model_id:
                             model = self._model
                         else:
                             from vertexai.generative_models import GenerativeModel
                             model = GenerativeModel(target_model_id)

                    response = await model.generate_content_async(message)
                    reply_text = response.text
                    
                    # Extract usage metadata
                    if hasattr(response, "usage_metadata"):
                        input_tokens = response.usage_metadata.prompt_token_count
                        output_tokens = response.usage_metadata.candidates_token_count
                    else:
                        # Fallback if not available
                        input_tokens = len(message) // 4
                        output_tokens = len(reply_text) // 4
                    
                    # Calculate cost
                    cost_usd = Config.estimate_gemini_cost(input_tokens, output_tokens)

                # Log masked response
                masked_reply = mask_pii(reply_text)
                logger.info(f"LLM Response | tenant={tenant_id} | len={len(reply_text)} | preview={masked_reply[:100]}",
                            extra={"tenant_id": tenant_id, "model": target_model_id})

                # Metrics
                duration_ms = (time.time() - start_time) * 1000
                tags = [f"tenant:{tenant_id}", f"model:{target_model_id}"]
                
                record_llm_latency_ms(duration_ms, tags=tags)
                record_llm_tokens(input_tokens, output_tokens, tags=tags)
                record_llm_cost_usd(cost_usd, tags=tags)
                
                # Add metrics to span
                span.set_metric("llm.latency_ms", duration_ms)
                span.set_metric("llm.tokens_input", input_tokens)
                span.set_metric("llm.tokens_output", output_tokens)
                span.set_metric("llm.cost_usd", cost_usd)

                return reply_text, target_model_id, input_tokens, output_tokens, cost_usd
                
            except Exception as e:
                span.set_tag("error", True)
                span.set_tag("error.msg", str(e))
                logger.error(f"Error generating reply for tenant {tenant_id}: {e}", exc_info=True,
                             extra={"tenant_id": tenant_id, "request_id": request_id or "unknown"})
                raise e

# Global instance
llm_client = VertexLLMClient()
