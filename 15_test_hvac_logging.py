import logging

from pathlib import Path

from tempfile import TemporaryDirectory

from logging.handlers import RotatingFileHandler

from hvac_logging import (
    configure_logging,
    get_logger,
)


def run_tests():

    with TemporaryDirectory() as temp_dir:

        log_file = (
            Path(temp_dir) /
            "test_application.log"
        )

        logger = configure_logging(
            level=logging.DEBUG,
            log_file=log_file,
        )

        try:

            # TEST 1: Logger initialization

            assert isinstance(
                logger,
                logging.Logger,
            )

            print(
                "TEST 1 PASSED: "
                "Logger initialized"
            )

            # TEST 2: File creation

            assert log_file.exists()

            print(
                "TEST 2 PASSED: "
                "Log file created"
            )

            # TEST 3: Logging levels

            logger.debug("Debug test message")

            logger.info("Info test message")

            logger.warning("Warning test message")

            logger.error("Error test message")

            content = log_file.read_text(
                encoding="utf-8"
            )

            assert "DEBUG" in content

            assert "INFO" in content

            assert "WARNING" in content

            assert "ERROR" in content

            print(
                "TEST 3 PASSED: "
                "Logging levels"
            )

            # TEST 4: Duplicate handler protection

            initial_handler_count = len(
                logger.handlers
            )

            same_logger = configure_logging(
                log_file=log_file,
            )

            assert logger is same_logger

            assert len(
                logger.handlers
            ) == initial_handler_count

            print(
                "TEST 4 PASSED: "
                "Duplicate handler protection"
            )

            # TEST 5: Log rotation configuration

            rotating_handlers = [
                handler
                for handler in logger.handlers
                if isinstance(
                    handler,
                    RotatingFileHandler,
                )
            ]

            assert len(rotating_handlers) == 1

            assert (
                rotating_handlers[0].maxBytes
                == 5 * 1024 * 1024
            )

            assert (
                rotating_handlers[0].backupCount
                == 3
            )

            print(
                "TEST 5 PASSED: "
                "Log rotation configuration"
            )

            # TEST 6: Module-specific logger

            module_logger = get_logger(
                "hvac_workflow"
            )

            module_logger.info(
                "Engineering workflow test"
            )

            assert (
                module_logger.name
                == "hvac_engineering.hvac_workflow"
            )

            content = log_file.read_text(
                encoding="utf-8"
            )

            assert (
                "Engineering workflow test"
                in content
            )

            print(
                "TEST 6 PASSED: "
                "Module-specific logging"
            )

            # TEST 7: Log message persistence

            assert "Debug test message" in content

            assert "Info test message" in content

            assert "Warning test message" in content

            assert "Error test message" in content

            print(
                "TEST 7 PASSED: "
                "Persistent log messages"
            )

        finally:

            # Close handlers before deleting
            # temporary files on Windows.

            for handler in logger.handlers[:]:

                handler.close()

                logger.removeHandler(handler)

    print("\n" + "=" * 60)

    print("APPLICATION LOGGING VALIDATION COMPLETED")

    print("=" * 60)

    print(
        "\nAll seven logging tests passed successfully."
    )


if __name__ == "__main__":

    run_tests()