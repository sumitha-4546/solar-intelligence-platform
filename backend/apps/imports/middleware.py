"""Middleware ensuring seed data is initialized on first request in new environments."""

from __future__ import annotations

from apps.imports.initializer import initialize_seed_data


class AutoSeedDataMiddleware:
    """Runs idempotent one-time seed check when the server handles its first request."""

    def __init__(self, get_response):
        self.get_response = get_response

    def __call__(self, request):
        initialize_seed_data()
        return self.get_response(request)
