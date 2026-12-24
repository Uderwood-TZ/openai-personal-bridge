"""Read and store exactly one project credential in Windows Credential Manager."""

import ctypes
from ctypes import wintypes
import os

TARGET = "Codex/OpenAI-Personal"
ENV_NAME = "OPENAI_PERSONAL_API_KEY"
STANDARD_ENV_NAME = "OPENAI_API_KEY"
CRED_TYPE_GENERIC = 1
CRED_PERSIST_LOCAL_MACHINE = 2
ERROR_NOT_FOUND = 1168
MAX_CREDENTIAL_BYTES = 2560
BYTE_POINTER = ctypes.POINTER(ctypes.c_ubyte)


class Credential(ctypes.Structure):
    _fields_ = [
        ("Flags", wintypes.DWORD), ("Type", wintypes.DWORD),
        ("TargetName", wintypes.LPWSTR), ("Comment", wintypes.LPWSTR),
        ("LastWritten", wintypes.FILETIME), ("CredentialBlobSize", wintypes.DWORD),
        ("CredentialBlob", BYTE_POINTER), ("Persist", wintypes.DWORD),
        ("AttributeCount", wintypes.DWORD), ("Attributes", ctypes.c_void_p),
        ("TargetAlias", wintypes.LPWSTR), ("UserName", wintypes.LPWSTR),
    ]


def credential_api():
    api = ctypes.WinDLL("Advapi32", use_last_error=True)
    api.CredReadW.argtypes = [wintypes.LPCWSTR, wintypes.DWORD, wintypes.DWORD,
                             ctypes.POINTER(ctypes.POINTER(Credential))]
    api.CredReadW.restype = wintypes.BOOL
    api.CredWriteW.argtypes = [ctypes.POINTER(Credential), wintypes.DWORD]
    api.CredWriteW.restype = wintypes.BOOL
    api.CredFree.argtypes = [ctypes.c_void_p]
    api.CredFree.restype = None
    return api


def validate_key(value):
    key = value.strip()
    if not key.startswith("sk-proj-") or len(key) == len("sk-proj-") or not all(33 <= ord(char) <= 126 for char in key):
        raise ValueError("Enter a project API key (sk-proj-...) from the Personal project.")
    if len(key) > MAX_CREDENTIAL_BYTES:
        raise ValueError("The project API key exceeds the system credential size limit.")
    return key


def read_key():
    configured = os.environ.get(ENV_NAME)
    if configured:
        return validate_key(configured)
    api = credential_api()
    ptr = ctypes.POINTER(Credential)()
    if not api.CredReadW(TARGET, CRED_TYPE_GENERIC, 0, ctypes.byref(ptr)):
        code = ctypes.get_last_error()
        if code == ERROR_NOT_FOUND:
            standard = os.environ.get(STANDARD_ENV_NAME)
            return validate_key(standard) if standard else None
        raise OSError(code, "Windows Credential Manager could not read the Personal project credential.")
    try:
        value = ptr.contents
        return validate_key(ctypes.string_at(value.CredentialBlob, value.CredentialBlobSize).decode("ascii"))
    except UnicodeError:
        raise ValueError("Re-enter the Personal project key using connect.cmd.") from None
    finally:
        api.CredFree(ptr)


def save_key(value):
    key = validate_key(value)
    blob = ctypes.create_string_buffer(key.encode("ascii"))
    item = Credential(Type=CRED_TYPE_GENERIC, TargetName=TARGET,
                      Comment="Local Codex OpenAI Personal project API key",
                      CredentialBlobSize=len(key), CredentialBlob=ctypes.cast(blob, BYTE_POINTER),
                      Persist=CRED_PERSIST_LOCAL_MACHINE, UserName="OpenAI Personal")
    try:
        if not credential_api().CredWriteW(ctypes.byref(item), 0):
            raise OSError(ctypes.get_last_error(), "Windows Credential Manager could not save the credential.")
    finally:
        ctypes.memset(blob, 0, ctypes.sizeof(blob))
