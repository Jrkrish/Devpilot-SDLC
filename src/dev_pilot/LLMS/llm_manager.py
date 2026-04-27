"""
LLM Manager
Provides unified access to different LLM providers.
"""

import os
import logging
from typing import Any, Optional, Dict
from enum import Enum

logger = logging.getLogger(__name__)


class LLMProvider(str, Enum):
    """Available LLM providers."""
    GROQ = "groq"
    GEMINI = "gemini"
    OPENAI = "openai"


class LLMManager:
    """
    Manages LLM instances and provides a unified interface.
    
    Usage:
        manager = LLMManager()
        llm = manager.get_default_llm()
        response = llm.invoke("Hello, world!")
    """
    
    def __init__(self):
        """Initialize the LLM manager."""
        self._llm_cache: Dict[str, Any] = {}
        self._default_provider = self._detect_provider()
    
    def _detect_provider(self) -> LLMProvider:
        """Detect available LLM provider based on environment variables."""
        if os.getenv("GOOGLE_API_KEY") or os.getenv("GEMINI_API_KEY"):
            return LLMProvider.GEMINI
        elif os.getenv("GROQ_API_KEY"):
            return LLMProvider.GROQ
        elif os.getenv("OPENAI_API_KEY"):
            return LLMProvider.OPENAI
        else:
            logger.warning("No LLM API key found, defaulting to Gemini")
            return LLMProvider.GEMINI
    
    def get_default_llm(self) -> Any:
        """Get the default LLM based on available API keys."""
        return self.get_llm(self._default_provider)
    
    def get_llm(self, provider: LLMProvider) -> Any:
        """
        Get an LLM instance for the specified provider.
        
        Args:
            provider: The LLM provider to use
            
        Returns:
            LangChain LLM instance
        """
        cache_key = provider.value
        
        if cache_key in self._llm_cache:
            return self._llm_cache[cache_key]
        
        llm = self._create_llm(provider)
        self._llm_cache[cache_key] = llm
        return llm
    
    def _create_llm(self, provider: LLMProvider) -> Any:
        """Create an LLM instance for the provider."""
        if provider == LLMProvider.GROQ:
            return self._create_groq_llm()
        elif provider == LLMProvider.GEMINI:
            return self._create_gemini_llm()
        elif provider == LLMProvider.OPENAI:
            return self._create_openai_llm()
        else:
            raise ValueError(f"Unknown provider: {provider}")
    
    def _create_groq_llm(self) -> Any:
        """Create Groq LLM instance."""
        from .groqllm import GroqLLM
        
        api_key = os.getenv("GROQ_API_KEY", "")
        model = os.getenv("GROQ_MODEL", "llama-3.3-70b-versatile")
        
        llm_factory = GroqLLM(api_key=api_key, model=model)
        return llm_factory.get_llm_model()
    
    def _create_gemini_llm(self) -> Any:
        """Create Gemini LLM instance."""
        from .geminillm import GeminiLLM
        
        api_key = os.getenv("GOOGLE_API_KEY") or os.getenv("GEMINI_API_KEY", "")
        model = os.getenv("GEMINI_MODEL", "gemini-3-pro-preview")
        
        llm_factory = GeminiLLM(api_key=api_key, model=model)
        return llm_factory.get_llm_model()
    
    def _create_openai_llm(self) -> Any:
        """Create OpenAI LLM instance."""
        from .openai_llm import OpenAILLM
        
        api_key = os.getenv("OPENAI_API_KEY", "")
        model = os.getenv("OPENAI_MODEL", "gpt-4o-mini")
        
        llm_factory = OpenAILLM(api_key=api_key, model=model)
        return llm_factory.get_llm_model()

