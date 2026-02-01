# E2E Testing Agents - Architecture

## High-Level Agent Interaction Diagram

```
┌─────────────────────────────────────────────────────────────────────────────────────┐
│                              EXTERNAL SYSTEMS                                        │
├─────────────────────────────────────────────────────────────────────────────────────┤
│  ┌─────────────┐    ┌─────────────┐    ┌─────────────┐    ┌─────────────┐           │
│  │    JIRA     │    │    XRAY     │    │   CLAUDE    │    │ PLAYWRIGHT  │           │
│  │   Cloud     │    │   Cloud     │    │     AI      │    │   Browser   │           │
│  └──────┬──────┘    └──────┬──────┘    └──────┬──────┘    └──────┬──────┘           │
└─────────┼──────────────────┼──────────────────┼──────────────────┼──────────────────┘
          │                  │                  │                  │
          ▼                  ▼                  ▼                  ▼
┌─────────────────────────────────────────────────────────────────────────────────────┐
│                                MCP TOOLS LAYER                                       │
├─────────────────────────────────────────────────────────────────────────────────────┤
│  ┌─────────────┐    ┌─────────────┐    ┌─────────────┐    ┌─────────────┐           │
│  │  JiraTool   │    │  XrayTool   │    │ FilesysTool │    │  ShellTool  │           │
│  │             │    │             │    │             │    │             │           │
│  │ •read_issue │    │•create_test │    │•write_test  │    │•run_playwrt │           │
│  │             │    │•upload_exec │    │•read_test   │    │•install     │           │
│  └──────┬──────┘    └──────┬──────┘    └──────┬──────┘    └──────┬──────┘           │
└─────────┼──────────────────┼──────────────────┼──────────────────┼──────────────────┘
          │                  │                  │                  │
          ▼                  ▼                  ▼                  ▼
┌─────────────────────────────────────────────────────────────────────────────────────┐
│                              LANGGRAPH AGENTS                                        │
├─────────────────────────────────────────────────────────────────────────────────────┤
│                                                                                      │
│   ┌──────────────────┐                                                               │
│   │  JIRA INGESTION  │ ◄─── Entry Point                                              │
│   │      AGENT       │                                                               │
│   │                  │  • Fetches user story from Jira                               │
│   │  Uses: JiraTool  │  • Extracts acceptance criteria                               │
│   └────────┬─────────┘  • Outputs: JiraIssue                                         │
│            │                                                                         │
│            ▼                                                                         │
│   ┌──────────────────┐                                                               │
│   │  TEST CASE GEN   │                                                               │
│   │      AGENT       │                                                               │
│   │                  │  • Generates test cases from AC                               │
│   │  Uses: Claude AI │  • Creates positive/negative/edge cases                       │
│   └────────┬─────────┘  • Outputs: TestCaseSet                                       │
│            │                                                                         │
│            ▼                                                                         │
│   ┌──────────────────┐                                                               │
│   │  XRAY MANAGEMENT │                                                               │
│   │      AGENT       │                                                               │
│   │                  │  • Creates tests in Xray                                      │
│   │  Uses: XrayTool  │  • Maps test cases to Xray keys                               │
│   └────────┬─────────┘  • Outputs: xray_test_keys[]                                  │
│            │                                                                         │
│            ▼                                                                         │
│   ┌──────────────────┐                                                               │
│   │   PLAYWRIGHT     │                                                               │
│   │  AUTHORING AGENT │                                                               │
│   │                  │  • Generates Playwright test code                             │
│   │  Uses: Claude AI │  • Writes .spec.ts file                                       │
│   │      + FilesysTool│  • Outputs: test_file_path                                   │
│   └────────┬─────────┘                                                               │
│            │                                                                         │
│            ▼                                                                         │
│   ┌──────────────────┐                                                               │
│   │  TEST EXECUTION  │                                                               │
│   │      AGENT       │                                                               │
│   │                  │  • Runs Playwright tests                                      │
│   │  Uses: ShellTool │  • Parses JSON results                                        │
│   └────────┬─────────┘  • Outputs: ExecutionResult                                   │
│            │                                                                         │
│            ▼                                                                         │
│   ┌──────────────────┐                                                               │
│   │   XRAY RESULTS   │                                                               │
│   │      AGENT       │                                                               │
│   │                  │  • Creates Test Execution in Xray                             │
│   │  Uses: XrayTool  │  • Uploads test results                                       │
│   └────────┬─────────┘  • Outputs: execution_key                                     │
│            │                                                                         │
│            ▼                                                                         │
│   ┌──────────────────┐                                                               │
│   │     SUMMARY      │                                                               │
│   │  REPORTING AGENT │ ◄─── Exit Point                                               │
│   │                  │                                                               │
│   │  Uses: State     │  • Generates human-readable summary                           │
│   └──────────────────┘  • Outputs: summary                                           │
│                                                                                      │
└─────────────────────────────────────────────────────────────────────────────────────┘
```

## Shared State Flow

```
┌─────────────────────────────────────────────────────────────────────────────────────┐
│                            WORKFLOW STATE (TypedDict)                                │
├─────────────────────────────────────────────────────────────────────────────────────┤
│                                                                                      │
│  ┌─────────────┐      ┌─────────────┐      ┌─────────────┐      ┌─────────────┐     │
│  │  issue_key  │ ───► │ jira_issue  │ ───► │test_case_set│ ───► │xray_test_keys│    │
│  │   (input)   │      │             │      │             │      │             │     │
│  └─────────────┘      └─────────────┘      └─────────────┘      └─────────────┘     │
│         │                    │                    │                    │            │
│         │                    │                    │                    │            │
│         ▼                    ▼                    ▼                    ▼            │
│  ┌─────────────┐      ┌─────────────┐      ┌─────────────┐      ┌─────────────┐     │
│  │   errors[]  │ ◄─── │test_file_   │ ◄─── │ execution_  │ ◄─── │ execution_  │     │
│  │             │      │   path      │      │   result    │      │    key      │     │
│  └─────────────┘      └─────────────┘      └─────────────┘      └─────────────┘     │
│         │                                                              │            │
│         │                                                              │            │
│         ▼                                                              ▼            │
│  ┌─────────────────────────────────────────────────────────────────────────────┐   │
│  │                              summary (output)                                │   │
│  └─────────────────────────────────────────────────────────────────────────────┘   │
│                                                                                      │
└─────────────────────────────────────────────────────────────────────────────────────┘
```

## LangGraph Workflow

```
                              ┌─────────────────┐
                              │      START      │
                              └────────┬────────┘
                                       │
                                       ▼
                              ┌─────────────────┐
                              │ jira_ingestion  │
                              └────────┬────────┘
                                       │
                          ┌────────────┴────────────┐
                          │                         │
                     [success]                  [failed]
                          │                         │
                          ▼                         │
                 ┌─────────────────┐                │
                 │test_case_gen    │                │
                 └────────┬────────┘                │
                          │                         │
                     ┌────┴────┐                    │
                     │         │                    │
                [success]  [failed]                 │
                     │         │                    │
                     ▼         │                    │
            ┌─────────────────┐│                    │
            │   xray_sync     ││                    │
            └────────┬────────┘│                    │
                     │         │                    │
                ┌────┴────┐    │                    │
                │         │    │                    │
           [success]  [failed] │                    │
                │         │    │                    │
                ▼         │    │                    │
       ┌─────────────────┐│    │                    │
       │playwright_author││    │                    │
       └────────┬────────┘│    │                    │
                │         │    │                    │
           ┌────┴────┐    │    │                    │
           │         │    │    │                    │
      [success]  [failed] │    │                    │
           │         │    │    │                    │
           ▼         │    │    │                    │
  ┌─────────────────┐│    │    │                    │
  │ test_execution  ││    │    │                    │
  └────────┬────────┘│    │    │                    │
           │         │    │    │                    │
      ┌────┴────┐    │    │    │                    │
      │         │    │    │    │                    │
 [success]  [failed] │    │    │                    │
      │         │    │    │    │                    │
      ▼         │    │    │    │                    │
┌─────────────────┐  │    │    │                    │
│  xray_upload    │  │    │    │                    │
└────────┬────────┘  │    │    │                    │
         │           │    │    │                    │
         └───────────┴────┴────┴────────────────────┤
                                                    │
                                                    ▼
                                           ┌─────────────────┐
                                           │     summary     │
                                           └────────┬────────┘
                                                    │
                                                    ▼
                                           ┌─────────────────┐
                                           │       END       │
                                           └─────────────────┘
```

## Data Flow Between Agents

```
┌───────────────────────────────────────────────────────────────────────────────────┐
│                                                                                    │
│  AGENT 1: Jira Ingestion                                                           │
│  ┌─────────────────────────────────────────────────────────────────────────────┐  │
│  │ Input:  issue_key: "XT-29"                                                  │  │
│  │ Output: jira_issue: {                                                       │  │
│  │           issue_key: "XT-29",                                               │  │
│  │           title: "User can login...",                                       │  │
│  │           acceptance_criteria: ["User can navigate...", "User can enter..."]│  │
│  │         }                                                                   │  │
│  └─────────────────────────────────────────────────────────────────────────────┘  │
│                                         │                                          │
│                                         ▼                                          │
│  AGENT 2: Test Case Generation                                                     │
│  ┌─────────────────────────────────────────────────────────────────────────────┐  │
│  │ Input:  jira_issue                                                          │  │
│  │ Output: test_case_set: {                                                    │  │
│  │           issue_key: "XT-29",                                               │  │
│  │           test_cases: [                                                     │  │
│  │             { title: "Login with valid credentials", steps: [...] },        │  │
│  │             { title: "Login with invalid password", steps: [...] },         │  │
│  │             ...                                                             │  │
│  │           ]                                                                 │  │
│  │         }                                                                   │  │
│  └─────────────────────────────────────────────────────────────────────────────┘  │
│                                         │                                          │
│                                         ▼                                          │
│  AGENT 3: Xray Management                                                          │
│  ┌─────────────────────────────────────────────────────────────────────────────┐  │
│  │ Input:  test_case_set                                                       │  │
│  │ Output: xray_test_keys: ["XT-30", "XT-31", "XT-32", ...]                    │  │
│  │         test_case_set: (updated with xray_test_key per test)                │  │
│  └─────────────────────────────────────────────────────────────────────────────┘  │
│                                         │                                          │
│                                         ▼                                          │
│  AGENT 4: Playwright Authoring                                                     │
│  ┌─────────────────────────────────────────────────────────────────────────────┐  │
│  │ Input:  test_case_set, jira_issue                                           │  │
│  │ Output: test_file_path: "/tests/xt_29.spec.ts"                              │  │
│  │         (writes TypeScript test file to disk)                               │  │
│  └─────────────────────────────────────────────────────────────────────────────┘  │
│                                         │                                          │
│                                         ▼                                          │
│  AGENT 5: Test Execution                                                           │
│  ┌─────────────────────────────────────────────────────────────────────────────┐  │
│  │ Input:  test_file_path, test_case_set                                       │  │
│  │ Output: execution_result: {                                                 │  │
│  │           total_tests: 12,                                                  │  │
│  │           passed_tests: 10,                                                 │  │
│  │           failed_tests: 2,                                                  │  │
│  │           test_results: [{ test_key: "XT-30", status: "PASS" }, ...]        │  │
│  │         }                                                                   │  │
│  └─────────────────────────────────────────────────────────────────────────────┘  │
│                                         │                                          │
│                                         ▼                                          │
│  AGENT 6: Xray Results                                                             │
│  ┌─────────────────────────────────────────────────────────────────────────────┐  │
│  │ Input:  execution_result, xray_test_keys                                    │  │
│  │ Output: execution_key: "XT-100"                                             │  │
│  │         (uploads results to Xray)                                           │  │
│  └─────────────────────────────────────────────────────────────────────────────┘  │
│                                         │                                          │
│                                         ▼                                          │
│  AGENT 7: Summary Reporting                                                        │
│  ┌─────────────────────────────────────────────────────────────────────────────┐  │
│  │ Input:  entire state (all previous outputs)                                 │  │
│  │ Output: summary: "User Story: XT-29\n✓ 10 Passed\n✗ 2 Failed\n..."          │  │
│  └─────────────────────────────────────────────────────────────────────────────┘  │
│                                                                                    │
└───────────────────────────────────────────────────────────────────────────────────┘
```

## Component Interaction Matrix

| Agent | Jira API | Xray API | Claude AI | Filesystem | Shell |
|-------|----------|----------|-----------|------------|-------|
| Jira Ingestion | ✓ Read | | | | |
| Test Case Gen | | | ✓ Generate | | |
| Xray Management | | ✓ Create | | | |
| Playwright Author | | | ✓ Generate | ✓ Write | |
| Test Execution | | | | ✓ Read | ✓ Run |
| Xray Results | | ✓ Upload | | | |
| Summary Report | | | | | |

## Error Handling Flow

```
┌─────────────────────────────────────────────────────────────────────────────────────┐
│                              ERROR HANDLING                                          │
├─────────────────────────────────────────────────────────────────────────────────────┤
│                                                                                      │
│   Each agent follows this pattern:                                                   │
│                                                                                      │
│   ┌─────────────────┐                                                                │
│   │  Agent Process  │                                                                │
│   └────────┬────────┘                                                                │
│            │                                                                         │
│            ▼                                                                         │
│   ┌─────────────────┐      ┌─────────────────────────────────────┐                  │
│   │   Try Action    │─────►│ Success: Return updated state       │                  │
│   └────────┬────────┘      │   { data: result,                   │                  │
│            │               │     current_step: "agent_complete",  │                  │
│            │ Exception     │     completed_steps: ["agent"] }     │                  │
│            ▼               └─────────────────────────────────────┘                  │
│   ┌─────────────────┐                                                                │
│   │  Catch Error    │                                                                │
│   └────────┬────────┘                                                                │
│            │                                                                         │
│            ▼                                                                         │
│   ┌─────────────────────────────────────┐                                           │
│   │ Failure: Return error state         │                                           │
│   │   { errors: ["Agent error: ..."],   │                                           │
│   │     current_step: "agent_failed" }  │──────► Goes to Summary Agent              │
│   └─────────────────────────────────────┘                                           │
│                                                                                      │
└─────────────────────────────────────────────────────────────────────────────────────┘
```
