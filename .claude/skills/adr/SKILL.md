---
name: adr
description: Record a decision that spans the project's repositories as an ADR (Architecture Decision Record) in docs/decisions/ — a protocol's design, identity and security, languages, how work is split between devices, the cloud and the app, the repositories themselves — or when the user asks to write down such a decision or to explain why it was chosen.
---

# Recording a decision (ADR)

1. Decide where it belongs:
   - it spans repositories, or binds every product (a protocol, identity, languages): here, in `docs/decisions/`;
   - it stays inside one repository (the robot's hardware, the cloud's stack): in that repository's `docs/decisions/`.
2. Read `docs/decisions/README.md` to get the next number and check for related ADRs, here and in the earlier ones it lists.
3. Copy `docs/decisions/0000-template.md` to `docs/decisions/NNNN-short-title.md` (four digits, kebab-case).
4. Fill in Context → Decision → Alternatives considered (with why each was rejected) → Consequences (positive and negative) → References. Keep it short; include numbers and sources where available, dated.
5. Status: `Proposed` while under discussion, `Accepted` only once the people responsible for the decision have explicitly agreed. Never accept a decision on your own. The Status line says only that, who agreed and when, and later whether the ADR is superseded: any other change goes in the lines of step 6.
6. **Never rewrite an accepted ADR's text.** A later change takes one of three forms, each recorded in the ADR's header and named in its row in `docs/decisions/README.md`:
   - **Superseded:** a decision changed or reversed, wholly or in part, takes a new ADR, whose `Supersedes:` line names the old one, and which of its decisions when not all. The old one's status becomes `Superseded by NNNN`, or names the part that is.
   - **Amended by a new ADR:** a new decision that adds to an older one, or changes some of its details, without replacing it, has an `Amends:` line that names the older one and what changes there, as ADR-0018's does, and the older one gains an `Amended by:` line that says the same. adr-tools links two ADRs alike, with `adr new -l "5:Amends:Amended by"` ([`src/adr-new`](https://github.com/npryce/adr-tools/blob/master/src/adr-new), read 2026-12-14).
   - **Revised:** a decision that stands, but whose details change with no new decision, such as a value or a rule that it quotes from a protocol's new minor, or a refinement accepted after a review, gains a dated item in its `Revised:` line: what changes, and why, naming the version or the review, with the dev log's entry of that date saying more. Text that no longer holds stays, and the item says what replaces it.

   A repository marks only its own ADRs: an ADR here that supersedes or amends one in another repository names it in its `Supersedes:` or `Amends:` line, and that repository marks its own, as ai-robot's ADR-0009 names ADR-0006 in its `Amended by:` line; the index's table of that repository's earlier decisions names the change in its row. A link whose target has moved may be pointed at its new place, which changes nothing that the ADR says. A `Proposed` ADR is simply edited.
7. Add a row to the table in `docs/decisions/README.md`, and name each later change in the row of the ADR that it changes.
8. Commit with the scope `decisions`, e.g. `docs(decisions): add ADR-0003 on devices`.
