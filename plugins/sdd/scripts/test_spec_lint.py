"""Unit tests for spec_lint.py.

Run: pytest plugins/sdd/scripts/test_spec_lint.py
"""

import json
import subprocess
import sys
from pathlib import Path

import pytest
import spec_lint
from spec_lint import Lint, lint, main

SCRIPT = Path(__file__).parent / "spec_lint.py"


def ids(findings, level=None):
    return {f["id"] for f in findings if level is None or f["level"] == level}


def errors(findings):
    return [f for f in findings if f["level"] == "error"]


def warnings(findings):
    return [f for f in findings if f["level"] == "warning"]


# ---------- golden fixtures: a clean feature spec and a clean bugfix spec ----------

REQUIREMENTS_MD = """\
# Feature Requirements

## Introduction

A user submits a form, and the system saves valid data.

### Business Context

Support staff retype paper forms each day.

### Success Criteria

- A valid form gives a saved record.

### Constraints

- Stdlib only.

### Out of Scope

- File uploads — the form has text fields only.

## Glossary

- **Submission**: A record created when a user submits the form.

## Requirement 1

**User Story:** As a user, I want to submit a form, so that my data is saved.

### Acceptance Criteria

1.1 WHEN a user submits a valid form THEN the system SHALL save the submission
1.2 IF the form is invalid THEN the system SHALL reject the submission
"""

DESIGN_MD = """\
# Design

## Overview

The submit endpoint accepts form data, validates it and persists valid submissions.

## Architecture

```mermaid
graph TD
    A[Client] --> B[Submit endpoint]
    B --> C[(Database)]
```

## Correctness Properties

### Property 1: Valid submissions always persist

For any valid submission payload, saving it and then loading it returns the same record.

**Generators:** random valid payloads that satisfy the schema

**Validates:** Requirements 1.1

## Testing Strategy

This strategy covers Property 1 with a generated test, plus an example-based check for Requirement 1.2.

### Unit tests

| Test | Input | Expected result | Criteria |
| --- | --- | --- | --- |
| rejects an invalid form | a payload missing a required field | a 400 response | 1.2 |
"""

TASKS_MD = """\
# Tasks

- [ ] 1. Tracer: implement the submit endpoint
  - [ ] 1.1 **Write a unit test for submit validation**
    - Test: an invalid payload → a 400 response
    - _Requirements: 1.2_
    - Outcome: the test fails because the endpoint does not exist yet
    - `tests/test_submit.py`
  - [ ] 1.2 **Implement the submit endpoint**
    - _Requirements: 1.1_
    - Outcome: the endpoint saves a valid submission and returns 200
    - `app/submit.py`
  - Verify: `pytest tests/test_submit.py` → both tests pass

- [ ] 2. Add property coverage for submissions
  - [ ] 2.1 **Write a property test for Property 1**
    - **Property 1**
    - For any valid payload, saving then loading returns the same record
    - **Generators:** random valid payloads that satisfy the schema
    - **Assert:** the loaded record equals the saved record
    - Validates: Requirements 1.1
    - Outcome: the property holds across generated inputs
    - `tests/test_submit_properties.py`
  - Verify: `pytest tests/test_submit_properties.py` → the property test passes

## Task Dependency Graph

```json
{"waves": [{"id": "0", "slices": ["1"]}, {"id": "1", "slices": ["2"]}]}
```
"""

BUGFIX_MD = """\
# Bugfix: due date calculation is wrong on weekends

## Context

The due date calculator adds a fixed number of days without checking whether the result lands on a weekend.

### Current Behavior

1.1 WHEN a loan is due on a Saturday THEN the system shows a due date that falls on a non-business day

### Expected Behavior

2.1 WHEN a loan is due on a Saturday THEN the system SHALL move the due date to the next business day

### Unchanged Behavior

3.1 WHEN a loan is due on a weekday THEN the system SHALL CONTINUE TO show the due date unchanged
"""

BUGFIX_DESIGN_MD = """\
# Design: fix due date weekend rollover

## Overview

Add a weekend check after computing the due date.

```mermaid
graph TD
    A[Compute due date] --> B{Falls on a weekend?}
    B -- yes --> C[Roll forward to next business day]
    B -- no --> D[Keep the computed date]
```

## Root Cause

The due date calculator in `app/due_date.py:42` adds days without checking the resulting weekday.

**Confirmed by:** the exploration test `tests/test_due_date.py::test_reproduces_weekend_due_date`

## Fix

Check the computed date's weekday and roll forward to the next Monday when it falls on a Saturday or Sunday.

## Validation Properties

### Property 1: Fix check for weekend rollover

For any due date that would fall on a Saturday or Sunday, the fixed calculator SHALL return the next business day.

**Generators:** random start dates and loan durations that land on a weekend

**Validates:** Requirements 2.1

### Property 2: Preservation of weekday due dates

For any due date that falls on a weekday, the fixed calculator SHALL return the same date as before the fix.

**Generators:** random start dates and loan durations that land on a weekday

**Validates:** Requirements 3.1

## Testing Strategy

This strategy covers Property 1 and Property 2 with generated tests.

### Integration tests

| Test | Input | Expected result | Criteria |
| --- | --- | --- | --- |
| rolls a Saturday due date forward | a loan due on a Saturday | a due date on the following Monday | 2.1 |
"""

BUGFIX_TASKS_MD = """\
# Tasks

- [ ] 1. Tracer: fix the weekend due date rollover
  - [ ] 1.1 **Write an exploration test that reproduces the weekend due date bug**
    - Test: a loan due on a Saturday → the calculator returns a due date that is still a Saturday
    - _Requirements: 1.1_
    - Outcome: the test fails, which confirms the root cause
    - `tests/test_due_date.py`
  - [ ] 1.2 **Fix the due date calculator to roll weekend dates forward**
    - _Requirements: 2.1_
    - Outcome: the calculator rolls a Saturday due date forward to Monday
    - `app/due_date.py`
  - Verify: `pytest tests/test_due_date.py` → all tests pass

- [ ] 2. Add property coverage for the due date fix
  - [ ] 2.1 **Write a property test for Property 1: fix check**
    - **Property 1**
    - For any due date that would fall on a weekend, the fixed calculator returns the next business day
    - **Generators:** random dates that land on a Saturday or Sunday
    - **Assert:** the returned date is a business day on or after the original date
    - Validates: Requirements 2.1
    - Outcome: the property holds across generated weekend dates
    - `tests/test_due_date_properties.py`
  - [ ] 2.2 **Write a property test for Property 2: preservation**
    - **Property 2**
    - For any due date that falls on a weekday, the fixed calculator returns the same date as before
    - **Generators:** random dates that land on a weekday
    - **Assert:** the returned date equals the input date
    - Validates: Requirements 3.1
    - Outcome: the property holds across generated weekday dates
    - `tests/test_due_date_properties.py`
  - Verify: `pytest tests/test_due_date_properties.py` → both property tests pass

## Task Dependency Graph

```json
{"waves": [{"id": "0", "slices": ["1"]}, {"id": "1", "slices": ["2"]}]}
```
"""


SLICE_3 = """\
- [ ] 3. Submitter sees a saved submission
  - [ ] 3.1 **Add the saved-submission view**
    - _Requirements: 1.1_
    - Outcome: the view shows a saved submission
    - `app/view.py`
  - Verify: `pytest tests/test_view.py` → the view shows the record

"""

FIX_SLICE_3 = """\
- [ ] 3. Review fixes (round 1)
  - [ ] 3.1 Fix [R1-01]: submit accepts an empty name
    - `app/view.py`, regression test `tests/test_view.py::test_empty_name`
    - _Finding: R1-01_
  - Verify: `pytest tests/test_view.py` → an empty name gets a 400 response

"""


def with_graph(text, waves, extra=""):
    head = text[: text.index("## Task Dependency Graph")]
    graph = json.dumps({"waves": [{"id": i, "slices": w} for i, w in enumerate(waves)]})
    return head + extra + "## Task Dependency Graph\n\n```json\n" + graph + "\n```\n"


def write_spec(
    tmp_path, req=REQUIREMENTS_MD, design=DESIGN_MD, tasks=TASKS_MD, bugfix=False
):
    spec = tmp_path / "spec"
    spec.mkdir()
    name = "bugfix.md" if bugfix else "requirements.md"
    (spec / name).write_text(req)
    (spec / "design.md").write_text(design)
    (spec / "tasks.md").write_text(tasks)
    return spec


@pytest.fixture
def feature_spec(tmp_path):
    return write_spec(tmp_path)


@pytest.fixture
def bugfix_spec(tmp_path):
    return write_spec(
        tmp_path,
        req=BUGFIX_MD,
        design=BUGFIX_DESIGN_MD,
        tasks=BUGFIX_TASKS_MD,
        bugfix=True,
    )


# ---------- golden baselines ----------


class TestGoldenBaseline:
    def test_feature_spec_has_no_errors_or_warnings(self, feature_spec):
        found = lint(feature_spec)
        assert errors(found) == []
        assert warnings(found) == []

    def test_bugfix_spec_has_no_errors_or_warnings(self, bugfix_spec):
        found = lint(bugfix_spec)
        assert errors(found) == []
        assert warnings(found) == []


# ---------- requirements phase ----------


class TestRequirements:
    def test_missing_file_is_an_error(self, tmp_path):
        spec = tmp_path / "spec"
        spec.mkdir()
        found = lint(spec, "requirements")
        assert ids(found) == {"REQ"}
        assert errors(found)[0]["message"] == "requirements.md does not exist"

    def test_missing_glossary(self, feature_spec):
        text = (feature_spec / "requirements.md").read_text()
        text = text.replace(
            "## Glossary\n\n- **Submission**: A record created when a user submits the form.\n\n",
            "",
        )
        (feature_spec / "requirements.md").write_text(text)
        found = lint(feature_spec, "requirements")
        assert "REQ" in ids(found, "error")

    def test_missing_requirement_heading(self, feature_spec):
        text = (feature_spec / "requirements.md").read_text()
        text = text.replace("## Requirement 1", "## Not A Requirement Section")
        (feature_spec / "requirements.md").write_text(text)
        found = lint(feature_spec, "requirements")
        msgs = [f["message"] for f in errors(found)]
        assert any("Requirement N" in m for m in msgs)

    def test_criterion_not_in_ears_form(self, feature_spec):
        text = (feature_spec / "requirements.md").read_text()
        text = text.replace(
            "1.1 WHEN a user submits a valid form THEN the system SHALL save the submission",
            "1.1 The system saves the submission",
        )
        (feature_spec / "requirements.md").write_text(text)
        found = lint(feature_spec, "requirements")
        assert "EARS" in ids(found, "error")

    def test_if_without_then(self, feature_spec):
        text = (feature_spec / "requirements.md").read_text()
        text = text.replace(
            "1.2 IF the form is invalid THEN the system SHALL reject the submission",
            "1.2 IF the form is invalid the system SHALL reject the submission",
        )
        (feature_spec / "requirements.md").write_text(text)
        found = lint(feature_spec, "requirements")
        assert "EARS" in ids(found, "error")

    def test_bugfix_missing_expected_section(self, bugfix_spec):
        text = (bugfix_spec / "bugfix.md").read_text()
        text = text.replace("### Expected Behavior", "### Something Else")
        (bugfix_spec / "bugfix.md").write_text(text)
        found = lint(bugfix_spec, "requirements")
        assert "B-PAIR" in ids(found, "error")

    def test_bugfix_current_item_without_matching_expected_item(self, bugfix_spec):
        text = (bugfix_spec / "bugfix.md").read_text()
        text = text.replace(
            "2.1 WHEN a loan is due on a Saturday THEN the system SHALL move the due date to the next business day",
            "2.2 WHEN a loan is due on a Saturday THEN the system SHALL move the due date to the next business day",
        )
        (bugfix_spec / "bugfix.md").write_text(text)
        found = lint(bugfix_spec, "requirements")
        msgs = [f["message"] for f in errors(found)]
        assert any("has no Expected item 2.1" in m for m in msgs)


# ---------- design phase ----------


class TestDesign:
    def test_missing_file_is_an_error(self, tmp_path):
        spec = tmp_path / "spec"
        spec.mkdir()
        found = lint(spec, "design")
        assert ids(found) == {"D0"}

    def test_missing_mermaid_diagram(self, feature_spec):
        text = (feature_spec / "design.md").read_text()
        text = text.replace(
            "```mermaid\ngraph TD\n    A[Client] --> B[Submit endpoint]\n    B --> C[(Database)]\n```",
            "No diagram here.",
        )
        (feature_spec / "design.md").write_text(text)
        found = lint(feature_spec, "design")
        msgs = [f["message"] for f in errors(found)]
        assert any("Mermaid" in m for m in msgs)

    def test_missing_testing_strategy(self, feature_spec):
        text = (feature_spec / "design.md").read_text()
        text = text.replace("## Testing Strategy", "## Test Approach")
        (feature_spec / "design.md").write_text(text)
        found = lint(feature_spec, "design")
        msgs = [f["message"] for f in errors(found)]
        assert any("Testing Strategy" in m for m in msgs)

    def test_property_missing_generators_line(self, feature_spec):
        text = (feature_spec / "design.md").read_text()
        text = text.replace(
            "**Generators:** random valid payloads that satisfy the schema\n\n", ""
        )
        (feature_spec / "design.md").write_text(text)
        found = lint(feature_spec, "design")
        msgs = [f["message"] for f in errors(found)]
        assert any("Generators" in m for m in msgs)

    def test_property_cites_unknown_criterion(self, feature_spec):
        text = (feature_spec / "design.md").read_text()
        text = text.replace(
            "**Validates:** Requirements 1.1", "**Validates:** Requirements 9.9"
        )
        (feature_spec / "design.md").write_text(text)
        found = lint(feature_spec, "design")
        assert "TRACE" in ids(found, "error")

    def test_criterion_with_no_test_row_or_property(self, feature_spec):
        text = (feature_spec / "design.md").read_text()
        text = text.replace(
            "**Validates:** Requirements 1.1", "**Validates:** Requirements 9.9"
        )
        text = text.replace(
            "| rejects an invalid form | a payload missing a required field | a 400 response | 1.2 |",
            "| rejects an invalid form | a payload missing a required field | a 400 response | 9.9 |",
        )
        (feature_spec / "design.md").write_text(text)
        found = lint(feature_spec, "design")
        msgs = [f["message"] for f in errors(found)]
        assert any("1.1" in m and "no row" in m for m in msgs)
        assert any("1.2" in m and "no row" in m for m in msgs)

    def test_integration_tests_warning_with_two_or_more_components(self, feature_spec):
        text = (feature_spec / "design.md").read_text()
        text = text.replace(
            "## Testing Strategy",
            "## Components\n\n### Auth\n\nHandles authentication.\n\n### Storage\n\nPersists submissions.\n\n## Testing Strategy",
        )
        (feature_spec / "design.md").write_text(text)
        found = lint(feature_spec, "design")
        assert "D3" in ids(found, "warning")

    def test_bugfix_missing_root_cause_section(self, bugfix_spec):
        text = (bugfix_spec / "design.md").read_text()
        text = text.replace("## Root Cause", "## Cause Analysis")
        (bugfix_spec / "design.md").write_text(text)
        found = lint(bugfix_spec, "design")
        msgs = [f["message"] for f in errors(found)]
        assert any("Root Cause" in m for m in msgs)

    def test_bugfix_uses_correctness_properties_instead_of_validation(
        self, bugfix_spec
    ):
        text = (bugfix_spec / "design.md").read_text()
        text = text.replace("## Validation Properties", "## Correctness Properties")
        (bugfix_spec / "design.md").write_text(text)
        found = lint(bugfix_spec, "design")
        msgs = [f["message"] for f in errors(found)]
        assert any("Correctness Properties" in m for m in msgs)
        assert any("Validation Properties" in m for m in msgs)


# ---------- tasks phase ----------


class TestTasks:
    def test_missing_file_is_an_error(self, tmp_path):
        spec = tmp_path / "spec"
        spec.mkdir()
        found = lint(spec, "tasks")
        assert ids(found) == {"T5"}

    def test_leaf_with_no_file(self, feature_spec):
        text = (feature_spec / "tasks.md").read_text()
        text = text.replace("    - `app/submit.py`\n", "")
        (feature_spec / "tasks.md").write_text(text)
        found = lint(feature_spec, "tasks")
        msgs = [f["message"] for f in errors(found)]
        assert any("names no file" in m for m in msgs)

    def test_leaf_touching_too_many_files(self, feature_spec):
        text = (feature_spec / "tasks.md").read_text()
        text = text.replace(
            "    - `app/submit.py`\n",
            "    - `app/submit.py` `app/a.py` `app/b.py` `app/c.py` `app/d.py` `app/e.py`\n",
        )
        (feature_spec / "tasks.md").write_text(text)
        found = lint(feature_spec, "tasks")
        msgs = [f["message"] for f in errors(found)]
        assert any("touches" in m and "limit is 5" in m for m in msgs)

    def test_test_leaf_after_code_leaf_for_same_requirement(self, feature_spec):
        text = (feature_spec / "tasks.md").read_text()
        # Swap the order of the test and code leaf, and make them cite the
        # same requirement, so the test now covers code that already exists.
        text = text.replace(
            "  - [ ] 1.1 **Write a unit test for submit validation**\n"
            "    - Test: an invalid payload → a 400 response\n"
            "    - _Requirements: 1.2_\n"
            "    - Outcome: the test fails because the endpoint does not exist yet\n"
            "    - `tests/test_submit.py`\n"
            "  - [ ] 1.2 **Implement the submit endpoint**\n"
            "    - _Requirements: 1.1_\n"
            "    - Outcome: the endpoint saves a valid submission and returns 200\n"
            "    - `app/submit.py`\n",
            "  - [ ] 1.2 **Implement the submit endpoint**\n"
            "    - _Requirements: 1.1_\n"
            "    - Outcome: the endpoint saves a valid submission and returns 200\n"
            "    - `app/submit.py`\n"
            "  - [ ] 1.1 **Write a unit test for submit validation**\n"
            "    - Test: an invalid payload → a 400 response\n"
            "    - _Requirements: 1.1_\n"
            "    - Outcome: the test fails because the endpoint does not exist yet\n"
            "    - `tests/test_submit.py`\n",
        )
        (feature_spec / "tasks.md").write_text(text)
        found = lint(feature_spec, "tasks")
        assert "T1" in ids(found, "error")

    def test_missing_task_dependency_graph(self, feature_spec):
        text = (feature_spec / "tasks.md").read_text()
        graph_start = text.index("## Task Dependency Graph")
        (feature_spec / "tasks.md").write_text(text[:graph_start])
        found = lint(feature_spec, "tasks")
        msgs = [f["message"] for f in errors(found)]
        assert any("Task Dependency Graph" in m for m in msgs)

    def test_legacy_leaf_graph(self, feature_spec):
        text = (feature_spec / "tasks.md").read_text()
        head = text[: text.index("## Task Dependency Graph")]
        (feature_spec / "tasks.md").write_text(
            head + '## Task Dependency Graph\n\n```json\n{"waves": [{"id": 0, "tasks": ["1.1"]}]}\n```\n'
        )
        found = lint(feature_spec, "tasks")
        msgs = [f["message"] for f in errors(found) if f["id"] == "T5"]
        assert any("lists leaves" in m and "/spec-sync" in m for m in msgs)

    def test_slice_in_no_wave(self, feature_spec):
        text = (feature_spec / "tasks.md").read_text()
        (feature_spec / "tasks.md").write_text(with_graph(text, [["1"]]))
        found = lint(feature_spec, "tasks")
        msgs = [f["message"] for f in errors(found)]
        assert "slice 2 is in no wave" in msgs

    def test_same_wave_slices_share_a_file(self, feature_spec):
        text = (feature_spec / "tasks.md").read_text()
        clash = SLICE_3.replace("`app/view.py`", "`tests/test_submit_properties.py`")
        (feature_spec / "tasks.md").write_text(with_graph(text, [["1"], ["2", "3"]], clash))
        found = lint(feature_spec, "tasks")
        msgs = [f["message"] for f in errors(found)]
        assert any("slices 2 and 3 both touch tests/test_submit_properties.py" in m for m in msgs)

    def test_same_wave_slices_with_different_files_pass(self, feature_spec):
        text = (feature_spec / "tasks.md").read_text()
        (feature_spec / "tasks.md").write_text(with_graph(text, [["1"], ["2", "3"]], SLICE_3))
        found = lint(feature_spec, "tasks")
        assert "T5" not in ids(found, "error")

    def test_tracer_not_alone_in_first_wave(self, feature_spec):
        text = (feature_spec / "tasks.md").read_text()
        (feature_spec / "tasks.md").write_text(with_graph(text, [["1", "2"]]))
        found = lint(feature_spec, "tasks")
        msgs = [f["message"] for f in errors(found)]
        assert any("tracer bullet (slice 1) is not alone" in m for m in msgs)

    def test_wave_order_against_document_order(self, feature_spec):
        text = (feature_spec / "tasks.md").read_text()
        (feature_spec / "tasks.md").write_text(with_graph(text, [["1"], ["3"], ["2"]], SLICE_3))
        found = lint(feature_spec, "tasks")
        msgs = [f["message"] for f in errors(found)]
        assert any("slice 3 is in an earlier wave than slice 2" in m for m in msgs)

    def test_review_fixes_not_alone_in_last_wave(self, feature_spec):
        text = (feature_spec / "tasks.md").read_text()
        (feature_spec / "tasks.md").write_text(with_graph(text, [["1"], ["2", "3"]], FIX_SLICE_3))
        found = lint(feature_spec, "tasks")
        msgs = [f["message"] for f in errors(found)]
        assert any("Review fixes slice 3 is not alone" in m for m in msgs)

    def test_checkpoint_item_is_a_warning(self, feature_spec):
        text = (feature_spec / "tasks.md").read_text()
        cp = "- [ ] 3. Checkpoint — run tests, ask user on questions\n\n"
        (feature_spec / "tasks.md").write_text(with_graph(text, [["1"], ["2"]], cp))
        found = lint(feature_spec, "tasks")
        assert any("remove checkpoint 3" in f["message"] for f in warnings(found))
        assert errors(found) == []

    def test_slice_with_no_verify_line(self, feature_spec):
        text = (feature_spec / "tasks.md").read_text()
        text = text.replace(
            "  - Verify: `pytest tests/test_submit.py` → both tests pass\n", ""
        )
        (feature_spec / "tasks.md").write_text(text)
        found = lint(feature_spec, "tasks")
        msgs = [f["message"] for f in errors(found)]
        assert any("has no '- Verify:" in m for m in msgs)

    def test_criterion_not_cited_by_any_leaf(self, feature_spec):
        text = (feature_spec / "tasks.md").read_text()
        text = text.replace("_Requirements: 1.2_", "_Requirements: 1.1_")
        text = text.replace(
            "Validates: Requirements 1.1", "Validates: Requirements 1.1"
        )
        (feature_spec / "tasks.md").write_text(text)
        found = lint(feature_spec, "tasks")
        msgs = [f["message"] for f in errors(found)]
        assert any("no leaf cites criterion 1.2" in m for m in msgs)

    def test_design_property_with_no_matching_task_leaf(self, feature_spec):
        design_text = (feature_spec / "design.md").read_text()
        design_text = design_text.replace(
            "### Property 1: Valid submissions always persist",
            "### Property 2: Valid submissions always persist",
        )
        (feature_spec / "design.md").write_text(design_text)
        found = lint(feature_spec, "tasks")
        msgs = [f["message"] for f in errors(found)]
        assert any("Property 2" in m and "no property leaf" in m for m in msgs)

    def test_bugfix_test_leaf_marked_optional(self, bugfix_spec):
        text = (bugfix_spec / "tasks.md").read_text()
        text = text.replace(
            "- [ ] 1.1 **Write an exploration test",
            "- [ ]* 1.1 **Write an exploration test",
        )
        (bugfix_spec / "tasks.md").write_text(text)
        found = lint(bugfix_spec, "tasks")
        assert "B1" in ids(found, "error")

    def test_bugfix_fix_leaf_before_exploration_test(self, bugfix_spec):
        text = (bugfix_spec / "tasks.md").read_text()
        text = text.replace(
            "  - [ ] 1.1 **Write an exploration test that reproduces the weekend due date bug**\n"
            "    - Test: a loan due on a Saturday → the calculator returns a due date that is still a Saturday\n"
            "    - _Requirements: 1.1_\n"
            "    - Outcome: the test fails, which confirms the root cause\n"
            "    - `tests/test_due_date.py`\n"
            "  - [ ] 1.2 **Fix the due date calculator to roll weekend dates forward**\n"
            "    - _Requirements: 2.1_\n"
            "    - Outcome: the calculator rolls a Saturday due date forward to Monday\n"
            "    - `app/due_date.py`\n",
            "  - [ ] 1.2 **Fix the due date calculator to roll weekend dates forward**\n"
            "    - _Requirements: 2.1_\n"
            "    - Outcome: the calculator rolls a Saturday due date forward to Monday\n"
            "    - `app/due_date.py`\n"
            "  - [ ] 1.1 **Write an exploration test that reproduces the weekend due date bug**\n"
            "    - Test: a loan due on a Saturday → the calculator returns a due date that is still a Saturday\n"
            "    - _Requirements: 1.1_\n"
            "    - Outcome: the test fails, which confirms the root cause\n"
            "    - `tests/test_due_date.py`\n",
        )
        (bugfix_spec / "tasks.md").write_text(text)
        found = lint(bugfix_spec, "tasks")
        assert "B1" in ids(found, "error")


# ---------- internal parsing helpers (unit-level) ----------


class TestUnfenced:
    def test_skips_fenced_lines(self):
        lines = ["before", "```", "inside the fence", "```", "after"]
        out = list(Lint.unfenced(lines))
        assert out == [(1, "before"), (5, "after")]

    def test_tracks_line_numbers_across_multiple_fences(self):
        lines = ["a", "```py", "b", "```", "c", "~~~", "d", "~~~", "e"]
        out = [i for i, _ in Lint.unfenced(lines)]
        assert out == [1, 5, 9]


class TestSections:
    def test_splits_on_heading_level(self):
        lines = [
            "# Title",
            "## First",
            "line one",
            "## Second",
            "line two",
            "line three",
        ]
        secs = Lint.sections(lines, 2)
        assert [s[0] for s in secs] == ["First", "Second"]
        assert secs[1][2] == [(5, "line two"), (6, "line three")]

    def test_ignores_headings_inside_a_fence(self):
        lines = ["## Real", "```", "## Not a heading", "```", "text"]
        secs = Lint.sections(lines, 2)
        assert [s[0] for s in secs] == ["Real"]


class TestSubsections:
    def test_splits_level2_body_at_level3_headings(self):
        body = [
            (1, "### A"),
            (2, "a text"),
            (3, "### B"),
            (4, "b text"),
        ]
        out = Lint.subsections(body)
        assert [s[0] for s in out] == ["A", "B"]
        assert out[0][2] == [(2, "a text")]
        assert out[1][2] == [(4, "b text")]


class TestTableRows:
    def test_drops_header_and_separator_rows(self):
        body = [
            (1, "| Test | Input | Expected | Criteria |"),
            (2, "| --- | --- | --- | --- |"),
            (3, "| a test | some input | some output | 1.1 |"),
        ]
        rows = Lint.table_rows(body)
        assert len(rows) == 1
        assert rows[0] == (3, ["a test", "some input", "some output", "1.1"])

    def test_no_rows_when_no_table_lines(self):
        assert Lint.table_rows([(1, "just text")]) == []


class TestProperties:
    def test_parses_property_blocks(self, tmp_path):
        design = tmp_path / "design.md"
        lines = [
            "### Property 1: Example",
            "For any input, the output holds.",
            "**Generators:** inputs",
            "**Validates:** Requirements 1.1, 2.2",
        ]
        design.write_text("\n".join(lines))
        li = Lint(tmp_path)
        props = li.properties(lines)
        assert set(props) == {"1"}
        assert props["1"]["title"] == "Example"
        assert props["1"]["validates"] == {"1.1", "2.2"}


class TestLeaves:
    def test_builds_slices_and_leaves(self, tmp_path):
        lines = TASKS_MD.splitlines()
        li = Lint(tmp_path)
        slices, leaves = li.leaves(lines)
        assert [s["id"] for s in slices] == ["1", "2"]
        assert set(leaves) == {"1.1", "1.2", "2.1"}
        assert leaves["1.1"]["kind"] == "test"
        assert leaves["1.2"]["kind"] == "code"
        assert leaves["2.1"]["kind"] == "test"
        assert leaves["2.1"]["prop"].group(1) == "1"

    def test_duplicate_leaf_id_is_flagged(self, tmp_path):
        lines = [
            "- [ ] 1. A slice",
            "  - [ ] 1.1 **First leaf**",
            "    `a.py`",
            "  - [ ] 1.1 **Second leaf with the same id**",
            "    `b.py`",
        ]
        li = Lint(tmp_path)
        li.leaves(lines)
        assert "T5" in ids(li.findings, "error")
        assert "appears twice" in errors(li.findings)[0]["message"]


class TestCriteria:
    def test_feature_requirements_are_grouped_by_requirement_number(self, feature_spec):
        li = Lint(feature_spec)
        crit, cover = li.criteria()
        assert set(crit) == {"1.1", "1.2"}
        assert cover == {"1.1", "1.2"}

    def test_bugfix_cover_set_excludes_current_behavior_items(self, bugfix_spec):
        li = Lint(bugfix_spec)
        assert li.bugfix is True
        crit, cover = li.criteria()
        assert set(crit) == {"1.1", "2.1", "3.1"}
        assert cover == {"2.1", "3.1"}

    def test_missing_requirements_file_returns_none(self, tmp_path):
        spec = tmp_path / "spec"
        spec.mkdir()
        li = Lint(spec)
        assert li.criteria() == (None, None)


# ---------- CLI / top-level API ----------


class TestCli:
    def test_lint_function_matches_lint_class(self, feature_spec):
        assert lint(feature_spec) == Lint(feature_spec).run()

    def test_phase_filter_only_runs_that_phase(self, feature_spec):
        text = (
            (feature_spec / "requirements.md")
            .read_text()
            .replace(
                "## Glossary\n\n- **Submission**: A record created when a user submits the form.\n\n",
                "",
            )
        )
        (feature_spec / "requirements.md").write_text(text)
        found = lint(feature_spec, phase="design")
        assert "REQ" not in ids(found)

    def test_nonexistent_spec_dir(self, tmp_path):
        found = lint(tmp_path / "does-not-exist")
        assert ids(found) == {"REQ"}

    def test_main_returns_1_when_errors_exist(self, tmp_path, capsys):
        rc = main([str(tmp_path / "does-not-exist")])
        assert rc == 1
        out = capsys.readouterr().out
        assert "spec_lint:" in out

    def test_main_returns_0_for_a_clean_spec(self, feature_spec, capsys):
        rc = main([str(feature_spec)])
        assert rc == 0
        out = capsys.readouterr().out
        assert "0 errors, 0 warnings" in out

    def test_main_prints_one_formatted_line_per_finding_by_level(
        self, tmp_path, monkeypatch, capsys
    ):
        findings = [
            {
                "file": "requirements.md",
                "line": 3,
                "id": "REQ",
                "level": "error",
                "message": "no '### Requirement N' heading",
            },
            {
                "file": "design.md",
                "line": 7,
                "id": "D2",
                "level": "warning",
                "message": "the design has no '### Property N' block",
            },
            {
                "file": "design.md",
                "line": 20,
                "id": "OPT",
                "level": "info",
                "message": "omitted optional parts: Edge cases",
            },
        ]
        monkeypatch.setattr(spec_lint, "lint", lambda spec, phase=None: findings)
        spec = tmp_path / "spec"
        spec.mkdir()
        rc = main([str(spec)])
        lines = capsys.readouterr().out.splitlines()
        assert lines == [
            "requirements.md:3 REQ no '### Requirement N' heading",
            "design.md:7 D2 warning: the design has no '### Property N' block",
            "design.md:20 OPT info: omitted optional parts: Edge cases",
            "spec_lint: 1 errors, 1 warnings, 1 info",
        ]
        assert rc == 1

    def test_main_json_output(self, tmp_path, capsys):
        rc = main([str(tmp_path / "does-not-exist"), "--json"])
        assert rc == 1
        payload = json.loads(capsys.readouterr().out)
        assert payload["errors"] == 1
        assert payload["findings"][0]["id"] == "REQ"

    def test_cli_subprocess_exit_code(self, feature_spec):
        result = subprocess.run(
            [sys.executable, str(SCRIPT), str(feature_spec)],
            capture_output=True,
            text=True,
            check=False,
        )
        assert result.returncode == 0
        assert "0 errors, 0 warnings" in result.stdout


# ---------- INTRO: Introduction sub-sections ----------


class TestIntro:
    def intro(self, spec):
        return [f for f in lint(spec, "requirements") if f["id"] == "INTRO"]

    def test_missing_sub_section_is_a_warning(self, feature_spec):
        p = feature_spec / "requirements.md"
        p.write_text(p.read_text().replace("### Constraints\n\n- Stdlib only.\n\n", ""))
        found = self.intro(feature_spec)
        assert [f["message"] for f in found] == ["no '### Constraints' under Introduction"]
        assert all(f["level"] == "warning" for f in found)

    def test_empty_sub_section_is_a_warning(self, feature_spec):
        p = feature_spec / "requirements.md"
        p.write_text(p.read_text().replace("- Stdlib only.\n", ""))
        assert [f["message"] for f in self.intro(feature_spec)] == ["'### Constraints' is empty"]

    def test_out_of_scope_item_without_reason(self, feature_spec):
        p = feature_spec / "requirements.md"
        p.write_text(p.read_text().replace("- File uploads — the form has text fields only.", "- File uploads"))
        assert [f["message"] for f in self.intro(feature_spec)] == ["Out of Scope item has no reason"]

    def test_legacy_brief_skips_the_check(self, feature_spec):
        p = feature_spec / "requirements.md"
        text = p.read_text()
        p.write_text(text[: text.index("## Introduction")] + text[text.index("## Glossary") :])
        assert [f["message"] for f in self.intro(feature_spec)] == ["no '## Introduction' section"]
        (feature_spec / "brief.md").write_text("# Brief\n")
        assert self.intro(feature_spec) == []

    def test_bugfix_spec_has_no_intro_check(self, bugfix_spec):
        assert self.intro(bugfix_spec) == []
