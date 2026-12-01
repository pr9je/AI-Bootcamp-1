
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
