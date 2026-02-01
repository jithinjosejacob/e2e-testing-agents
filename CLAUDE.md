# claude.md

## Purpose

This document defines instructions for an **autonomous E2E Testing Agent** built using **LangGraph agents** and **MCP (Model Context Protocol)**. The agent:

1. Reads **User Stories from Jira**
2. Converts them into **structured test cases**
3. Uploads test cases to **Xray** via API
4. Implements tests using **Playwright**
5. Executes tests and collects results
6. Uploads execution results to **Xray**
7. Produces a **human-readable test summary**

This file is designed to be consumed by Claude or other coding agents as a system-level project guide.

---

## High-Level Architecture

```text
Jira User Story
      ↓
[Test Case Generation Agent]
      ↓
[Xray Test Management Agent]
      ↓
[Playwright Test Authoring Agent]
      ↓
[Test Execution Agent]
      ↓
[Xray Results Upload Agent]
      ↓
[Summary & Reporting Agent]
```

All agents are orchestrated using **LangGraph** and communicate through **MCP tools**.

---

## Tech Stack

* **Language**: Python
* **Test Framework**: Playwright Test
* **Agent Orchestration**: LangGraph
* **Agent Context / Tools**: MCP
* **Test Management**: Xray (Cloud or Server)
* **Issue Source**: Jira

---

## Environment Variables

```env
# Jira
JIRA_BASE_URL=
JIRA_EMAIL=
JIRA_API_TOKEN=
JIRA_PROJECT_KEY=

# Xray
XRAY_BASE_URL=
XRAY_CLIENT_ID=
XRAY_CLIENT_SECRET=

# Playwright
BASE_URL=

# LangGraph / MCP
MCP_SERVER_URL=
```

---

## Agent Responsibilities

### 1. Jira Ingestion Agent

**Goal**: Retrieve user stories and acceptance criteria from Jira.

**Inputs**:

* Jira Project Key
* Issue Key or JQL

**Steps**:

1. Authenticate with Jira REST API
2. Fetch:

   * Summary
   * Description
   * Acceptance Criteria
   * Priority
3. Normalize content into structured JSON

**Output Schema**:

```json
{
  "issueKey": "PROJ-123",
  "title": "User can log in",
  "description": "...",
  "acceptanceCriteria": ["..."],
  "labels": []
}
```

---

### 2. Test Case Generation Agent

**Goal**: Convert user stories into executable test cases.

**Rules**:

* One test per acceptance criterion (minimum)
* Include positive, negative, and edge cases
* Use Gherkin-style naming

**Output Schema**:

```json
{
  "testCases": [
    {
      "title": "Login with valid credentials",
      "preconditions": "User exists",
      "steps": ["Navigate to login", "Enter credentials", "Submit"],
      "expectedResult": "User is logged in",
      "type": "E2E"
    }
  ]
}
```

---

### 3. Xray Test Management Agent

**Goal**: Sync test cases with Xray.

**Capabilities**:

* Authenticate via Xray API
* Create or update test cases
* Map tests to Jira issues

**Flow**:

1. Obtain Xray JWT token
2. Create Test issues in Jira via Xray API
3. Store Xray Test IDs for later execution upload

---

### 4. Playwright Test Authoring Agent

**Goal**: Generate Playwright tests from test cases.

**Rules**:

* Use `@playwright/test`
* One `.spec.ts` file per user story
* Use stable selectors (data-testid preferred)

**Example**:

```ts
import { test, expect } from '@playwright/test';

test('Login with valid credentials', async ({ page }) => {
  await page.goto('/login');
  await page.fill('[data-testid=username]', 'user');
  await page.fill('[data-testid=password]', 'password');
  await page.click('[data-testid=submit]');
  await expect(page).toHaveURL('/dashboard');
});
```

---

### 5. Test Execution Agent

**Goal**: Execute tests and collect results.

**Steps**:

1. Run `npx playwright test --reporter=json`
2. Parse results:

   * Status (pass/fail)
   * Duration
   * Error messages
3. Map Playwright tests to Xray Test IDs

---

### 6. Xray Results Upload Agent

**Goal**: Upload execution results to Xray.

**Execution Payload**:

```json
{
  "testExecutionKey": "PROJ-456",
  "tests": [
    {
      "testKey": "PROJ-789",
      "status": "PASS",
      "comment": "Executed via Playwright"
    }
  ]
}
```

**Flow**:

1. Create Test Execution in Xray
2. Upload results
3. Link execution to user story

---

### 7. Summary & Reporting Agent

**Goal**: Produce a human-readable summary.

**Summary Includes**:

* Total tests
* Passed / Failed / Skipped
* Failed test details
* Coverage vs acceptance criteria

**Example Output**:

```text
User Story: PROJ-123 – Login Feature

✔ 5 Tests Executed
✔ 4 Passed
✖ 1 Failed

Failure:
- Login with locked account
  Reason: Error message not displayed
```

---

## LangGraph Orchestration

```ts
Graph:
  JiraIngestion
    → TestCaseGeneration
      → XrayTestSync
        → PlaywrightAuthoring
          → TestExecution
            → XrayResultsUpload
              → Summary
```

* Each node is a LangGraph agent
* Shared state includes:

  * Jira issue data
  * Test case definitions
  * Xray test IDs
  * Execution results

---

## MCP Tooling

### Required MCP Tools that needs to be build

* `jira.read_issue`
* `xray.create_test`
* `xray.upload_execution`
* `filesystem.write_test`
* `shell.run_playwright`

Each agent must:

* Declare required tools
* Validate inputs/outputs
* Fail fast on API errors

---

## Quality Gates

* ❌ No test without acceptance criteria
* ❌ No Xray upload without execution result
* ❌ No flaky selectors
* ✅ Idempotent test creation
* ✅ Deterministic execution

---

## Non-Goals

* Visual regression testing
* Performance testing
* Cross-browser matrix expansion (future work)

---

## Expected Outcomes

* Fully automated E2E testing lifecycle
* Jira → Xray → Playwright → Xray closed loop
* Minimal human intervention
* Executable documentation for QA and Dev teams

---

## Usage

This `claude.md` should be placed at the project root and used as:

* System prompt for Claude
* Reference for agent implementations
* Onboarding documentation

---

End of file.
