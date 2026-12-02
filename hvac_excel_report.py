import json
import tempfile

from datetime import datetime
from pathlib import Path
from math import isfinite

from openpyxl import Workbook

from openpyxl.styles import (
    Font,
    PatternFill,
    Alignment,
    Border,
    Side,
)

from openpyxl.chart import (
    BarChart,
    PieChart,
    Reference,
)

from openpyxl.utils import get_column_letter

from openpyxl.cell.cell import (
    ILLEGAL_CHARACTERS_RE,
)

from hvac_workflow import evaluate_room

from hvac_pdf_report import as_dictionary

from vrf_gradio_interface import (
    CAPACITY_HEADERS,
    COMPATIBILITY_HEADERS,
    format_capacity_table,
    format_compatibility_table,
)

from hvac_logging import log_operation

# =====================================================
# EXCEL COLOUR PALETTE
# =====================================================

NAVY = "0F172A"
BLUE = "0284C7"
WHITE = "FFFFFF"
LIGHT_BLUE = "E0F2FE"
LIGHT_GREY = "F1F5F9"
GREEN = "DCFCE7"
RED = "FEE2E2"
AMBER = "FEF3C7"


# =====================================================
# SAFE EXCEL CELL VALUES
# =====================================================

def excel_value(value):

    if value is None:
        return "Not supplied / Not applicable"

    if isinstance(value, (dict, list)):

        value = json.dumps(
            value,
            ensure_ascii=False,
        )

    if isinstance(value, float):

        if not isfinite(value):
            return "Invalid numeric value"

    if isinstance(value, str):

        value = ILLEGAL_CHARACTERS_RE.sub(
            "",
            value,
        )

        return value[:32767]

    return value


# =====================================================
# CREATE AND FORMAT WORKSHEET
# =====================================================

def create_worksheet(
    workbook,
    title,
    headers,
    rows,
    widths,
):

    sheet = workbook.create_sheet(
        title=title
    )

    sheet.append(headers)

    # Format header row

    for cell in sheet[1]:

        cell.fill = PatternFill(
            "solid",
            fgColor=NAVY,
        )

        cell.font = Font(
            color=WHITE,
            bold=True,
            size=11,
        )

        cell.alignment = Alignment(
            horizontal="center",
            vertical="center",
            wrap_text=True,
        )

    sheet.row_dimensions[1].height = 30

    # Populate worksheet data

    for row in rows:

        sheet.append([
            excel_value(value)
            for value in row
        ])

        row_number = sheet.max_row

        for cell in sheet[row_number]:

            # Treat user and AI-generated strings as text,
            # rather than executable Excel formulas.

            if isinstance(cell.value, str):
                cell.data_type = "s"

            cell.alignment = Alignment(
                vertical="top",
                wrap_text=True,
            )

            cell.border = Border(
                bottom=Side(
                    style="thin",
                    color="CBD5E1",
                )
            )

            if row_number % 2 == 0:

                cell.fill = PatternFill(
                    "solid",
                    fgColor=LIGHT_GREY,
                )

            if isinstance(cell.value, float):

                cell.number_format = (
                    "0.000000"
                )

            if cell.value == "PASS":

                cell.fill = PatternFill(
                    "solid",
                    fgColor=GREEN,
                )

                cell.font = Font(
                    color="166534",
                    bold=True,
                )

            elif cell.value == "FAIL":

                cell.fill = PatternFill(
                    "solid",
                    fgColor=RED,
                )

                cell.font = Font(
                    color="991B1B",
                    bold=True,
                )

            elif cell.value == "NOT RUN":

                cell.fill = PatternFill(
                    "solid",
                    fgColor=AMBER,
                )

    # Set column widths

    for index, width in enumerate(
        widths,
        start=1,
    ):

        column = get_column_letter(index)

        sheet.column_dimensions[
            column
        ].width = width

    # Estimate row height for wrapped text

    for row in sheet.iter_rows(min_row=2):

        if not row:
            continue

        max_lines = 1

        for cell in row:

            text = str(cell.value or "")

            index = cell.column - 1

            width = (
                widths[index]
                if index < len(widths)
                else 20
            )

            lines = sum(
                max(
                    1,
                    (len(line) // max(1, int(width * 0.8))) + 1,
                )
                for line in text.splitlines()
            )

            max_lines = max(
                max_lines,
                lines,
            )

        sheet.row_dimensions[
            row[0].row
        ].height = min(
            400,
            max(22, max_lines * 15),
        )

    # Improve spreadsheet navigation

    sheet.freeze_panes = "A2"

    sheet.auto_filter.ref = (
        sheet.dimensions
    )

    sheet.sheet_view.showGridLines = False

    sheet.sheet_properties.tabColor = BLUE

    return sheet


# =====================================================
# LOAD DISTRIBUTION PIE CHART
# =====================================================

def add_load_pie_chart(
    sheet,
    sensible_kw,
    latent_kw,
):

    if (
        sensible_kw < 0
        or latent_kw < 0
        or sensible_kw + latent_kw <= 0
    ):

        return

    chart = PieChart()

    chart.title = (
        "Sensible and Latent Heat Distribution"
    )

    data = Reference(
        sheet,
        min_col=2,
        min_row=1,
        max_row=3,
    )

    labels = Reference(
        sheet,
        min_col=1,
        min_row=2,
        max_row=3,
    )

    chart.add_data(
        data,
        titles_from_data=True,
    )

    chart.set_categories(
        labels
    )

    chart.width = 15
    chart.height = 10

    sheet.add_chart(
        chart,
        "E2",
    )


# =====================================================
# HEAT-GAIN COMPONENT BAR CHART
# =====================================================

def add_component_bar_chart(sheet):

    if sheet.max_row < 2:
        return

    chart = BarChart()

    chart.type = "bar"

    chart.title = (
        "Individual Heat-Gain Components"
    )

    chart.x_axis.title = (
        "Heat Gain (W)"
    )

    chart.y_axis.title = (
        "Engineering Component"
    )

    data = Reference(
        sheet,
        min_col=3,
        min_row=1,
        max_row=sheet.max_row,
    )

    categories = Reference(
        sheet,
        min_col=1,
        min_row=2,
        max_row=sheet.max_row,
    )

    chart.add_data(
        data,
        titles_from_data=True,
    )

    chart.set_categories(
        categories
    )

    chart.legend = None

    chart.width = 21
    chart.height = 12

    sheet.add_chart(
        chart,
        "E2",
    )


# =====================================================
# MAIN EXCEL REPORT GENERATOR
# =====================================================

@log_operation("hvac_excel_report")
def build_excel_report(
    project_name,
    calculation_result,
    vrf_report=None,
    ai_review=None,
):

    report = calculation_result[
        "calculation_report"
    ]

    room_data = calculation_result[
        "validated_room_data"
    ]

    if report["calculation_status"] != "calculated":

        raise ValueError(
            "A complete HVAC calculation is required."
        )

    vrf_report = vrf_report or {}

    ai_review = ai_review or {}

    workbook = Workbook()

    workbook.remove(
        workbook.active
    )

    workbook.properties.title = (
        "HVAC Engineering Report"
    )

    workbook.properties.creator = (
        "HVAC VRF/VRV Engineering AI"
    )

    # =================================================
    # WORKSHEET 1: PROJECT INFORMATION
    # =================================================

    project_rows = [

        ["Project name", project_name],

        [
            "Generated",
            datetime.now().astimezone().strftime(
                "%d %B %Y | %H:%M %Z"
            )
        ],

        [
            "Calculation status",
            report["calculation_status"]
        ],

        [
            "Calculation scope",
            report.get("calculation_scope")
        ],

        [
            "VRF selection status",
            vrf_report.get(
                "selection_status",
                "not_run",
            )
        ],

        [
            "AI review status",
            ai_review.get(
                "status",
                "not_run",
            )
        ],

        [
            "Equipment data basis",
            "fictional_demo"
        ],

        [
            "Equipment selection ready",
            False
        ],
    ]

    corrected = (
        vrf_report.get(
            "corrected_screening"
        ) or {}
    )

    conditions = corrected.get(
        "design_conditions"
    ) or {}

    for field, value in conditions.items():

        project_rows.append([
            "VRF condition: " + field,
            value,
        ])

    assessments = vrf_report.get(
        "compatibility_assessments",
        [],
    )

    if assessments:

        assessment = assessments[0].get(
            "assessment",
            {},
        )

        if "total_equivalent_piping_m" in assessment:

            project_rows.append([
                "Total equivalent piping (m)",
                assessment[
                    "total_equivalent_piping_m"
                ],
            ])

    create_worksheet(
        workbook,
        "Project",
        ["Parameter", "Value"],
        project_rows,
        [40, 95],
    )

    # =================================================
    # WORKSHEET 2: VALIDATED ROOM INPUTS
    # =================================================

    create_worksheet(
        workbook,
        "Room Inputs",
        ["Engineering Parameter", "Value"],
        list(room_data.items()),
        [52, 90],
    )

    # =================================================
    # WORKSHEET 3: COOLING LOAD SUMMARY
    # =================================================

    load_rows = [

        [
            "Sensible heat gain",
            report["sensible_heat_gain_kw"],
            "kW",
        ],

        [
            "Latent heat gain",
            report["latent_heat_gain_kw"],
            "kW",
        ],

        [
            "Total heat gain",
            report["total_heat_gain_kw"],
            "kW",
        ],

        [
            "Total heat gain",
            report["total_heat_gain_w"],
            "W",
        ],

        [
            "Refrigeration equivalent",
            report["total_heat_gain_tr"],
            "TR",
        ],

        [
            "Total heat gain",
            report["total_heat_gain_btu_hr"],
            "BTU/hr",
        ],

        [
            "Sensible heat ratio",
            report["sensible_heat_ratio"],
            "Ratio",
        ],
    ]

    summary_sheet = create_worksheet(
        workbook,
        "Load Summary",
        ["Engineering Parameter", "Value", "Unit"],
        load_rows,
        [38, 20, 15],
    )

    add_load_pie_chart(
        summary_sheet,
        report["sensible_heat_gain_kw"],
        report["latent_heat_gain_kw"],
    )

    # =================================================
    # WORKSHEET 4: HEAT-GAIN COMPONENTS
    # =================================================

    component_rows = []

    for name, component in report.get(
        "components",
        {},
    ).items():

        component_rows.append([

            name.replace("_", " ").title(),

            component.get(
                "status",
                "unknown",
            ),

            component.get(
                "heat_gain_w"
            ),

            component.get(
                "heat_gain_kw"
            ),
        ])

    component_sheet = create_worksheet(
        workbook,
        "Heat Gain Components",

        [
            "Engineering Component",
            "Status",
            "Heat Gain (W)",
            "Heat Gain (kW)",
        ],

        component_rows,

        [48, 22, 20, 20],
    )

    add_component_bar_chart(
        component_sheet
    )

    # =================================================
    # WORKSHEET 5: NOMINAL SCREENING
    # =================================================

    nominal_rows = format_capacity_table(
        vrf_report.get(
            "nominal_screening"
        )
    )

    create_worksheet(
        workbook,
        "Nominal Screening",
        CAPACITY_HEADERS,
        nominal_rows,
        [18, 18, 18, 18, 15, 85],
    )

    # =================================================
    # WORKSHEET 6: CORRECTED SCREENING
    # =================================================

    corrected_rows = format_capacity_table(
        vrf_report.get(
            "corrected_screening"
        )
    )

    create_worksheet(
        workbook,
        "Corrected Screening",
        CAPACITY_HEADERS,
        corrected_rows,
        [18, 18, 18, 18, 15, 85],
    )

    # =================================================
    # WORKSHEET 7: SYSTEM COMPATIBILITY
    # =================================================

    compatibility_rows = (
        format_compatibility_table(
            vrf_report
        )
    )

    create_worksheet(
        workbook,
        "Compatibility",
        COMPATIBILITY_HEADERS,
        compatibility_rows,
        [20, 22, 25, 25, 15, 90],
    )

    # =================================================
    # WORKSHEET 8: COMPATIBLE DEMO SYSTEMS
    # =================================================

    system_rows = []

    for system in vrf_report.get(
        "compatible_systems",
        [],
    ):

        system_rows.append([

            system["indoor_model_id"],

            system["outdoor_model_id"],

            system["corrected_indoor_total_kw"],

            system["corrected_indoor_sensible_kw"],

            system["corrected_indoor_latent_kw"],

            system["outdoor_available_capacity_kw"],

            system["connection_ratio_pct"],

            system["outdoor_capacity_margin_kw"],

            False,
        ])

    create_worksheet(
        workbook,
        "Compatible Systems",

        [
            "Indoor Model",
            "Outdoor Model",
            "Indoor Total (kW)",
            "Indoor Sensible (kW)",
            "Indoor Latent (kW)",
            "Outdoor Capacity (kW)",
            "Connection Ratio (%)",
            "Outdoor Margin (kW)",
            "Equipment Approved",
        ],

        system_rows,

        [20, 22, 23, 23, 23, 25, 24, 24, 23],
    )

    # =================================================
    # WORKSHEET 9: MULTI-AGENT AI REVIEW
    # =================================================

    review_rows = []

    for key, agent_name in [

        ("analysis", "Engineering Analyst"),

        ("review", "HVAC Reviewer"),
    ]:

        agent_report = (
            ai_review.get(key) or {}
        )

        for field, value in agent_report.items():

            if isinstance(value, list):

                for item in value:

                    review_rows.append([
                        agent_name,
                        field,
                        item,
                    ])

            else:

                review_rows.append([
                    agent_name,
                    field,
                    value,
                ])

    if not review_rows:

        review_rows.append([
            "AI Review",
            "Status",
            "Optional AI review was not performed "
            "or is unavailable.",
        ])

    create_worksheet(
        workbook,
        "AI Review",

        [
            "Agent",
            "Review Category",
            "Engineering Observation",
        ],

        review_rows,

        [26, 36, 110],
    )

    # =================================================
    # WORKSHEET 10: ENGINEERING LIMITATIONS
    # =================================================

    limitation_rows = []

    for warning in report.get(
        "warnings",
        [],
    ):

        limitation_rows.append([
            "HVAC Calculation",
            warning,
        ])

    for warning in vrf_report.get(
        "warnings",
        [],
    ):

        limitation_rows.append([
            "VRF Screening",
            warning,
        ])

    limitation_rows.extend([

        [
            "AI Review",
            "AI-generated interpretations must "
            "be independently verified."
        ],

        [
            "Engineering Design",
            "A full dynamic load calculation and "
            "manufacturer performance verification "
            "are required for actual equipment selection."
        ],

        [
            "Data Consistency",
            "This workbook is a snapshot of the "
            "calculated engineering results. "
            "Editing cells does not rerun the Python backend."
        ],

        [
            "Equipment Approval",
            "NOT GRANTED"
        ],
    ])

    create_worksheet(
        workbook,
        "Limitations",

        ["Category", "Engineering Limitation"],

        limitation_rows,

        [30, 115],
    )

    # =================================================
    # SAVE EXCEL WORKBOOK
    # =================================================

    output_directory = Path(
        tempfile.mkdtemp(
            prefix="hvac_excel_"
        )
    )

    output_path = (
        output_directory
        / "HVAC_Engineering_Report.xlsx"
    )

    workbook.active = 0

    workbook.save(
        output_path
    )

    return str(output_path)


# =====================================================
# GRADIO EXCEL EXPORT CALLBACK
# =====================================================

def generate_excel_ui(
    project_name,
    room_json,
    confirmed_json,
    existing_report,
    vrf_report,
    ai_review,
):

    if not project_name or not project_name.strip():

        return (
            "Please enter a project name.",
            None,
        )

    if (
        confirmed_json is None
        or room_json != confirmed_json
    ):

        return (
            "Excel export blocked. Confirm the "
            "current engineering inputs first.",
            None,
        )

    try:

        existing_report = as_dictionary(
            existing_report
        )

        if (
            existing_report.get("calculation_status")
            != "calculated"
        ):

            return (
                "Excel export blocked. Complete the "
                "HVAC heat-gain calculation first.",
                None,
            )

        # Verify current confirmed engineering data.

        calculation_result = evaluate_room(
            json.loads(room_json)
        )

        current_report = calculation_result[
            "calculation_report"
        ]

        if current_report != existing_report:

            return (
                "The calculation report is outdated. "
                "Calculate the HVAC heat gain again.",
                None,
            )

        vrf_report = as_dictionary(
            vrf_report
        )

        ai_review = as_dictionary(
            ai_review
        )

        # Exclude equipment reports associated
        # with a different calculation.

        if vrf_report and (
            vrf_report.get("calculation_report")
            != current_report
        ):

            vrf_report = {}

        file_path = build_excel_report(
            project_name.strip(),
            calculation_result,
            vrf_report,
            ai_review,
        )

        return (
            "Excel engineering workbook generated successfully.",
            file_path,
        )

    except (ValueError, TypeError, OSError) as error:

        return (
            f"Excel generation failed: {error}",
            None,
        )