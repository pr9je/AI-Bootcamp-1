from time import perf_counter
from threading import Lock

from hvac_logging import get_logger


_metrics = {}

_metrics_lock = Lock()


def create_empty_metrics():
    """Create an empty agent statistics record."""

    return {
        "requests": 0,
        "successful_requests": 0,
        "failed_requests": 0,
        "usage_reports": 0,
        "prompt_tokens": 0,
        "completion_tokens": 0,
        "total_tokens": 0,
        "total_latency_seconds": 0.0,
    }


def extract_token_usage(completion):
    """Extract API-reported token usage."""

    usage = getattr(
        completion,
        "usage",
        None,
    )

    if usage is None:
        return None

    token_data = {
        "prompt_tokens": getattr(
            usage,
            "prompt_tokens",
            None,
        ),

        "completion_tokens": getattr(
            usage,
            "completion_tokens",
            None,
        ),

        "total_tokens": getattr(
            usage,
            "total_tokens",
            None,
        ),
    }

    for value in token_data.values():

        if type(value) is not int or value < 0:

            return None

    return token_data


def record_api_request(
    agent_name,
    success,
    duration,
    token_data=None,
):
    """Update thread-safe monitoring statistics."""

    with _metrics_lock:

        stats = _metrics.setdefault(
            agent_name,
            create_empty_metrics(),
        )

        stats["requests"] += 1

        stats["total_latency_seconds"] += duration

        if success:

            stats["successful_requests"] += 1

        else:

            stats["failed_requests"] += 1

        if success and token_data is not None:

            stats["usage_reports"] += 1

            stats["prompt_tokens"] += (
                token_data["prompt_tokens"]
            )

            stats["completion_tokens"] += (
                token_data["completion_tokens"]
            )

            stats["total_tokens"] += (
                token_data["total_tokens"]
            )


def monitored_completion(
    client,
    *,
    agent_name,
    **kwargs,
):
    """
    Execute and monitor a non-streaming
    Groq chat completion.

    Preserves the original response and exceptions.
    """

    if kwargs.get("stream", False):

        raise ValueError(
            "Streaming is not supported by "
            "this monitoring function."
        )

    logger = get_logger("hvac_monitoring")

    start_time = perf_counter()

    try:

        completion = (
            client.chat.completions.create(
                **kwargs
            )
        )

    except Exception as error:

        duration = (
            perf_counter() - start_time
        )

        record_api_request(
            agent_name=agent_name,
            success=False,
            duration=duration,
        )

        logger.warning(
            "Agent: %s | API request failed | "
            "Error type: %s | Latency: %.4f s",
            agent_name,
            type(error).__name__,
            duration,
        )

        raise

    duration = perf_counter() - start_time

    token_data = extract_token_usage(
        completion
    )

    record_api_request(
        agent_name=agent_name,
        success=True,
        duration=duration,
        token_data=token_data,
    )

    logger.info(
        "Agent: %s | Latency: %.4f s | "
        "Token usage: %s",
        agent_name,
        duration,
        token_data,
    )

    return completion


def get_api_metrics():
    """Return a snapshot of current process metrics."""

    with _metrics_lock:

        snapshot = {
            agent: stats.copy()
            for agent, stats in _metrics.items()
        }

    for stats in snapshot.values():

        requests = stats["requests"]

        stats["average_latency_seconds"] = round(
            stats["total_latency_seconds"] / requests
            if requests else 0.0,
            4,
        )

        stats["success_rate_pct"] = round(
            stats["successful_requests"] / requests * 100
            if requests else 0.0,
            2,
        )

        stats["missing_usage_reports"] = (
            stats["successful_requests"]
            - stats["usage_reports"]
        )

    return snapshot