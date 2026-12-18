# EssentialGuard

A planned tool for IT teams to track security gaps on Windows devices, assign fixes and verify the results against selected [Essential Eight](https://www.cyber.gov.au/publication/essential-eight-assessment-process-guide) requirements.

**Status** · Planning. No application code yet.

## First milestone

Demonstrate one complete remediation using a fictional laptop and synthetic records.

1. Import a dated inventory showing an application that needs a security update.
2. Open a finding with the relevant requirement, evidence, owner and due date.
3. Record the update and request a fresh inventory.
4. Compare the two inventories. Close the finding only when the new evidence confirms the fix.

The first demo should show what happens if the new evidence is missing or stale. The finding stays open. A passed check applies only to the selected device and requirement.

## Proposed stack

React and TypeScript for the interface, FastAPI and PostgreSQL for records, PowerShell for lab inventory, and Playwright for workflow tests.

## Data boundaries

Use synthetic fixtures and independently created lab data. Keep customer identifiers, device exports, credentials and employer materials out of this repository.
