import pytest
from pydantic import ValidationError

from data_quality_copilot.config import (
    LLMSettings,
    get_database_path,
    get_llm_settings,
)

# ============================================================
# Fixtures
# ============================================================


@pytest.fixture
def clean_llm_environment(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    env_names = (
        "DQ_LLM_PROVIDER",
        "OPENAI_API_KEY",
        "OPENAI_MODEL",
        "DQ_LLM_TIMEOUT",
        "DQ_LLM_MAX_OUTPUT_TOKENS",
        "DQ_LLM_MAX_RETRIES",
    )

    for name in env_names:
        monkeypatch.delenv(name, raising=False)


# ============================================================
# Database configuration tests
# ============================================================


def test_get_database_path_default(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    monkeypatch.delenv("DQ_DATABASE_PATH", raising=False)

    assert get_database_path() == "quality.duckdb"


def test_get_database_path_from_environment(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    monkeypatch.setenv("DQ_DATABASE_PATH", "custom.duckdb")

    assert get_database_path() == "custom.duckdb"


# ============================================================
# LLMSettings: valid configurations
# ============================================================


def test_llm_settings_defaults() -> None:
    settings = LLMSettings()

    assert settings.provider == "simulated"
    assert settings.api_key is None
    assert settings.model is None
    assert settings.timeout == 30.0
    assert settings.max_output_tokens == 300
    assert settings.max_retries == 0


def test_simulated_provider_without_credentials() -> None:
    settings = LLMSettings(
        provider="simulated",
        api_key=None,
        model=None,
    )

    assert settings.provider == "simulated"
    assert settings.api_key is None
    assert settings.model is None


def test_valid_openai_settings() -> None:
    settings = LLMSettings(
        provider="openai",
        api_key="sk-test-example",
        model="test-model",
    )

    assert settings.provider == "openai"
    assert settings.api_key is not None
    assert settings.api_key.get_secret_value() == "sk-test-example"
    assert settings.model == "test-model"

    # Verify that the credential is masked.
    assert "sk-test-example" not in repr(settings)
    assert "sk-test-example" not in settings.model_dump_json()


# ============================================================
# LLMSettings: provider validation
# ============================================================


def test_invalid_provider() -> None:
    with pytest.raises(ValidationError) as exc_info:
        LLMSettings(provider="invalid")

    error = exc_info.value.errors(include_input=False)[0]

    assert error["loc"] == ("provider",)
    assert error["type"] == "literal_error"


# ============================================================
# LLMSettings: credential validation
# ============================================================


@pytest.mark.parametrize(
    ("api_key", "message"),
    [
        pytest.param(
            None,
            "An API key is required",
            id="missing-key",
        ),
        pytest.param(
            "",
            "must not be empty",
            id="empty-key",
        ),
        pytest.param(
            "sk-test example",
            "must not contain whitespace",
            id="whitespace",
        ),
        pytest.param(
            "sk-test\x00example",
            "must contain only printable characters",
            id="non-printable",
        ),
        pytest.param(
            "invalid-key",
            "must start with",
            id="invalid-prefix",
        ),
        pytest.param(
            "sk-",
            "must contain characters after",
            id="prefix-only",
        ),
    ],
)
def test_invalid_openai_api_key(
    api_key: str | None,
    message: str,
) -> None:
    with pytest.raises(ValidationError, match=message) as exc_info:
        LLMSettings(
            provider="openai",
            api_key=api_key,
            model="test-model",
        )

    error = exc_info.value.errors(include_input=False)[0]

    assert error["type"] == "value_error"


# ============================================================
# LLMSettings: model validation
# ============================================================


@pytest.mark.parametrize(
    "model",
    [
        pytest.param(None, id="missing-model"),
        pytest.param("   ", id="whitespace-only-model"),
    ],
)
def test_invalid_openai_model(
    model: str | None,
) -> None:
    with pytest.raises(
        ValidationError,
        match="A non-empty model is required",
    ):
        LLMSettings(
            provider="openai",
            api_key="sk-test-example",
            model=model,
        )


def test_model_whitespace_normalization() -> None:
    settings = LLMSettings(
        provider="openai",
        api_key="sk-test-example",
        model="  test-model  ",
    )

    assert settings.model == "test-model"


# ============================================================
# LLMSettings: numerical constraints
# ============================================================


@pytest.mark.parametrize(
    ("field", "value", "error_type"),
    [
        pytest.param(
            "timeout",
            0,
            "greater_than",
            id="zero-timeout",
        ),
        pytest.param(
            "timeout",
            -10,
            "greater_than",
            id="negative-timeout",
        ),
        pytest.param(
            "timeout",
            float("inf"),
            "finite_number",
            id="infinite-timeout",
        ),
        pytest.param(
            "max_output_tokens",
            0,
            "greater_than",
            id="zero-output-tokens",
        ),
        pytest.param(
            "max_retries",
            -1,
            "greater_than_equal",
            id="negative-retries",
        ),
    ],
)
def test_invalid_numeric_settings(
    field: str,
    value: float,
    error_type: str,
) -> None:
    with pytest.raises(ValidationError) as exc_info:
        LLMSettings.model_validate({field: value})

    error = exc_info.value.errors(include_input=False)[0]

    assert error["loc"] == (field,)
    assert error["type"] == error_type


def test_numeric_string_coercion() -> None:
    settings = LLMSettings.model_validate(
        {
            "timeout": "45.5",
            "max_output_tokens": "500",
            "max_retries": "2",
        }
    )

    assert settings.timeout == 45.5
    assert settings.max_output_tokens == 500
    assert settings.max_retries == 2

    assert type(settings.timeout) is float
    assert type(settings.max_output_tokens) is int
    assert type(settings.max_retries) is int


# ============================================================
# Environment variable loader tests
# ============================================================


def test_get_llm_settings_defaults(
    clean_llm_environment: None,
) -> None:
    settings = get_llm_settings()

    assert settings == LLMSettings()


def test_get_llm_settings_from_environment(
    clean_llm_environment: None,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    monkeypatch.setenv("DQ_LLM_PROVIDER", "openai")
    monkeypatch.setenv("OPENAI_API_KEY", "sk-test-example")
    monkeypatch.setenv("OPENAI_MODEL", "test-model")
    monkeypatch.setenv("DQ_LLM_TIMEOUT", "45.5")
    monkeypatch.setenv("DQ_LLM_MAX_OUTPUT_TOKENS", "500")
    monkeypatch.setenv("DQ_LLM_MAX_RETRIES", "2")

    settings = get_llm_settings()

    assert settings.provider == "openai"
    assert settings.api_key is not None
    assert settings.api_key.get_secret_value() == "sk-test-example"
    assert settings.model == "test-model"
    assert settings.timeout == 45.5
    assert settings.max_output_tokens == 500
    assert settings.max_retries == 2


@pytest.mark.parametrize(
    ("env_name", "value", "field", "error_type"),
    [
        pytest.param(
            "DQ_LLM_PROVIDER",
            "invalid",
            "provider",
            "literal_error",
            id="invalid-provider",
        ),
        pytest.param(
            "DQ_LLM_TIMEOUT",
            "abc",
            "timeout",
            "float_parsing",
            id="non-numeric-timeout",
        ),
        pytest.param(
            "DQ_LLM_TIMEOUT",
            "-10",
            "timeout",
            "greater_than",
            id="negative-timeout",
        ),
    ],
)
def test_invalid_environment_settings(
    clean_llm_environment: None,
    monkeypatch: pytest.MonkeyPatch,
    env_name: str,
    value: str,
    field: str,
    error_type: str,
) -> None:
    monkeypatch.setenv(env_name, value)

    with pytest.raises(ValidationError) as exc_info:
        get_llm_settings()

    error = exc_info.value.errors(include_input=False)[0]

    assert error["loc"] == (field,)
    assert error["type"] == error_type


def test_empty_api_key_from_environment(
    clean_llm_environment: None,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    monkeypatch.setenv("DQ_LLM_PROVIDER", "openai")
    monkeypatch.setenv("OPENAI_API_KEY", "")
    monkeypatch.setenv("OPENAI_MODEL", "test-model")

    with pytest.raises(
        ValidationError,
        match="must not be empty",
    ):
        get_llm_settings()


def test_missing_model_from_environment(
    clean_llm_environment: None,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    monkeypatch.setenv("DQ_LLM_PROVIDER", "openai")
    monkeypatch.setenv("OPENAI_API_KEY", "sk-test-example")

    with pytest.raises(
        ValidationError,
        match="A non-empty model is required",
    ):
        get_llm_settings()


def test_partial_environment_configuration(
    clean_llm_environment: None,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    monkeypatch.setenv("DQ_LLM_TIMEOUT", "60.0")

    settings = get_llm_settings()

    assert settings == LLMSettings(timeout=60.0)
