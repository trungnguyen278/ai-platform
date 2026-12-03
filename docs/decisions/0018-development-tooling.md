# 0018 — Where the whole system's development tooling lives

- **Status:** Accepted, 2026-12-04, by the coordinator after review: a technical decision, delegated to the assistant.
- **Date:** 2026-12-04
- **Amends:** [ADR-0001](0001-repositories.md)'s decision 2: ai-platform also holds the tooling that runs the repositories together.

## Context

- **Running the whole system** on one machine takes the three code repositories in order: ai-cloud's database, tables, `api` and `worker`; then ai-robot's `local.toml` and `ai-robot provision` ([ai-robot ADR-0024](https://github.com/trungnguyen278/ai-robot/blob/main/docs/decisions/0024-provisioning-for-development.md)); then ai-app, built with the cloud's address. Each README documents its own part, and none documents the whole.
- **The guide** that does is [running-locally.md](../running-locally.md), and a script may follow it, to start and stop it all. This ADR settles where such tooling lives.
- **ai-platform** already holds what the repositories share, and each one pins it at `platform/` ([ADR-0001](0001-repositories.md)). A pin moves only with a change that the repository implements.
- **Prior art,** read 2026-12-04:
  - **OpenStack's DevStack** is a repository of its own: "a series of extensible scripts used to quickly bring up a complete OpenStack environment", run with `./stack.sh` and a `local.conf` at its root ([DevStack](https://docs.openstack.org/devstack/latest/), source at opendev.org/openstack/devstack). It finds the projects in `DEST`, "by default … /opt/stack", and "only clones the project repos if they do not exist in $DEST", from `*_REPO` and `*_BRANCH` ([configuration](https://docs.openstack.org/devstack/latest/configuration.html)).
  - **The GitLab Development Kit** is a project of its own, too: it "installs GitLab on your workstation" and "manages GitLab requirements, development tools and databases", with defaults that a `gdk.yml` "in the GDK root" overrides ([README](https://gitlab.com/gitlab-org/gitlab-development-kit), [configuration](https://gitlab-org.gitlab.io/gitlab-development-kit/configuration/)). It now says that "Caproni replaces GDK as the GitLab strategic development platform".

## Decision

1. **The tooling that spans the repositories lives in ai-platform:** its guides in `docs/`, its scripts in `tools/`. A repository's own tooling stays in it.
2. **It drives each repository through the commands that its README documents,** never through its internals, and links to that README, which stays the reference for its part.
3. **It runs from a clone of ai-platform of its own, beside the others,** never from the copy that each repository pins at `platform/`: that copy sits inside the repository, so that its "siblings" are the repository's own folders, and it is as old as its pin, which decision 4 never moves. The tooling finds the other repositories from configuration, as DevStack reads `DEST` and GDK its `gdk.yml`: environment variables or a file that git ignores, and by default the siblings of that clone. It names no fixed path, and no machine's own values.
4. **It is no part of the protocols.** The check does not depend on it, and no pin moves for it.
5. **The guide names the commits that it was checked against.** A change to a repository's commands that the guide uses updates the guide, in a pull request here.

## Alternatives considered

| Alternative | Why not |
|---|---|
| A repository of its own, as DevStack and GDK | Both serve a large product with many projects and teams. Here, three code repositories would get a fifth repository to keep in step with them, and the owner would review one more. ai-platform already spans them, and its tooling needs no pin of its own. |
| In ai-cloud, which the others connect to | The guide runs the robot and the app as much as the cloud, and ai-cloud's README is the cloud's alone. |
| No shared guide: each README documents its own part | Nothing would say the order across the repositories, or the values that one takes from another, such as the cloud's address for the robot and for the app. |

## Consequences

- Positive:
  - One place documents the whole system, beside [the overview](../architecture.md), which the owner reviews with the protocols.
  - The repositories stay the owners of how each runs.
- Negative / accepted trade-offs:
  - ai-platform holds more than protocols, which amends ADR-0001's decision 2. Its submodule, in every repository, then carries the tooling too, which does not run from there (decision 3).
  - The guide can fall behind a repository's commands. Decision 5 bounds that: it says what it was checked against.
- Follow-up: each code repository's review checklist names the guide, so that a change to a command that it uses updates it (decision 5).

## References

- [DevStack](https://docs.openstack.org/devstack/latest/) and its [configuration](https://docs.openstack.org/devstack/latest/configuration.html), read 2026-12-04.
- [GitLab Development Kit](https://gitlab.com/gitlab-org/gitlab-development-kit) and its [configuration](https://gitlab-org.gitlab.io/gitlab-development-kit/configuration/), read 2026-12-04.
- [ADR-0001](0001-repositories.md): the repositories.
