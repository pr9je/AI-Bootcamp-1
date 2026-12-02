import sys
import subprocess

from pathlib import Path
from time import perf_counter


BASE_DIR = Path(__file__).resolve().parent


def get_test_files():
    """Collect automated regression test scripts."""

    required_tests = [
        "10_test_hvac_load_calculator.py",
        "10_test_window_load.py",
        "10_test_internal_heat_gain.py",
        "10_test_heat_gain.py",
        "10_test_latent_heat_gain.py",
        "10_test_total_cooling_load.py",

        "11_test_validated_calculator.py",
        "11_test_missing_inputs.py",

        "12_test_vrf_equipment_selector.py",
        "12_test_vrf_performance.py",
        "12_test_vrf_compatibility.py",
        "12_test_vrf_selection_workflow.py",

        "14_test_report_exports.py",

        "15_test_hvac_logging.py",
        "15_test_workflow_logging.py",
        "15_test_api_resilience.py",
        "15_test_api_monitoring.py",
    ]

    # Discover additional Step 10 tests,
    # including the roof conduction test.

    discovered_tests = [
        file.name
        for file in BASE_DIR.glob("10_test_*.py")
    ]

    all_tests = sorted(
        set(required_tests + discovered_tests)
    )

    return [
        BASE_DIR / name
        for name in all_tests
    ]


def run_test(test_file):
    """Run one test in an independent Python process."""

    start_time = perf_counter()

    if not test_file.is_file():

        return {
            "file": test_file.name,
            "status": "MISSING",
            "duration": 0.0,
        }

    print("\n" + "=" * 65)

    print(
        f"RUNNING: {test_file.name}",
        flush=True,
    )

    print("=" * 65, flush=True)

    try:

        process = subprocess.run(
            [
                sys.executable,
                "-u",
                str(test_file),
            ],

            cwd=BASE_DIR,

            stdin=subprocess.DEVNULL,

            timeout=120,

            check=False,
        )

        status = (
            "PASS"
            if process.returncode == 0
            else "FAIL"
        )

    except subprocess.TimeoutExpired:

        status = "TIMEOUT"

    except OSError:

        status = "FAIL"

    duration = (
        perf_counter() - start_time
    )

    return {
        "file": test_file.name,
        "status": status,
        "duration": round(duration, 3),
    }


def run_regression_suite():

    print("=" * 75)

    print("HVAC VRF/VRV ENGINEERING AI")

    print("Step 15.5 - Application Regression Suite")

    print("=" * 75)

    test_files = get_test_files()

    results = []

    start_time = perf_counter()

    for test_file in test_files:

        result = run_test(test_file)

        results.append(result)

    total_duration = (
        perf_counter() - start_time
    )

    passed = sum(
        result["status"] == "PASS"
        for result in results
    )

    failed = sum(
        result["status"] == "FAIL"
        for result in results
    )

    missing = sum(
        result["status"] == "MISSING"
        for result in results
    )

    timed_out = sum(
        result["status"] == "TIMEOUT"
        for result in results
    )

    print("\n" + "=" * 75)

    print("FINAL REGRESSION TEST REPORT")

    print("=" * 75)

    print(
        f"{'TEST FILE':<48}"
        f"{'STATUS':<12}"
        f"{'TIME (s)':>10}"
    )

    print("-" * 75)

    for result in results:

        print(
            f"{result['file']:<48}"
            f"{result['status']:<12}"
            f"{result['duration']:>10.3f}"
        )

    print("-" * 75)

    print(f"Total test scripts : {len(results)}")
    print(f"Passed             : {passed}")
    print(f"Failed             : {failed}")
    print(f"Missing            : {missing}")
    print(f"Timed out          : {timed_out}")

    print(
        f"Execution time     : "
        f"{total_duration:.3f} seconds"
    )

    success_rate = (
        passed / len(results) * 100
        if results else 0
    )

    print(
        f"Success rate       : "
        f"{success_rate:.2f}%"
    )

    print("=" * 75)

    if results and passed == len(results):

        print(
            "\nALL REGRESSION TEST SCRIPTS "
            "PASSED SUCCESSFULLY."
        )

        return 0

    print(
        "\nREGRESSION TESTING REQUIRES ATTENTION."
    )

    return 1


if __name__ == "__main__":

    sys.exit(
        run_regression_suite()
    )