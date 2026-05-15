# API Test Framework Desktop

Tkinter desktop application for validating old and new API behavior from Excel test cases. This project is a standalone desktop version of the API testing framework and does not require Streamlit.

## Features

- Authenticates against a user-provided auth URL and extracts `sessionID`.
- Generates Excel templates for:
  - `claims_adjuster`
  - `claims_details`
  - `claims_search`
  - `claims_consumers`
- Uploads Excel workbooks containing one or all supported sheets.
- Executes old and new APIs per test case with `Content-Type` and `IDS-SESSION-ID` headers.
- Supports parallel execution.
- Compares matching old/new responses by the same row and `TestcaseNumber`.
- Uses DeepDiff for nested JSON comparison.
- Provides QA-readable response difference summaries.
- Tracks status, response, and performance pass/fail results.
- Produces downloadable Excel reports with a summary sheet.
- Supports SSL verification, custom CA bundles, and test-only SSL verification disablement.
- Writes logs and audit trails under `logs/`.

## Flowchart

```mermaid
flowchart TD
    A["User opens Tkinter desktop app"] --> B["Authenticate and capture sessionID"]
    B --> C["Generate or download Excel template"]
    C --> D["User fills test cases"]
    D --> E["Upload workbook"]
    E --> F["Select sheets and execution settings"]
    F --> G["Execute rows in parallel"]
    G --> H["Call old API for each row"]
    G --> I["Call new API for same row"]
    H --> J["Compare same-row old/new results"]
    I --> J
    J --> K["Create QA-readable differences and raw DeepDiff"]
    K --> L["Show summary and save Excel report"]
```

## Architecture

```mermaid
flowchart LR
    UI["Tkinter Desktop UI\ntkinter_app.py"] --> Auth["Authentication\nsrc/api_tester/auth.py"]
    UI --> Templates["Template Builder\nsrc/api_tester/templates.py"]
    UI --> Runner["Execution Engine\nsrc/api_tester/execution.py"]
    Runner --> APIs["Old and New APIs"]
    Runner --> Compare["Comparison Engine\nsrc/api_tester/comparison.py"]
    Compare --> Reports["Report Builder\nsrc/api_tester/reports.py"]
    Auth --> Logs["Logging and Audit\nsrc/api_tester/logging_config.py"]
    Runner --> Logs
    UI --> Reports
    Tests["Unit Tests\ntests/"] --> Compare
```

## Setup

```bash
python -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
```

Tkinter ships with most Python installations. If your Python distribution does not include Tkinter, install the Tk package for your operating system.

## Run

```bash
python tkinter_app.py
```

## Test

```bash
pytest
```

## Excel Test Case Format

Every sheet includes these common columns:

- `TestcaseNumber`
- `oldendpoint`
- `newendpoint`
- `method`

All other non-empty columns are converted into the JSON request body for that row.

## Report

The Excel report includes:

- original testcase metadata
- request headers and body
- old and new status codes
- old and new responses
- performance timings
- status/response/performance comparison results
- `differences_summary` for QA review
- `differences_raw` for technical traceability
- summary counts including performance pass/fail

## License

This project is licensed under the MIT License. See [LICENSE](LICENSE).
