
from hvac_room_schema import (
    calculate_validated_room,
)


# -------------------------------------------------
# USER-FRIENDLY ENGINEERING FIELD DESCRIPTIONS
# -------------------------------------------------

FIELD_PROMPTS = {

    # Room location

    "floor_location":
        "Room floor location (top/intermediate/ground)",

    # Building envelope

    "external_wall_area_m2":
        "Net exposed opaque external wall area (m²)",

    "window_area_m2":
        "External window area (m²)",

    "wall_u_value_w_m2k":
        "Wall U-value (W/m²·K)",

    "window_u_value_w_m2k":
        "Window U-value (W/m²·K)",

    "window_shgc":
        "Window SHGC (0 to 1)",

    "solar_irradiance_w_m2":
        "Incident solar irradiance on window (W/m²)",

    # Roof

    "roof_area_m2":
        "Exposed roof area (m²)",

    "roof_u_value_w_m2k":
        "Roof U-value (W/m²·K)",

    # Temperatures

    "indoor_target_c":
        "Indoor target temperature (°C)",

    "outdoor_design_c":
        "Outdoor design temperature (°C)",

    "ventilation_supply_air_temp_c":
        "Ventilation supply air temperature (°C)",

    # Internal heat gains

    "occupant_sensible_heat_w":
        "Total occupant sensible heat gain (W)",

    "occupant_latent_heat_w":
        "Total occupant latent heat gain (W)",

    "lighting_load_w":
        "Total lighting heat gain (W)",

    "equipment_load_w":
        "Total equipment heat gain (W)",

    "other_latent_heat_w":
        "Other internal latent heat gain (W)",

    # Airflow

    "ventilation_rate_m3_s":
        "Ventilation airflow (m³/s)",

    "infiltration_rate_m3_s":
        "Infiltration airflow (m³/s)",

    # Humidity ratios

    "indoor_humidity_ratio":
        "Indoor humidity ratio (kg/kg dry air)",

    "outdoor_humidity_ratio":
        "Outdoor humidity ratio (kg/kg dry air)",

    "ventilation_supply_humidity_ratio":
        "Ventilation supply humidity ratio (kg/kg dry air)",
}


# Collect conditional parameters first

FIELD_PRIORITY = [
    "floor_location",
    "ventilation_rate_m3_s",
    "infiltration_rate_m3_s",
]


# -------------------------------------------------
# CONVERT TERMINAL INPUT TO THE CORRECT DATA TYPE
# -------------------------------------------------

def parse_user_input(field, answer):

    answer = answer.strip()

    if field == "floor_location":

        value = answer.lower()

        allowed_values = {
            "top",
            "intermediate",
            "ground",
        }

        if value not in allowed_values:

            raise ValueError(
                "Enter top, intermediate or ground."
            )

        return value

    # All remaining calculation inputs are numerical

    return float(answer)


# -------------------------------------------------
# SELECT NEXT MISSING INPUT
# -------------------------------------------------

def select_next_field(missing_fields):

    for field in FIELD_PRIORITY:

        if field in missing_fields:
            return field

    return sorted(missing_fields)[0]


# -------------------------------------------------
# DYNAMIC MISSING-INPUT COLLECTION
# -------------------------------------------------

def collect_missing_inputs(
    raw_data,
    input_fn=input,
    output_fn=print,
):
    """Collect missing data without additional LLM calls."""

    # Preserve original extracted data

    data = dict(raw_data)

    skipped_fields = set()

    result = calculate_validated_room(data)

    output_fn(
        "\n--- CALCULATION READINESS CHECK ---"
    )

    # Repeat until the calculation is complete
    # or no further inputs can be collected

    while True:

        report = result["calculation_report"]

        status = report["calculation_status"]

        # STEP 1: Stop if calculation is complete

        if status == "calculated":

            output_fn(
                "\nAll required calculation inputs "
                "are available."
            )

            return result

        # STEP 2: Stop on existing invalid data

        if status == "invalid_data":

            output_fn("\nInvalid engineering data:")

            output_fn(report["errors"])

            return result

        # STEP 3: Determine currently missing fields

        remaining_fields = [

            field

            for field in report["missing_inputs"]

            if field not in skipped_fields
        ]

        # STEP 4: Stop if all remaining fields were skipped

        if not remaining_fields:

            output_fn(
                "\nNo further inputs are available."
            )

            output_fn(
                "Calculation remains incomplete."
            )

            return result

        # STEP 5: Ask for the next missing field

        field = select_next_field(
            remaining_fields
        )

        if field not in FIELD_PROMPTS:

            output_fn(
                f"Unsupported input field: {field}"
            )

            skipped_fields.add(field)

            continue

        description = FIELD_PROMPTS[field]

        answer = input_fn(
            f"\nEnter {description}, "
            "or type 'skip': "
        ).strip()

        # STEP 6: Handle unknown values

        if answer.lower() in {
            "skip",
            "null",
            "none",
            "n/a",
        }:

            skipped_fields.add(field)

            output_fn(
                f"Skipped: {field}"
            )

            continue

        if not answer:

            output_fn(
                "Input cannot be empty. "
                "Enter a value or type 'skip'."
            )

            continue

        # STEP 7: Convert and validate supplied value

        try:

            value = parse_user_input(
                field, answer
            )

            candidate_data = {
                **data,
                field: value,
            }

            candidate_result = (
                calculate_validated_room(
                    candidate_data
                )
            )

            candidate_report = candidate_result[
                "calculation_report"
            ]

            if (
                candidate_report["calculation_status"]
                == "invalid_data"
            ):

                output_fn(
                    candidate_report["errors"]
                )

                continue

            # STEP 8: Accept validated value

            data = candidate_data

            result = candidate_result

            output_fn(
                f"Accepted: {field} = {value}"
            )

        except (ValueError, OverflowError) as error:

            output_fn(
                f"Invalid input: {error}"
            )

            output_fn(
                "Please enter a valid value."
            )
