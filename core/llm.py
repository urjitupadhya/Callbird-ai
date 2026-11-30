"""LLM provider abstraction with support for OpenAI, Anthropic, and Google Gemini."""

import os
from typing import Optional, Dict, Any
from enum import Enum
from pathlib import Path

# Load .env file if it exists
try:
    from dotenv import load_dotenv
    env_path = Path(__file__).parent.parent / '.env'
    if env_path.exists():
        load_dotenv(env_path)
        print(f"✅ Loaded environment variables from {env_path}")
except ImportError:
    print("⚠️  python-dotenv not installed. Install with: pip install python-dotenv")
    print("⚠️  Using system environment variables only")


class LLMProvider(str, Enum):
    """Supported LLM providers."""
    OPENAI = "openai"
    ANTHROPIC = "anthropic"
    GEMINI = "gemini"
    FAKE = "fake"  # For testing


class LLMConfig:
    """LLM configuration and initialization."""
    
    def __init__(
        self,
        provider: LLMProvider = LLMProvider.GEMINI,
        model: Optional[str] = None,
        temperature: float = 0.0,
        max_tokens: int = 1000,
        **kwargs
    ):
        self.provider = provider
        self.temperature = temperature
        self.max_tokens = max_tokens
        self.kwargs = kwargs
        
        # Default models per provider
        self.model = model or self._get_default_model(provider)
        
    def _get_default_model(self, provider: LLMProvider) -> str:
        """Get default model for provider."""
        defaults = {
            LLMProvider.OPENAI: "gpt-4-turbo-preview",
            LLMProvider.ANTHROPIC: "claude-3-5-sonnet-20241022",
            LLMProvider.GEMINI: "gemini-2.0-flash-exp",  # Fast, multilingual, cost-effective
            LLMProvider.FAKE: "fake-model",
        }
        return defaults.get(provider, "gpt-4-turbo-preview")
    
    def get_llm(self):
        """Initialize and return LLM instance based on provider."""
        if self.provider == LLMProvider.GEMINI:
            return self._get_gemini_llm()
        elif self.provider == LLMProvider.OPENAI:
            return self._get_openai_llm()
        elif self.provider == LLMProvider.ANTHROPIC:
            return self._get_anthropic_llm()
        elif self.provider == LLMProvider.FAKE:
            return self._get_fake_llm()
        else:
            raise ValueError(f"Unsupported provider: {self.provider}")
    
    def _get_gemini_llm(self):
        """Initialize Google Gemini LLM."""
        try:
            from langchain_google_genai import ChatGoogleGenerativeAI
        except ImportError:
            raise ImportError(
                "Google Generative AI not installed. "
                "Install with: pip install langchain-google-genai"
            )
        
        api_key = os.getenv("GOOGLE_API_KEY") or os.getenv("GEMINI_API_KEY")
        if not api_key:
            raise ValueError(
                "GOOGLE_API_KEY or GEMINI_API_KEY environment variable not set. "
                "Get your key from: https://makersuite.google.com/app/apikey"
            )
        
        return ChatGoogleGenerativeAI(
            model=self.model,
            google_api_key=api_key,
            temperature=self.temperature,
            max_output_tokens=self.max_tokens,
            convert_system_message_to_human=True,  # Gemini doesn't support system messages natively
            **self.kwargs
        )
    
    def _get_openai_llm(self):
        """Initialize OpenAI LLM."""
        try:
            from langchain_openai import ChatOpenAI
        except ImportError:
            raise ImportError(
                "OpenAI not installed. "
                "Install with: pip install langchain-openai"
            )
        
        api_key = os.getenv("OPENAI_API_KEY")
        if not api_key:
            raise ValueError("OPENAI_API_KEY environment variable not set")
        
        return ChatOpenAI(
            model=self.model,
            api_key=api_key,
            temperature=self.temperature,
            max_tokens=self.max_tokens,
            **self.kwargs
        )
    
    def _get_anthropic_llm(self):
        """Initialize Anthropic Claude LLM."""
        try:
            from langchain_anthropic import ChatAnthropic
        except ImportError:
            raise ImportError(
                "Anthropic not installed. "
                "Install with: pip install langchain-anthropic"
            )
        
        api_key = os.getenv("ANTHROPIC_API_KEY")
        if not api_key:
            raise ValueError("ANTHROPIC_API_KEY environment variable not set")
        
        return ChatAnthropic(
            model=self.model,
            api_key=api_key,
            temperature=self.temperature,
            max_tokens=self.max_tokens,
            **self.kwargs
        )
    
    def _get_fake_llm(self):
        """Initialize fake LLM for testing."""
        from langchain_core.language_models.fake import FakeListLLM
        
        # Fake responses for testing
        responses = [
            '{"intent": "knowledge_lookup", "urgency": "P3_normal", "language": "en", "confidence": 0.95, "reasoning": "Customer asking for tire pressure"}',
            '{"facts": [{"source_id": "KB-TIRE-001", "content": "Apollo-99 tire pressure: 32 PSI"}], "next_step": "decide"}',
            '{"action_type": "retrieve_knowledge", "parameters": {}, "reasoning": "Customer needs tire pressure info"}',
            "Thank you for contacting support. The recommended tire pressure for Apollo-99 is 32 PSI [source_id: KB-TIRE-001].",
        ]
        
        return FakeListLLM(responses=responses)


# Convenience function for quick LLM creation
def get_llm(
    provider: str = "gemini",
    model: Optional[str] = None,
    temperature: float = 0.0,
    **kwargs
) -> Any:
    """
    Get an LLM instance.
    
    Args:
        provider: LLM provider ("gemini", "openai", "anthropic", "fake")
        model: Model name (defaults to provider's recommended model)
        temperature: Sampling temperature (0.0 for deterministic)
        **kwargs: Additional provider-specific arguments
    
    Returns:
        LangChain LLM instance
    
    Example:
        >>> llm = get_llm("gemini", temperature=0.0)
        >>> response = llm.invoke("What is the capital of India?")
    """
    config = LLMConfig(
        provider=LLMProvider(provider),
        model=model,
        temperature=temperature,
        **kwargs
    )
    return config.get_llm()


# Default LLM for the helpdesk agent (Gemini 2.0 Flash - fast, multilingual, cheap)
def get_default_llm() -> Any:
    """
    Get the default LLM for the helpdesk agent.
    
    Uses Gemini 2.0 Flash Experimental because:
    - Excellent Hindi/multilingual support
    - Fast (sub-second latency)
    - Cost-effective (~$0.01 per 1M tokens)
    - Strong reasoning capabilities
    - Handles Hinglish code-switching well
    
    Falls back to fake LLM if no API key is set (for testing).
    """
    provider = os.getenv("LLM_PROVIDER", "gemini")
    
    try:
        return get_llm(provider=provider, temperature=0.0)
    except ValueError as e:
        if "not set" in str(e):
            print(f"⚠️  {e}")
            print("⚠️  Falling back to fake LLM for testing")
            return get_llm(provider="fake")
        raise


class GeminiClient:
    """Convenience and backward-compatible client wrapper for Gemini LLM."""

    def __init__(self, api_key: Optional[str] = None, model: str = "gemini-2.0-flash-exp"):
        self.api_key = api_key or os.getenv("GEMINI_API_KEY")
        self.model = model
        self.config = LLMConfig(
            provider=LLMProvider.GEMINI,
            model=model,
            api_key=self.api_key,
            temperature=0.7,
        )

    async def generate(self, prompt: str, context: Optional[Dict[str, Any]] = None) -> Dict[str, Any]:
        """Generate response from Gemini."""
        llm = self.config.get_llm()
        if hasattr(llm, "ainvoke"):
            res = await llm.ainvoke(prompt)
        else:
            res = llm.invoke(prompt)
        text = getattr(res, "content", str(res))
        return {
            "text": text,
            "tokens_used": len(text.split()),
            "model": self.model,
        }


class MegaLLMClient:
    """Ultra-low latency client wrapper for MegaLLM open-source models (openai-gpt-oss-20b/120b, gpt-5.4-mini)."""

    def __init__(
        self,
        api_key: Optional[str] = None,
        base_url: Optional[str] = None,
        model: Optional[str] = None,
        temperature: float = 0.3,
    ):
        self.api_key = api_key or os.getenv("MEGALLM_API_KEY") or os.getenv("OPENAI_API_KEY")
        self.base_url = (base_url or os.getenv("MEGALLM_BASE_URL") or os.getenv("OPENAI_BASE_URL") or "https://ai.megallm.io/v1").rstrip("/")
        self.model = model or os.getenv("MEGALLM_MODEL") or os.getenv("OPENAI_MODEL_NAME") or "openai-gpt-oss-20b"
        self.temperature = temperature

    def generate(self, messages: list, max_tokens: int = 120) -> Optional[str]:
        if not self.api_key:
            return None
        import requests
        headers = {
            "Authorization": f"Bearer {self.api_key}",
            "Content-Type": "application/json"
        }
        candidate_models = [self.model, "gpt-5.4-mini", "openai-gpt-oss-120b"]
        for m in candidate_models:
            try:
                payload = {
                    "model": m,
                    "messages": messages,
                    "max_tokens": max_tokens,
                    "temperature": self.temperature,
                }
                res = requests.post(f"{self.base_url}/chat/completions", headers=headers, json=payload, timeout=4)
                if res.status_code == 200:
                    data = res.json()
                    msg = data.get("choices", [{}])[0].get("message", {})
                    content = (msg.get("content") or msg.get("reasoning") or "").strip()
                    if content and len(content) > 3:
                        return content
            except Exception:
                continue
        return None


