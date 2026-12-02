from types import SimpleNamespace
from concurrent.futures import ThreadPoolExecutor

from hvac_monitoring import (
    monitored_completion,
    get_api_metrics,
)


class MockCompletions:

    def __init__(self, usage=None, error=None):

        self.usage = usage
        self.error = error

    def create(self, **kwargs):

        if self.error is not None:
            raise self.error

        return SimpleNamespace(
            usage=self.usage,
            choices=[],
        )


def create_mock_client(usage=None, error=None):

    return SimpleNamespace(
        chat=SimpleNamespace(
            completions=MockCompletions(
                usage=usage,
                error=error,
            ),
        ),
    )


def run_tests():

    usage = SimpleNamespace(
        prompt_tokens=100,
        completion_tokens=50,
        total_tokens=150,
    )

    client = create_mock_client(usage=usage)

    # TEST 1: Response preservation

    result = monitored_completion(
        client,
        agent_name="HVAC Expert",
    )

    assert result.usage is usage

    print("TEST 1 PASSED: Response preservation")


    # TEST 2: Token usage tracking

    expert = get_api_metrics()["HVAC Expert"]

    assert expert["prompt_tokens"] == 100
    assert expert["completion_tokens"] == 50
    assert expert["total_tokens"] == 150

    print("TEST 2 PASSED: Token usage tracking")


    # TEST 3: Request counting

    assert expert["requests"] == 1
    assert expert["successful_requests"] == 1
    assert expert["failed_requests"] == 0

    print("TEST 3 PASSED: Request counting")


    # TEST 4: Latency monitoring

    assert expert["total_latency_seconds"] >= 0

    assert expert["average_latency_seconds"] >= 0

    print("TEST 4 PASSED: Latency monitoring")


    # TEST 5: Separate agent statistics

    monitored_completion(
        client,
        agent_name="Engineering Analyst",
    )

    metrics = get_api_metrics()

    assert len(metrics) == 2

    assert (
        metrics["Engineering Analyst"]["total_tokens"]
        == 150
    )

    print("TEST 5 PASSED: Agent-level statistics")


    # TEST 6: API failure monitoring

    expected_error = RuntimeError(
        "Intentional API failure"
    )

    failed_client = create_mock_client(
        error=expected_error
    )

    try:

        monitored_completion(
            failed_client,
            agent_name="HVAC Expert",
        )

    except RuntimeError as error:

        assert error is expected_error

    else:

        raise AssertionError(
            "Expected exception was not raised."
        )

    expert = get_api_metrics()["HVAC Expert"]

    assert expert["requests"] == 2
    assert expert["failed_requests"] == 1
    assert expert["success_rate_pct"] == 50.0

    print("TEST 6 PASSED: API failure tracking")


    # TEST 7: Missing token usage

    monitored_completion(
        create_mock_client(),
        agent_name="HVAC Reviewer",
    )

    reviewer = get_api_metrics()["HVAC Reviewer"]

    assert reviewer["usage_reports"] == 0
    assert reviewer["missing_usage_reports"] == 1
    assert reviewer["total_tokens"] == 0

    print("TEST 7 PASSED: Missing usage protection")


    # TEST 8: Accumulated statistics

    monitored_completion(
        client,
        agent_name="HVAC Expert",
    )

    expert = get_api_metrics()["HVAC Expert"]

    assert expert["requests"] == 3
    assert expert["successful_requests"] == 2
    assert expert["total_tokens"] == 300

    print("TEST 8 PASSED: Cumulative statistics")


    # TEST 9: Snapshot protection

    snapshot = get_api_metrics()

    snapshot["HVAC Expert"]["total_tokens"] = 999

    assert (
        get_api_metrics()["HVAC Expert"]["total_tokens"]
        == 300
    )

    print("TEST 9 PASSED: Metrics snapshot protection")


    # TEST 10: Concurrent request monitoring

    def worker(_):

        monitored_completion(
            client,
            agent_name="Concurrent Test",
        )

    with ThreadPoolExecutor(max_workers=5) as executor:

        list(
            executor.map(
                worker,
                range(20),
            )
        )

    concurrent = get_api_metrics()["Concurrent Test"]

    assert concurrent["requests"] == 20
    assert concurrent["total_tokens"] == 3000

    print("TEST 10 PASSED: Thread-safe monitoring")


    print("\n" + "=" * 60)

    print("API MONITORING VALIDATION COMPLETED")

    print("=" * 60)

    print(
        "\nAll ten API monitoring tests "
        "passed successfully."
    )


if __name__ == "__main__":

    run_tests()