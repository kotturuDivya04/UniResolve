"""Tests for the health check endpoint."""

from app.main import app, health_check


def test_health_route_registered() -> None:
    """GET /health is registered on the FastAPI app."""
    routes = {route.path: route.methods for route in app.routes}
    assert "/health" in routes
    assert "GET" in routes["/health"]


def test_health_endpoint_response() -> None:
    """health_check() returns the expected status payload."""
    assert health_check() == {
        "status": "ok",
        "service": "onebridge-ai",
    }
