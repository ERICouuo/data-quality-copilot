from data_quality_copilot.clients.simulated import (
    SimulatedLLMClient,
)
from data_quality_copilot.services.analysis import LLMClient


def get_llm_client() -> LLMClient:
    return SimulatedLLMClient()
