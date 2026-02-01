# E2E Testing Agents

An autonomous E2E testing system built with **LangGraph** agents and **Playwright**. The system reads user stories from Jira, generates test cases using AI, syncs them to Xray, creates Playwright tests, executes them, and uploads results back to Xray.

## Features

- **Jira Integration** - Fetches user stories and acceptance criteria from Jira
- **AI-Powered Test Generation** - Uses Claude to generate comprehensive test cases
- **Xray Sync** - Creates and manages tests in Xray Test Management
- **Playwright Test Authoring** - Automatically generates Playwright test code
- **Test Execution** - Runs tests and collects results
- **Results Upload** - Uploads execution results to Xray
- **Summary Reports** - Generates human-readable test summaries

## Architecture

### System Overview

```
                              ┌──────────────────────────────────────────┐
                              │           EXTERNAL SERVICES              │
                              ├──────────────────────────────────────────┤
                              │  ┌────────┐  ┌────────┐  ┌────────────┐  │
                              │  │  JIRA  │  │  XRAY  │  │  CLAUDE AI │  │
                              │  │ Cloud  │  │ Cloud  │  │ (Anthropic)│  │
                              │  └───┬────┘  └───┬────┘  └─────┬──────┘  │
                              └──────┼──────────┼─────────────┼─────────┘
                                     │          │             │
┌────────────────────────────────────┼──────────┼─────────────┼──────────────────────────────────┐
│                                    │          │             │                                  │
│                           L A N G G R A P H   W O R K F L O W                                  │
│                                    │          │             │                                  │
│  ┌─────────────────────────────────┼──────────┼─────────────┼─────────────────────────────┐   │
│  │                                 ▼          │             │                             │   │
│  │  ┌─────────────────────────────────────────┴─────────────┴─────────────────────────┐  │   │
│  │  │                           SHARED WORKFLOW STATE                                  │  │   │
│  │  │  issue_key | jira_issue | test_cases | xray_keys | test_file | results | summary │  │   │
│  │  └─────────────────────────────────────────────────────────────────────────────────┘  │   │
│  │         │             │            │           │           │          │               │   │
│  └─────────┼─────────────┼────────────┼───────────┼───────────┼──────────┼───────────────┘   │
│            │             │            │           │           │          │                   │
│            ▼             ▼            ▼           ▼           ▼          ▼                   │
│  ┌──────────────────────────────────────────────────────────────────────────────────────┐   │
│  │                                                                                      │   │
│  │   ┌───────────┐      ┌───────────┐      ┌───────────┐      ┌───────────┐             │   │
│  │   │   JIRA    │      │ TEST CASE │      │   XRAY    │      │PLAYWRIGHT │             │   │
│  │   │ INGESTION │─────►│GENERATION │─────►│MANAGEMENT │─────►│ AUTHORING │             │   │
│  │   │   AGENT   │      │   AGENT   │      │   AGENT   │      │   AGENT   │             │   │
│  │   └───────────┘      └───────────┘      └───────────┘      └───────────┘             │   │
│  │        │                   │                  │                  │                   │   │
│  │        │ JiraIssue        │ TestCaseSet      │ XrayTestKeys     │ test_file_path    │   │
│  │        │                  │                  │                  │                   │   │
│  │        │                  │                  │                  ▼                   │   │
│  │        │                  │                  │           ┌───────────┐              │   │
│  │        │                  │                  │           │   TEST    │              │   │
│  │        │                  │                  │           │ EXECUTION │              │   │
│  │        │                  │                  │           │   AGENT   │              │   │
│  │        │                  │                  │           └───────────┘              │   │
│  │        │                  │                  │                  │                   │   │
│  │        │                  │                  │                  │ ExecutionResult   │   │
│  │        │                  │                  │                  ▼                   │   │
│  │        │                  │                  │           ┌───────────┐              │   │
│  │        │                  │                  └──────────►│   XRAY    │              │   │
│  │        │                  │                              │  RESULTS  │              │   │
│  │        │                  │                              │   AGENT   │              │   │
│  │        │                  │                              └───────────┘              │   │
│  │        │                  │                                    │                    │   │
│  │        │                  │                                    │ execution_key      │   │
│  │        │                  │                                    ▼                    │   │
│  │        │                  │                              ┌───────────┐              │   │
│  │        └──────────────────┴─────────────────────────────►│  SUMMARY  │              │   │
│  │                                                          │ REPORTING │              │   │
│  │                                                          │   AGENT   │              │   │
│  │                                                          └───────────┘              │   │
│  │                                                                │                    │   │
│  │                                                                ▼                    │   │
│  │                                                          Human-Readable            │   │
│  │                                                             Summary                │   │
│  │                                                                                    │   │
│  └────────────────────────────────────────────────────────────────────────────────────┘   │
│                                                                                            │
└────────────────────────────────────────────────────────────────────────────────────────────┘
```

### Agent-to-Agent Data Flow

```
┌─────────────────┐
│  User Input:    │
│  Issue Key      │
│  (e.g., XT-29)  │
└────────┬────────┘
         │
         ▼
┌─────────────────────────────────────────────────────────────────────────────────────────┐
│ AGENT 1: JIRA INGESTION                                                                 │
│ ─────────────────────                                                                   │
│ Input:  issue_key                                                                       │
│ Action: Fetch issue from Jira REST API                                                  │
│ Output: JiraIssue {key, summary, description, acceptance_criteria[], labels, priority}  │
└────────────────────────────────────────────┬────────────────────────────────────────────┘
                                             │
                                             ▼
┌─────────────────────────────────────────────────────────────────────────────────────────┐
│ AGENT 2: TEST CASE GENERATION                                                           │
│ ──────────────────────────────                                                          │
│ Input:  JiraIssue (acceptance_criteria)                                                 │
│ Action: Claude AI generates test cases from acceptance criteria                         │
│ Output: TestCaseSet {test_cases[]: {title, preconditions, steps[], expected_result}}    │
└────────────────────────────────────────────┬────────────────────────────────────────────┘
                                             │
                                             ▼
┌─────────────────────────────────────────────────────────────────────────────────────────┐
│ AGENT 3: XRAY MANAGEMENT                                                                │
│ ────────────────────────                                                                │
│ Input:  TestCaseSet, JiraIssue                                                          │
│ Action: Create Test issues in Xray via GraphQL API                                      │
│ Output: xray_test_keys[] (e.g., ["XT-30", "XT-31", "XT-32", ...])                        │
└────────────────────────────────────────────┬────────────────────────────────────────────┘
                                             │
                                             ▼
┌─────────────────────────────────────────────────────────────────────────────────────────┐
│ AGENT 4: PLAYWRIGHT AUTHORING                                                           │
│ ─────────────────────────────                                                           │
│ Input:  TestCaseSet, JiraIssue                                                          │
│ Action: Claude AI generates Playwright TypeScript test code                             │
│ Output: test_file_path (e.g., "tests/xt_29.spec.ts")                                    │
└────────────────────────────────────────────┬────────────────────────────────────────────┘
                                             │
                                             ▼
┌─────────────────────────────────────────────────────────────────────────────────────────┐
│ AGENT 5: TEST EXECUTION                                                                 │
│ ───────────────────────                                                                 │
│ Input:  test_file_path                                                                  │
│ Action: Run `npx playwright test` and parse JSON results                                │
│ Output: ExecutionResult {total, passed, failed, skipped, test_results[]}                │
└────────────────────────────────────────────┬────────────────────────────────────────────┘
                                             │
                                             ▼
┌─────────────────────────────────────────────────────────────────────────────────────────┐
│ AGENT 6: XRAY RESULTS                                                                   │
│ ─────────────────────                                                                   │
│ Input:  ExecutionResult, xray_test_keys, JiraIssue                                      │
│ Action: Create Test Execution in Xray, upload test run statuses                         │
│ Output: execution_key (e.g., "XT-50")                                                   │
└────────────────────────────────────────────┬────────────────────────────────────────────┘
                                             │
                                             ▼
┌─────────────────────────────────────────────────────────────────────────────────────────┐
│ AGENT 7: SUMMARY REPORTING                                                              │
│ ──────────────────────────                                                              │
│ Input:  JiraIssue, TestCaseSet, ExecutionResult, execution_key                          │
│ Action: Generate human-readable summary with pass/fail statistics                       │
│ Output: summary (formatted text report)                                                 │
└────────────────────────────────────────────┬────────────────────────────────────────────┘
                                             │
                                             ▼
┌─────────────────┐
│  Final Output:  │
│  Test Summary   │
│  & Xray Links   │
└─────────────────┘
```

### LangGraph State Machine

```
                                    START
                                      │
                                      ▼
                            ┌─────────────────┐
                            │ jira_ingestion  │
                            └────────┬────────┘
                                     │
                         ┌───────────┴───────────┐
                         ▼                       ▼
                    [success]               [failure]
                         │                       │
                         ▼                       ▼
              ┌─────────────────┐          ┌─────────┐
              │ test_generation │          │  END    │
              └────────┬────────┘          └─────────┘
                       │
           ┌───────────┴───────────┐
           ▼                       ▼
      [success]               [failure]
           │                       │
           ▼                       ▼
  ┌─────────────────┐        ┌───────────────────┐
  │ xray_management │        │ summary_reporting │──► END
  └────────┬────────┘        └───────────────────┘
           │
           ▼
┌─────────────────────┐
│ playwright_authoring│
└──────────┬──────────┘
           │
           ▼
  ┌─────────────────┐
  │ test_execution  │
  └────────┬────────┘
           │
           ▼
   ┌──────────────┐
   │ xray_results │
   └───────┬──────┘
           │
           ▼
┌───────────────────┐
│ summary_reporting │
└─────────┬─────────┘
          │
          ▼
         END
```

For detailed architecture documentation, see [docs/architecture.md](docs/architecture.md).

## Prerequisites

- Python 3.11+
- Node.js 18+
- Jira Cloud account
- Xray Cloud (installed in Jira)
- Anthropic API key

## Installation

### 1. Clone and Install Python Dependencies

```bash
cd e2e-testing-agents
pip install -r requirements.txt
```

### 2. Install Node Dependencies and Playwright

```bash
npm install
npx playwright install chromium
```

### 3. Configure Environment Variables

Copy `.env.example` to `.env` and fill in your credentials:

```env
# Jira
JIRA_BASE_URL=https://your-instance.atlassian.net
JIRA_EMAIL=your-email@example.com
JIRA_API_TOKEN=your-jira-api-token
JIRA_PROJECT_KEY=YOUR_PROJECT

# Xray
XRAY_BASE_URL=https://your-instance.atlassian.net/
XRAY_CLIENT_ID=your-xray-client-id
XRAY_CLIENT_SECRET=your-xray-client-secret

# Playwright
BASE_URL=https://your-app-url.com/

# Anthropic
ANTHROPIC_API_KEY=your-anthropic-api-key
```

#### Getting API Credentials

**Jira API Token:**
1. Go to https://id.atlassian.com/manage-profile/security/api-tokens
2. Create a new API token

**Xray API Credentials:**
1. Go to your Jira instance → Apps → Xray → API Keys
2. Or visit: `https://your-instance.atlassian.net/plugins/servlet/ac/com.xpandit.plugins.xray/api-keys`
3. Generate a new Client ID and Client Secret

**Anthropic API Key:**
1. Go to https://console.anthropic.com/
2. Create an API key

## Usage

### Run the Agent

python3 -m venv .venv
source .venv/bin/activate

Process a Jira issue through the full E2E testing workflow:

```bash
python -m src.main ISSUE-KEY
```

With verbose output:

```bash
python -m src.main ISSUE-KEY -v
```

### Example

```bash
python3 -m src.main XT-29 -v
```

This will:
1. Fetch issue XT-29 from Jira
2. Extract acceptance criteria
3. Generate test cases using AI
4. Create tests in Xray
5. Generate Playwright test file
6. Execute tests
7. Upload results to Xray
8. Display summary report

### Run Tests Manually

Run all tests:

```bash
npx playwright test
```

Run specific test file:

```bash
npx playwright test tests/xt_29.spec.ts
```

Run in headed mode (visible browser):

```bash
npx playwright test --headed
```

View test report:

```bash
npx playwright show-report
```

## Project Structure

```
e2e-testing-agents/
├── src/
│   ├── agents/                 # LangGraph agents
│   │   ├── jira_ingestion.py   # Fetches Jira issues
│   │   ├── test_case_generation.py  # AI test case generation
│   │   ├── xray_management.py  # Xray test sync
│   │   ├── playwright_authoring.py  # Test code generation
│   │   ├── test_execution.py   # Runs Playwright tests
│   │   ├── xray_results.py     # Uploads results to Xray
│   │   └── summary_reporting.py # Generates reports
│   ├── models/                 # Pydantic data models
│   │   ├── jira.py
│   │   ├── test_case.py
│   │   ├── execution.py
│   │   └── state.py
│   ├── tools/                  # MCP tools
│   │   ├── jira_tool.py
│   │   ├── xray_tool.py
│   │   ├── filesystem_tool.py
│   │   └── shell_tool.py
│   ├── workflow/               # LangGraph orchestration
│   │   └── graph.py
│   ├── config.py               # Configuration management
│   └── main.py                 # CLI entry point
├── tests/                      # Generated Playwright tests
├── playwright.config.ts        # Playwright configuration
├── package.json
├── requirements.txt
├── pyproject.toml
└── .env                        # Environment variables
```

## Workflow Details

### 1. Jira Ingestion Agent

Fetches user story details from Jira REST API:
- Summary and description
- Acceptance criteria (extracted from description)
- Labels and priority

### 2. Test Case Generation Agent

Uses Claude AI to convert acceptance criteria into test cases:
- Creates positive, negative, and edge case tests
- Uses Gherkin-style naming
- Includes preconditions, steps, and expected results

### 3. Xray Management Agent

Syncs generated test cases to Xray:
- Creates Test issues in Jira via Xray GraphQL API
- Maps test cases to Xray test keys
- Supports manual test type with steps

### 4. Playwright Authoring Agent

Generates Playwright test code using Claude AI:
- TypeScript with @playwright/test
- Uses stable selectors (data-testid, roles, text)
- Includes proper assertions and waits

### 5. Test Execution Agent

Runs Playwright tests and collects results:
- Executes via `npx playwright test`
- Parses JSON reporter output
- Maps results to test cases

### 6. Xray Results Agent

Uploads execution results to Xray:
- Creates Test Execution issue
- Updates test run statuses (PASS/FAIL/SKIP)
- Includes error messages and comments

### 7. Summary Reporting Agent

Generates human-readable summary:
- Total/passed/failed/skipped counts
- Pass rate percentage
- Failed test details with errors
- Coverage analysis

## Configuration

### Playwright Config

Edit `playwright.config.ts` to customize:

```typescript
export default defineConfig({
  testDir: './tests',
  baseURL: process.env.BASE_URL,
  // ... other options
});
```

### Test Generation

The AI agents use Claude to generate tests. You can customize the prompts in:
- `src/agents/test_case_generation.py` - Test case generation prompt
- `src/agents/playwright_authoring.py` - Playwright code generation prompt

## Troubleshooting

### Common Issues

**Jira 404 Error:**
- Verify `JIRA_BASE_URL` doesn't have `/jira` suffix
- Check that the issue key exists

**Xray 401 Unauthorized:**
- Regenerate Xray API credentials
- Ensure credentials have correct permissions

**Anthropic API Error:**
- Verify `ANTHROPIC_API_KEY` is set correctly
- Check API key has sufficient credits

**Tests Fail:**
- The generated tests may need adjustment for your specific application
- Review selectors and assertions in generated test files

### Debug Mode

Run with verbose output to see detailed information:

```bash
python -m src.main ISSUE-KEY -v
```

## License

MIT

## Contributing

1. Fork the repository
2. Create a feature branch
3. Make your changes
4. Submit a pull request
# e2e-testing-agents
