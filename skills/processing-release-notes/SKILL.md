---
name: processing-release-notes
description: Draft en-GB Jira release text for the Processing Team (PT) from Jira versions, GitHub changes and deployment evidence. Use for weekly release reviews and release backfills for TXPricing, Elite Vision and Internal Tools.
---

# Draft Processing Team release notes

Review all three release lines unless the user selects specific ones. Produce drafts ready to paste into Jira. Use the [source guide](sources.md) for the repository and environment evidence specific to each line.

| Release line | Repositories |
| --- | --- |
| TXPricing | `txodds/txpricing` |
| Elite Vision | `txodds/lacerta-pricing-ui`, `txodds/ui-connector` |
| Internal Tools | `txodds/alps-market-catalogue`, `txodds/alps-market-dashboard` |

## Establish the scope

1. On the [Processing Team Releases page](https://txodds.atlassian.net/projects/PT?selectedItem=com.atlassian.jira.jira-projects-plugin%3Arelease-page), check Released and Unreleased versions for each line. Record the last applicable Released version and its linked issues, and look for an existing matching Unreleased version before proposing a new name. For a backfill, use the last release before the requested target. Use the Jira connector if available, or the authenticated Jira UI.
2. Set the target from the requested version, cut-off or deployment. For a routine weekly run, use the last applicable Jira release as the lower bound and evidence available as of the run date as the upper bound. A weekly run can cover more than seven days. Review current UAT and planned work for a short follow-up only where it affects the release.
3. Identify the previous and target refs for each repository independently. If a Jira description omits a component version, trace the last verified deployment as of that release and label the inferred baseline. For an initial release or an unresolved baseline, state the limitation and any user-supplied window. Keep provisional changes separate from the confirmed release scope.

## Collect changes and tickets

- Compare the baseline and target refs, and review intervening promotions where useful for explaining the release. Check PRs and direct commits in the range, including relevant changes to manifests or configuration that ship separately from image tags. Check rollbacks, reverts and backports before summarising the net change.
- Use GitHub to establish what is in each target, the component-specific source to verify where it reached, and Jira to verify the ticket and Fix Version. An unassigned Fix Version can be an omission to flag. A closed ticket, a merge, a tag, a desired image in Git and a verified rollout are different pieces of evidence.
- Keep the notable change and its impact, grouped by feature or fix. Deduplicate the same change across related PRs and repositories while retaining the affected components. Verify each ticket against the shipped change. Put candidates, unrelated tickets and conflicts outside the copy-ready text, and mention relevant shipped work with no verified ticket.
- Treat **Released** as a proposed Jira status only when the scope and rollout are supported, or publication is the verified delivery milestone for an artifact-only release. For the combined Internal Tools line, report catalogue publication and dashboard rollout separately. If a deployment is planned, use **Unreleased** and give a date only if sourced. If the evidence is incomplete, flag the missing confirmation even when the Jira version is already marked Released.

## Format the result

Write in British English. Use existing Jira naming and date conventions, and keep exact component versions in the description. For Internal Tools, reuse an existing release series if present. If it has no established name or tag, propose `Internal Tools Release — DD/MM/YY` and give each component's SHA or artifact revision separately.

Use this block for every release with a supported delta:

```text
Name: <existing or proposed Jira release name>
Release date: <DD/MM/YYYY or TBD> (status: <Released or Unreleased>)
Previous release: <Jira release name and date, or first release / baseline unverified>

Description:
<Release scope, covered versions and evidenced deployment dates.>

- <Change and its impact>

Tickets: <comma-separated verified keys, or None verified>
```

For a line with no confirmed delta, say so and give the relevant reason, such as unchanged refs or a pending rollout. After the drafts, link the Jira versions, comparisons, rollout records and tickets needed to verify them, and list pending decisions or Fix Version gaps. The draft workflow is read-only. Creating or releasing versions, updating tickets and scheduling runs are separate actions.
