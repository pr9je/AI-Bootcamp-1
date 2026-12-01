
import math

from typing import Literal, Optional

from pydantic import (
    BaseModel,
    Field,
    ConfigDict,
)

from hvac_load_calculator import (
    calculate_rated_heat_gain,
    calculate_total_cooling_load,
)


# -------------------------------------------------
# SCHEMA 1: Individual lighting or equipment item
# -------------------------------------------------

class RatedItem(BaseModel):

    model_config = ConfigDict(
        extra="forbid",
        strict=True,
        allow_inf_nan=False,
    )

    quantity: int = Field(ge=0)

    watts_per_unit: float = Field(ge=0)


# -------------------------------------------------
# SCHEMA 2: Complete HVAC room data
# -------------------------------------------------

class HVACRoomData(BaseModel):

    model_config = ConfigDict(
        extra="forbid",
        strict=True,
        allow_inf_nan=False,
        validate_assignment=True,
    )

    # Basic room information

    room_dimensions: Optional[str] = None

    floor_location: Optional[
        Literal["top", "intermediate", "ground"]
    ] = None

    # Room geometry

    length_m: Optional[float] = Field(
        default=None, gt=0
    )

    width_m: Optional[float] = Field(
        default=None, gt=0
    )

    floor_area_m2: Optional[float] = Field(
        default=None, gt=0
    )

    ceiling_height_m: Optional[float] = Field(
        default=None, gt=0
    )

    # Building envelope

    external_wall_area_m2: Optional[float] = Field(
        default=None,
        ge=0,
        description=(
            "Net exposed opaque exterior wall area, "
            "excluding windows and other openings."
        ),
    )

    window_area_m2: Optional[float] = Field(
        default=None, ge=0
    )

    roof_area_m2: Optional[float] = Field(
        default=None, ge=0
    )

    # Thermal properties

    wall_u_value_w_m2k: Optional[float] = Field(
        default=None, gt=0
    )

    window_u_value_w_m2k: Optional[float] = Field(
        default=None, gt=0
    )

    roof_u_value_w_m2k: Optional[float] = Field(
        default=None, gt=0
    )

    window_shgc: Optional[float] = Field(
        default=None, ge=0, le=1
    )

    solar_irradiance_w_m2: Optional[float] = Field(
        default=None, ge=0
    )

    solar_gain_orientation: Optional[str] = None

    # Temperature conditions

    indoor_target_c: Optional[float] = None

    outdoor_design_c: Optional[float] = None

    ventilation_supply_air_temp_c: Optional[
        float
    ] = None

    # Occupancy

    occupancy: Optional[int] = Field(
        default=None, ge=0
    )

    occupant_sensible_heat_per_person_w: Optional[
        float
    ] = Field(default=None, ge=0)

    occupant_latent_heat_per_person_w: Optional[
        float
    ] = Field(default=None, ge=0)

    occupant_sensible_heat_w: Optional[float] = Field(
        default=None, ge=0
    )

    occupant_latent_heat_w: Optional[float] = Field(
        default=None, ge=0
    )

    # Lighting and equipment

    lighting_items: Optional[list[RatedItem]] = None

    equipment_items: Optional[list[RatedItem]] = None

    lighting_load_w: Optional[float] = Field(
        default=None, ge=0
    )

    equipment_load_w: Optional[float] = Field(
        default=None, ge=0
    )

    # Ventilation and infiltration

    ventilation_rate_m3_s: Optional[float] = Field(
        default=None, ge=0
    )

    infiltration_rate_m3_s: Optional[float] = Field(
        default=None, ge=0
    )

    # Humidity ratios
    # Units: kg water / kg dry air

    indoor_humidity_ratio: Optional[float] = Field(
        default=None, ge=0
    )

    outdoor_humidity_ratio: Optional[float] = Field(
        default=None, ge=0
    )

    ventilation_supply_humidity_ratio: Optional[
        float
    ] = Field(default=None, ge=0)

    humidity_control_parameters: Optional[str] = None

    # Additional internal latent sources

    other_latent_heat_w: Optional[float] = Field(
        default=None, ge=0
    )


# -------------------------------------------------
# HELPER: Prevent conflicting derived values
# -------------------------------------------------

def set_derived_value(data, field, calculated_value):
    """Store a Python-derived value if consistent."""

    supplied_value = data.get(field)

    if supplied_value is not None:

        if not math.isclose(
            supplied_value,
            calculated_value,
            rel_tol=0.000001,
            abs_tol=0.01,
        ):

            raise ValueError(
                f"Conflicting value for {field}: "
                f"supplied={supplied_value}, "
                f"calculated={calculated_value}"
            )

    data[field] = calculated_value


# -------------------------------------------------
# PREPARE VALIDATED ENGINEERING DATA
# -------------------------------------------------

def prepare_room_data(raw_data):

    # Initial Pydantic validation

    room = HVACRoomData.model_validate(raw_data)

    data = room.model_dump()

    # Calculate rectangular floor area

    length = data["length_m"]
    width = data["width_m"]

    if length is not None and width is not None:

        set_derived_value(
            data,
            "floor_area_m2",
            length * width,
        )

    # Calculate lighting and equipment totals

    item_groups = [
        ("lighting_items", "lighting_load_w"),
        ("equipment_items", "equipment_load_w"),
    ]

    for items_field, total_field in item_groups:

        items = data[items_field]

        if items is not None:

            total_w = math.fsum(
                calculate_rated_heat_gain(
                    item["quantity"],
                    item["watts_per_unit"],
                )
                for item in items
            )

            set_derived_value(
                data,
                total_field,
                total_w,
            )

    # Calculate occupant sensible and latent loads

    occupancy = data["occupancy"]

    occupant_fields = [
        (
            "occupant_sensible_heat_per_person_w",
            "occupant_sensible_heat_w",
        ),
        (
            "occupant_latent_heat_per_person_w",
            "occupant_latent_heat_w",
        ),
    ]

    for per_person_field, total_field in occupant_fields:

        per_person = data[per_person_field]

        if occupancy == 0:

            set_derived_value(
                data, total_field, 0.0
            )

        elif (
            occupancy is not None
            and per_person is not None
        ):

            calculated_value = (
                calculate_rated_heat_gain(
                    occupancy,
                    per_person,
                )
            )

            set_derived_value(
                data,
                total_field,
                calculated_value,
            )

    # Validate again after Python calculations

    validated_room = HVACRoomData.model_validate(
        data
    )

    return validated_room


# -------------------------------------------------
# CALCULATION BRIDGE
# -------------------------------------------------

def calculate_validated_room(raw_data):

    room = prepare_room_data(raw_data)

    validated_data = room.model_dump(mode="json")

    calculation_report = calculate_total_cooling_load(
        validated_data
    )

    return {
        "validated_room_data": validated_data,
        "calculation_report": calculation_report,
    }
