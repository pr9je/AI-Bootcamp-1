import logging

from pathlib import Path

from logging.handlers import RotatingFileHandler

from functools import wraps
from time import perf_counter


BASE_DIR = Path(__file__).resolve().parent

LOG_DIR = BASE_DIR / "logs"

LOG_FILE = LOG_DIR / "hvac_application.log"

LOGGER_NAME = "hvac_engineering"


def configure_logging(
    level=logging.INFO,
    log_file=None,
):
    """
    Configure application logging.

    Supports console logging, persistent file logging
    and automatic log rotation.
    """

    if log_file is None:

        log_file = LOG_FILE

    log_file = Path(log_file)

    log_file.parent.mkdir(
        parents=True,
        exist_ok=True,
    )

    logger = logging.getLogger(LOGGER_NAME)

    logger.setLevel(level)

    logger.propagate = False

    # Prevent duplicate log handlers

    if logger.handlers:

        return logger

    formatter = logging.Formatter(
        fmt=(
            "%(asctime)s | "
            "%(levelname)s | "
            "%(name)s | "
            "%(message)s"
        ),
        datefmt="%Y-%m-%d %H:%M:%S",
    )

    # Console logging

    console_handler = logging.StreamHandler()

    console_handler.setLevel(level)

    console_handler.setFormatter(formatter)

    # Persistent file logging

    file_handler = RotatingFileHandler(
        filename=log_file,
        maxBytes=5 * 1024 * 1024,
        backupCount=3,
        encoding="utf-8",
    )

    file_handler.setLevel(level)

    file_handler.setFormatter(formatter)

    logger.addHandler(console_handler)

    logger.addHandler(file_handler)

    return logger


def get_logger(module_name):

    application_logger = logging.getLogger(
        LOGGER_NAME
    )

    if not application_logger.handlers:

        configure_logging()

    return application_logger.getChild(
        module_name
    )

def log_operation(module_name):
    """
    Log operation start, execution time,
    completion and failure.

    Function inputs and outputs are not logged
    to protect confidential information.
    """

    def decorator(func):

        @wraps(func)
        def wrapper(*args, **kwargs):

            logger = get_logger(module_name)

            operation = func.__name__

            start_time = perf_counter()

            logger.info(
                "Operation started: %s",
                operation,
            )

            try:

                result = func(*args, **kwargs)

                duration = (
                    perf_counter() - start_time
                )

                logger.info(
                    "Operation returned: %s | "
                    "Duration: %.4f seconds",
                    operation,
                    duration,
                )

                return result

            except Exception as error:

                duration = (
                    perf_counter() - start_time
                )

                logger.error(
                    "Operation failed: %s | "
                    "Error type: %s | "
                    "Duration: %.4f seconds",
                    operation,
                    type(error).__name__,
                    duration,
                )

                raise

        return wrapper

    return decorator

if __name__ == "__main__":

    logger = configure_logging()

    logger.info("Logging system initialized.")

    logger.info("HVAC application started.")

    logger.warning("Example missing input warning.")

    logger.error("Example application error.")