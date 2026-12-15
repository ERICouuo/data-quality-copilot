import os
from typing import Literal, Self

from pydantic import (
    BaseModel,
    ConfigDict,
    Field,
    SecretStr,
    model_validator,
)


def get_database_path() -> str:
    return os.getenv(
        "DQ_DATABASE_PATH",
        "quality.duckdb",
    )


class LLMSettings(BaseModel):
    model_config = ConfigDict(
        hide_input_in_errors=True,
    )

    provider: Literal["simulated", "openai"] = Field(
        default="simulated",
        description="LLM provider",
    )
    api_key: SecretStr | None = Field(
        default=None,
        description="LLM API key",
    )
    model: str | None = Field(
        default=None,
        description="LLM model",
    )
    timeout: float = Field(
        default=30.0,
        gt=0,
        allow_inf_nan=False,
        description="LLM request timeout in seconds",
    )
    max_output_tokens: int = Field(
        default=300,
        gt=0,
        description="Maximum output tokens for the LLM",
    )
    max_retries: int = Field(
        default=0,
        ge=0,
        description="Maximum retries for the LLM request",
    )

    @model_validator(mode="after")
    def validate_provider_settings(self) -> Self:
        if self.provider == "simulated":
            return self

        if self.api_key is None:
            raise ValueError("An API key is required for the OpenAI provider")

        key = self.api_key.get_secret_value()
        if not key:
            raise ValueError("The OpenAI API key must not be empty")
        if any(char.isspace() for char in key):
            raise ValueError("The OpenAI API key must not contain whitespace")
        if not key.isprintable():
            raise ValueError(
                "The OpenAI API key must contain only printable characters"
            )
        if not key.startswith("sk-"):
            raise ValueError("The OpenAI API key must start with 'sk-'")
        if len(key) <= len("sk-"):
            raise ValueError("The OpenAI API key must contain characters after 'sk-'")
        if self.model is None or not self.model.strip():
            raise ValueError("A non-empty model is required for the OpenAI provider")

        self.model = self.model.strip()
        return self


_ENV_MAPPING = {
    "DQ_LLM_PROVIDER": "provider",
    "OPENAI_API_KEY": "api_key",
    "OPENAI_MODEL": "model",
    "DQ_LLM_TIMEOUT": "timeout",
    "DQ_LLM_MAX_OUTPUT_TOKENS": "max_output_tokens",
    "DQ_LLM_MAX_RETRIES": "max_retries",
}


def get_llm_settings() -> LLMSettings:

    raw_settings: dict[str, str] = {}
    for env_name, field_name in _ENV_MAPPING.items():
        value = os.getenv(env_name)
        if value is not None:
            raw_settings[field_name] = value
    return LLMSettings.model_validate(raw_settings)
