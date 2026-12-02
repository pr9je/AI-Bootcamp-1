import logging

from pathlib import Path

from tempfile import TemporaryDirectory

from hvac_logging import (
    configure_logging,
    log_operation,
)


@log_operation("test_workflow")
def successful_calculation(a, b):

    return a + b


@log_operation("test_workflow")
def failed_calculation():

    raise ValueError(
        "Intentional test exception"
    )


@log_operation("test_workflow")
def sensitive_operation(api_key):

    return "Operation completed"


def run_tests():

    with TemporaryDirectory() as temp_dir:

        log_file = (
            Path(temp_dir) /
            "test_workflow.log"
        )

        logger = configure_logging(
            level=logging.INFO,
            log_file=log_file,
        )

        try:

            # TEST 1: Preserve return value

            result = successful_calculation(
                20,
                30,
            )

            assert result == 50

            print(
                "TEST 1 PASSED: "
                "Return value preserved"
            )


            # TEST 2: Operation start

            content = log_file.read_text(
                encoding="utf-8"
            )

            assert (
                "Operation started: "
                "successful_calculation"
                in content
            )

            print(
                "TEST 2 PASSED: "
                "Operation start logged"
            )


            # TEST 3: Operation completion

            assert (
                "Operation returned: "
                "successful_calculation"
                in content
            )

            print(
                "TEST 3 PASSED: "
                "Operation completion logged"
            )


            # TEST 4: Performance monitoring

            assert "Duration:" in content

            print(
                "TEST 4 PASSED: "
                "Execution time recorded"
            )


            # TEST 5: Exception propagation

            exception_received = False

            try:

                failed_calculation()

            except ValueError:

                exception_received = True

            assert exception_received

            print(
                "TEST 5 PASSED: "
                "Exception propagation"
            )


            # TEST 6: Error logging

            content = log_file.read_text(
                encoding="utf-8"
            )

            assert (
                "Operation failed: "
                "failed_calculation"
                in content
            )

            assert (
                "Error type: ValueError"
                in content
            )

            print(
                "TEST 6 PASSED: "
                "Application failure logged"
            )


            # TEST 7: Sensitive input protection

            fake_api_key = (
                "SECRET_TEST_API_KEY_12345"
            )

            sensitive_operation(
                fake_api_key
            )

            content = log_file.read_text(
                encoding="utf-8"
            )

            assert fake_api_key not in content

            assert (
                "Intentional test exception"
                not in content
            )

            print(
                "TEST 7 PASSED: "
                "Sensitive input protection"
            )


            # TEST 8: Function metadata protection

            assert (
                successful_calculation.__name__
                == "successful_calculation"
            )

            print(
                "TEST 8 PASSED: "
                "Function metadata preserved"
            )

        finally:

            for handler in logger.handlers[:]:

                handler.close()

                logger.removeHandler(handler)

    print("\n" + "=" * 60)

    print(
        "WORKFLOW LOGGING VALIDATION COMPLETED"
    )

    print("=" * 60)

    print(
        "\nAll eight workflow logging tests "
        "passed successfully."
    )


if __name__ == "__main__":

    run_tests()