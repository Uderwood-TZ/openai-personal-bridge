<div align="center">

# OpenAI Personal Bridge

### Use your OpenAI API project from a Codex `@` mention.

[![Windows](https://img.shields.io/badge/Windows-local_plugin-0078D4?style=flat-square)](#quick-start)
[![Python](https://img.shields.io/badge/Python-3.10%2B-3776AB?style=flat-square&logo=python&logoColor=white)](#quick-start)
[![MCP](https://img.shields.io/badge/MCP-stdio-3466ec?style=flat-square)](https://modelcontextprotocol.io/)
[![License](https://img.shields.io/badge/license-MIT-555?style=flat-square)](LICENSE)

[Quick start](#quick-start) · [Tools](#tools) · [Multiple windows](#multiple-windows) · [Credentials](#credentials) · [Changelog](CHANGELOG.md)

</div>

---

`@OpenAI Personal` sends text questions and analysis tasks to the official OpenAI Responses API using a project key you authorize. Each reply includes the actual API model, response ID, response status, and token usage when the API supplies them. The default is **GPT-6.3 Astra** with **`max`** reasoning.

## Quick start

Use Windows with local Codex plugin support, a project API key, and Python 3.10 or newer. The launcher can use the Python bundled with Codex.

```powershell
git clone https://github.com/Uderwood-TZ/openai-personal-bridge.git
cd openai-personal-bridge
codex plugin marketplace add .
codex plugin add openai-personal@openai-personal-bridge
```

1. Copy a project key from the [OpenAI Platform](https://platform.openai.com/api-keys). For a restricted key, allow model listing and Responses creation. See the [OpenAI permissions guide](https://developers.openai.com/api/docs/guides/rbac).
2. Open `connect.cmd` and press Enter to save the copied key to Windows Credential Manager. The helper also accepts direct input in a hidden prompt.
3. Open a new Codex chat, select **`@OpenAI Personal`**, and call `status` to validate access.

> @OpenAI Personal Use `gpt-6.2-sol` with `high` reasoning to review this code for race conditions.

## Tools

| Tool | Function |
| --- | --- |
| `status` | Check the project key and default model access without generating text. |
| `list_models` | Read live model IDs visible to the key. Model-specific reasoning settings depend on the [API model catalog](https://developers.openai.com/api/docs/models). |
| `ask` | Send text to the Responses API with optional `model`, `effort`, and `max_output_tokens`. |

Every generation request uses the authorized project's API quota. The bridge returns incomplete responses explicitly and leaves retry decisions to the caller.

## Multiple windows

Each call creates its own Responses API request. Different Codex windows can call the plugin concurrently with different prompts, models, and reasoning effort. A response ID identifies the API reply for that call. For a follow-up, include the relevant context in the new prompt.

The stdio worker can handle up to four tool calls at once per connection. When a connection closes, the bridge drops work still waiting to start. An already-started API request can still finish and use quota.

The mixed-model test uses four independent Codex clients with Astra at <code>max</code>, Sol at <code>high</code>, Terra at <code>medium</code>, and Luna at <code>low</code>. It checks each answer, the reported request and API settings, and the uniqueness of the four response IDs. See the [changelog](CHANGELOG.md) for the release results.

## Credentials

The bridge checks `OPENAI_PERSONAL_API_KEY`, its dedicated Windows Credential Manager entry, and then `OPENAI_API_KEY`. The two environment variables are forwarded by name. Keep the key in a local credential store or provide it in the environment of the Codex process that launches the plugin.

Requests go to `api.openai.com`, use `store: false`, and reject HTTP redirects. The repository contains source code only. Project keys, credential contents, prompts, and local settings belong to the installation that uses the bridge.

## Tests

```powershell
python -m unittest discover -s tests -v
```

The automated tests use fixtures and require no API key. This project is independently maintained and uses the public [OpenAI Responses API](https://developers.openai.com/api/docs/guides/migrate-to-responses).
