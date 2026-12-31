def test_dashboard_http_client_imports():
    from dashboard.api_client import APIClient

    assert APIClient.__name__ == "APIClient"
