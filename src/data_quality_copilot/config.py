import os


def get_database_path() -> str:
    return os.getenv(
        "DQ_DATABASE_PATH",
        "quality.duckdb",
    )
