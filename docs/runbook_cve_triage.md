# Runbook: CVE triage analyst

## Purpose
Reads one CVE ID, looks it up in the KEV catalogue, EPSS and the CVE record, and returns a
triage decision with evidence. It may draft a ticket only after a person approves.

## Owners
First call: the engineer on duty for this service (name and channel go here). Backup: the
person named in the scope sheet as owner. Fill both in before go-live.

## How to tell it is broken
- Alarm "errors": more than a few failed runs in five minutes (Chapter 27 dashboard).
- Alarm "slow": the slowest 5% of runs far above normal work time.
- Users report decisions that a senior reviewer changes more often than the weekly sample says.

## First 15 minutes
1. Open the dashboard and read the three alarms; note the time the first one fired.
2. Look at the logs for `guard_error` (guardrail unreachable) and `run_error` (model errors).
3. Find the last release record (Chapter 30) and compare it with the previous one.
4. If the cause is a release, roll back (below). If it is the model service, wait and watch.
5. Tell the customer owner what is known, in two sentences, within the first fifteen minutes.

## Kill switch
Set the service's desired count to 0 (ECS) or remove the `approvers` group from the users
who can approve tickets. Confirm: a test request returns an error and no ticket is drafted.

## Rollback
Revert the commit and let the pipeline redeploy; point the service at the previous numbered
guardrail version. The release record shows what to go back to. The shift lead approves.

## Data handled
Public vulnerability data, and the CVE IDs users type. Run logs hold redacted user names and
no question text. Delete run logs by expiring the log group; tickets live in the ticket system.

## Contacts
Customer owner, security contact and cloud account owner: fill in before go-live.
