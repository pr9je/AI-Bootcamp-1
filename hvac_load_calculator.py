
"""
HVAC Cooling Load Calculator
Phase 1: Wall conduction calculation
"""

from math import isfinite


def calculate_wall_conduction(room_data):

    required_fields = [
        "external_wall_area_m2",
        "wall_u_value_w_m2k",
        "indoor_target_c",
        "outdoor_design_c",
    ]

    missing_inputs = [
        field for field in required_fields
        if room_data.get(field) is None
    ]

    if missing_inputs:
        return {
            "component": "wall_conduction",
            "status": "insufficient_data",
            "missing_inputs": missing_inputs,
            "heat_gain_w": None,
            "heat_gain_kw": None,
        }

    area = float(room_data["external_wall_area_m2"])
    u_value = float(room_data["wall_u_value_w_m2k"])
    indoor_temp = float(room_data["indoor_target_c"])
    outdoor_temp = float(room_data["outdoor_design_c"])

    if not all(
        isfinite(value)
        for value in [area, u_value, indoor_temp, outdoor_temp]
    ):
        raise ValueError("Inputs must be finite numbers.")

    if area < 0:
        raise ValueError("Wall area cannot be negative.")

    if u_value <= 0:
        raise ValueError("Wall U-value must be positive.")

    delta_t = outdoor_temp - indoor_temp

    # Signed heat transfer:
    # Positive = heat gain into room
    # Negative = heat loss from room
    heat_gain_w = u_value * area * delta_t

    return {
        "component": "wall_conduction",
        "status": "calculated",
        "method": "Steady-state U × A × Delta T",
        "external_wall_area_m2": area,
        "wall_u_value_w_m2k": u_value,
        "temperature_difference_k": delta_t,
        "heat_gain_w": round(heat_gain_w, 2),
        "heat_gain_kw": round(heat_gain_w / 1000, 4),
        "missing_inputs": [],
    }


import math


def validate_numeric_inputs(room_data, required_fields):
    """Identify missing inputs and validate numeric values."""

    missing_inputs = [
        field
        for field in required_fields
        if room_data.get(field) is None
    ]

    if missing_inputs:
        return None, missing_inputs

    values = {}

    for field in required_fields:
        raw_value = room_data[field]

        if isinstance(raw_value, bool):
            raise ValueError(f"{field} must be numeric.")

        try:
            value = float(raw_value)
        except (TypeError, ValueError):
            raise ValueError(f"{field} must be numeric.")

        if not math.isfinite(value):
            raise ValueError(f"{field} must be finite.")

        values[field] = value

    return values, []


def calculate_window_conduction(room_data):
    """Calculate steady-state window conduction."""

    required_fields = [
        "window_area_m2",
        "window_u_value_w_m2k",
        "indoor_target_c",
        "outdoor_design_c",
    ]

    values, missing_inputs = validate_numeric_inputs(
        room_data, required_fields
    )

    if missing_inputs:
        return {
            "component": "window_conduction",
            "status": "insufficient_data",
            "heat_gain_w": None,
            "heat_gain_kw": None,
            "missing_inputs": missing_inputs,
        }

    area = values["window_area_m2"]
    u_value = values["window_u_value_w_m2k"]
    indoor_temp = values["indoor_target_c"]
    outdoor_temp = values["outdoor_design_c"]

    if area < 0:
        raise ValueError("Window area cannot be negative.")

    if u_value <= 0:
        raise ValueError("Window U-value must be positive.")

    delta_t = outdoor_temp - indoor_temp

    heat_gain_w = u_value * area * delta_t

    return {
        "component": "window_conduction",
        "status": "calculated",
        "method": "Steady-state U x A x Delta T",
        "window_area_m2": area,
        "window_u_value_w_m2k": u_value,
        "temperature_difference_k": delta_t,
        "heat_gain_w": round(heat_gain_w, 4),
        "heat_gain_kw": round(heat_gain_w / 1000, 6),
        "missing_inputs": [],
    }


def calculate_solar_heat_gain(room_data):
    """Calculate simplified solar heat gain through glazing."""

    required_fields = [
        "window_area_m2",
        "window_shgc",
        "solar_irradiance_w_m2",
    ]

    values, missing_inputs = validate_numeric_inputs(
        room_data, required_fields
    )

    if missing_inputs:
        return {
            "component": "solar_heat_gain",
            "status": "insufficient_data",
            "heat_gain_w": None,
            "heat_gain_kw": None,
            "missing_inputs": missing_inputs,
        }

    area = values["window_area_m2"]
    shgc = values["window_shgc"]
    irradiance = values["solar_irradiance_w_m2"]

    if area < 0:
        raise ValueError("Window area cannot be negative.")

    if not 0 <= shgc <= 1:
        raise ValueError("SHGC must be between 0 and 1.")

    if irradiance < 0:
        raise ValueError("Solar irradiance cannot be negative.")

    heat_gain_w = area * shgc * irradiance

    return {
        "component": "solar_heat_gain",
        "status": "calculated",
        "method": "Window area x SHGC x Solar irradiance",
        "window_area_m2": area,
        "window_shgc": shgc,
        "solar_irradiance_w_m2": irradiance,
        "heat_gain_w": round(heat_gain_w, 4),
        "heat_gain_kw": round(heat_gain_w / 1000, 6),
        "missing_inputs": [],
    }


def calculate_rated_heat_gain(quantity, watts_per_unit):
    """Calculate heat gain from quantity and unit rating."""

    data = {
        "quantity": quantity,
        "watts_per_unit": watts_per_unit,
    }

    values, missing_inputs = validate_numeric_inputs(
        data,
        ["quantity", "watts_per_unit"]
    )

    if missing_inputs:
        raise ValueError(
            f"Missing inputs: {missing_inputs}"
        )

    quantity = values["quantity"]
    watts_per_unit = values["watts_per_unit"]

    if quantity < 0 or not quantity.is_integer():
        raise ValueError(
            "Quantity must be a non-negative integer."
        )

    if watts_per_unit < 0:
        raise ValueError(
            "Heat gain per unit cannot be negative."
        )

    heat_gain_w = quantity * watts_per_unit

    if not math.isfinite(heat_gain_w):
        raise ValueError("Calculated heat gain is not finite.")

    return heat_gain_w


def calculate_internal_heat_gain(room_data):
    """Calculate total internal sensible heat gain."""

    required_fields = [
        "occupant_sensible_heat_w",
        "lighting_load_w",
        "equipment_load_w",
    ]

    values, missing_inputs = validate_numeric_inputs(
        room_data,
        required_fields
    )

    if missing_inputs:
        return {
            "component": "internal_sensible_heat_gain",
            "status": "insufficient_data",
            "heat_gain_w": None,
            "heat_gain_kw": None,
            "missing_inputs": missing_inputs,
        }

    occupant_heat = values["occupant_sensible_heat_w"]
    lighting_heat = values["lighting_load_w"]
    equipment_heat = values["equipment_load_w"]

    for field, value in values.items():
        if value < 0:
            raise ValueError(
                f"{field} cannot be negative."
            )

    total_heat_gain_w = (
        occupant_heat
        + lighting_heat
        + equipment_heat
    )

    if not math.isfinite(total_heat_gain_w):
        raise ValueError(
            "Calculated total heat gain is not finite."
        )

    return {
        "component": "internal_sensible_heat_gain",
        "status": "calculated",
        "method": "Occupants + Lighting + Equipment",
        "occupant_sensible_heat_w": occupant_heat,
        "lighting_load_w": lighting_heat,
        "equipment_load_w": equipment_heat,
        "heat_gain_w": round(total_heat_gain_w, 4),
        "heat_gain_kw": round(
            total_heat_gain_w / 1000, 6
        ),
        "missing_inputs": [],
    }


def calculate_roof_conduction(room_data):
    """Calculate conditional steady-state roof conduction."""

    floor_location = room_data.get("floor_location")

    # STEP 1: Check whether floor location is provided

    if floor_location is None:
        return {
            "component": "roof_conduction",
            "status": "insufficient_data",
            "heat_gain_w": None,
            "heat_gain_kw": None,
            "missing_inputs": ["floor_location"],
        }

    # STEP 2: Validate floor location

    if not isinstance(floor_location, str):
        raise ValueError("Floor location must be text.")

    floor_location = floor_location.strip().lower()

    allowed_locations = {
        "top",
        "intermediate",
        "ground",
    }

    if floor_location not in allowed_locations:
        raise ValueError(
            "Floor location must be top, "
            "intermediate or ground."
        )

    # STEP 3: Roof conduction is not applicable
    # for non-top-floor rooms in this simplified model

    if floor_location in {"intermediate", "ground"}:

        return {
            "component": "roof_conduction",
            "status": "not_applicable",
            "floor_location": floor_location,
            "heat_gain_w": 0.0,
            "heat_gain_kw": 0.0,
            "missing_inputs": [],
            "explanation": (
                "No directly exposed roof under "
                "the simplified floor-location model."
            ),
        }

    # STEP 4: Required inputs for top-floor rooms

    required_fields = [
        "roof_area_m2",
        "roof_u_value_w_m2k",
        "indoor_target_c",
        "outdoor_design_c",
    ]

    values, missing_inputs = validate_numeric_inputs(
        room_data,
        required_fields
    )

    if missing_inputs:
        return {
            "component": "roof_conduction",
            "status": "insufficient_data",
            "floor_location": floor_location,
            "heat_gain_w": None,
            "heat_gain_kw": None,
            "missing_inputs": missing_inputs,
        }

    # STEP 5: Extract validated numeric values

    roof_area = values["roof_area_m2"]
    u_value = values["roof_u_value_w_m2k"]
    indoor_temp = values["indoor_target_c"]
    outdoor_temp = values["outdoor_design_c"]

    # STEP 6: Engineering validation

    if roof_area <= 0:
        raise ValueError(
            "Exposed roof area must be positive "
            "for a top-floor room."
        )

    if u_value <= 0:
        raise ValueError(
            "Roof U-value must be positive."
        )

    # STEP 7: Calculate roof conduction

    delta_t = outdoor_temp - indoor_temp

    heat_gain_w = (
        u_value * roof_area * delta_t
    )

    if not math.isfinite(heat_gain_w):
        raise ValueError(
            "Calculated roof heat gain is not finite."
        )

    # STEP 8: Return structured result

    return {
        "component": "roof_conduction",
        "status": "calculated",
        "method": "Steady-state U x A x Delta T",
        "floor_location": floor_location,
        "roof_area_m2": roof_area,
        "roof_u_value_w_m2k": u_value,
        "temperature_difference_k": delta_t,
        "heat_gain_w": round(heat_gain_w, 4),
        "heat_gain_kw": round(heat_gain_w / 1000, 6),
        "missing_inputs": [],
    }


# Approximate air properties for simplified calculations

AIR_DENSITY_KG_M3 = 1.2
AIR_SPECIFIC_HEAT_J_KGK = 1006.0


def calculate_air_sensible_heat_gain(
    room_data,
    airflow_field,
    temperature_field,
    component,
):
    """Calculate sensible heat gain from entering air."""

    required_fields = [
        airflow_field,
        temperature_field,
        "indoor_target_c",
    ]

    # Identify missing airflow separately

    airflow_values, missing_airflow = (
        validate_numeric_inputs(
            room_data,
            [airflow_field]
        )
    )

    if not missing_airflow:

        airflow = airflow_values[airflow_field]

        if airflow < 0:
            raise ValueError(
                f"{airflow_field} cannot be negative."
            )

        # Explicit zero airflow means no heat transfer

        if airflow == 0:

            return {
                "component": component,
                "status": "calculated",
                "airflow_m3_s": 0.0,
                "mass_flow_rate_kg_s": 0.0,
                "heat_gain_w": 0.0,
                "heat_gain_kw": 0.0,
                "missing_inputs": [],
                "explanation": "No entering airflow.",
            }

    # Validate all required inputs

    values, missing_inputs = validate_numeric_inputs(
        room_data,
        required_fields
    )

    if missing_inputs:

        return {
            "component": component,
            "status": "insufficient_data",
            "heat_gain_w": None,
            "heat_gain_kw": None,
            "missing_inputs": missing_inputs,
        }

    # Extract validated inputs

    airflow = values[airflow_field]
    entering_temp = values[temperature_field]
    indoor_temp = values["indoor_target_c"]

    # Calculate temperature difference

    delta_t = entering_temp - indoor_temp

    # Calculate mass flow rate

    mass_flow_rate = (
        AIR_DENSITY_KG_M3 * airflow
    )

    # Calculate sensible heat gain

    heat_gain_w = (
        mass_flow_rate
        * AIR_SPECIFIC_HEAT_J_KGK
        * delta_t
    )

    if not math.isfinite(heat_gain_w):
        raise ValueError(
            "Calculated air heat gain is not finite."
        )

    # Return structured calculation

    return {
        "component": component,
        "status": "calculated",
        "method": "Air density x Airflow x Cp x Delta T",
        "airflow_m3_s": airflow,
        "air_density_kg_m3": AIR_DENSITY_KG_M3,
        "air_specific_heat_j_kgk": (
            AIR_SPECIFIC_HEAT_J_KGK
        ),
        "mass_flow_rate_kg_s": round(
            mass_flow_rate, 6
        ),
        "entering_air_temp_c": entering_temp,
        "indoor_target_c": indoor_temp,
        "temperature_difference_k": delta_t,
        "heat_gain_w": round(heat_gain_w, 4),
        "heat_gain_kw": round(
            heat_gain_w / 1000, 6
        ),
        "missing_inputs": [],
    }


def calculate_ventilation_heat_gain(room_data):
    """Calculate ventilation sensible heat gain."""

    return calculate_air_sensible_heat_gain(
        room_data=room_data,
        airflow_field="ventilation_rate_m3_s",
        temperature_field="ventilation_supply_air_temp_c",
        component="ventilation_sensible_heat_gain",
    )


def calculate_infiltration_heat_gain(room_data):
    """Calculate infiltration sensible heat gain."""

    return calculate_air_sensible_heat_gain(
        room_data=room_data,
        airflow_field="infiltration_rate_m3_s",
        temperature_field="outdoor_design_c",
        component="infiltration_sensible_heat_gain",
    )


# Approximate latent heat of vaporization

WATER_LATENT_HEAT_J_KG = 2450000.0


def calculate_air_latent_heat_gain(
    room_data,
    airflow_field,
    humidity_field,
    component,
):
    """Calculate latent heat gain from entering air."""

    required_fields = [
        airflow_field,
        humidity_field,
        "indoor_humidity_ratio",
    ]

    # Check airflow independently

    airflow_values, missing_airflow = (
        validate_numeric_inputs(
            room_data,
            [airflow_field]
        )
    )

    if not missing_airflow:

        airflow = airflow_values[airflow_field]

        if airflow < 0:
            raise ValueError(
                f"{airflow_field} cannot be negative."
            )

        # Explicit zero airflow

        if airflow == 0:

            return {
                "component": component,
                "status": "calculated",
                "heat_gain_w": 0.0,
                "heat_gain_kw": 0.0,
                "missing_inputs": [],
                "explanation": "No entering airflow.",
            }

    # Validate required numerical inputs

    values, missing_inputs = validate_numeric_inputs(
        room_data,
        required_fields
    )

    if missing_inputs:

        return {
            "component": component,
            "status": "insufficient_data",
            "heat_gain_w": None,
            "heat_gain_kw": None,
            "missing_inputs": missing_inputs,
        }

    # Extract validated values

    airflow = values[airflow_field]

    entering_humidity = values[humidity_field]

    indoor_humidity = values[
        "indoor_humidity_ratio"
    ]

    # Validate humidity ratios

    if entering_humidity < 0 or indoor_humidity < 0:
        raise ValueError(
            "Humidity ratio cannot be negative."
        )

    # Calculate humidity ratio difference

    delta_w = (
        entering_humidity - indoor_humidity
    )

    # Approximate dry-air mass flow rate

    mass_flow_rate = (
        AIR_DENSITY_KG_M3 * airflow
    )

    # Calculate moisture addition or removal

    moisture_rate_kg_s = (
        mass_flow_rate * delta_w
    )

    # Calculate latent heat gain

    heat_gain_w = (
        moisture_rate_kg_s
        * WATER_LATENT_HEAT_J_KG
    )

    if not math.isfinite(heat_gain_w):
        raise ValueError(
            "Calculated latent heat gain is not finite."
        )

    return {
        "component": component,
        "status": "calculated",
        "method": (
            "Dry-air mass flow x Latent heat x Delta W"
        ),
        "airflow_m3_s": airflow,
        "dry_air_mass_flow_kg_s": round(
            mass_flow_rate, 6
        ),
        "entering_humidity_ratio": entering_humidity,
        "indoor_humidity_ratio": indoor_humidity,
        "humidity_ratio_difference": round(
            delta_w, 8
        ),
        "moisture_rate_kg_h": round(
            moisture_rate_kg_s * 3600, 6
        ),
        "heat_gain_w": round(heat_gain_w, 4),
        "heat_gain_kw": round(
            heat_gain_w / 1000, 6
        ),
        "missing_inputs": [],
    }


def calculate_ventilation_latent_heat_gain(room_data):
    """Calculate ventilation latent heat gain."""

    return calculate_air_latent_heat_gain(
        room_data=room_data,
        airflow_field="ventilation_rate_m3_s",
        humidity_field="ventilation_supply_humidity_ratio",
        component="ventilation_latent_heat_gain",
    )


def calculate_infiltration_latent_heat_gain(room_data):
    """Calculate infiltration latent heat gain."""

    return calculate_air_latent_heat_gain(
        room_data=room_data,
        airflow_field="infiltration_rate_m3_s",
        humidity_field="outdoor_humidity_ratio",
        component="infiltration_latent_heat_gain",
    )


def calculate_total_latent_heat_gain(room_data):
    """Calculate total simplified latent heat gain."""

    ventilation = calculate_ventilation_latent_heat_gain(
        room_data
    )

    infiltration = calculate_infiltration_latent_heat_gain(
        room_data
    )

    required_fields = [
        "occupant_latent_heat_w",
        "other_latent_heat_w",
    ]

    values, missing_internal = validate_numeric_inputs(
        room_data,
        required_fields
    )

    # Combine missing inputs without duplicates

    missing_inputs = sorted(set(
        ventilation["missing_inputs"]
        + infiltration["missing_inputs"]
        + missing_internal
    ))

    if missing_inputs:

        return {
            "component": "total_latent_heat_gain",
            "status": "insufficient_data",
            "heat_gain_w": None,
            "heat_gain_kw": None,
            "missing_inputs": missing_inputs,
        }

    occupant_latent = values[
        "occupant_latent_heat_w"
    ]

    other_latent = values[
        "other_latent_heat_w"
    ]

    if occupant_latent < 0 or other_latent < 0:
        raise ValueError(
            "Internal latent heat cannot be negative."
        )

    total_latent = (
        ventilation["heat_gain_w"]
        + infiltration["heat_gain_w"]
        + occupant_latent
        + other_latent
    )

    if not math.isfinite(total_latent):
        raise ValueError(
            "Total latent heat gain is not finite."
        )

    return {
        "component": "total_latent_heat_gain",
        "status": "calculated",
        "ventilation_latent_heat_w": (
            ventilation["heat_gain_w"]
        ),
        "infiltration_latent_heat_w": (
            infiltration["heat_gain_w"]
        ),
        "occupant_latent_heat_w": occupant_latent,
        "other_latent_heat_w": other_latent,
        "heat_gain_w": round(total_latent, 4),
        "heat_gain_kw": round(
            total_latent / 1000, 6
        ),
        "missing_inputs": [],
    }


def calculate_sensible_heat_ratio(
    sensible_heat_w,
    latent_heat_w
):
    """Calculate SHR for non-negative cooling loads."""

    data = {
        "sensible_heat_w": sensible_heat_w,
        "latent_heat_w": latent_heat_w,
    }

    values, missing_inputs = validate_numeric_inputs(
        data,
        ["sensible_heat_w", "latent_heat_w"]
    )

    if missing_inputs:
        return None

    sensible = values["sensible_heat_w"]
    latent = values["latent_heat_w"]

    total = sensible + latent

    if not math.isfinite(total):
        raise ValueError("Total heat is not finite.")

    # Conventional cooling SHR is not applicable
    # to negative net loads or zero total loads

    if sensible < 0 or latent < 0 or total == 0:
        return None

    return round(sensible / total, 6)


# Cooling-load unit conversion constants

WATTS_PER_BTU_HR = 0.2930711
WATTS_PER_TR = 3516.853


def calculate_total_cooling_load(room_data):
    """Run all simplified HVAC heat-gain calculations."""

    sensible_calculators = {
        "wall_conduction":
            calculate_wall_conduction,

        "window_conduction":
            calculate_window_conduction,

        "solar_heat_gain":
            calculate_solar_heat_gain,

        "internal_sensible_heat_gain":
            calculate_internal_heat_gain,

        "roof_conduction":
            calculate_roof_conduction,

        "ventilation_sensible_heat_gain":
            calculate_ventilation_heat_gain,

        "infiltration_sensible_heat_gain":
            calculate_infiltration_heat_gain,
    }

    calculators = {
        **sensible_calculators,

        "total_latent_heat_gain":
            calculate_total_latent_heat_gain,
    }

    components = {}
    missing_inputs = set()
    errors = {}

    # STEP 1: Execute every calculation function

    for name, calculator in calculators.items():

        try:

            result = calculator(room_data)

            # Reject non-finite calculation results

            heat_gain = result.get("heat_gain_w")

            if heat_gain is not None:

                if not math.isfinite(heat_gain):
                    raise ValueError(
                        "Heat gain is not finite."
                    )

            components[name] = result

            missing_inputs.update(
                result.get("missing_inputs", [])
            )

        except (ValueError, OverflowError) as error:

            errors[name] = str(error)

            components[name] = {
                "component": name,
                "status": "invalid_data",
                "heat_gain_w": None,
                "heat_gain_kw": None,
                "missing_inputs": [],
                "error": str(error),
            }

    # STEP 2: Calculate complete component subtotals

    sensible_results = [
        components[name]
        for name in sensible_calculators
    ]

    valid_statuses = {
        "calculated",
        "not_applicable",
    }

    sensible_heat_w = None
    latent_heat_w = None
    total_heat_w = None
    shr = None

    try:

        if all(
            result["status"] in valid_statuses
            and result["heat_gain_w"] is not None
            for result in sensible_results
        ):

            sensible_heat_w = math.fsum(
                result["heat_gain_w"]
                for result in sensible_results
            )

        latent_result = components[
            "total_latent_heat_gain"
        ]

        if latent_result["status"] == "calculated":

            latent_heat_w = latent_result["heat_gain_w"]

        # STEP 3: Calculate total only if complete

        if (
            sensible_heat_w is not None
            and latent_heat_w is not None
            and not missing_inputs
            and not errors
        ):

            total_heat_w = math.fsum([
                sensible_heat_w,
                latent_heat_w,
            ])

            shr = calculate_sensible_heat_ratio(
                sensible_heat_w,
                latent_heat_w
            )

    except (ValueError, OverflowError) as error:

        errors["aggregation"] = str(error)
        total_heat_w = None
        shr = None

    # STEP 4: Determine calculation status

    if errors:
        status = "invalid_data"

    elif missing_inputs or total_heat_w is None:
        status = "insufficient_data"

    else:
        status = "calculated"

    # STEP 5: Engineering warnings

    warnings = [
        "Simplified steady-state heat-gain model only.",
        "Not a complete dynamic cooling-load calculation.",
        "Manufacturer performance data and qualified "
        "engineering review are required for VRF selection.",
    ]

    if sensible_heat_w is not None and sensible_heat_w < 0:

        warnings.append(
            "Negative net sensible heat gain. "
            "Assess heating requirements separately."
        )

    if latent_heat_w is not None and latent_heat_w < 0:

        warnings.append(
            "Negative net latent heat gain. "
            "Assess moisture control separately."
        )

    # STEP 6: Return structured engineering report

    return {
        "calculation_status": status,

        "calculation_scope":
            "simplified_room_heat_gain",

        "equipment_selection_ready": False,

        "sensible_heat_gain_w": (
            round(sensible_heat_w, 4)
            if sensible_heat_w is not None
            else None
        ),

        "sensible_heat_gain_kw": (
            round(sensible_heat_w / 1000, 6)
            if sensible_heat_w is not None
            else None
        ),

        "latent_heat_gain_w": (
            round(latent_heat_w, 4)
            if latent_heat_w is not None
            else None
        ),

        "latent_heat_gain_kw": (
            round(latent_heat_w / 1000, 6)
            if latent_heat_w is not None
            else None
        ),

        "total_heat_gain_w": (
            round(total_heat_w, 4)
            if total_heat_w is not None
            else None
        ),

        "total_heat_gain_kw": (
            round(total_heat_w / 1000, 6)
            if total_heat_w is not None
            else None
        ),

        "total_heat_gain_btu_hr": (
            round(total_heat_w / WATTS_PER_BTU_HR, 2)
            if total_heat_w is not None
            else None
        ),

        "total_heat_gain_tr": (
            round(total_heat_w / WATTS_PER_TR, 6)
            if total_heat_w is not None
            else None
        ),

        "sensible_heat_ratio": shr,

        "missing_inputs": sorted(missing_inputs),

        "errors": errors,

        "components": components,

        "warnings": warnings,
    }
