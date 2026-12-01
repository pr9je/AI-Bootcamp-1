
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
