
import json

from hvac_load_calculator import calculate_wall_conduction


test_room = {
    "external_wall_area_m2": 20,
    "wall_u_value_w_m2k": 0.5,
    "indoor_target_c": 24,
    "outdoor_design_c": 40,
}

result = calculate_wall_conduction(test_room)

print("\n--- HVAC WALL CONDUCTION TEST ---")
print(json.dumps(result, indent=2))

assert result["status"] == "calculated"
assert result["heat_gain_w"] == 160
assert result["heat_gain_kw"] == 0.16

# Test missing inputs
missing_room = test_room.copy()
missing_room["external_wall_area_m2"] = None

missing_result = calculate_wall_conduction(missing_room)

assert missing_result["status"] == "insufficient_data"
assert missing_result["heat_gain_w"] is None

print("\nAll tests passed successfully.")
