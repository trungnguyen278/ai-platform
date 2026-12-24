# 0033 — Configuration and settings: deployment keys from files and the environment, declared settings from the store

- **Status:** Proposed
- **Date:** 2026-12-25
- **Amends:** [ai-robot ADR-0016](https://github.com/trungnguyen278/ai-robot/blob/main/docs/decisions/0016-settings.md), decision 2: each setting's value carries its source, and a reset to the shipped value deletes the kept one.

## Context

- **The owner's idea** was "database first": a value that a person saves in a settings screen wins over the configuration files, for every key. The coordinator told the owner that this ADR refines it into two classes of keys.
- **The three sides today** (read on `main`, 2026-12-11, and checked again 2026-12-25):
  - **ai-robot** loads `base.toml`, then `profiles/<profile>.toml`, then a git-ignored `local.toml`; the environment names only directories (`AI_ROBOT_CONFIG_DIR`, `AI_ROBOT_PROTOCOL_DIR`, `AI_ROBOT_PLATFORM_DIR`). What the owner changes is [its ADR-0016](https://github.com/trungnguyen278/ai-robot/blob/main/docs/decisions/0016-settings.md): modules declare settings with a JSON Schema, the owner's change is checked against it first, and a `settings` module keeps the chosen values in a file, which "replace" the shipped ones (decisions 1 and 2). The safety classes change only at the robot (SEC-9), and the cloud's settings (IO-12) will never hold them (decision 6).
  - **ai-cloud** loads `base.toml`, then `environments/<name>.toml`, then a git-ignored `local.toml`, validated by a pydantic model at start; "Secrets never come from these files: they come from the environment, or the deployment's secret store" (`config/base.toml`), as `AI_CLOUD_DATABASE_URL` or its `_FILE` variant. It has no settings table.
  - **ai-app** has its own files, `config/base.toml` and `config/environments/`, checked by `config/schema.json`, and no settings that a server sends.
- **Products that let a stored value win** (each read 2026-12-11, in the research of that day):
  - **Grafana:** "Updates that happen at runtime are stored in the database and override settings from other sources", and its page warns that after such an update "Grafana keeps using the stored value and your change has no effect"; deleting the stored record clears it, so that "your configuration file takes over again" (settings updates at runtime).
  - **Vaultwarden:** the admin page's `config.json` "will override any other configuration method", and once it exists "you cannot modify those options via any of the other methods"; options that need a restart are a read-only section, not editable; a saved configuration is validated before it is written, and an invalid file "is not used until those errors are resolved" (configuration overview; `src/config.rs`).
  - **Sentry:** an option is read from the database store first, unless it is flagged `FLAG_PRIORITIZE_DISK`, which makes "the value immutable to changes from web UI"; `FLAG_CREDENTIAL` values "should not show up in web UI"; `can_update()` returns a typed reason (`READONLY`, `OPTION_ON_DISK`, `CHANNEL_NOT_ALLOWED`); and `sentry config get|set|delete` changes a value from the host (`src/sentry/options/manager.py`, `runner/commands/config.py`).
- **Products where the file or the environment wins:** Mattermost: "Environment variables override settings in `config.json`", and "system admins can't modify them in the System Console". Discourse hides a site setting that a global setting shadows, and ignores writes to it with a warning (`lib/site_setting_extension.rb`). Rocket.Chat takes `SETTING_ID=VALUE` only as a first value, and pins a key only when the operator names it (`OVERWRITE_SETTING_`, `SETTINGS_BLOCKED`, `SETTINGS_HIDDEN`).
- **Products that never put one key in two places:** GitLab keeps the infrastructure in `gitlab.rb` and the instance's behaviour in one `application_settings` table, edited by the Admin UI or the Settings API. Home Assistant configures an integration in the UI or in `configuration.yaml`.
- **No product read lets the database win for every key,** and none falls back by itself to a last value known to be good at start. The safeguards they share: validate before saving; never need the store to start; ignore an invalid store rather than fail; reset by deleting the stored value (Grafana, `sentry config delete`, `mmctl config reset`), never by writing the default; a command on the host; secrets that are written and never read back, as Grafana's `secureJsonFields` gives `true` for each secret that is set.
- **Drawing the screen:** react-jsonschema-form draws HTML forms from a JSON Schema and has no official React Native theme, only community packages; pydantic's `model_json_schema()` gives a schema, and its `SecretStr` gives `format: password` with `writeOnly: true`.

## Decision

1. **Every key belongs to one of three kinds, declared in the code that reads it,** and never to two:
   - **deployment keys:** what a process needs to start or to connect: ports, URLs, hostnames, paths, and the secrets a process needs to start;
   - **declared settings:** what a person is meant to change while the product runs, such as a volume, the time before sleep, or a person's preferences;
   - **local settings:** declared settings that only the device's own screen may change, never the cloud nor the app, such as the robot's safety classes, which the owner switches on the robot (SEC-9; ai-robot's ADR-0016, decision 5). They follow decision 3, and a write from any other channel is refused with that reason, as Sentry's `can_update()` returns `CHANNEL_NOT_ALLOWED`.
2. **A deployment key comes from the files, then the environment,** as each side's configuration orders them today; no store holds one. A settings screen shows one, if at all, read-only, with the reason that it is locked, as Mattermost and Sentry's typed reasons do.
3. **A declared setting, local or not, is declared once,** with its type, its shipped value, its bounds or choices, whether it applies at once or after a restart, and whether it is a secret: by a JSON Schema on the robot (ADR-0016), by a pydantic model in the cloud. For these keys only, a stored value wins over the shipped one, and:
   - a value is checked against its declaration before it is saved, and refused if it fails;
   - a stored value that is unreadable or no longer valid is ignored and logged, and the shipped value is used; it never stops a start;
   - a reset deletes the stored value, and never writes the shipped one, so that a later shipped value applies;
   - each value carries its source: shipped, chosen, or pinned by a file (decision 4);
   - a secret is written and never read back: a reader learns only whether it is set;
   - a change is logged with its key and who made it, never a secret's value (SEC-5);
   - a command on the host lists, sets and unsets values, without the screen.
4. **A file pins a declared setting only with a marker of its own,** apart from the shipped values, as Rocket.Chat's `OVERWRITE_SETTING_<id>` differs from the `<id>=value` that gives only a first value, and as Sentry flags an option `FLAG_PRIORITIZE_DISK`: naming a setting where the configuration holds the shipped values, as the robot's `base.toml` names each, never pins it. The pinned value wins, and the screen shows the setting locked, with the reason.
5. **On each side:**
   - **ai-robot** keeps ADR-0016, and adds each value's source and a reset to the shipped value that deletes the kept one. The safety classes are local settings (decision 1), which the cloud's settings (IO-12) never carry (ADR-0016, decision 6).
   - **ai-cloud** keeps its files and the environment for every deployment key, and stores only the declared preferences of an account, a home or a device, in typed tables; no operator's setting lives in the database. Its command on the host comes before any web page.
   - **ai-app** draws a settings screen with native controls from a list of descriptors that the cloud or the robot sends: key, type, bounds or choices, unit, source, locked and its reason, set or not for a secret, and whether a restart applies it. The protocol that carries the list defines its fields, when one carries settings.

## Alternatives considered

| Alternative | Why not |
|---|---|
| The store wins for every key (the owner's idea, read literally) | The trap that Grafana and Vaultwarden write down: a changed file or variable "has no effect", and a value saved by mistake can break what a process needs to start. No product read does it. |
| The file and the environment win for every key (Mattermost, Spring Boot, pydantic-settings) | Nobody could change a setting while the product runs, which ADR-0016 already does on the robot. |
| A deployment key's value stored too, with a flag that pins the file | It puts one key in two places, which is what makes Grafana's trap possible; GitLab's split avoids the question. Decision 4 keeps the pin for the declared settings only. |
| Drawing the app's screen from a JSON Schema with react-jsonschema-form | No official React Native support, only community packages whose upkeep was not verified; native controls (a slider, a switch) from a short descriptor list are cheaper. |
| A history of saved versions to roll back, as Mattermost keeps five | The settings are few and independent, and a reset per key restores each; the log of changes says what changed. |
| Falling back by itself to the last value known to be good | No product read does it; ignoring an invalid value and using the shipped one gives the same safety. |

## Consequences

- Positive: a person's choice survives an update and a restart, and a deployment can never be broken from a settings screen; each side keeps the configuration it has, and the robot's ADR-0016 already holds most of the design.
- Negative / accepted trade-offs: each key needs a class, decided when it is added; a setting a file pins cannot be changed on the screen until the file stops naming it.
- Follow-up:
  - ai-robot: each value's source, and the reset to the shipped value, in its settings panel;
  - ai-cloud: the command on the host, then the typed tables for the preferences that a feature needs;
  - the protocols: the descriptor's fields, in the app API and in the cloud link's IO-12 settings, when either carries settings.

## References

- The coordinator's research of 2026-12-11, *Layered configuration with a settings UI*, which quotes each source below and dates it.
- Grafana, *Settings updates at runtime*: <https://grafana.com/docs/grafana/latest/setup-grafana/configure-grafana/settings-updates-at-runtime/>.
- Vaultwarden, *Configuration overview*: <https://github.com/dani-garcia/vaultwarden/wiki/Configuration-overview>; `src/config.rs`.
- Sentry, `src/sentry/options/manager.py` and `src/sentry/runner/commands/config.py`: <https://github.com/getsentry/sentry>.
- Mattermost, *Environment variables*: <https://docs.mattermost.com/administration-guide/configure/environment-variables.html>.
- Discourse, `lib/site_setting_extension.rb`: <https://github.com/discourse/discourse>.
- Rocket.Chat, *Manage settings using environmental variables*: <https://docs.rocket.chat/docs/manage-settings-using-environmental-variables>.
- GitLab, *Application settings*: <https://docs.gitlab.com/17.6/development/application_settings>.
- Home Assistant, *Configuration*: <https://www.home-assistant.io/docs/configuration/>.
- react-jsonschema-form: <https://rjsf-team.github.io/react-jsonschema-form/docs/>; pydantic, `pydantic/types.py` (`SecretStr`).
