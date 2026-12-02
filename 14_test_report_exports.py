import runpy

from pathlib import Path
from math import isclose

from pypdf import PdfReader
from openpyxl import load_workbook

from hvac_workflow import evaluate_room

from vrf_performance import load_demo_performance

from vrf_selection_workflow import run_vrf_selection

from hvac_pdf_report import build_pdf_report

from hvac_excel_report import build_excel_report


BASE_DIR = Path(__file__).resolve().parent


def assert_close(actual, expected):

    assert isclose(
        actual,
        expected,
        rel_tol=1e-6,
        abs_tol=1e-6,
    ), f"Expected {expected}, received {actual}"


def create_test_data():

    test_module = runpy.run_path(
        str(
            BASE_DIR /
            "12_test_vrf_selection_workflow.py"
        )
    )

    room_data = test_module[
        "create_sample_room"
    ]()

    calculation_result = evaluate_room(
        room_data
    )

    performance = load_demo_performance()

    vrf_report = run_vrf_selection(
        calculation_result,
        performance.design_conditions,
        30.0,
    )

    # Simulated AI response for export testing.
    # No Groq API request is required.

    ai_review = {
        "status": "completed",

        "analysis": {
            "summary": (
                "TEST FIXTURE ONLY: "
                "Simplified HVAC engineering analysis."
            ),

            "major_heat_gain_sources": [
                "Ventilation",
                "Internal sensible loads",
                "Solar heat gain",
            ],

            "engineering_observations": [
                "Python calculations are authoritative."
            ],

            "limitations": [
                "Simplified steady-state model."
            ],
        },

        "review": {
            "review_summary": (
                "TEST FIXTURE ONLY: "
                "Simulated engineering review."
            ),

            "engineering_concerns": [
                "Manufacturer verification required."
            ],

            "recommended_next_steps": [
                "Obtain manufacturer performance data."
            ],

            "safety_note": (
                "Actual equipment selection requires "
                "qualified engineering review."
            ),
        },
    }

    return calculation_result, vrf_report, ai_review


def run_tests():

    calculation_result, vrf_report, ai_review = (
        create_test_data()
    )

    report = calculation_result[
        "calculation_report"
    ]

    project_name = "HVAC Report Export Test"

    # TEST 1: Confirm engineering calculation

    assert report[
        "calculation_status"
    ] == "calculated"

    assert_close(
        report["total_heat_gain_kw"],
        4.036112,
    )

    assert report[
        "equipment_selection_ready"
    ] is False

    print("TEST 1 PASSED: Engineering calculation")


    # TEST 2: Generate PDF report

    pdf_path = Path(
        build_pdf_report(
            project_name,
            calculation_result,
            vrf_report,
            ai_review,
        )
    )

    assert pdf_path.is_file()

    assert pdf_path.stat().st_size > 0

    with pdf_path.open("rb") as file:

        assert file.read(4) == b"%PDF"

    reader = PdfReader(str(pdf_path))

    assert len(reader.pages) > 0

    print("TEST 2 PASSED: PDF report generated")


    # TEST 3: Validate PDF content

    pdf_text = " ".join(
        page.extract_text() or ""
        for page in reader.pages
    )

    pdf_text = " ".join(pdf_text.split())

    assert project_name in pdf_text

    assert "DEMO-E" in pdf_text

    assert "DEMO-ODU-1" in pdf_text

    assert any(
        value in pdf_text
        for value in [
            "4.036112",
            "4.036",
            "4.04",
        ]
    )

    assert "TEST FIXTURE ONLY" in pdf_text

    print("TEST 3 PASSED: PDF content validation")


    # TEST 4: Generate Excel workbook

    excel_path = Path(
        build_excel_report(
            project_name,
            calculation_result,
            vrf_report,
            ai_review,
        )
    )

    assert excel_path.is_file()

    assert excel_path.stat().st_size > 0

    workbook = load_workbook(excel_path)

    print("TEST 4 PASSED: Excel workbook generated")


    # TEST 5: Required worksheets

    expected_sheets = [
        "Project",
        "Room Inputs",
        "Load Summary",
        "Heat Gain Components",
        "Nominal Screening",
        "Corrected Screening",
        "Compatibility",
        "Compatible Systems",
        "AI Review",
        "Limitations",
    ]

    assert workbook.sheetnames == expected_sheets

    print("TEST 5 PASSED: All ten worksheets")


    # TEST 6: Calculation integrity

    summary = workbook["Load Summary"]

    assert_close(
        summary["B2"].value,
        2.338512,
    )

    assert_close(
        summary["B3"].value,
        1.6976,
    )

    assert_close(
        summary["B4"].value,
        4.036112,
    )

    assert_close(
        summary["B2"].value +
        summary["B3"].value,
        summary["B4"].value,
    )

    print("TEST 6 PASSED: Calculation integrity")


    # TEST 7: Component heat-gain reconciliation

    components = workbook[
        "Heat Gain Components"
    ]

    total_component_heat_w = sum(
        row[2]
        for row in components.iter_rows(
            min_row=2,
            values_only=True,
        )
        if isinstance(row[2], (int, float))
    )

    assert_close(
        total_component_heat_w,
        4036.112,
    )

    assert_close(
        total_component_heat_w / 1000,
        summary["B4"].value,
    )

    print("TEST 7 PASSED: Component reconciliation")


    # TEST 8: Corrected equipment screening

    corrected_sheet = workbook[
        "Corrected Screening"
    ]

    passed_models = [
        row[0]
        for row in corrected_sheet.iter_rows(
            min_row=2,
            values_only=True,
        )
        if row[4] == "PASS"
    ]

    assert passed_models == ["DEMO-E"]

    systems = workbook[
        "Compatible Systems"
    ]

    assert systems["A2"].value == "DEMO-E"

    assert systems["B2"].value == "DEMO-ODU-1"

    assert_close(
        systems["C2"].value,
        5.096,
    )

    print("TEST 8 PASSED: VRF equipment screening")


    # TEST 9: Validate embedded Excel charts

    assert len(
        workbook["Load Summary"]._charts
    ) == 1

    assert len(
        workbook["Heat Gain Components"]._charts
    ) == 1

    print("TEST 9 PASSED: Excel chart structure")


    # TEST 10: Equipment approval safeguard

    assert systems["I2"].value is False

    assert report[
        "equipment_selection_ready"
    ] is False

    print("TEST 10 PASSED: Equipment approval protection")


    # TEST 11: Workbook integrity

    for worksheet in workbook.worksheets:

        for row in worksheet.iter_rows():

            for cell in row:

                assert cell.data_type != "e", (
                    f"Excel error in "
                    f"{worksheet.title}!{cell.coordinate}"
                )

    workbook.close()

    print("TEST 11 PASSED: Workbook integrity")


    # TEST 12: Reports without optional AI or VRF data

    optional_pdf = Path(
        build_pdf_report(
            project_name,
            calculation_result,
            None,
            None,
        )
    )

    optional_excel = Path(
        build_excel_report(
            project_name,
            calculation_result,
            None,
            None,
        )
    )

    assert optional_pdf.is_file()

    assert optional_excel.is_file()

    optional_workbook = load_workbook(
        optional_excel
    )

    assert_close(
        optional_workbook[
            "Load Summary"
        ]["B4"].value,
        4.036112,
    )

    optional_workbook.close()

    print("TEST 12 PASSED: Optional report data")


    print("\n" + "=" * 60)

    print("REPORT EXPORT VALIDATION COMPLETED")

    print("=" * 60)

    print("\nGenerated PDF:")
    print(pdf_path)

    print("\nGenerated Excel workbook:")
    print(excel_path)

    print(
        "\nAll twelve report export tests "
        "passed successfully."
    )


if __name__ == "__main__":

    run_tests()