# 0019 — The repositories' settings on GitHub: one merge method, and a protected `main`

- **Status:** Proposed. The owner approved setting the repositories to the project's standard on 2026-12-11; its details are technical decisions, delegated to the assistant.
- **Date:** 2026-12-11
- **Amends:** [ADR-0001](0001-repositories.md)'s decision 6: every repository is also set up alike on GitHub.

## Context

- **Each `CONTRIBUTING.md` says** that a pull request carries exactly one commit, and is merged with a merge commit, the only merge method enabled. Nothing recorded the rest: what protects `main`, and which checks a pull request must pass.
- **On 2026-12-11, read with `gh api`:**
  - all four repositories allowed merge commits only, deleted a head branch on merge, and had auto-merge off;
  - ai-robot's `main` had a branch protection rule: a pull request, with no approval and stale reviews dismissed; no force push and no deletion; no required check; administrators not bound by it. A ruleset named `main`, disabled since 2026-10-15, allowed all three merge methods;
  - ai-cloud's had the same rule, with stale reviews kept;
  - ai-platform's and ai-app's had none.
- **One person:** the owner. The assistants work under the owner's account, and the coordinator merges through it, with `gh pr merge <number> --merge --delete-branch --match-head-commit <sha>`.
- **GitHub, read 2026-12-11:**
  - A workflow skipped by path filtering leaves its required checks "in a "Pending" state", which "block merging"; a job skipped by a conditional "reports "Success""; and GitHub advises: "Avoid requiring workflows that can be skipped" ([troubleshooting required status checks](https://docs.github.com/en/pull-requests/collaborating-with-pull-requests/collaborating-on-repositories-with-code-quality-features/troubleshooting-required-status-checks)).
  - A required check can name the GitHub App that sets it: "If the status is set by any other person or integration, merging won't be allowed." Strict checks require the branch to be up to date with the base branch before merging. A rule does not bind administrators unless "Do not allow bypassing the above settings" is on. Force pushes and deletion are blocked on a protected branch by default ([about protected branches](https://docs.github.com/en/repositories/configuring-branches-and-merges-in-your-repository/managing-protected-branches/about-protected-branches)).
  - Rulesets and branch protection rules "work alongside each other, and all applicable rules are enforced" ([about rulesets](https://docs.github.com/en/repositories/configuring-branches-and-merges-in-your-repository/managing-rulesets/about-rulesets)).
  - The checks of all three repositories that have one on every pull request are set by the app `github-actions`, id 15368 (the check-runs API).
- **The GitHub CLI 2.97.0** refuses to merge a pull request whose merge state is `BLOCKED`, as when a required check is pending or failed, or `BEHIND`, unless it is given `--admin` (`blockedReason` in `pkg/cmd/pr/merge/merge.go`, read 2026-12-11).

## Decision

1. **Each repository** allows merge commits only, deletes a pull request's branch once it is merged, and has auto-merge off.
2. **`main` is protected by a branch protection rule,** the same in every repository, as ai-robot's was:
   - a pull request, with no approval required, since the owner is the only person; stale reviews dismissed, and no code owner review;
   - no force push, and no deletion; no linear history, which merge commits would break;
   - administrators not bound: the owner can still merge past a rule with `gh pr merge --admin`, and the assistants never pass it (`CONTRIBUTING.md`).
3. **The required checks are each repository's own CI jobs that run on every pull request,** set by GitHub Actions (app 15368), and a branch need not be up to date with `main` to merge (not strict):

   | Repository | Required checks |
   |---|---|
   | ai-robot | none: its two workflows run only when their paths change |
   | ai-cloud | `Lint and test` |
   | ai-platform | `Schemas, examples and compatibility` |
   | ai-app | `Types, lint, boundaries and tests`, `Android build`, `iOS simulator build` |

4. **A change to CI changes the required checks with it:** a pull request that renames, adds or removes a job that runs on every pull request, or filters one by path, comes with the new list, which the owner sets as it merges. A required check that never reports blocks every pull request, the one that renamed it included.

## Alternatives considered

| Alternative | Why not |
|---|---|
| A ruleset in place of the branch protection rule | It would hold the same rules here, and both apply at once, so a move changes the form only. ai-robot's rule already worked, and its disabled ruleset allowed squash and rebase, which `CONTRIBUTING.md` rules out. |
| Strict checks: a branch up to date with `main` | Each merge would put every open pull request behind. With one commit per pull request, each is then rebased and force-pushed, and its CI runs again, 20 to 35 minutes for ai-app's mobile builds. The coordinator checks each pull request against the current `main` before merging, and CI runs again on `main` after the merge. |
| Requiring ai-robot's path-filtered jobs | A pull request that changes neither path, such as one of hardware or docs, would wait for them forever. |
| Administrators bound by the rule | The owner's account is the only one, so a broken or renamed check would leave no way to merge but changing the rule; `gh pr merge` already refuses a blocked pull request without `--admin`. |
| One approval required | The owner is the only person, and the assistants act through the owner's account. |

## Consequences

- Positive: a pull request merges only once its repository's CI passes, `main` cannot be force-pushed or deleted, and the four repositories are set up alike, as written here.
- Negative / accepted trade-offs: the owner's account can still push to `main` and merge past a check; that only the owner does so is a rule of `CONTRIBUTING.md`, not of GitHub. A pull request can merge with its CI run against an older `main`; CI runs again on `main` after the merge.
- Follow-up: ai-robot requires no check while its workflows filter by path. Requiring one takes a job that reports on every pull request, such as one that a conditional skips, which reports success: a change to ai-robot's workflows.

## References

- [Troubleshooting required status checks](https://docs.github.com/en/pull-requests/collaborating-with-pull-requests/collaborating-on-repositories-with-code-quality-features/troubleshooting-required-status-checks), [About protected branches](https://docs.github.com/en/repositories/configuring-branches-and-merges-in-your-repository/managing-protected-branches/about-protected-branches), [About rulesets](https://docs.github.com/en/repositories/configuring-branches-and-merges-in-your-repository/managing-rulesets/about-rulesets), GitHub Docs, read 2026-12-11.
- GitHub CLI 2.97.0, [`pkg/cmd/pr/merge/merge.go`](https://github.com/cli/cli/blob/trunk/pkg/cmd/pr/merge/merge.go), read 2026-12-11.
- [ADR-0001](0001-repositories.md), decision 6: every repository works the same way.
