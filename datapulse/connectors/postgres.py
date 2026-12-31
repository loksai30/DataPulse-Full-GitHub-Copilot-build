from typing import Any

import psycopg
from psycopg import sql

from datapulse.core.security import CredentialCipher
from datapulse.database.models import Dataset, SourceConnection


def connect_source(
    connection: SourceConnection, cipher: CredentialCipher, timeout_ms: int = 10_000
):
    """Open a bounded PostgreSQL connection that is read-only for its lifetime."""
    return psycopg.connect(
        host=connection.host,
        port=connection.port,
        dbname=connection.database,
        user=connection.username,
        password=cipher.decrypt(connection.encrypted_password),
        sslmode=connection.sslmode,
        connect_timeout=5,
        options=f"-c default_transaction_read_only=on -c statement_timeout={int(timeout_ms)}",
        application_name="datapulse-monitor",
    )


def test_source(connection: SourceConnection, cipher: CredentialCipher) -> bool:
    with connect_source(connection, cipher) as conn, conn.cursor() as cur:
        cur.execute("SELECT 1")
        return cur.fetchone()[0] == 1


def discover(connection: SourceConnection, cipher: CredentialCipher) -> list[dict[str, Any]]:
    query = """
        SELECT table_schema, table_name, table_type
        FROM information_schema.tables
        WHERE table_schema NOT IN ('pg_catalog', 'information_schema')
          AND table_type IN ('BASE TABLE', 'VIEW')
        ORDER BY table_schema, table_name
    """
    with connect_source(connection, cipher) as conn, conn.cursor() as cur:
        cur.execute(query)
        relations = cur.fetchall()
        discovered = []
        for schema, table, relation_type in relations:
            cur.execute(
                """
                SELECT column_name, data_type, is_nullable
                FROM information_schema.columns
                WHERE table_schema = %s AND table_name = %s
                ORDER BY ordinal_position
                """,
                (schema, table),
            )
            columns = [
                {"name": n, "type": t, "nullable": nullable == "YES"} for n, t, nullable in cur
            ]
            discovered.append(
                {
                    "schema_name": schema,
                    "table_name": table,
                    "relation_type": "VIEW" if relation_type == "VIEW" else "TABLE",
                    "columns": columns,
                }
            )
        return discovered


def profile_dataset(
    dataset: Dataset,
    connection: SourceConnection,
    cipher: CredentialCipher,
    timeout_ms: int = 10_000,
) -> dict[str, Any]:
    with connect_source(connection, cipher, timeout_ms) as conn, conn.cursor() as cur:
        cur.execute(
            """
            SELECT column_name, data_type, is_nullable
            FROM information_schema.columns
            WHERE table_schema = %s AND table_name = %s
            ORDER BY ordinal_position
            """,
            (dataset.schema_name, dataset.table_name),
        )
        columns = [
            {"name": name, "type": dtype, "nullable": nullable == "YES"}
            for name, dtype, nullable in cur.fetchall()
        ]
        if not columns:
            raise ValueError("Source dataset is unavailable or has no visible columns")
        cur.execute(
            sql.SQL("SELECT count(*) FROM {}.{}").format(
                sql.Identifier(dataset.schema_name), sql.Identifier(dataset.table_name)
            )
        )
        row_count = int(cur.fetchone()[0])
        profiles: dict[str, dict[str, Any]] = {}
        for column in columns:
            name, dtype = column["name"], column["type"].lower()
            identifier = sql.Identifier(name)
            cur.execute(
                sql.SQL(
                    "SELECT count(*) FILTER (WHERE {c} IS NULL), "
                    "count(DISTINCT {c}) FILTER (WHERE {c} IS NOT NULL) "
                    "FROM {s}.{t}"
                ).format(
                    c=identifier,
                    s=sql.Identifier(dataset.schema_name),
                    t=sql.Identifier(dataset.table_name),
                )
            )
            nulls, distinct = cur.fetchone()
            item: dict[str, Any] = {
                "type": column["type"],
                "null_count": int(nulls),
                "nonnull_count": row_count - int(nulls),
                "null_pct": (int(nulls) / row_count * 100) if row_count else 0.0,
                "distinct_count": int(distinct),
            }
            if any(
                t in dtype for t in ("int", "numeric", "decimal", "real", "double", "date", "time")
            ):
                try:
                    cur.execute(
                        sql.SQL("SELECT min({c})::text, max({c})::text FROM {s}.{t}").format(
                            c=identifier,
                            s=sql.Identifier(dataset.schema_name),
                            t=sql.Identifier(dataset.table_name),
                        )
                    )
                    low, high = cur.fetchone()
                    item.update(min=low, max=high)
                    if any(t in dtype for t in ("int", "numeric", "decimal", "real", "double")):
                        cur.execute(
                            sql.SQL(
                                "SELECT avg({c})::float8, stddev_pop({c})::float8 FROM {s}.{t}"
                            ).format(
                                c=identifier,
                                s=sql.Identifier(dataset.schema_name),
                                t=sql.Identifier(dataset.table_name),
                            )
                        )
                        mean, stddev = cur.fetchone()
                        item.update(mean=mean, stddev=stddev)
                except psycopg.Error:
                    conn.rollback()
                    raise
            profiles[name] = item
        return {
            "row_count": row_count,
            "exact_count": True,
            "schema": columns,
            "columns": profiles,
        }


def scalar_for_dataset(
    dataset: Dataset,
    connection: SourceConnection,
    cipher: CredentialCipher,
    expression: sql.Composable,
    params: tuple[Any, ...] = (),
) -> Any:
    query = sql.SQL("SELECT {} FROM {}.{}").format(
        expression, sql.Identifier(dataset.schema_name), sql.Identifier(dataset.table_name)
    )
    with connect_source(connection, cipher) as conn, conn.cursor() as cur:
        cur.execute(query, params)
        return cur.fetchone()[0]


def count_duplicates(
    dataset: Dataset, connection: SourceConnection, cipher: CredentialCipher, columns: list[str]
) -> int:
    if not columns or any(c not in {x["name"] for x in dataset.columns} for c in columns):
        raise ValueError("Check columns must exist on the selected dataset")
    group = sql.SQL(", ").join(map(sql.Identifier, columns))
    query = sql.SQL(
        "SELECT count(*) FROM (SELECT 1 FROM {}.{} GROUP BY {} HAVING count(*) > 1) d"
    ).format(sql.Identifier(dataset.schema_name), sql.Identifier(dataset.table_name), group)
    with connect_source(connection, cipher) as conn, conn.cursor() as cur:
        cur.execute(query)
        return int(cur.fetchone()[0])
