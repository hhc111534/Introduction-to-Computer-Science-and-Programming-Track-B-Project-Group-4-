import base64
import ctypes
import json
import os
import tempfile
from ctypes import wintypes
from pathlib import Path

APP_DIR_NAME = "paper-reader"
FILE_NAME = "settings.json"

class StoreError(Exception):
    pass

class Blob(ctypes.Structure):
    _fields_ = [("cbData", wintypes.DWORD), ("pbData", ctypes.POINTER(ctypes.c_char))]

is_windows = os.name == "nt"
if is_windows:
    crypt32 = ctypes.WinDLL("crypt32", use_last_error=True)
    kernel32 = ctypes.WinDLL("kernel32", use_last_error=True)
    crypt32.CryptProtectData.argtypes = [
        ctypes.POINTER(Blob),
        wintypes.LPCWSTR,
        ctypes.POINTER(Blob),
        ctypes.c_void_p,
        ctypes.c_void_p,
        wintypes.DWORD,
        ctypes.POINTER(Blob),
    ]
    crypt32.CryptProtectData.restype = wintypes.BOOL
    crypt32.CryptUnprotectData.argtypes = [
        ctypes.POINTER(Blob),
        ctypes.POINTER(wintypes.LPWSTR),
        ctypes.POINTER(Blob),
        ctypes.c_void_p,
        ctypes.c_void_p,
        wintypes.DWORD,
        ctypes.POINTER(Blob),
    ]
    crypt32.CryptUnprotectData.restype = wintypes.BOOL
    kernel32.LocalFree.argtypes = [ctypes.c_void_p]
    kernel32.LocalFree.restype = ctypes.c_void_p

def check_windows():
    if not is_windows:
        raise StoreError("当前系统不支持 DPAPI，请改用环境变量 DEEPSEEK_API_KEY。")

def protect(data):
    check_windows()
    buf = ctypes.create_string_buffer(data, len(data))
    in_blob = Blob(len(data), ctypes.cast(buf, ctypes.POINTER(ctypes.c_char)))
    out_blob = Blob()
    ok = crypt32.CryptProtectData(
        ctypes.byref(in_blob),
        "paper-reader api key",
        None,
        None,
        None,
        0,
        ctypes.byref(out_blob),
    )
    if not ok:
        raise StoreError("系统加密失败（错误码 " + str(ctypes.get_last_error()) + "）")
    try:
        return ctypes.string_at(out_blob.pbData, out_blob.cbData)
    finally:
        kernel32.LocalFree(out_blob.pbData)

def unprotect(data):
    check_windows()
    buf = ctypes.create_string_buffer(data, len(data))
    in_blob = Blob(len(data), ctypes.cast(buf, ctypes.POINTER(ctypes.c_char)))
    out_blob = Blob()
    ok = crypt32.CryptUnprotectData(
        ctypes.byref(in_blob),
        None,
        None,
        None,
        None,
        0,
        ctypes.byref(out_blob),
    )
    if not ok:
        raise StoreError("无法解密已保存的密钥（可能不是当前用户保存的）")
    try:
        return ctypes.string_at(out_blob.pbData, out_blob.cbData)
    finally:
        kernel32.LocalFree(out_blob.pbData)

def config_dir():
    override = os.environ.get("PAPER_READER_CONFIG_DIR")
    if override:
        return Path(override)
    appdata = os.environ.get("APPDATA")
    if appdata:
        return Path(appdata) / APP_DIR_NAME
    return Path.home() / ".paper-reader"

def settings_path():
    return config_dir() / FILE_NAME

def load():
    path = settings_path()
    if not path.is_file():
        return {}
    try:
        raw = json.loads(path.read_text(encoding="utf-8"))
        data = json.loads(unprotect(base64.b64decode(raw["blob"])).decode("utf-8"))
    except Exception:
        return {}
    if not isinstance(data, dict) or not data.get("api_key"):
        return {}
    return data

def save(api_key, model="", base_url=""):
    from paper_term_explainer.client import DeepSeekConfig

    api_key = api_key.strip()
    data = {
        "api_key": api_key,
        "model": model.strip() or "deepseek-chat",
        "base_url": base_url.strip() or "https://api.deepseek.com",
    }
    DeepSeekConfig(data["api_key"], data["model"], data["base_url"])
    blob = protect(json.dumps(data, ensure_ascii=False).encode("utf-8"))
    directory = config_dir()
    directory.mkdir(parents=True, exist_ok=True)
    handle, temp_name = tempfile.mkstemp(dir=str(directory), prefix=".settings-", suffix=".tmp")
    try:
        file = os.fdopen(handle, "wb")
        file.write(json.dumps({"v": 1, "blob": base64.b64encode(blob).decode("ascii")}).encode("utf-8"))
        file.close()
        os.replace(temp_name, settings_path())
    finally:
        if os.path.exists(temp_name):
            os.unlink(temp_name)

def clear():
    try:
        settings_path().unlink()
    except FileNotFoundError:
        pass

def status():
    data = load()
    return {
        "api_key_present": bool(data.get("api_key")),
        "model": data.get("model") or "deepseek-chat",
        "base_url": data.get("base_url") or "https://api.deepseek.com",
        "storage": "windows-dpapi",
        "storage_path": str(settings_path()),
    }

def apply_to_env(force=False):
    data = load()
    if not data.get("api_key"):
        return False

    def put(name, value):
        if force or not os.environ.get(name, "").strip():
            os.environ[name] = value

    put("DEEPSEEK_API_KEY", data["api_key"])
    put("DEEPSEEK_MODEL", data.get("model") or "deepseek-chat")
    put("DEEPSEEK_BASE_URL", data.get("base_url") or "https://api.deepseek.com")
    return True

def clear_env():
    names = ["DEEPSEEK_API_KEY", "DEEPSEEK_MODEL", "DEEPSEEK_BASE_URL"]
    for name in names:
        os.environ.pop(name, None)
