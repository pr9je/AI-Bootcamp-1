import httpx

from groq import APIError, APITimeoutError

from hvac_api import (
    create_groq_client,
    safe_api_error,
    API_TIMEOUT_SECONDS,
    API_MAX_RETRIES,
)


def simulate_api(status_codes):

    attempts = []

    def handler(request):

        index = min(
            len(attempts),
            len(status_codes) - 1,
        )

        status = status_codes[index]

        attempts.append(status)

        if status == 200:

            return httpx.Response(
                200,
                json={
                    "object": "list",
                    "data": [],
                },
            )

        return httpx.Response(
            status,
            headers={
                "retry-after": "0.01",
            },
            json={
                "error": {
                    "message": "PRIVATE_TEST_ERROR_DETAIL",
                    "type": "test_error",
                }
            },
        )

    transport = httpx.MockTransport(handler)

    with create_groq_client(

        api_key="fake-test-key",

        base_url="https://example.invalid",

        http_client=httpx.Client(
            transport=transport,
            trust_env=False,
        ),

    ) as client:

        try:

            client.models.list()

            return {
                "success": True,
                "attempts": len(attempts),
                "message": None,
            }

        except APIError as error:

            return {
                "success": False,
                "attempts": len(attempts),
                "message": safe_api_error(error),
            }


def run_tests():

    # TEST 1: Successful request

    result = simulate_api([200])

    assert result["success"] is True
    assert result["attempts"] == 1

    print("TEST 1 PASSED: Successful API request")


    # TEST 2: Temporary server failure

    result = simulate_api([500, 200])

    assert result["success"] is True
    assert result["attempts"] == 2

    print("TEST 2 PASSED: Server error retry")


    # TEST 3: Rate limit recovery

    result = simulate_api([429, 200])

    assert result["success"] is True
    assert result["attempts"] == 2

    print("TEST 3 PASSED: Rate limit retry")


    # TEST 4: Maximum retries

    result = simulate_api([500, 500, 500])

    assert result["success"] is False
    assert result["attempts"] == 3
    assert "temporarily unavailable" in result["message"]

    print("TEST 4 PASSED: Maximum retry protection")


    # TEST 5: Authentication protection

    result = simulate_api([401])

    assert result["success"] is False
    assert result["attempts"] == 1
    assert "authentication failed" in result["message"]

    print("TEST 5 PASSED: Authentication protection")


    # TEST 6: Permission protection

    result = simulate_api([403])

    assert result["success"] is False
    assert result["attempts"] == 1
    assert "restricted" in result["message"]

    print("TEST 6 PASSED: Permission protection")


    # TEST 7: Model availability

    result = simulate_api([404])

    assert result["success"] is False
    assert result["attempts"] == 1
    assert "unavailable" in result["message"]

    print("TEST 7 PASSED: Model availability protection")


    # TEST 8: Timeout handling

    request = httpx.Request(
        "GET",
        "https://example.invalid",
    )

    error = APITimeoutError(request=request)

    message = safe_api_error(error)

    assert "timed out" in message

    print("TEST 8 PASSED: Timeout handling")


    # TEST 9: Sensitive information protection

    result = simulate_api([400])

    assert result["success"] is False
    assert result["attempts"] == 1

    assert (
        "PRIVATE_TEST_ERROR_DETAIL"
        not in result["message"]
    )

    print("TEST 9 PASSED: Sensitive error protection")


    # TEST 10: Centralized configuration

    with create_groq_client(
        api_key="fake-test-key",
    ) as client:

        assert client.max_retries == API_MAX_RETRIES

        assert client.timeout == API_TIMEOUT_SECONDS

    print("TEST 10 PASSED: API configuration")


    print("\n" + "=" * 60)

    print("API RESILIENCE VALIDATION COMPLETED")

    print("=" * 60)

    print("\nAll ten API resilience tests passed successfully.")


if __name__ == "__main__":

    run_tests()