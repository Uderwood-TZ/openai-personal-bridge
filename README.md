<div align="center">

<img src="assets/hero.svg" alt="OpenAI Personal Bridge" width="100%" />

[![Release v0.1.5](https://img.shields.io/badge/release-v0.1.5-0b8978?style=flat-square)](https://github.com/Uderwood-TZ/openai-personal-bridge/releases/tag/v0.1.5) [![Windows](https://img.shields.io/badge/Windows-local-1672AE?style=flat-square)](#quick-start) [![MCP](https://img.shields.io/badge/MCP-stdio-46556C?style=flat-square)](https://modelcontextprotocol.io/) [![MIT license](https://img.shields.io/badge/license-MIT-4C596A?style=flat-square)](LICENSE)

[Quick start](#quick-start) &nbsp;·&nbsp; [Tools](#tools) &nbsp;·&nbsp; [Preapproval](#optional-tool-preapproval) &nbsp;·&nbsp; [Multiple windows](#multiple-windows) &nbsp;·&nbsp; [Changelog](CHANGELOG.md) &nbsp;·&nbsp; [中文](#中文简介)

</div>

**`@OpenAI Personal`** sends a question to the [Responses API](https://developers.openai.com/api/docs/guides/migrate-to-responses) using your project key. The default is **`gpt-6.3-astra`** with **`max`** reasoning. You can choose a different pair on each call.

> `@OpenAI Personal` Use gpt-6.2-sol with high reasoning. Explain how a timeout after a successful write could cause duplicate orders.

`status` checks access without generating text. An `ask` call uses project quota and returns the model, response ID and token usage when supplied by the API.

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

## Optional tool preapproval

To allow Codex to call **all tools in this plugin** without a separate confirmation for each call, add the following table to `~/.codex/config.toml`. If the table already exists, update its setting in place.

```toml
[plugins."openai-personal@openai-personal-bridge".mcp_servers."openai-personal"]
default_tools_approval_mode = "approve"
```

This setting covers `status`, `list_models` and `ask`. Each generation still uses the configured project's API quota. Keep the project key in the local credential store.

Open a new Codex conversation and call `status` to check the installation. To restore inherited approval behavior, remove the setting. Managed approval policies can still apply. [Codex configuration reference](https://learn.chatgpt.com/docs/config-file/config-reference)

## Tools

| Tool | Function |
| --- | --- |
| `status` | Check the project key and default model access without generating text. |
| `list_models` | Read live model IDs visible to the key. Model-specific reasoning settings depend on the [API model catalog](https://developers.openai.com/api/docs/models). |
| `ask` | Send text to the Responses API with optional `model`, `effort`, and `max_output_tokens`. |

Every generation request uses the authorized project's API quota. The bridge returns incomplete responses explicitly and leaves retry decisions to the caller.

## Multiple windows

If you choose another model and omit `effort`, the API supplies that model's default. Compare `requested_effort` with `effort` to see what the request specified and what the API reported.

Each call creates its own Responses API request. Different Codex windows can call the plugin concurrently with different prompts, models, and reasoning effort. A response ID identifies the API reply for that call. For a follow-up, include the relevant context in the new prompt.

The stdio worker can handle up to four tool calls at once per connection. When a connection closes, the bridge drops work still waiting to start. An already-started API request can still finish and use quota.

The mixed-model test uses four independent Codex clients with Astra at `max`, Sol at `high`, Terra at `medium`, and Luna at `low`. It checks each answer, the reported request and API settings, and the uniqueness of the four response IDs. See the [changelog](CHANGELOG.md) for the release results.

## Credentials

The bridge checks `OPENAI_PERSONAL_API_KEY`, its dedicated Windows Credential Manager entry, and then `OPENAI_API_KEY`. The two environment variables are forwarded by name. Keep the key in a local credential store or provide it in the environment of the Codex process that launches the plugin.

Requests go to `api.openai.com`, use `store: false`, and reject HTTP redirects. The repository contains source code only. Project keys, credential contents, prompts, and local settings belong to the installation that uses the bridge.

## Tests

```powershell
python -m unittest discover -s tests -v
```

The automated tests use fixtures and require no API key. This project is independently maintained and uses the public [OpenAI Responses API](https://developers.openai.com/api/docs/guides/migrate-to-responses).

## 中文简介

用 `connect.cmd` 在本机保存项目密钥，再在 Codex 中选 `@OpenAI Personal`。不同窗口可以各自指定模型和推理强度。调用 `ask` 会消耗项目的 API 额度。

如需为这个插件单独开启自动批准，请按[预授权说明](#optional-tool-preapproval)修改个人配置。

---

[Back to quick start](#quick-start) &nbsp;·&nbsp; [Release notes](https://github.com/Uderwood-TZ/openai-personal-bridge/releases) &nbsp;·&nbsp; [Report an issue](https://github.com/Uderwood-TZ/openai-personal-bridge/issues/new)
