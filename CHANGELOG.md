# Changelog

### Documentation · 2026-12-25

- Added a project banner, direct links to setup and tools, and a worked Codex prompt. The Chinese overview covers the default workflow.
- Added a per-request model example and explained the difference between checking project access and generating a response that consumes API quota.
- Added an opt-in TOML example for the MCP server bundled with this GitHub marketplace. Users can enable it per plugin and restore inherited behavior by removing the setting.

## 0.1.5

- Expanded the parallel regression test to cover four simultaneous requests with distinct prompts, models, and reasoning levels. The Astra request omits both settings to exercise the bridge default. The other requests explicitly use Sol at `high`, Terra at `medium`, and Luna at `low`.
- The test checks completion, exact answer-to-request pairing, distinct response IDs, the API-reported model, and both requested and API-reported reasoning effort for every call.
- Added a regression test for selecting a different model with no reasoning override. The bridge leaves reasoning to that model's API default and reports the effort returned by the API.
- Verified the four configurations on 0.1.4 and reran the same matrix against the installed 0.1.5 plugin with four independent Codex clients and real Responses API calls. All calls completed with their own answer and requested settings. The concurrent runs reproduced no settings or response mix-up.

## 0.1.4

- Packaged the first public Windows marketplace release with local authorization instructions and an MIT license.
- Verified independent tool requests across Codex windows and kept up to four simultaneous calls per MCP connection. Closing a connection now cancels its waiting calls without cancelling other windows' work.
- Added requested and API-reported reasoning-effort fields to help users verify separate model calls alongside response IDs and token usage.
- Added a system Python fallback for Windows installations that have neither bundled Python nor the `py` launcher.
- Added credential-boundary, request-configuration and concurrent response correlation tests.
- Passed five offline regression tests and four simultaneous live Codex client calls. Each live call used Astra with `max` reasoning and returned its own answer and API response ID.

## 0.1.3

- Added explicit clipboard-based key entry so the user can copy the key and press Enter when Ctrl+V is unavailable. Hidden entry remained available.
- Confirmed an authenticated Responses API call returned a real answer with the default Astra model and token usage.

## 0.1.2

- Set GPT-6.3 Astra and `max` reasoning as defaults. Preserved overrides on individual requests and the API default reasoning effort for a different model when no override is provided.

## 0.1.1

- Forwarded the dedicated local credential variable and added `OPENAI_API_KEY` as a local environment fallback. The Windows credential entry retains priority over the generic variable.

## 0.1.0

- Created the local `@OpenAI Personal` marketplace plugin with Responses API calls, project model discovery, Windows Credential Manager enrollment, and explicit API errors.
- Used GPT-6 Luna with `low` reasoning as the original default.
