import os
import json
import runpy

from pathlib import Path

import gradio as gr

from groq import APIError, RateLimitError

from pydantic import ValidationError

from hvac_workflow import (
    extract_room,
    evaluate_room,
)

from hvac_dashboard import render_dashboard

from vrf_gradio_interface import (
    CAPACITY_HEADERS,
    COMPATIBILITY_HEADERS,
    screen_vrf_ui,
    clear_vrf_results,
)

from hvac_review_ui import (
    run_ai_review_ui,
    clear_ai_review,
)

from hvac_ui_styles import APP_CSS

from hvac_pdf_report import generate_pdf_ui

from hvac_excel_report import generate_excel_ui

from hvac_logging import configure_logging
# =====================================================
# JSON HELPER
# =====================================================

def format_json(data):

    return json.dumps(
        data,
        indent=2,
        ensure_ascii=False,
    )


# =====================================================
# LOAD SAMPLE HVAC ROOM
# =====================================================

def load_sample_room():

    sample_file = (
        Path(__file__).resolve().parent
        / "12_test_vrf_selection_workflow.py"
    )

    sample_module = runpy.run_path(
        str(sample_file)
    )

    room_data = sample_module[
        "create_sample_room"
    ]()

    return (
        format_json(room_data),
        None,
        "Sample office data loaded. Review and confirm.",
        "",
        {},
    )


# =====================================================
# GROQ HVAC EXPERT AGENT
# =====================================================

def extract_hvac_data(question):

    if not question.strip():

        return (
            "",
            None,
            "Please enter an HVAC project description.",
            "",
            {},
        )

    try:

        # Existing Groq-powered extraction workflow

        room_data = extract_room(
            question.strip()
        )

        return (
            format_json(room_data),
            None,
            "Extraction completed. Review all values "
            "and correct missing or inaccurate inputs.",
            "",
            {},
        )

    except RateLimitError:

        return (
            "",
            None,
            "Groq rate limit reached. Wait before retrying.",
            "",
            {},
        )

    except ValidationError as error:

        return (
            "",
            None,
            f"Engineering validation failed:\n\n{error}",
            "",
            {},
        )

    except APIError as error:

        return (
            "",
            None,
            f"Groq API error: {type(error).__name__}",
            "",
            {},
        )

    except (ValueError, TypeError) as error:

        return (
            "",
            None,
            f"Extraction error: {error}",
            "",
            {},
        )


# =====================================================
# USER CONFIRMATION
# =====================================================

def confirm_room_data(room_json):

    try:

        if not room_json.strip():

            return (
                None,
                "No engineering data available.",
                "",
                {},
            )

        room_data = json.loads(
            room_json
        )

        if not isinstance(room_data, dict):

            raise ValueError(
                "Room data must be a JSON object."
            )

        # Save the exact confirmed input in session state

        return (
            room_json,
            "Room data confirmed. "
            "You can now calculate HVAC heat gain.",
            "",
            {},
        )

    except (ValueError, TypeError) as error:

        return (
            None,
            f"Input confirmation failed: {error}",
            "",
            {},
        )


# =====================================================
# RESET CONFIRMATION AFTER INPUT EDITING
# =====================================================

def reset_confirmation():

    return (
        None,
        "Input changed. Review and confirm the room data again.",
        "",
        {},
    )


# =====================================================
# HVAC ENGINEERING CALCULATION
# =====================================================

def calculate_hvac(
    room_json,
    confirmed_json,
):

    # Prevent calculation of unconfirmed engineering data

    if (
        confirmed_json is None
        or room_json != confirmed_json
    ):

        return (
            "### Confirmation required\n\n"
            "Review and confirm the current room data "
            "before calculating.",
            {},
        )

    try:

        room_data = json.loads(
            room_json
        )

        # Execute deterministic engineering calculation

        result = evaluate_room(
            room_data
        )

        report = result[
            "calculation_report"
        ]

        # -------------------------------------------------
        # Check calculation readiness
        # -------------------------------------------------

        status = report[
            "calculation_status"
        ]

        if status != "calculated":

            missing_inputs = report.get(
                "missing_inputs",
                [],
            )

            errors = report.get(
                "errors",
                {},
            )

            message = (
                "### Calculation incomplete or invalid\n\n"
                f"**Status:** {status}\n\n"
            )

            if missing_inputs:

                message += "**Missing engineering inputs:**\n\n"

                for field in missing_inputs:

                    message += f"- {field}\n"

            if errors:

                message += "\n**Engineering errors:**\n\n"

                for field, error in errors.items():

                    message += f"- {field}: {error}\n"

            message += (
                "\nCorrect the room JSON, confirm it again, "
                "and repeat the calculation."
            )

            return message, report

        # -------------------------------------------------
        # Extract engineering results
        # -------------------------------------------------

        sensible_kw = report[
            "sensible_heat_gain_kw"
        ]

        latent_kw = report[
            "latent_heat_gain_kw"
        ]

        total_kw = report[
            "total_heat_gain_kw"
        ]

        total_tr = report[
            "total_heat_gain_tr"
        ]

        shr = report[
            "sensible_heat_ratio"
        ]

        # -------------------------------------------------
        # Display engineering summary
        # -------------------------------------------------

        message = f"""
### HVAC Calculation Completed

| Engineering Parameter | Result |
|---|---:|
| Sensible heat gain | {sensible_kw:.3f} kW |
| Latent heat gain | {latent_kw:.3f} kW |
| Total heat gain | {total_kw:.3f} kW |
| Refrigeration capacity equivalent | {total_tr:.3f} TR |
| Sensible heat ratio | {shr:.4f} |

**Calculation scope:** Simplified room heat gain

**Equipment selection ready:** No

Manufacturer performance data and qualified
engineering review are required.
"""

        return message, report

    except ValidationError as error:

        return (
            f"### Engineering validation failed\n\n{error}",
            {},
        )

    except (ValueError, TypeError) as error:

        return (
            f"### Calculation error\n\n{error}",
            {},
        )


# =====================================================
# CLEAR APPLICATION
# =====================================================

def clear_application():

    return (
        "",
        "",
        None,
        "",
        "",
        {},
    )

# =====================================================
# INTEGRATED UI STATE MANAGEMENT
# =====================================================

def reset_downstream_views():

    return (
        "",          # KPI cards
        None,        # Heat-gain distribution chart
        None,        # Component chart
        *clear_vrf_results(),
        *clear_ai_review(),
    )


def load_project_ui():

    return (
        *load_sample_room(),
        *reset_downstream_views(),
    )


def extract_project_ui(question):

    return (
        *extract_hvac_data(question),
        *reset_downstream_views(),
    )


def confirm_project_ui(room_json):

    return (
        *confirm_room_data(room_json),
        *reset_downstream_views(),
    )


def invalidate_project_ui():

    return (
        *reset_confirmation(),
        *reset_downstream_views(),
    )


def change_description_ui():

    return (
        "",
        None,
        "Project description changed. Extract new parameters "
        "or enter the engineering data manually.",
        "",
        {},
        *reset_downstream_views(),
    )


def calculate_project_ui(
    room_json,
    confirmed_json,
):

    summary, report = calculate_hvac(
        room_json,
        confirmed_json,
    )

    dashboard = render_dashboard(
        report
    )

    return (
        summary,
        report,
        *dashboard,
        *clear_vrf_results(),
        *clear_ai_review(),
    )


def clear_project_ui():

    return (
        *clear_application(),
        *reset_downstream_views(),

        # Reset VRF design conditions
        None,
        None,
        None,
        None,

        # Reset project name
        "",

        # Reset PDF outputs
        "",
        None,

        # Reset Excel outputs
        "",
        None,
    )

# =====================================================
# PROFESSIONAL GRADIO USER INTERFACE
# =====================================================

with gr.Blocks(
    title="HVAC VRF/VRV Engineering AI"
) as demo:

    confirmed_data = gr.State(
        value=None
    )

    # =================================================
    # APPLICATION HEADER
    # =================================================

    gr.Markdown(
        """
# HVAC VRF/VRV Engineering AI

### Intelligent Multi-Agent Engineering Assistant

Python | Groq | Pydantic | Plotly | Gradio

**Version 1.0 — Engineering Demonstration**
        """,
        elem_id="app-header",
    )

    gr.Markdown(
        """
**Workflow:**

1. Extract and confirm engineering data.
2. Calculate room heat gains.
3. Screen fictional VRF equipment.
4. Run the optional AI engineering review.
        """,
        elem_id="workflow-guide",
    )

    clear_button = gr.Button(
        "Clear Application",
        variant="secondary",
    )

    # =================================================
    # MAIN NAVIGATION TABS
    # =================================================

    with gr.Tabs():

        # =============================================
        # TAB 1: PROJECT INPUT
        # =============================================

        with gr.Tab("01 · Project Input"):

            gr.Markdown(
                "## HVAC Project Information"
            )

            question_input = gr.Textbox(
                label="Describe Your HVAC Project",
                placeholder=(
                    "Describe room dimensions, occupancy, "
                    "building envelope, ventilation, "
                    "equipment and design conditions..."
                ),
                lines=8,
            )

            with gr.Row():

                extract_button = gr.Button(
                    "Extract HVAC Parameters",
                    variant="primary",
                )

                sample_button = gr.Button(
                    "Load Sample Office Data"
                )

            status_output = gr.Markdown(
                elem_id="project-status"
            )

            room_input = gr.Textbox(
                label="Review and Edit Engineering Data (JSON)",
                lines=28,
                interactive=True,
            )

            confirm_button = gr.Button(
                "Confirm Engineering Data",
                variant="primary",
            )

            gr.Markdown(
                """
After confirming the engineering data,
open **02 · Cooling Load** to calculate
the room heat gains.
                """
            )

        # =============================================
        # TAB 2: COOLING LOAD DASHBOARD
        # =============================================

        with gr.Tab("02 · Cooling Load"):

            gr.Markdown(
                """
## HVAC Engineering Dashboard

Deterministic Python heat-gain calculations.
                """
            )

            calculate_button = gr.Button(
                "Calculate HVAC Heat Gain",
                variant="primary",
            )

            kpi_output = gr.HTML()

            with gr.Row():

                with gr.Column(scale=1):

                    heat_gain_plot = gr.Plot(
                        label="Heat-Gain Distribution"
                    )

                with gr.Column(scale=1):

                    component_plot = gr.Plot(
                        label="Sensible Heat-Gain Components"
                    )

            summary_output = gr.Markdown()

            with gr.Accordion(
                "Detailed Engineering Calculation Report",
                open=False,
            ):

                report_output = gr.JSON(
                    label="Calculation Report"
                )

        # =============================================
        # TAB 3: VRF EQUIPMENT SCREENING
        # =============================================

        with gr.Tab("03 · VRF Selection"):

            gr.Markdown(
                """
## Indoor and Outdoor Equipment Screening

The indoor and outdoor dry-bulb temperatures
are obtained from the confirmed room data.

This section uses fictional training equipment.
                """
            )

            with gr.Row():

                indoor_wb_input = gr.Number(
                    label="Indoor Wet-Bulb Temperature (°C)",
                    value=None,
                )

                branch_length_input = gr.Number(
                    label="Equivalent Branch Piping Length (m)",
                    value=None,
                )

            with gr.Row():

                elevation_input = gr.Number(
                    label="Outdoor Unit Relative Elevation (m)",
                    info=(
                        "Positive: outdoor above indoor. "
                        "Negative: outdoor below indoor."
                    ),
                    value=None,
                )

                total_piping_input = gr.Number(
                    label="Total Equivalent Piping Length (m)",
                    value=None,
                )

            gr.Markdown(
                """
**Supported fictional performance point**

Indoor DB: 24°C | Indoor WB: 17°C |
Outdoor DB: 40°C | Branch piping: 30 m |
Outdoor elevation: +5 m.
                """
            )

            screen_vrf_button = gr.Button(
                "Run VRF Equipment Screening",
                variant="primary",
            )

            vrf_summary_output = gr.Markdown()

            with gr.Tabs():

                with gr.Tab("Nominal Capacity"):

                    nominal_table_output = gr.Dataframe(
                        headers=CAPACITY_HEADERS,

                        datatype=[
                            "str",
                            "number",
                            "number",
                            "number",
                            "str",
                            "str",
                        ],

                        interactive=False,
                    )

                with gr.Tab("Corrected Capacity"):

                    corrected_table_output = gr.Dataframe(
                        headers=CAPACITY_HEADERS,

                        datatype=[
                            "str",
                            "number",
                            "number",
                            "number",
                            "str",
                            "str",
                        ],

                        interactive=False,
                    )

                with gr.Tab("System Compatibility"):

                    compatibility_table_output = gr.Dataframe(
                        headers=COMPATIBILITY_HEADERS,

                        datatype=[
                            "str",
                            "str",
                            "number",
                            "number",
                            "str",
                            "str",
                        ],

                        interactive=False,
                    )

            with gr.Accordion(
                "Detailed VRF Equipment Report",
                open=False,
            ):

                vrf_report_output = gr.JSON(
                    label="VRF Screening Report"
                )

        # =============================================
        # TAB 4: AI ENGINEERING REVIEW
        # =============================================

        with gr.Tab("04 · AI Review"):

            gr.Markdown(
                """
## Multi-Agent Engineering Review

The Engineering Analyst and HVAC Reviewer
interpret the room heat-gain calculation.

This optional operation uses the Groq API.
                """
            )

            review_button = gr.Button(
                "Run AI Engineering Review",
                variant="primary",
            )

            review_status_output = gr.Textbox(
                label="AI Review Status",
                interactive=False,
            )

            with gr.Tabs():

                with gr.Tab("Engineering Analyst"):

                    gr.Markdown(
                        "### Engineering Analyst Agent"
                    )

                    analyst_output = gr.JSON(
                        label="Engineering Analyst Report"
                    )

                with gr.Tab("HVAC Reviewer"):

                    gr.Markdown(
                        "### HVAC Reviewer Agent"
                    )

                    reviewer_output = gr.JSON(
                        label="HVAC Reviewer Report"
                    )

                with gr.Tab("Engineering Notes"):

                    notes_output = gr.Textbox(
                        label="Engineering Notes and Limitations",
                        lines=12,
                        interactive=False,
                    )

            with gr.Accordion(
                "Detailed Multi-Agent AI Report",
                open=False,
            ):

                ai_review_output = gr.JSON(
                    label="Complete AI Engineering Review"
                )

                # =============================================
        # TAB 5: ENGINEERING REPORTS
        # =============================================

        with gr.Tab("05 · Engineering Reports"):

            gr.Markdown(
                """
            ## Downloadable Engineering Reports

            Generate a professional PDF report using the
            confirmed project data and completed calculations.

            The exported report includes available VRF screening
            and AI review results.

            No additional Groq API calls are required.
                """
            )

            project_name_input = gr.Textbox(
                label="Project Name",
                placeholder="Example: Office Cooling Load Study",
                lines=1,
            )

            pdf_button = gr.Button(
                "Generate PDF Engineering Report",
                variant="primary",
            )

            pdf_status_output = gr.Textbox(
                label="PDF Generation Status",
                interactive=False,
            )

            pdf_file_output = gr.File(
                label="Download Engineering PDF",
                interactive=False,
            )

            gr.Markdown("---")

            excel_button = gr.Button(
                "Generate Excel Engineering Workbook",
                variant="primary",
            )

            excel_status_output = gr.Textbox(
                label="Excel Generation Status",
                interactive=False,
            )

            excel_file_output = gr.File(
                label="Download Engineering Excel Workbook",
                interactive=False,
            )

            gr.Markdown(
                """
                **Note:** The downloaded document is a dated snapshot.
                Generate a new report after modifying any engineering
                inputs, equipment conditions or AI review results.

                Equipment selection and installation are not approved.
                """
            )

    # =================================================
    # ENGINEERING DISCLAIMER
    # =================================================

    gr.Markdown(
        """
### Engineering Disclaimer

- This application uses simplified heat-gain calculations.
- AI-generated engineering inputs must be independently verified.
- Python engineering calculations are authoritative.
- VRF equipment catalogue data are fictional.
- Actual equipment selection and installation require
  manufacturer verification and qualified engineering review.
        """,
        elem_id="engineering-disclaimer",
    )

    # =================================================
    # GROUP OUTPUT COMPONENTS
    # =================================================

    vrf_outputs = [
        vrf_summary_output,
        nominal_table_output,
        corrected_table_output,
        compatibility_table_output,
        vrf_report_output,
    ]

    ai_review_outputs = [
        review_status_output,
        analyst_output,
        reviewer_output,
        notes_output,
        ai_review_output,
    ]

    downstream_outputs = [
        kpi_output,
        heat_gain_plot,
        component_plot,
        *vrf_outputs,
        *ai_review_outputs,
    ]

    project_outputs = [
        room_input,
        confirmed_data,
        status_output,
        summary_output,
        report_output,
        *downstream_outputs,
    ]

    confirmation_outputs = [
        confirmed_data,
        status_output,
        summary_output,
        report_output,
        *downstream_outputs,
    ]

    # =================================================
    # PROJECT INPUT EVENTS
    # =================================================

    extract_button.click(
        fn=extract_project_ui,
        inputs=question_input,
        outputs=project_outputs,
        concurrency_id="engineering",
        concurrency_limit=1,
    )

    sample_button.click(
        fn=load_project_ui,
        inputs=None,
        outputs=project_outputs,
        concurrency_id="engineering",
        concurrency_limit=1,
    )

    confirm_button.click(
        fn=confirm_project_ui,
        inputs=room_input,
        outputs=confirmation_outputs,
        concurrency_id="engineering",
        concurrency_limit=1,
    )

    room_input.input(
        fn=invalidate_project_ui,
        inputs=None,
        outputs=confirmation_outputs,
        concurrency_id="engineering",
        concurrency_limit=1,
    )

    question_input.input(
        fn=change_description_ui,
        inputs=None,
        outputs=project_outputs,
        concurrency_id="engineering",
        concurrency_limit=1,
    )

    # =================================================
    # HVAC CALCULATION EVENT
    # =================================================

    calculate_button.click(
        fn=calculate_project_ui,

        inputs=[
            room_input,
            confirmed_data,
        ],

        outputs=[
            summary_output,
            report_output,
            *downstream_outputs,
        ],

        concurrency_id="engineering",
        concurrency_limit=1,
    )

    # =================================================
    # VRF EQUIPMENT SCREENING EVENT
    # =================================================

    screen_vrf_button.click(
        fn=screen_vrf_ui,

        inputs=[
            room_input,
            confirmed_data,
            report_output,
            indoor_wb_input,
            branch_length_input,
            elevation_input,
            total_piping_input,
        ],

        outputs=vrf_outputs,

        concurrency_id="engineering",
        concurrency_limit=1,
    )

    # Clear old VRF results when operating conditions change.

    for component in [
        indoor_wb_input,
        branch_length_input,
        elevation_input,
        total_piping_input,
    ]:

        component.input(
            fn=clear_vrf_results,
            inputs=None,
            outputs=vrf_outputs,
            concurrency_id="engineering",
            concurrency_limit=1,
        )

    # =================================================
    # AI ENGINEERING REVIEW EVENT
    # =================================================

    review_button.click(
        fn=run_ai_review_ui,

        inputs=[
            room_input,
            confirmed_data,
            report_output,
        ],

        outputs=ai_review_outputs,

        concurrency_id="engineering",
        concurrency_limit=1,
    )


    # =================================================
    # PDF ENGINEERING REPORT EVENT
    # =================================================

    pdf_button.click(
        fn=generate_pdf_ui,

        inputs=[
            project_name_input,
            room_input,
            confirmed_data,
            report_output,
            vrf_report_output,
            ai_review_output,
        ],

        outputs=[
            pdf_status_output,
            pdf_file_output,
        ],

        concurrency_id="engineering",
        concurrency_limit=1,
    )

        # =================================================
    # EXCEL ENGINEERING REPORT EVENT
    # =================================================

    excel_button.click(
        fn=generate_excel_ui,

        inputs=[
            project_name_input,
            room_input,
            confirmed_data,
            report_output,
            vrf_report_output,
            ai_review_output,
        ],

        outputs=[
            excel_status_output,
            excel_file_output,
        ],

        concurrency_id="engineering",
        concurrency_limit=1,
    )

    # =================================================
    # CLEAR APPLICATION EVENT
    # =================================================

    clear_button.click(
        fn=clear_project_ui,

        inputs=None,

        outputs=[
            question_input,
            *project_outputs,

            indoor_wb_input,
            branch_length_input,
            elevation_input,
            total_piping_input,

            project_name_input,

            pdf_status_output,
            pdf_file_output,

            excel_status_output,
            excel_file_output,
        ],

        concurrency_id="engineering",
        concurrency_limit=1,
    )


# =====================================================
# APPLICATION ENTRY POINT
# =====================================================

if __name__ == "__main__":

    logger = configure_logging()

    logger.info(
        "HVAC VRF/VRV Engineering AI application starting."
    )

    # Detect cloud environment

    is_cloud = os.getenv("RENDER", "").lower() == "true"

    server_host = "0.0.0.0" if is_cloud else "127.0.0.1"

    server_port = (
        int(os.getenv("PORT", "10000"))
        if is_cloud
        else 7860
    )

    # Cloud authentication

    auth_config = None

    if is_cloud:

        username = os.getenv("HVAC_APP_USERNAME")
        password = os.getenv("HVAC_APP_PASSWORD")

        if not username or not password:
            raise RuntimeError(
                "Cloud authentication configuration is missing."
            )

        if not os.getenv("GROQ_API_KEY"):
            raise RuntimeError(
                "Groq API configuration is missing."
            )

        auth_config = (username, password)

    # Protect sensitive files

    base_dir = Path(__file__).resolve().parent

    blocked_paths = [
        str(base_dir / ".env"),
        str(base_dir / ".git"),
        str(base_dir / "logs"),
        str(base_dir / "memory_store.json"),
    ]

    logger.info(
        "Application environment: %s",
        "cloud" if is_cloud else "local",
    )

    logger.info(
        "Server configuration: %s:%s",
        server_host,
        server_port,
    )

    demo.queue(
        max_size=8,
        default_concurrency_limit=1,
    )

    demo.launch(
        server_name=server_host,
        server_port=server_port,
        share=False,
        inbrowser=not is_cloud,
        auth=auth_config,
        blocked_paths=blocked_paths,
        show_error=False,
        theme=gr.themes.Soft(),
        css=APP_CSS,
    )
