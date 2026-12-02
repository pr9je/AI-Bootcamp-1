# System Architecture

## HVAC VRF/VRV Intelligence
### Multi-Agent AI Engineering Assistant

## 1. Architecture Overview

The application follows a modular, layered architecture
that separates artificial intelligence, engineering
calculations, user interaction and application monitoring.

The primary architectural objective is to prevent
LLM-generated engineering calculations from replacing
deterministic numerical results.

## 2. High-Level Architecture

```mermaid
flowchart TD
    A[User] --> B[Gradio Dashboard]
    B --> C[HVAC Expert Agent]
    C --> D[Pydantic Validation]
    D --> E[User Confirmation]
    E --> F{Calculation Inputs Complete?}

    F -->|No| G[Missing Input Collection]
    G --> E

    F -->|Yes| H[Python Engineering Engine]

    H --> I[VRF Equipment Screening]
    H --> J[Engineering Analyst]
    J --> K[HVAC Reviewer]

    I --> L[Engineering Results]
    K --> L

    L --> M[PDF Report]
    L --> N[Excel Workbook]

    C --> O[Centralized Groq API]
    J --> O
    K --> O

    O --> P[Token and Latency Monitoring]
    P --> Q[Application Logging]
```

## 3. Architectural Layers

### 3.1 Presentation Layer

The Gradio interface provides:

- Natural-language engineering project input.
- Engineering data confirmation.
- Interactive cooling heat-gain visualization.
- VRF equipment screening.
- Multi-agent engineering review.
- PDF and Excel report downloads.

Primary modules:

- 13_hvac_gradio_app.py
- hvac_dashboard.py
- hvac_ui_styles.py
- vrf_gradio_interface.py
- hvac_review_ui.py

### 3.2 Artificial Intelligence Layer

The application uses three specialized agents.

| Agent | Responsibility |
|---|---|
| HVAC Expert | Extract structured engineering inputs |
| Engineering Analyst | Interpret calculation results |
| HVAC Reviewer | Identify limitations and verification requirements |

Primary modules:

- hvac_expert_agent.py
- hvac_review_agents.py
- hvac_api.py

Model:

openai/gpt-oss-120b

The model is accessed through the Groq API.

### 3.3 Validation Layer

Pydantic validates engineering input types,
numerical constraints and structured output schemas.

Missing values are retained as unknown rather than
automatically replaced with invented assumptions.

Primary modules:

- hvac_room_schema.py
- hvac_missing_inputs.py

### 3.4 Engineering Calculation Layer

Engineering calculations are executed by deterministic
Python functions.

The calculation engine evaluates:

- Wall and window conduction.
- Solar heat gain.
- Internal sensible heat gain.
- Conditional roof conduction.
- Ventilation and infiltration sensible heat.
- Ventilation and infiltration latent heat.
- Occupant latent heat.
- Other specified latent heat gains.

Primary modules:

- hvac_load_calculator.py
- hvac_workflow.py

### 3.5 VRF Equipment Screening Layer

The screening process evaluates total, sensible
and latent cooling capacity independently.

It applies available fictional equipment correction
factors and evaluates indoor/outdoor compatibility.

Primary modules:

- vrf_equipment_selector.py
- vrf_performance.py
- vrf_compatibility.py
- vrf_selection_workflow.py

The demonstration catalogue does not represent
verified commercial manufacturer equipment.

### 3.6 Reporting Layer

The application provides structured engineering
reports in PDF and Excel formats.

Primary modules:

- hvac_pdf_report.py
- hvac_excel_report.py

The reports preserve deterministic calculation results,
equipment screening outcomes and engineering limitations.

### 3.7 Observability Layer

Application monitoring includes:

- Persistent logging.
- Automatic log rotation.
- Execution-time measurement.
- Centralized API retry configuration.
- API latency tracking.
- API-reported token usage.
- Successful and failed request tracking.
- Thread-safe, in-memory agent statistics.

Primary modules:

- hvac_logging.py
- hvac_api.py
- hvac_monitoring.py

## 4. Multi-Agent Interaction

```mermaid
sequenceDiagram
    participant U as User
    participant E as HVAC Expert
    participant V as Validation
    participant P as Python Engine
    participant A as Engineering Analyst
    participant R as HVAC Reviewer

    U->>E: Natural-language HVAC question
    E->>V: Extracted JSON
    V->>U: Request input confirmation
    U->>V: Confirmed engineering inputs
    V->>P: Validated room data
    P->>P: Calculate sensible and latent heat gain
    P-->>U: Deterministic engineering report
    P->>A: Calculation context
    A->>R: Engineering interpretation
    R-->>U: Review and limitations
```

AI review is optional and is not required for
the numerical calculation engine to operate.

## 5. Engineering Calculation Methodology

### Conduction Heat Gain

Q = U x A x Delta T

Where:

- Q = heat gain in watts.
- U = thermal transmittance in W/m²K.
- A = applicable exposed area in m².
- Delta T = temperature difference in K.

### Solar Heat Gain

Q = A x SHGC x I

Where:

- A = window area in m².
- SHGC = solar heat gain coefficient.
- I = incident solar irradiance in W/m².

### Sensible Airflow Heat Gain

Q = rho x V x Cp x Delta T

Where:

- rho = assumed air density in kg/m³.
- V = airflow in m³/s.
- Cp = specific heat capacity in J/kgK.

### Latent Airflow Heat Gain

Q = m_da x h_fg x Delta W

Where:

- m_da = dry-air mass flow rate in kg/s.
- h_fg = assumed latent heat of vaporization in J/kg.
- Delta W = humidity ratio difference in kg/kg dry air.

These equations are simplified engineering models
and use the assumptions implemented in the calculator.

### Total Heat Gain

Total Heat Gain = Sensible Heat Gain + Latent Heat Gain

### Sensible Heat Ratio

SHR = Sensible Heat Gain / Total Heat Gain

## 6. API Resilience

The centralized Groq API client uses:

- Timeout setting: 30 seconds.
- Maximum automatic retries: 2.
- SDK-managed retry behavior.
- User-friendly API error messages.
- Restricted logging of sensitive information.

```mermaid
flowchart TD
    A[API Request] --> B[Groq SDK]
    B --> C{Response}
    C -->|Successful| D[Structured Data Validation]
    C -->|Retryable Failure| E[Bounded Retry]
    E --> B
    C -->|Permanent Failure or Exhausted Retries| F[Safe Error Message]
    F --> G[Application Logging]
```

The timeout setting does not guarantee an overall
30-second workflow duration because retries and
multiple agent requests may increase execution time.

## 7. Performance Monitoring

Measured statistics from a successful live workflow
on December 2, 2026:

| Agent | Prompt Tokens | Completion Tokens | Total Tokens | Latency |
|---|---:|---:|---:|---:|
| HVAC Expert | 1944 | 551 | 2495 | 1.9870 s |
| Engineering Analyst | 840 | 452 | 1292 | 1.6542 s |
| HVAC Reviewer | 1132 | 316 | 1448 | 1.4573 s |
| Total | 3916 | 1319 | 5235 | 5.0985 s |

These results represent a single observed execution,
not a guaranteed production performance benchmark.

## 8. Security and Privacy

- API credentials are stored in local environment variables.
- The .env file must not be committed to version control.
- Raw prompts and API keys are excluded from custom logs.
- Raw API error details are not exposed by the safe error handler.
- Local logs and generated reports are excluded from Git.
- AI output is validated against Pydantic schemas.

Authentication, access control, hosted secret management,
request quotas and multi-user isolation require additional
verification before public deployment.

## 9. Testing Strategy

The application includes validation for:

- Individual engineering calculations.
- Integrated cooling heat gain.
- Pydantic schema integration.
- Missing engineering data.
- Equipment capacity and performance correction.
- Indoor/outdoor compatibility.
- PDF and Excel report generation.
- Application logging.
- API retries and error handling.
- Token usage and concurrent monitoring.

Latest deterministic regression result:

- Test scripts executed: 18.
- Passed: 18.
- Failed: 0.
- Missing: 0.
- Timed out: 0.
- Success rate: 100%.
- Execution time: 5.439 seconds.

Run the regression suite:

```bash
python 15_test_regression_suite.py
```

## 10. Architectural Decisions

| Decision | Reason |
|---|---|
| Separate AI reasoning from engineering calculations | Preserve numerical integrity |
| Pydantic validation | Reduce invalid structured inputs |
| Modular engineering functions | Improve testing and maintainability |
| Centralized API configuration | Standardize retries and timeouts |
| Fictional equipment catalogue | Avoid unsupported manufacturer approval |
| Thread-safe monitoring | Support concurrent statistics collection |
| Independent test processes | Avoid shared-state interference |

## 11. Limitations

- Simplified steady-state room heat-gain calculation.
- No comprehensive hourly dynamic load simulation.
- Single-room engineering model.
- Fictional VRF equipment catalogue.
- Limited performance correction data.
- AI-generated interpretations require independent review.
- In-memory monitoring statistics reset when the process restarts.
- No professional engineering approval is granted.
- Public cloud deployment requires additional security verification.

## 12. Future Architectural Extensions

- Retrieval-Augmented Generation with HVAC technical manuals.
- Verified manufacturer catalogue integration.
- Multi-room and multi-zone engineering calculations.
- Advanced psychrometric modelling.
- Refrigerant piping design.
- Energy optimization.
- Project database.
- Authentication and role-based access.
- Persistent production monitoring.

## 13. Engineering Disclaimer

This project is intended for educational and preliminary
engineering demonstration purposes.

Actual HVAC and VRF/VRV system design requires comprehensive
load calculations, applicable engineering code compliance,
manufacturer verification and qualified engineering review.

## Author

Mitesh Prajapati

Mechanical Engineering | Artificial Intelligence
and Machine Learning