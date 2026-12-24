---
name: openai-personal
description: Use when the user mentions OpenAI Personal or requests an explicit text call billed to their authorized OpenAI Personal API project.
---

Use `status` to check authorization and the project model catalog. Use `list_models` to find the exact API model ID when the user asks about available models. Use `ask` for an authorized text question or analysis task. Pass only the prompt and context the user has chosen to share with their API project. Use the default model and effort unless the user specifies something else. If a response is incomplete, report that state and its reason. Report the API model and token usage when relevant.

Each call is independent and can run concurrently with calls from other Codex windows. Pass follow-up context explicitly. Include the API response ID if the user needs to distinguish results from parallel requests.

The local server checks `OPENAI_PERSONAL_API_KEY`, the dedicated Windows credential, and then `OPENAI_API_KEY`. These must belong to the user's chosen Personal project. If no key is available, direct the user to copy the key on their computer, open `connect.cmd`, and press Enter to save from the clipboard. Do not ask for keys in chat.
