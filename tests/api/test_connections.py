from fastapi.testclient import TestClient
from sqlalchemy import create_engine, select
from sqlalchemy.orm import sessionmaker
from sqlalchemy.pool import StaticPool

from datapulse.api.main import app, db_session
from datapulse.core.config import get_settings
from datapulse.database.models import SourceConnection
from datapulse.database.session import Base


def test_connection_password_is_encrypted_and_never_returned():
    engine = create_engine(
        "sqlite://",
        connect_args={"check_same_thread": False},
        poolclass=StaticPool,
    )
    Base.metadata.create_all(engine)
    test_sessions = sessionmaker(bind=engine, expire_on_commit=False)

    def override_session():
        with test_sessions() as session:
            yield session

    app.dependency_overrides[db_session] = override_session
    try:
        client = TestClient(app)
        response = client.post(
            "/api/connections",
            headers={"X-API-Key": get_settings().api_key},
            json={
                "name": "safe-demo",
                "host": "localhost",
                "database": "shop",
                "username": "reader",
                "password": "do-not-return-this",
            },
        )
        assert response.status_code == 201
        assert "password" not in response.json()
        assert "encrypted_password" not in response.json()
        with test_sessions() as session:
            record = session.scalar(select(SourceConnection))
            assert record.encrypted_password != "do-not-return-this"
        listing = client.get("/api/connections", headers={"X-API-Key": get_settings().api_key})
        assert listing.status_code == 200
        assert "do-not-return-this" not in listing.text
    finally:
        app.dependency_overrides.pop(db_session, None)
        Base.metadata.drop_all(engine)
        engine.dispose()
