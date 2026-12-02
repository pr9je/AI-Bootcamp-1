import json
import tempfile

from datetime import datetime
from pathlib import Path
from xml.sax.saxutils import escape

from reportlab.lib import colors
from reportlab.lib.pagesizes import A4

from reportlab.lib.styles import (
    getSampleStyleSheet,
    ParagraphStyle,
)

from reportlab.platypus import (
    SimpleDocTemplate,
    Paragraph,
    Spacer,
    LongTable,
    TableStyle,
    PageBreak,
)

from reportlab.graphics.shapes import (
    Drawing,
    Rect,
    String,
    Line,
)

from hvac_workflow import evaluate_room

from vrf_gradio_interface import (
    CAPACITY_HEADERS,
    COMPATIBILITY_HEADERS,
    format_capacity_table,
    format_compatibility_table,
)

from hvac_logging import log_operation

# =====================================================
# REPORT COLOURS
# =====================================================

NAVY = colors.HexColor("#0F172A")

BLUE = colors.HexColor("#0284C7")

LIGHT_BLUE = colors.HexColor("#E0F2FE")

AMBER = colors.HexColor("#D97706")

GREY = colors.HexColor("#64748B")

LIGHT_GREY = colors.HexColor("#F1F5F9")


# =====================================================
# PDF STYLES
# =====================================================

def create_styles():

    styles = getSampleStyleSheet()

    styles.add(
        ParagraphStyle(
            name="EngineeringTitle",
            fontName="Helvetica-Bold",
            fontSize=22,
            leading=27,
            textColor=NAVY,
            spaceAfter=14,
        )
    )

    styles.add(
        ParagraphStyle(
            name="EngineeringHeading",
            fontName="Helvetica-Bold",
            fontSize=15,
            leading=19,
            textColor=BLUE,
            spaceBefore=14,
            spaceAfter=8,
        )
    )

    styles.add(
        ParagraphStyle(
            name="EngineeringBody",
            fontName="Helvetica",
            fontSize=10,
            leading=14,
            spaceAfter=6,
        )
    )

    styles.add(
        ParagraphStyle(
            name="EngineeringCell",
            fontName="Helvetica",
            fontSize=8,
            leading=11,
            splitLongWords=True,
        )
    )

    styles.add(
        ParagraphStyle(
            name="EngineeringHeaderCell",
            fontName="Helvetica-Bold",
            fontSize=8,
            leading=11,
            textColor=colors.white,
        )
    )

    return styles


# =====================================================
# SAFE TEXT FORMATTER
# =====================================================

def format_value(value):

    if value is None:

        return "Not supplied / Not applicable"

    if isinstance(value, bool):

        return "Yes" if value else "No"

    if isinstance(value, (dict, list)):

        value = json.dumps(
            value,
            ensure_ascii=False,
        )

    value = str(value)

    # Basic compatibility with Helvetica PDF fonts.

    value = (
        value.replace("²", "^2")
        .replace("³", "^3")
        .replace("×", "x")
        .replace("−", "-")
        .replace("‑", "-")
        .replace("Δ", "Delta ")
    )

    value = value.encode(
        "cp1252",
        errors="replace",
    ).decode("cp1252")

    # Avoid oversized individual table cells.

    if len(value) > 1600:

        value = (
            value[:1600]
            + "... [additional text omitted]"
        )

    return value


def make_paragraph(value, style):

    return Paragraph(
        escape(
            format_value(value)
        ).replace("\n", "<br/>"),
        style,
    )


# =====================================================
# CREATE PDF TABLE
# =====================================================

def make_table(headers, rows, widths, styles):

    data = [
        [
            make_paragraph(
                header,
                styles["EngineeringHeaderCell"],
            )
            for header in headers
        ]
    ]

    for row in rows:

        data.append([
            make_paragraph(
                value,
                styles["EngineeringCell"],
            )
            for value in row
        ])

    table = LongTable(
        data,
        colWidths=widths,
        repeatRows=1,
        hAlign="LEFT",
    )

    table.setStyle(
        TableStyle([
            ("BACKGROUND", (0, 0), (-1, 0), NAVY),

            ("ROWBACKGROUNDS",
             (0, 1), (-1, -1),
             [colors.white, LIGHT_GREY]),

            ("GRID", (0, 0), (-1, -1),
             0.35, colors.HexColor("#CBD5E1")),

            ("VALIGN", (0, 0), (-1, -1), "TOP"),

            ("TOPPADDING", (0, 0), (-1, -1), 6),

            ("BOTTOMPADDING", (0, 0), (-1, -1), 6),
        ])
    )

    return table


# =====================================================
# PAGE HEADER AND FOOTER
# =====================================================

def draw_page_footer(canvas, doc):

    width, height = A4

    canvas.saveState()

    canvas.setStrokeColor(
        colors.HexColor("#CBD5E1")
    )

    canvas.line(
        42,
        43,
        width - 42,
        43,
    )

    canvas.setFont(
        "Helvetica",
        8,
    )

    canvas.setFillColor(GREY)

    canvas.drawString(
        42,
        29,
        "HVAC Engineering AI | Training demonstration",
    )

    canvas.drawRightString(
        width - 42,
        29,
        f"Page {doc.page}",
    )

    canvas.restoreState()


# =====================================================
# HEAT-GAIN COMPONENT CHART
# =====================================================

def create_component_chart(report):

    labels = {
        "wall_conduction": "Wall conduction",
        "window_conduction": "Window conduction",
        "solar_heat_gain": "Solar heat gain",
        "internal_sensible_heat_gain": "Internal sensible",
        "roof_conduction": "Roof conduction",
        "ventilation_sensible_heat_gain": "Ventilation sensible",
        "infiltration_sensible_heat_gain": "Infiltration sensible",
        "total_latent_heat_gain": "Total latent heat",
    }

    data = []

    for key, label in labels.items():

        component = report.get(
            "components",
            {},
        ).get(key, {})

        value = component.get("heat_gain_w")

        if isinstance(value, (int, float)):

            data.append(
                (label, value)
            )

    if not data:

        return None

    data.sort(
        key=lambda item: item[1],
        reverse=True,
    )

    height = len(data) * 24 + 24

    drawing = Drawing(
        500,
        height,
    )

    minimum = min(
        0,
        min(value for _, value in data),
    )

    maximum = max(
        0,
        max(value for _, value in data),
    )

    span = maximum - minimum or 1

    plot_start = 150

    plot_width = 250

    zero_x = (
        plot_start
        + (0 - minimum) / span * plot_width
    )

    drawing.add(
        Line(
            zero_x,
            8,
            zero_x,
            height - 5,
            strokeColor=GREY,
            strokeWidth=0.5,
        )
    )

    for index, (label, value) in enumerate(data):

        y = height - 24 - index * 24

        value_x = (
            plot_start
            + (value - minimum) / span * plot_width
        )

        drawing.add(
            String(
                0,
                y + 3,
                label,
                fontName="Helvetica",
                fontSize=9,
                fillColor=NAVY,
            )
        )

        if value != 0:

            drawing.add(
                Rect(
                    min(zero_x, value_x),
                    y,
                    abs(value_x - zero_x),
                    15,
                    fillColor=(
                        AMBER
                        if label == "Total latent heat"
                        else BLUE
                    ),
                    strokeColor=None,
                )
            )

        drawing.add(
            String(
                408,
                y + 3,
                f"{value:.2f} W",
                fontSize=8,
                fillColor=NAVY,
            )
        )

    return drawing


# =====================================================
# MAIN PDF GENERATOR
# =====================================================
@log_operation("hvac_pdf_report")
def build_pdf_report(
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

    # Create a unique temporary output directory.

    output_directory = Path(
        tempfile.mkdtemp(
            prefix="hvac_pdf_"
        )
    )

    output_path = (
        output_directory
        / "HVAC_Engineering_Report.pdf"
    )

    styles = create_styles()

    document = SimpleDocTemplate(
        str(output_path),

        pagesize=A4,

        rightMargin=42,
        leftMargin=42,

        topMargin=42,
        bottomMargin=60,

        title="HVAC Engineering Report",
        author="HVAC VRF/VRV Engineering AI",
    )

    story = []

    def heading(text):

        story.append(
            make_paragraph(
                text,
                styles["EngineeringHeading"],
            )
        )

    def body(text):

        story.append(
            make_paragraph(
                text,
                styles["EngineeringBody"],
            )
        )

    def key_value_table(data):

        story.append(
            make_table(
                ["Parameter", "Value"],
                list(data.items()),
                [190, 315],
                styles,
            )
        )

        story.append(
            Spacer(1, 10)
        )

    # =================================================
    # REPORT COVER AND SUMMARY
    # =================================================

    story.append(
        make_paragraph(
            "HVAC VRF/VRV Engineering Report",
            styles["EngineeringTitle"],
        )
    )

    body(
        "Multi-Agent Engineering Assistant"
    )

    body(
        "Project: " + project_name
    )

    body(
        "Generated: "
        + datetime.now().astimezone().strftime(
            "%d %B %Y | %H:%M %Z"
        )
    )

    body(
        "Report classification: Educational and "
        "fictional engineering demonstration."
    )

    heading("1. Executive Engineering Summary")

    key_value_table({

        "Calculation status":
            report["calculation_status"],

        "Sensible heat gain":
            f"{report['sensible_heat_gain_kw']:.6f} kW",

        "Latent heat gain":
            f"{report['latent_heat_gain_kw']:.6f} kW",

        "Total heat gain":
            f"{report['total_heat_gain_kw']:.6f} kW",

        "Refrigeration equivalent":
            f"{report['total_heat_gain_tr']:.6f} TR",

        "Sensible heat ratio":
            report["sensible_heat_ratio"],

        "Equipment selection ready":
            False,
    })

    # =================================================
    # CONFIRMED ROOM INPUTS
    # =================================================

    heading("2. Validated Engineering Inputs")

    key_value_table(
        room_data
    )

    # =================================================
    # COMPONENT CALCULATIONS
    # =================================================

    heading("3. Heat-Gain Component Breakdown")

    component_rows = []

    for name, component in report.get(
        "components",
        {},
    ).items():

        value = component.get(
            "heat_gain_w"
        )

        formatted_value = (
            f"{value:.3f}"
            if isinstance(value, (int, float))
            else "Not calculated"
        )

        component_rows.append([

            name.replace("_", " ").title(),

            component.get(
                "status",
                "unknown",
            ),

            formatted_value,
        ])

    story.append(
        make_table(
            [
                "Engineering Component",
                "Status",
                "Heat Gain (W)",
            ],
            component_rows,
            [255, 125, 125],
            styles,
        )
    )

    story.append(
        Spacer(1, 16)
    )

    chart = create_component_chart(
        report
    )

    if chart is not None:

        story.append(chart)

    body(
        "The total latent heat is shown separately "
        "from individual sensible heat-gain components "
        "to avoid double-counting."
    )

    # =================================================
    # VRF EQUIPMENT SCREENING
    # =================================================

    story.append(
        PageBreak()
    )

    heading("4. VRF Equipment Screening")

    if vrf_report:

        body(
            "Selection status: "
            + str(
                vrf_report.get(
                    "selection_status",
                    "unknown",
                )
            )
        )

        body(
            "All equipment models, correction factors "
            "and compatibility limits are fictional."
        )

        for section, title in [

            (
                "nominal_screening",
                "Nominal Capacity Screening",
            ),

            (
                "corrected_screening",
                "Corrected Capacity Screening",
            ),
        ]:

            heading(title)

            screening = (
                vrf_report.get(section)
                or {}
            )

            rows = format_capacity_table(
                screening
            )

            if rows:

                story.append(
                    make_table(
                        CAPACITY_HEADERS,
                        rows,
                        [65, 58, 58, 58, 48, 218],
                        styles,
                    )
                )

            else:

                body(
                    "Screening results unavailable."
                )

        heading(
            "Indoor/Outdoor Compatibility"
        )

        compatibility_rows = (
            format_compatibility_table(
                vrf_report
            )
        )

        if compatibility_rows:

            story.append(
                make_table(
                    COMPATIBILITY_HEADERS,
                    compatibility_rows,
                    [65, 80, 70, 70, 45, 175],
                    styles,
                )
            )

        else:

            body(
                "No compatibility assessments available."
            )

        heading(
            "Compatible Fictional Systems"
        )

        systems = vrf_report.get(
            "compatible_systems",
            [],
        )

        if systems:

            for system in systems:

                key_value_table(system)

        else:

            body(
                "No compatible fictional systems found."
            )

        heading(
            "VRF Screening Limitations"
        )

        for warning in vrf_report.get(
            "warnings",
            [],
        ):

            body("- " + warning)

    else:

        body(
            "VRF equipment screening was not completed "
            "or is unavailable for this report."
        )

    # =================================================
    # AI ENGINEERING REVIEW
    # =================================================

    heading(
        "5. Multi-Agent Engineering Review"
    )

    if ai_review:

        body(
            "AI review status: "
            + str(
                ai_review.get(
                    "status",
                    "unknown",
                )
            )
        )

        for key, title in [

            ("analysis", "Engineering Analyst"),

            ("review", "HVAC Reviewer"),
        ]:

            heading(title)

            agent_report = (
                ai_review.get(key)
                or {}
            )

            if not agent_report:

                body(
                    "Agent response unavailable."
                )

                continue

            for field, value in agent_report.items():

                body(
                    field.replace(
                        "_", " "
                    ).title()
                )

                if isinstance(value, list):

                    for item in value:

                        body(
                            "- " + format_value(item)
                        )

                else:

                    body(value)

    else:

        body(
            "Optional AI engineering review "
            "was not performed."
        )

    # =================================================
    # ENGINEERING LIMITATIONS
    # =================================================

    heading("6. Engineering Limitations")

    for warning in report.get(
        "warnings",
        [],
    ):

        body("- " + warning)

    body(
        "- This is a simplified steady-state heat-gain "
        "calculation, not a complete dynamic load study."
    )

    body(
        "- AI-generated interpretations must be "
        "independently verified."
    )

    body(
        "- Fictional equipment screening does not "
        "constitute actual equipment selection."
    )

    body(
        "- Manufacturer performance verification and "
        "qualified engineering review are mandatory."
    )

    body(
        "FINAL EQUIPMENT APPROVAL: NOT GRANTED."
    )

    # =================================================
    # GENERATE PDF
    # =================================================

    document.build(
        story,
        onFirstPage=draw_page_footer,
        onLaterPages=draw_page_footer,
    )

    return str(output_path)


# =====================================================
# GRADIO JSON CONVERSION
# =====================================================

def as_dictionary(value):

    if isinstance(value, str):

        value = json.loads(value)

    return value if isinstance(value, dict) else {}


# =====================================================
# GRADIO PDF EXPORT CALLBACK
# =====================================================

def generate_pdf_ui(
    project_name,
    room_json,
    confirmed_json,
    existing_report,
    vrf_report,
    ai_review,
):

    if not project_name.strip():

        return (
            "Please enter a project name.",
            None,
        )

    if (
        confirmed_json is None
        or room_json != confirmed_json
    ):

        return (
            "PDF export blocked. Confirm the current "
            "engineering inputs first.",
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
                "PDF export blocked. Complete the "
                "HVAC calculation first.",
                None,
            )

        # Recalculate to verify that the report
        # matches the current confirmed room data.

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

        # Exclude unrelated VRF reports.

        if vrf_report and (
            vrf_report.get("calculation_report")
            != current_report
        ):

            vrf_report = {}

        file_path = build_pdf_report(
            project_name.strip(),
            calculation_result,
            vrf_report,
            ai_review,
        )

        return (
            "PDF engineering report generated successfully.",
            file_path,
        )

    except (ValueError, TypeError, OSError) as error:

        return (
            f"PDF generation failed: {error}",
            None,
        )