from typing import Protocol

import duckdb

from data_quality_copilot.db.quality_rules import (
    check_age_validity,
    check_customer_id_uniqueness,
    check_email_completeness,
)
from data_quality_copilot.schemas import DataQualityRequest


class QualityRepository(Protocol):
    def get_email_metrics(
        self,
        threshold: float = 0.05,
    ) -> DataQualityRequest: ...

    def get_age_metrics(
        self,
        min_age: int = 0,
        max_age: int = 120,
        threshold: float = 0.05,
    ) -> DataQualityRequest: ...

    def get_customer_id_metrics(
        self,
        threshold: float = 0.05,
    ) -> DataQualityRequest: ...


class DuckDBQualityRepository:
    def __init__(
        self,
        connection: duckdb.DuckDBPyConnection,
    ) -> None:
        self._connection = connection

    def get_email_metrics(
        self,
        threshold: float = 0.05,
    ) -> DataQualityRequest:
        return check_email_completeness(
            self._connection,
            threshold=threshold,
        )

    def get_age_metrics(
        self,
        min_age: int = 0,
        max_age: int = 120,
        threshold: float = 0.05,
    ) -> DataQualityRequest:
        return check_age_validity(
            self._connection,
            min_age=min_age,
            max_age=max_age,
            threshold=threshold,
        )

    def get_customer_id_metrics(
        self,
        threshold: float = 0.05,
    ) -> DataQualityRequest:
        return check_customer_id_uniqueness(
            self._connection,
            threshold=threshold,
        )


class FakeQualityRepository:
    def get_email_metrics(
        self,
        threshold: float = 0.05,
    ) -> DataQualityRequest:
        return DataQualityRequest(
            dataset_name="customers",
            failed_rows=2,
            total_rows=10,
            threshold=threshold,
        )

    def get_age_metrics(
        self,
        min_age: int = 0,
        max_age: int = 120,
        threshold: float = 0.05,
    ) -> DataQualityRequest:
        return DataQualityRequest(
            dataset_name="customers",
            failed_rows=3,
            total_rows=10,
            threshold=threshold,
        )

    def get_customer_id_metrics(
        self,
        threshold: float = 0.05,
    ) -> DataQualityRequest:
        return DataQualityRequest(
            dataset_name="customers",
            failed_rows=1,
            total_rows=10,
            threshold=threshold,
        )
