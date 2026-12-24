"""One-time interactive authorization. Never echoes or accepts the key as an argument."""

import ctypes
from ctypes import wintypes
from getpass import GetPassWarning, getpass
import sys
import time
import warnings

from credentials import save_key


def read_clipboard_text():
    user32 = ctypes.WinDLL("user32", use_last_error=True)
    kernel32 = ctypes.WinDLL("kernel32", use_last_error=True)
    user32.OpenClipboard.argtypes = [wintypes.HWND]
    user32.OpenClipboard.restype = wintypes.BOOL
    user32.CloseClipboard.argtypes = []
    user32.CloseClipboard.restype = wintypes.BOOL
    user32.GetClipboardData.argtypes = [wintypes.UINT]
    user32.GetClipboardData.restype = wintypes.HANDLE
    kernel32.GlobalSize.argtypes = [wintypes.HANDLE]
    kernel32.GlobalSize.restype = ctypes.c_size_t
    kernel32.GlobalLock.argtypes = [wintypes.HANDLE]
    kernel32.GlobalLock.restype = ctypes.c_void_p
    kernel32.GlobalUnlock.argtypes = [wintypes.HANDLE]
    kernel32.GlobalUnlock.restype = wintypes.BOOL

    for _ in range(10):
        if user32.OpenClipboard(None):
            break
        time.sleep(0.05)
    else:
        raise OSError("The clipboard is busy. Copy the key again and retry.")

    try:
        handle = user32.GetClipboardData(13)  # CF_UNICODETEXT
        if not handle:
            raise ValueError("No text was copied. Copy the project key in the browser first.")
        size = kernel32.GlobalSize(handle)
        if not 2 <= size <= 16384:
            raise ValueError("The clipboard does not contain a project key of the expected size.")
        pointer = kernel32.GlobalLock(handle)
        if not pointer:
            raise OSError("Windows could not read the copied text. Copy the key again and retry.")
        try:
            raw = ctypes.string_at(pointer, size - size % 2)
            return raw.decode("utf-16-le").split("\0", 1)[0]
        except UnicodeError:
            raise ValueError("The clipboard does not contain a readable project key.") from None
        finally:
            kernel32.GlobalUnlock(handle)
    finally:
        user32.CloseClipboard()


def main():
    if not sys.stdin.isatty():
        print("Open connect.cmd in a local terminal to enter the project key.")
        return 1
    print("Use a project key created in the Personal organization at https://platform.openai.com/api-keys")
    print("The key is saved under Codex/OpenAI-Personal in Windows Credential Manager.")
    try:
        with warnings.catch_warnings():
            warnings.simplefilter("error", GetPassWarning)
            entered = getpass("Copy the project key in your browser, then press Enter to save from the clipboard. "
                              "You can also paste here (hidden) and press Enter: ")
            save_key(entered if entered else read_clipboard_text())
    except (GetPassWarning, EOFError, KeyboardInterrupt):
        print("Key entry cancelled or the terminal cannot hide input.")
        return 1
    except (OSError, ValueError) as exc:
        print(exc)
        return 1
    print("Saved. Use @OpenAI Personal status to verify the key and project model access.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
