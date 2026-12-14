# Salesforce AI Test Creation Agent

**An AI-assisted Salesforce quality engineering proof of concept that connects Jira user stories, Gemini CLI workflows, test design, test data generation, and Playwright-based execution.**

[![Python](https://img.shields.io/badge/Python-3.10%2B-blue)](https://www.python.org/)
[![Playwright](https://img.shields.io/badge/Automation-Playwright-green)](https://playwright.dev/python/)
[![Pytest](https://img.shields.io/badge/Testing-Pytest-orange)](https://pytest.org/)
[![AI Workflow](https://img.shields.io/badge/AI-Gemini%20CLI-purple)](https://github.com/google-gemini/gemini-cli)

## Project overview

The project explores how a Salesforce QA workflow can be accelerated with AI-assisted requirement analysis and reusable automation.

Using a Salesforce Lead Management story as the working example, the workflow starts with a Jira-style user story, uses Gemini CLI custom commands to prepare test artefacts, and executes browser-based checks against Salesforce Lightning Experience.

> **Current scope:** AI-assisted generation workflows and a working Salesforce UI automation implementation. The repository does not yet claim fully autonomous end-to-end agent orchestration or unattended test generation.

## Workflow

```mermaid
flowchart TD
    A[Jira User Story] --> B[Story saved in stories/]
    B --> C[Gemini CLI: Generate Test Cases]
    C --> D[Reviewable Test Case Document]
    D --> E[Gemini CLI: Generate Test Data]
    E --> F[CSV Test Data]
    D --> G[Gemini CLI: Generate Playwright Script]
    F --> G
    G --> H[Review and refine automation]
    H --> I[Pytest + Playwright]
    I --> J[Salesforce Lightning]
    J --> K[Execution results and diagnostics]
```

## What is implemented

### 1. Jira-driven requirement workflow
- Uses a real Salesforce Lead Management requirement (KAN-4) as the sample input.
- Keeps the story in `stories/KAN-4.md`.
- Includes Gemini CLI custom commands for generating test cases, test data, and Playwright automation drafts.

### 2. AI-assisted test artefact generation
The custom commands under `.gemini/commands/qa/` provide reusable workflows:

| Command | Purpose |
|---|---|
| `/qa:testcases KAN-4` | Generate Salesforce test cases from a user story |
| `/qa:testdata KAN-4` | Generate CSV test data from the test case document |
| `/qa:automate KAN-4` | Generate a Python Playwright automation script from test cases and data |

Generated artefacts are intended to be reviewed and refined by the QA engineer before execution.

### 3. Salesforce business rule validation
The sample Salesforce configuration includes a Lead conversion rule:

- When Annual Revenue is **greater than $1,000,000**, Email is mandatory for conversion.
- Revenue at exactly **$1,000,000** does not trigger this condition.
- The rule is exercised through positive, negative, and boundary scenarios.

The validation rule itself is configured in the Salesforce org; this repository contains the test workflow and automation, not a deployable Salesforce metadata package.

### 4. Browser automation and engineering
- Python, Playwright Sync API, and Pytest.
- Page Object Model and reusable helper classes.
- Data-driven execution using CSV test data.
- Salesforce Lightning record creation and Lead conversion workflows.
- Validation of Account, Contact, and Opportunity outcomes during conversion.
- Per-test unique data suffixes to reduce collisions between runs.
- Cleanup helpers for records created during execution.
- Failure diagnostics through screenshots and DOM details written to the temporary directory.

## Automated test coverage

The current executable suite contains **8 test functions**, each tagged with its matching manual Test Case ID using a registered Pytest marker:

| Test | Scenario | Coverage |
|---|---|---|
| TC-KAN-4-01 | Create Lead with mandatory fields | Positive |
| TC-KAN-4-02 | Create Lead with all fields | Positive |
| TC-KAN-4-03 | Convert a qualified Lead | Positive; Account, Contact, Opportunity |
| TC-KAN-4-04 | Create Lead without Last Name | Negative validation |
| TC-KAN-4-05 | Create Lead without Company | Negative validation |
| TC-KAN-4-06 | Convert Lead above $1M without Email | Negative business-rule validation |
| TC-KAN-4-07 | $1M / $1,000,001 boundary and email retry | Boundary + positive/negative |
| TC-KAN-4-08 | Duplicate Account detection during conversion | Duplicate handling |

The complete manual steps and the Manual TC ID → automated test mapping are maintained in [artifacts/KAN-4-testcases.md](artifacts/KAN-4-testcases.md). Tests are tagged with `@pytest.mark.tc_id(...)` for traceability.

**Latest full-suite result recorded during development: `8 passed`.** Execution time in that run was approximately 5 minutes 12 seconds. Results depend on Salesforce org configuration, credentials, data, and environment.

## Technology stack

- **AI-assisted workflow:** Gemini CLI custom commands
- **Requirement source:** Jira story / Jira MCP-assisted workflow
- **Application under test:** Salesforce Lightning Experience (Sales Cloud)
- **Language:** Python
- **Automation:** Playwright
- **Test runner:** Pytest
- **Test data:** CSV
- **Development environment:** GitHub Codespaces

## Repository structure

```text
.
├── .gemini/
│   └── commands/qa/
│       ├── testcases.toml
│       ├── testdata.toml
│       └── automate.toml
├── stories/
│   └── KAN-4.md
├── artifacts/
│   ├── KAN-4-testcases.md
│   ├── KAN-4-testdata.csv
│   ├── conftest.py
│   └── test_KAN-4.py
├── GEMINI.md
└── README.md
```

## Run locally

### Prerequisites
- Python 3.10 or later
- Access to a Salesforce org with the required Lead, Account, Contact, and Opportunity permissions
- Gemini CLI for using the AI-assisted artefact-generation commands
- Jira access / Jira MCP connection if retrieving or working with live Jira content

### 1. Clone and install dependencies

```bash
git clone https://github.com/rishabhanand21/sfdc-qa-agent.git
cd sfdc-qa-agent

python -m venv .venv
source .venv/bin/activate   # Windows: .venv\\Scripts\\activate

pip install -r requirements.txt
playwright install chromium
```

### 2. Configure Salesforce access

Copy the template to a local `.env` file and fill in your own values (never commit `.env`):

```bash
cp .env.example .env
```

Then edit `.env`:

```env
SF_LOGIN_URL=https://your-salesforce-domain.my.salesforce.com
SF_USERNAME=your-salesforce-username
SF_PASSWORD=your-salesforce-password
```

Use credentials and an org that are authorized for testing. If the org enforces MFA/OTP, complete its approved verification flow. The test harness can reuse a local authenticated browser state file named `sf_auth.json` when available; that file is intentionally excluded from Git.

### 3. Execute the tests

```bash
pytest artifacts/test_KAN-4.py -v
```

For test discovery only:

```bash
pytest --collect-only -q
```

The Salesforce org must contain the required validation rule and duplicate-management configuration for the corresponding scenarios to pass.

## Security notes

- Never commit `.env`, passwords, access tokens, cookies, or `sf_auth.json`.
- Use a dedicated test org and non-production test data wherever possible.
- Use test accounts with only the permissions needed for the scenarios.
- Review generated AI artefacts before running them against an org.

## Roadmap

- Strengthen the requirement-to-test traceability between Jira stories, acceptance criteria, test cases, and automation.
- Improve structured test generation and validation before code generation.
- Add execution reporting and richer quality insights.
- Expand reusable Salesforce object and workflow coverage.
- Explore more autonomous orchestration while retaining human review and approval.

## Author's note

This is a hands-on proof of concept built to explore practical applications of generative AI in Salesforce Quality Engineering. The focus is on connecting requirement understanding, test design, data preparation, and real browser execution—not presenting a conventional UI script collection as a fully autonomous agent.
