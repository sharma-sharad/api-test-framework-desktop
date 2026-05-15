# Architecture

## Components

```mermaid
flowchart LR
    UI["Tkinter Desktop UI"] --> Auth["Auth Module"]
    UI --> Templates["Template Module"]
    UI --> Execution["Execution Engine"]
    Execution --> OldAPI["Old API"]
    Execution --> NewAPI["New API"]
    Execution --> Compare["Comparison Engine"]
    Compare --> Report["Report Builder"]
    Auth --> Audit["Logging and Audit Trail"]
    Execution --> Audit
    Report --> UI
```

## Module Responsibilities

| Module | Responsibility |
| --- | --- |
| `tkinter_app.py` | Tkinter tabs, forms, file upload, report save, comparison lab |
| `src/api_tester/auth.py` | Authentication request and `sessionID` extraction |
| `src/api_tester/templates.py` | Supported sheets and Excel template generation |
| `src/api_tester/execution.py` | Row parsing, request creation, parallel old/new API execution |
| `src/api_tester/comparison.py` | Status, response, performance, and DeepDiff-based nested JSON comparison |
| `src/api_tester/reports.py` | Excel report and summary generation |
| `src/api_tester/ssl_config.py` | SSL verification and custom CA bundle option handling |
| `src/api_tester/logging_config.py` | Application logging and JSONL audit trail |
| `tests/` | Automated validation of comparison behavior |

## Execution Model

The execution engine uses `ThreadPoolExecutor` to process test case rows in parallel. Each row is self-contained, so old and new endpoint calls are compared only within the same row and same `TestcaseNumber`.

Response comparison is powered by DeepDiff so nested dictionaries and arrays are reported with precise paths. The report includes a QA-friendly `differences_summary` column and a technical `differences_raw` column. The summary uses old API/new API language and describes array entries as records, for example: `For claim > payments > record 1, field amount changed from 40 in old API to 50 in new API.` The UI also provides an option to ignore array order when order is not meaningful for a particular API.

## Audit Trail

Audit events are written to `logs/audit_trail.jsonl`. Events include authentication start/success, execution start/completion, and testcase start/completion. Runtime logs are written to `logs/api_testing.log`.
