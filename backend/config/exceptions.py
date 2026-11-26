"""Consistent DRF exception handler returning structured error envelopes."""

from __future__ import annotations

import logging
from rest_framework import status
from rest_framework.response import Response
from rest_framework.views import exception_handler

from services.scoring import ScoringValidationError

logger = logging.getLogger(__name__)


def custom_exception_handler(exc: Exception, context: dict) -> Response | None:
    if isinstance(exc, ScoringValidationError):
        return Response(
            {
                "error": "validation_error",
                "message": str(exc),
                "details": {"scoring": [str(exc)]},
            },
            status=status.HTTP_400_BAD_REQUEST,
        )

    response = exception_handler(exc, context)
    if response is not None:
        detail = response.data
        message = "Request validation or processing error."
        if isinstance(detail, dict) and "detail" in detail:
            message = str(detail["detail"])
        response.data = {
            "error": "api_error",
            "message": message,
            "details": detail,
        }
        return response

    logger.exception("Unhandled API exception", exc_info=exc)
    return Response(
        {
            "error": "internal_server_error",
            "message": "An unexpected internal error occurred.",
        },
        status=status.HTTP_500_INTERNAL_SERVER_ERROR,
    )
