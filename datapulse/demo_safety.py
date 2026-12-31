from urllib.parse import urlparse


def validate_demo_seed_target(url: str, demo_mode: bool, confirmed: bool) -> None:
    if not demo_mode:
        raise ValueError("DEMO_MODE must be true.")
    if not confirmed:
        raise ValueError("ALLOW_DEMO_SEED=1 confirmation is required.")
    target = urlparse(url)
    expected_port = {"source-db": 5432, "localhost": 5433, "127.0.0.1": 5433}
    if (
        target.scheme not in {"postgres", "postgresql"}
        or target.hostname not in expected_port
        or target.port != expected_port.get(target.hostname)
        or target.path != "/shop"
        or target.username != "demo_admin"
        or target.password != "demo-admin-only"
    ):
        raise ValueError("Target must match the bundled shop demonstration database.")
