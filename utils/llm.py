"""
LLM Configuration — Ollama Local Model Setup

Supports any model available in your Ollama installation.
Change MODEL_NAME to switch between llama3.1, mixtral, mistral, etc.
"""

from langchain_ollama import ChatOllama
from langchain_core.language_models import BaseChatModel

# ── Configuration ──────────────────────────────────────────────────────────────

# Change this to any model you have pulled via `ollama pull <model>`
MODEL_NAME = "llama3.1"

# Ollama server URL (default — change if running on another host)
OLLAMA_BASE_URL = "http://localhost:11434"

# Model parameters
TEMPERATURE = 0.3          # Lower = more consistent/deterministic (good for audit)
NUM_CTX = 8192             # Context window (increase for longer SARs)
NUM_PREDICT = 1024         # Max tokens per agent response


# ── Model Registry ─────────────────────────────────────────────────────────────
# Assign different models to different agents if you want specialization
# e.g., use mixtral for the arbiter, mistral for faster agents

AGENT_MODELS = {
    "investigator":    MODEL_NAME,   # Can use a reasoning-heavy model
    "compliance":      MODEL_NAME,   # Can use a factual/precise model
    "behavioral":      MODEL_NAME,   # Can use a psychology-focused model
    "devil_advocate":  MODEL_NAME,   # Can use a creative/contrarian model
    "risk_arbiter":    MODEL_NAME,   # Should use your best/largest model
}


def get_llm(agent_name: str = "default", temperature: float = TEMPERATURE) -> BaseChatModel:
    """
    Returns a ChatOllama instance for the specified agent.
    
    Args:
        agent_name: Which agent is requesting the LLM (for model routing)
        temperature: Override the default temperature if needed
    
    Returns:
        Configured ChatOllama instance
    
    Example:
        llm = get_llm("investigator")
        response = llm.invoke("Analyze this SAR...")
    """
    model = AGENT_MODELS.get(agent_name, MODEL_NAME)

    return ChatOllama(
        model=model,
        base_url=OLLAMA_BASE_URL,
        temperature=temperature,
        num_ctx=NUM_CTX,
        num_predict=NUM_PREDICT,
    )


def get_arbiter_llm() -> BaseChatModel:
    """
    Returns a lower-temperature LLM for the Risk Arbiter.
    The arbiter needs to be more deterministic in its scoring.
    """
    return get_llm("risk_arbiter", temperature=0.1)


def check_ollama_connection() -> bool:
    """
    Quick health check — confirms Ollama is running and model is available.
    Call this at startup to give helpful error messages.
    """
    import httpx
    try:
        response = httpx.get(f"{OLLAMA_BASE_URL}/api/tags", timeout=5.0)
        if response.status_code == 200:
            models = [m["name"] for m in response.json().get("models", [])]
            available = any(MODEL_NAME in m for m in models)
            if not available:
                print(f"⚠️  Model '{MODEL_NAME}' not found. Available: {models}")
                print(f"    Run: ollama pull {MODEL_NAME}")
                return False
            print(f"✅ Ollama connected. Using model: {MODEL_NAME}")
            return True
    except Exception as e:
        print(f"❌ Cannot connect to Ollama at {OLLAMA_BASE_URL}")
        print(f"   Error: {e}")
        print(f"   Run: ollama serve")
        return False
