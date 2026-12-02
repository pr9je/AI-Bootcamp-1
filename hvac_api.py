from groq import (
    Groq,
    APIError,
    APITimeoutError,
    APIConnectionError,
    APIStatusError,
)

from hvac_logging import get_logger


API_TIMEOUT_SECONDS = 30.0

API_MAX_RETRIES = 2


def create_groq_client(**kwargs):
    """
    Create a centrally configured Groq client.

    Uses SDK-managed retries and timeouts.
    """

    kwargs.setdefault(
        "timeout",
        API_TIMEOUT_SECONDS,
    )

    kwargs.setdefault(
        "max_retries",
        API_MAX_RETRIES,
    )

    return Groq(**kwargs)


def safe_api_error(error):
    """
    Convert Groq API failures into safe,
    user-friendly application messages.

    Raw API responses and credentials are
    not written to the application log.
    """

    logger = get_logger("hvac_api")

    status_code = getattr(
        error,
        "status_code",
        None,
    )

    logger.warning(
        "Groq API failure | "
        "Error type: %s | "
        "HTTP status: %s",
        type(error).__name__,
        status_code,
    )

    if isinstance(error, APITimeoutError):

        return (
            "The Groq API request timed out. "
            "Please try again later."
        )

    if isinstance(error, APIConnectionError):

        return (
            "Unable to connect to Groq. "
            "Check your internet connection."
        )

    if isinstance(error, APIStatusError):

        messages = {

            400: (
                "Invalid AI request. "
                "Check the application configuration."
            ),

            401: (
                "Groq authentication failed. "
                "Check your API key configuration."
            ),

            403: (
                "Access to the requested AI model "
                "is restricted."
            ),

            404: (
                "The requested AI model is unavailable."
            ),

            408: (
                "The Groq API request timed out."
            ),

            409: (
                "A temporary API conflict occurred. "
                "Please try again."
            ),

            422: (
                "Groq could not process the request."
            ),

            429: (
                "Groq rate limit reached. "
                "Wait before trying again."
            ),

        }

        if status_code in messages:

            return messages[status_code]

        if (
            status_code is not None
            and status_code >= 500
        ):

            return (
                "The Groq service is temporarily "
                "unavailable. Please try again later."
            )

    if isinstance(error, APIError):

        return (
            "An AI service error occurred. "
            "Please try again later."
        )

    return (
        "An unexpected application error occurred."
    )