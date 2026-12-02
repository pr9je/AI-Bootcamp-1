import json

from math import isfinite

import plotly.graph_objects as go


# =====================================================
# NUMERIC VALIDATION
# =====================================================

def valid_number(value):

    return (
        isinstance(value, (int, float))
        and not isinstance(value, bool)
        and isfinite(value)
    )


# =====================================================
# ENGINEERING KPI CARDS
# =====================================================

def create_kpi_cards(report):

    metrics = [
        (
            "Sensible Heat Gain",
            report["sensible_heat_gain_kw"],
            "kW",
            "#38BDF8",
        ),
        (
            "Latent Heat Gain",
            report["latent_heat_gain_kw"],
            "kW",
            "#F59E0B",
        ),
        (
            "Total Heat Gain",
            report["total_heat_gain_kw"],
            "kW",
            "#10B981",
        ),
        (
            "Refrigeration Equivalent",
            report["total_heat_gain_tr"],
            "TR",
            "#A78BFA",
        ),
        (
            "Sensible Heat Ratio",
            report["sensible_heat_ratio"],
            "",
            "#F472B6",
        ),
    ]

    cards = []

    for title, value, unit, color in metrics:

        if not valid_number(value):

            continue

        card = f"""
        <div style="
            border: 1px solid {color};
            border-radius: 12px;
            padding: 18px;
            text-align: center;
            background: rgba(128,128,128,0.06);
        ">
            <div style="
                font-size: 14px;
                margin-bottom: 10px;
            ">
                {title}
            </div>

            <div style="
                font-size: 30px;
                font-weight: bold;
                color: {color};
            ">
                {value:.3f}
            </div>

            <div style="font-size: 14px;">
                {unit}
            </div>
        </div>
        """

        cards.append(card)

    return (
        '<div style="'
        'display:grid;'
        'grid-template-columns:repeat(auto-fit,minmax(130px,1fr));'
        'gap:12px;'
        'margin:10px 0;'
        '">'
        + "".join(cards)
        + "</div>"
    )


# =====================================================
# SENSIBLE VS LATENT HEAT-GAIN CHART
# =====================================================

def create_heat_gain_chart(report):

    sensible = report["sensible_heat_gain_kw"]

    latent = report["latent_heat_gain_kw"]

    total = report["total_heat_gain_kw"]

    # Pie charts require non-negative values and
    # a positive combined heat gain.

    if not all(
        valid_number(value)
        for value in [sensible, latent, total]
    ):

        return None

    if (
        sensible < 0
        or latent < 0
        or sensible + latent <= 0
    ):

        return None

    figure = go.Figure(
        data=[
            go.Pie(
                labels=[
                    "Sensible Heat",
                    "Latent Heat",
                ],

                values=[
                    sensible,
                    latent,
                ],

                hole=0.65,

                marker=dict(
                    colors=[
                        "#38BDF8",
                        "#F59E0B",
                    ]
                ),

                textinfo="percent",

                hovertemplate=(
                    "%{label}<br>"
                    "%{value:.3f} kW<br>"
                    "%{percent}"
                    "<extra></extra>"
                ),
            )
        ]
    )

    figure.update_layout(
        title="Sensible and Latent Heat-Gain Distribution",

        template="plotly_dark",

        height=380,

        margin=dict(
            l=20,
            r=20,
            t=65,
            b=20,
        ),

        legend=dict(
            orientation="h",
            x=0.5,
            xanchor="center",
            y=-0.05,
        ),

        annotations=[
            dict(
                text=(
                    f"<b>{total:.3f}</b>"
                    "<br>kW"
                ),
                x=0.5,
                y=0.5,
                font_size=22,
                showarrow=False,
            )
        ],
    )

    return figure


# =====================================================
# INDIVIDUAL SENSIBLE HEAT-GAIN COMPONENTS
# =====================================================

def create_component_chart(report):

    components = report.get(
        "components",
        {},
    )

    component_labels = {

        "wall_conduction":
            "Wall Conduction",

        "window_conduction":
            "Window Conduction",

        "solar_heat_gain":
            "Solar Heat Gain",

        "internal_sensible_heat_gain":
            "Internal Sensible Loads",

        "roof_conduction":
            "Roof Conduction",

        "ventilation_sensible_heat_gain":
            "Ventilation",

        "infiltration_sensible_heat_gain":
            "Infiltration",
    }

    chart_data = []

    for key, label in component_labels.items():

        component = components.get(
            key,
            {},
        )

        value = component.get(
            "heat_gain_w"
        )

        if (
            component.get("status")
            in {"calculated", "not_applicable"}
            and valid_number(value)
        ):

            chart_data.append(
                (label, value)
            )

    if not chart_data:

        return None

    # Sort the components from smallest to largest
    # for a horizontal bar chart.

    chart_data.sort(
        key=lambda item: item[1]
    )

    labels = [
        item[0]
        for item in chart_data
    ]

    values = [
        item[1]
        for item in chart_data
    ]

    colors = [
        "#38BDF8" if value >= 0 else "#F59E0B"
        for value in values
    ]

    figure = go.Figure(
        data=[
            go.Bar(
                x=values,
                y=labels,

                orientation="h",

                marker=dict(
                    color=colors
                ),

                text=[
                    f"{value:.2f} W"
                    for value in values
                ],

                textposition="outside",

                cliponaxis=False,

                hovertemplate=(
                    "%{y}<br>"
                    "%{x:.3f} W"
                    "<extra></extra>"
                ),
            )
        ]
    )

    figure.update_layout(

        title="Individual Sensible Heat-Gain Components",

        template="plotly_dark",

        height=420,

        xaxis_title="Heat Gain (W)",

        yaxis_title="Engineering Component",

        margin=dict(
            l=30,
            r=100,
            t=65,
            b=50,
        ),

        showlegend=False,
    )

    return figure


# =====================================================
# MAIN DASHBOARD GENERATOR
# =====================================================

def render_dashboard(report):

    if isinstance(report, str):

        try:

            report = json.loads(report)

        except json.JSONDecodeError:

            return "", None, None

    if not isinstance(report, dict):

        return "", None, None

    # Never display charts for incomplete calculations.

    if report.get(
        "calculation_status"
    ) != "calculated":

        return "", None, None

    required_fields = [
        "sensible_heat_gain_kw",
        "latent_heat_gain_kw",
        "total_heat_gain_kw",
        "total_heat_gain_tr",
        "sensible_heat_ratio",
    ]

    if not all(
        valid_number(report.get(field))
        for field in required_fields
    ):

        return "", None, None

    kpi_cards = create_kpi_cards(
        report
    )

    heat_gain_chart = create_heat_gain_chart(
        report
    )

    component_chart = create_component_chart(
        report
    )

    return (
        kpi_cards,
        heat_gain_chart,
        component_chart,
    )