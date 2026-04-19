import logging
from rest_framework.views import exception_handler
from rest_framework.response import Response
from rest_framework import status

logger = logging.getLogger(__name__)


def custom_exception_handler(exc, context):
    """
    Wraps DRF's default handler to ensure a consistent JSON envelope:
      { "detail": "...", "errors": {...} }
    Also logs 5xx errors for alerting.
    """
    response = exception_handler(exc, context)

    if response is None:
        # Unhandled exception — return 500
        logger.exception("Unhandled exception in view %s: %s", context.get("view"), exc)
        return Response(
            {"detail": "An unexpected error occurred. Please try again later."},
            status=status.HTTP_500_INTERNAL_SERVER_ERROR,
        )

    if isinstance(response.data, list):
        response.data = {"detail": response.data}
    elif "detail" not in response.data:
        response.data = {"detail": "Error", "errors": response.data}

    return response
