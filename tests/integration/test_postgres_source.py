import os

import psycopg
import pytest

from datapulse.connectors.postgres import discover, profile_dataset, connect_source
from datapulse.core.security import CredentialCipher
from datapulse.database.models import Dataset, SourceConnection


SOURCE_URL = os.getenv("TEST_SOURCE_DATABASE_URL")
pytestmark = pytest.mark.skipif(not SOURCE_URL, reason="TEST_SOURCE_DATABASE_URL is not configured")


def source_connection() -> tuple[SourceConnection, CredentialCipher]:
    cipher = CredentialCipher("MDAwMDAwMDAwMDAwMDAwMDAwMDAwMDAwMDAwMDAwMDA=")
    parsed = psycopg.conninfo.conninfo_to_dict(SOURCE_URL)
    source = SourceConnection(
        name="integration-source",
        host=parsed["host"],
        port=int(parsed["port"]),
        database=parsed["dbname"],
        username=parsed["user"],
        encrypted_password=cipher.encrypt(parsed["password"]),
        sslmode=parsed.get("sslmode", "prefer"),
    )
    return source, cipher


def test_postgres_discovery_and_aggregate_profile():
    source, cipher = source_connection()
    discovered = discover(source, cipher)
    orders = next(item for item in discovered if item["table_name"] == "orders")
    assert orders["relation_type"] == "TABLE"
    assert {"name": "amount", "type": "numeric", "nullable": False} in orders["columns"]
    dataset = Dataset(schema_name="public", table_name="orders", columns=orders["columns"])
    result = profile_dataset(dataset, source, cipher)
    assert result["row_count"] == 1200
    assert result["columns"]["amount"]["null_count"] == 0
    assert result["columns"]["amount"]["mean"] is not None


def test_source_connector_rejects_mutation():
    source, cipher = source_connection()
    with pytest.raises(psycopg.errors.ReadOnlySqlTransaction):
        with connect_source(source, cipher) as connection:
            connection.execute("CREATE TABLE datapulse_must_not_write (id integer)")
