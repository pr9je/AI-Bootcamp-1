
import json

from groq import APIError

from pydantic import BaseModel, ConfigDict

from hvac_expert_agent import (
    create_groq_client,
    MODEL,
)

from hvac_logging import log_operation
from hvac_api import create_groq_client as create_configured_groq_client
from hvac_monitoring import monitored_completion

# -------------------------------------------------
# ENGINEERING ANALYST OUTPUT SCHEMA
# -------------------------------------------------

class EngineeringAnalysis(BaseModel):

    model_config = ConfigDict(
        extra="forbid",
        strict=True,
    )

    summary: str

    major_heat_gain_sources: list[str]

    engineering_observations: list[str]

    limitations: list[str]


# -------------------------------------------------
# HVAC REVIEWER OUTPUT SCHEMA
# -------------------------------------------------

class EngineeringReview(BaseModel):

    model_config = ConfigDict(
        extra="forbid",
        strict=True,
    )

    review_summary: str

    engineering_concerns: list[str]

    recommended_next_steps: list[str]

    safety_note: str


# -------------------------------------------------
# SHARED GROQ AGENT FUNCTION
# -------------------------------------------------

def ask_structured_agent(
    client,
    agent_name,
    instructions,
    context,
    output_schema,
):

    schema = json.dumps(
        output_schema.model_json_schema(),
        separators=(",", ":"),
    )

    
    additional_rules = """
        Engineering consistency requirements:

        1. When roof_conduction_status is not_applicable,
        respect that conditional calculation result.

        2. Do not request roof U-value or roof area when
        external roof conduction is not applicable.

        3. You may recommend verifying actual roof exposure,
        but do not assume missing roof heat gain.

        4. Ventilation airflow is a supplied engineering
        input. Do not claim it was determined by the
        floor location.

        5. Distinguish user-supplied engineering values
        from model assumptions.

        6. Consider all calculated heat-gain components,
        including solar heat gain.

        7. Never interpret calculation completeness as
        professional engineering approval.
        """

    system_prompt = (
        instructions
        + "\n"
        + additional_rules
        + "\nReturn exactly one JSON object "
        "matching this schema:\n"
        + schema
    )


    completion = monitored_completion(client,agent_name=agent_name,

        model=MODEL,

        messages=[
            {
                "role": "system",
                "content": system_prompt,
            },
            {
                "role": "user",
                "content": json.dumps(
                    context,
                    separators=(",", ":"),
                    ensure_ascii=False,
                ),
            },
        ],

        response_format={
            "type": "json_object"
        },

        temperature=0.1,

        reasoning_effort="low",

        max_completion_tokens=1500,
    )

    choice = completion.choices[0]

    print(f"\nAgent: {agent_name}")

    print(
        "Finish reason:",
        choice.finish_reason,
    )

    if choice.finish_reason != "stop":

        raise ValueError(
            f"{agent_name} returned an "
            "incomplete response."
        )

    content = choice.message.content

    if not content:

        raise ValueError(
            f"{agent_name} returned an empty response."
        )

    validated_output = (
        output_schema.model_validate_json(
            content
        )
    )

    return validated_output.model_dump()


# -------------------------------------------------
# PREPARE COMPACT ENGINEERING CONTEXT
# -------------------------------------------------

def build_engineering_context(result):

    report = result["calculation_report"]

    room = result["validated_room_data"]

    component_heat_gains = {

        name: component["heat_gain_w"]

        for name, component
        in report["components"].items()
    }

    latent_component = report["components"][
        "total_latent_heat_gain"
    ]

    return {

        "floor_location":
            room["floor_location"],

        "roof_conduction_status":
             report["components"]["roof_conduction"]["status"],

        "roof_conduction_explanation":
            report["components"]["roof_conduction"].get(
                "explanation"
            ),

        "ventilation_rate_m3_s":
            room["ventilation_rate_m3_s"],

        "infiltration_rate_m3_s":
            room["infiltration_rate_m3_s"],

        "ventilation_supply_air_temp_c":
            room["ventilation_supply_air_temp_c"],

        "ventilation_supply_humidity_ratio":
            room["ventilation_supply_humidity_ratio"],

        "floor_area_m2":
            room["floor_area_m2"],

        "calculation_status":
            report["calculation_status"],

        "calculation_scope":
            report["calculation_scope"],

        "equipment_selection_ready":
            report["equipment_selection_ready"],

        "sensible_heat_gain_kw":
            report["sensible_heat_gain_kw"],

        "latent_heat_gain_kw":
            report["latent_heat_gain_kw"],

        "total_heat_gain_kw":
            report["total_heat_gain_kw"],

        "sensible_heat_ratio":
            report["sensible_heat_ratio"],

        "component_heat_gains_w":
            component_heat_gains,

        "latent_heat_breakdown_w": {

            "ventilation":
                latent_component.get(
                    "ventilation_latent_heat_w"
                ),

            "infiltration":
                latent_component.get(
                    "infiltration_latent_heat_w"
                ),

            "occupants":
                latent_component.get(
                    "occupant_latent_heat_w"
                ),

            "other":
                latent_component.get(
                    "other_latent_heat_w"
                ),
        },

        "missing_inputs":
            report["missing_inputs"],

        "warnings":
            report["warnings"],
    }


# -------------------------------------------------
# AGENT 2: ENGINEERING ANALYST
# -------------------------------------------------

def run_engineering_analyst(client, context):

    instructions = """
You are an HVAC Engineering Analyst specializing
in VRF and VRV systems.

Interpret the supplied deterministic Python
engineering calculation report.

Rules:

1. Treat the Python report as authoritative.
2. Do not modify or recalculate engineering values.
3. Identify the major sensible and latent sources.
4. Explain the impact of ventilation and infiltration.
5. Interpret the sensible heat ratio qualitatively.
6. Respect the supplied floor location.
7. Do not double-count total latent heat and its
   individual breakdown.
8. Explain the limitations of the simplified model.
9. Do not invent missing engineering data.
10. Do not recommend or approve specific equipment.
11. Avoid repeating numerical results in prose.
12. Keep explanations concise and beginner-friendly.
13. Return JSON matching the output schema.
"""

    return ask_structured_agent(

        client=client,

        agent_name="Engineering Analyst",

        instructions=instructions,

        context=context,

        output_schema=EngineeringAnalysis,
    )


# -------------------------------------------------
# AGENT 3: HVAC REVIEWER
# -------------------------------------------------

def run_hvac_reviewer(
    client,
    context,
    analysis,
):

    instructions = """
You are an HVAC engineering reviewer.

Review the supplied Python calculation report
and the Engineering Analyst's interpretation.

Rules:

1. Treat the Python calculation report as authoritative.
2. Check the analyst's interpretation for consistency.
3. Do not modify calculated engineering values.
4. Identify simplified-model limitations.
5. Respect conditional roof requirements.
6. Consider sensible and latent cooling requirements.
7. Explain why manufacturer performance data
   is required before equipment selection.
8. Identify further engineering verification needs.
9. Do not recommend specific equipment models.
10. Do not claim professional approval or certification.
11. Do not override equipment_selection_ready.
12. Avoid repeating numerical results in prose.
13. Return concise JSON matching the output schema.
"""

    reviewer_context = {

        "engineering_data": context,

        "analyst_interpretation": analysis,
    }

    return ask_structured_agent(

        client=client,

        agent_name="HVAC Reviewer",

        instructions=instructions,

        context=reviewer_context,

        output_schema=EngineeringReview,
    )


# -------------------------------------------------
# MULTI-AGENT REVIEW WORKFLOW
# -------------------------------------------------

def run_review_agents(result, client=None):

    report = result["calculation_report"]

    # Do not request AI review of incomplete calculations

    if report["calculation_status"] != "calculated":

        return {
            "status": "not_run",
            "reason": (
                "A complete engineering calculation "
                "is required before AI review."
            ),
            "analysis": None,
            "review": None,
        }

    analysis = None
    review = None

    owns_client = client is None


    try:

        if client is None:

            client = create_groq_client()

        context = build_engineering_context(
            result
        )

        # Execute Engineering Analyst

        analysis = run_engineering_analyst(
            client,
            context,
        )

        # Execute HVAC Reviewer

        review = run_hvac_reviewer(
            client,
            context,
            analysis,
        )

        return {
            "status": "completed",
            "analysis": analysis,
            "review": review,
        }

    except (APIError, ValueError) as error:

        return {

            "status": (
                "partial"
                if analysis is not None
                else "unavailable"
            ),

            "analysis": analysis,

            "review": review,

            "error_type": type(error).__name__,

            "message": (
                "AI review could not be completed. "
                "The original Python calculation "
                "report remains unchanged."
            ),
        }

    finally:

        if owns_client and client is not None:

            client.close()