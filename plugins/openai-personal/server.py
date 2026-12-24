"""Windows-local MCP tools for an explicitly provisioned OpenAI Personal API key."""

from concurrent.futures import ThreadPoolExecutor
import json
import re
import sys
from threading import Lock
from urllib.error import HTTPError, URLError
from urllib.request import HTTPRedirectHandler, Request, build_opener

from credentials import read_key

VERSION = "0.1.5"
BASE = "https://api.openai.com/v1"
DEFAULT_MODEL = "gpt-6.3-astra"
DEFAULT_EFFORT = "max"
EFFORTS = ("none", "low", "medium", "high", "xhigh", "max")
MODEL_ID = re.compile(r"[a-zA-Z0-9][a-zA-Z0-9_.:-]{0,200}\Z")
MAX_REPLY_BYTES = 2 * 1024 * 1024
MAX_OUTPUT_TOKENS = 16384
OUTPUT_LOCK = Lock()


class NoRedirect(HTTPRedirectHandler):
    def redirect_request(self, req, fp, code, msg, headers, newurl):
        return None


class ApiError(RuntimeError):
    def __init__(self, code, message):
        super().__init__(message)
        self.code = code


def project_key():
    try:
        return read_key()
    except (OSError, ValueError) as exc:
        raise ApiError("CREDENTIAL_ERROR", str(exc)) from None


def api_request(path, key, payload=None):
    if path not in ("/models", "/responses"):
        raise ValueError("Unsupported API endpoint.")
    headers = {"Authorization": "Bearer " + key, "Accept": "application/json",
               "User-Agent": "codex-openai-personal/" + VERSION}
    data = None
    if payload is not None:
        headers["Content-Type"] = "application/json"
        data = json.dumps(payload, ensure_ascii=False).encode("utf-8")
    request = Request(BASE + path, data=data, headers=headers)
    try:
        with build_opener(NoRedirect()).open(request, timeout=75 if data else 15) as response:
            raw = response.read(MAX_REPLY_BYTES + 1)
    except HTTPError as exc:
        with exc:
            try:
                body = json.loads(exc.read(16384))
                api_code = body.get("error", {}).get("code")
            except (ValueError, AttributeError):
                api_code = None
        if exc.code == 401:
            raise ApiError("INVALID_KEY", "OpenAI rejected this project key. Check Personal project authorization.") from None
        if exc.code == 403:
            raise ApiError("ACCESS_DENIED", "The key or project lacks permission for this request.") from None
        if api_code in ("insufficient_quota", "billing_hard_limit_reached"):
            raise ApiError("INSUFFICIENT_QUOTA", "OpenAI reports insufficient API quota or a billing limit for this project.") from None
        if api_code == "model_not_found" or exc.code == 404:
            raise ApiError("MODEL_UNAVAILABLE", "This endpoint or model is unavailable to the project. Check list_models.") from None
        if exc.code == 400:
            raise ApiError("INVALID_REQUEST", "OpenAI rejected the request parameters. Check the model, effort or input size.") from None
        if exc.code == 429:
            raise ApiError("RATE_LIMIT", "OpenAI rate-limited the request.") from None
        raise ApiError("API_HTTP_ERROR", f"OpenAI returned HTTP {exc.code}.") from None
    except (URLError, TimeoutError, OSError):
        raise ApiError("NETWORK_ERROR", "The OpenAI API connection failed or timed out. No automatic retry was made.") from None
    if len(raw) > MAX_REPLY_BYTES:
        raise ApiError("REPLY_TOO_LARGE", "The OpenAI API reply exceeded the local result size limit.")
    try:
        result = json.loads(raw)
    except (ValueError, UnicodeError):
        raise ApiError("INVALID_REPLY", "The API reply was not valid JSON.") from None
    if not isinstance(result, dict):
        raise ApiError("INVALID_REPLY", "The API reply had an unexpected shape.")
    return result


def require_key():
    key = project_key()
    if not key:
        raise ApiError("NEEDS_KEY", "Run connect.cmd or supply a Personal project key in the local OPENAI_API_KEY environment variable.")
    return key


def catalog(key):
    result = api_request("/models", key)
    return sorted({item["id"] for item in result.get("data", [])
                   if isinstance(item, dict) and isinstance(item.get("id"), str)})


def status():
    base = {"version": VERSION, "default_model": DEFAULT_MODEL, "default_effort": DEFAULT_EFFORT}
    try:
        key = project_key()
        if not key:
            return {**base, "state": "needs_key", "configured": False}
        models = catalog(key)
        return {**base, "state": "ready", "configured": True, "model_count": len(models),
                "default_model_available": DEFAULT_MODEL in models}
    except ApiError as exc:
        return {**base, "state": "unavailable", "code": exc.code, "error": str(exc)}


def list_models():
    models = catalog(require_key())
    return {"models": models, "default_model": DEFAULT_MODEL, "default_model_available": DEFAULT_MODEL in models}


def ask(prompt, model=DEFAULT_MODEL, effort=None, max_output_tokens=2048):
    if not isinstance(prompt, str) or not prompt.strip():
        raise ValueError("Provide a nonempty text prompt.")
    if not isinstance(model, str) or not MODEL_ID.fullmatch(model):
        raise ValueError("Provide a valid API model ID from list_models.")
    if effort is not None and effort not in EFFORTS:
        raise ValueError("Provide a valid reasoning effort supported by this model.")
    if type(max_output_tokens) is not int or not 32 <= max_output_tokens <= MAX_OUTPUT_TOKENS:
        raise ValueError(f"max_output_tokens must be between 32 and {MAX_OUTPUT_TOKENS}.")
    payload = {"model": model, "input": prompt, "store": False, "max_output_tokens": max_output_tokens}
    if effort is None and model == DEFAULT_MODEL:
        effort = DEFAULT_EFFORT
    if effort is not None:
        payload["reasoning"] = {"effort": effort}
    response = api_request("/responses", require_key(), payload)
    texts, refusals = [], []
    for item in response.get("output", []):
        if item.get("type") != "message" or item.get("role") != "assistant":
            continue
        for part in item.get("content", []):
            if part.get("type") == "output_text" and isinstance(part.get("text"), str):
                texts.append(part["text"])
            elif part.get("type") == "refusal" and isinstance(part.get("refusal"), str):
                refusals.append(part["refusal"])
    return {"state": response.get("status", "unknown"), "model": response.get("model"),
            "requested_effort": effort, "effort": (response.get("reasoning") or {}).get("effort"),
            "response_id": response.get("id"), "answer": "\n\n".join(texts),
            "refusal": "\n\n".join(refusals) or None, "usage": response.get("usage"),
            "incomplete_reason": (response.get("incomplete_details") or {}).get("reason"),
            "error_code": (response.get("error") or {}).get("code")}


def object_schema(properties, required=()):
    return {"type": "object", "properties": properties, "required": list(required), "additionalProperties": False}


TOOLS = [
    {"name": "status", "description": "Verify the local Personal project credential and model catalog without generating text.",
     "inputSchema": object_schema({})},
    {"name": "list_models", "description": "Read the model IDs visible to this Personal project key.",
     "inputSchema": object_schema({})},
    {"name": "ask", "description": "Send an authorized request to the OpenAI Personal project's Responses API. Uses API quota.",
     "inputSchema": object_schema({
         "prompt": {"type": "string", "minLength": 1},
         "model": {"type": "string", "default": DEFAULT_MODEL},
         "effort": {"type": "string", "enum": list(EFFORTS),
                    "description": f"Defaults to {DEFAULT_EFFORT} for {DEFAULT_MODEL}; other models use their API default if omitted."},
         "max_output_tokens": {"type": "integer", "default": 2048, "minimum": 32, "maximum": MAX_OUTPUT_TOKENS},
     }, ("prompt",))},
]
HANDLERS = {"status": status, "list_models": list_models, "ask": ask}


def reply(message):
    params = message.get("params", {})
    method = message.get("method")
    result = {"jsonrpc": "2.0", "id": message["id"]}
    if not isinstance(params, dict):
        result["error"] = {"code": -32602, "message": "Invalid parameters."}
    elif method == "initialize":
        result["result"] = {"protocolVersion": params.get("protocolVersion", "2025-03-26"),
                            "serverInfo": {"name": "openai-personal", "version": VERSION},
                            "capabilities": {"tools": {}}}
    elif method == "ping":
        result["result"] = {}
    elif method == "tools/list":
        result["result"] = {"tools": TOOLS}
    elif method == "tools/call":
        failed = False
        try:
            value = HANDLERS[params["name"]](**params.get("arguments", {}))
        except ApiError as exc:
            value, failed = {"code": exc.code, "error": str(exc)}, True
        except (ValueError, TypeError, KeyError):
            value, failed = {"code": "INVALID_ARGUMENTS", "error": "Check the tool name and input schema."}, True
        except Exception:
            value, failed = {"code": "INTERNAL_ERROR", "error": "The local Personal API bridge encountered an unexpected error."}, True
        result["result"] = {"content": [{"type": "text", "text": json.dumps(value, ensure_ascii=False)}],
                            "isError": failed}
    else:
        result["error"] = {"code": -32601, "message": "Method unavailable."}
    with OUTPUT_LOCK:
        print(json.dumps(result, ensure_ascii=True), flush=True)


def main():
    workers = ThreadPoolExecutor(max_workers=4)
    try:
        for line in sys.stdin:
            try:
                message = json.loads(line)
            except (ValueError, RecursionError):
                continue
            if not isinstance(message, dict) or "id" not in message:
                continue
            if message.get("method") == "tools/call":
                workers.submit(reply, message)
            else:
                reply(message)
    finally:
        # Each local MCP connection has its own workers. After its client closes
        # stdin, discard waiting calls without affecting other connections.
        workers.shutdown(wait=True, cancel_futures=True)


if __name__ == "__main__":
    main()
