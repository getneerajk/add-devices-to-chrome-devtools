#!/usr/bin/env python3
"""Add custom emulated devices to Chrome DevTools Preferences.

Device definitions live in devices.json next to this script.
Chrome must be fully quit before running this, or it will overwrite
Preferences on exit and your devices will disappear.
"""

import json
import os
import platform
import shutil
import subprocess
import sys


SCRIPT_DIR = os.path.dirname(os.path.abspath(__file__))
DEVICES_JSON = os.path.join(SCRIPT_DIR, "devices.json")


def chrome_user_data_dir() -> str:
    """Return the Google Chrome user-data directory for this OS."""
    override = os.environ.get("CHROME_USER_DATA_DIR")
    if override:
        return os.path.expanduser(override)

    system = platform.system()
    if system == "Darwin":
        return os.path.expanduser("~/Library/Application Support/Google/Chrome")
    if system == "Windows":
        local_app_data = os.environ.get("LOCALAPPDATA")
        if not local_app_data:
            raise FileNotFoundError("LOCALAPPDATA is not set; cannot locate Chrome.")
        return os.path.join(local_app_data, "Google", "Chrome", "User Data")
    # Linux and other Unix-like systems
    return os.path.expanduser("~/.config/google-chrome")


def chrome_is_running() -> bool:
    system = platform.system()
    try:
        if system == "Windows":
            out = subprocess.check_output(
                ["tasklist", "/FI", "IMAGENAME eq chrome.exe"],
                text=True,
                stderr=subprocess.DEVNULL,
            )
            return "chrome.exe" in out.lower()
        if system == "Darwin":
            out = subprocess.check_output(
                ["pgrep", "-fl", "Google Chrome"],
                text=True,
                stderr=subprocess.DEVNULL,
            )
            return bool(out.strip())
        out = subprocess.check_output(
            ["pgrep", "-f", "chrome"],
            text=True,
            stderr=subprocess.DEVNULL,
        )
        # Ignore helpers that are not the main browser binary when possible
        lines = [line for line in out.splitlines() if line.strip()]
        return bool(lines)
    except (subprocess.CalledProcessError, FileNotFoundError):
        return False


def resolve_profile_dir(chrome_dir: str) -> str:
    """Prefer last-used profile from Local State; fall back to Default."""
    local_state_path = os.path.join(chrome_dir, "Local State")
    if os.path.exists(local_state_path):
        with open(local_state_path, "r", encoding="utf-8") as f:
            local_state = json.load(f)
        last_used = local_state.get("profile", {}).get("last_used")
        if last_used:
            candidate = os.path.join(chrome_dir, last_used)
            if os.path.isdir(candidate):
                return candidate
    return os.path.join(chrome_dir, "Default")


def make_device(
    title,
    dev_type,
    width,
    height,
    dpr,
    ua="",
    touch=True,
    mobile=True,
    foldable=False,
    default_orient="vertical",
):
    """Build a DevTools custom device.

    width/height must be the *portrait* (vertical) CSS size. DevTools always
    stores vertical + horizontal by swapping those two values. Passing a
    landscape size here (e.g. 1728x1117) makes horizontal mode show 1117x1728.
    """
    if width > height:
        raise ValueError(
            f"{title}: pass portrait CSS size (width <= height); got {width}x{height}. "
            "For laptops/monitors use the short side as width, e.g. 1117x1728."
        )

    caps = []
    if touch:
        caps.append("touch")
    if mobile:
        caps.append("mobile")

    # Always register both orientations so DevTools rotate works.
    # default_orient only picks which mode comes first when the device is selected.
    insets = {"left": 0, "top": 0, "right": 0, "bottom": 0}
    vertical = {"title": "default", "orientation": "vertical", "insets": insets}
    horizontal = {"title": "default", "orientation": "horizontal", "insets": insets}
    if default_orient == "horizontal":
        modes = [horizontal, vertical]
    else:
        modes = [vertical, horizontal]

    return {
        "title": title,
        "type": dev_type,
        "user-agent": ua,
        "capabilities": caps,
        "screen": {
            "device-pixel-ratio": dpr,
            "vertical": {"width": width, "height": height},
            "horizontal": {"width": height, "height": width},
        },
        "modes": modes,
        "show-by-default": True,
        "dual-screen": False,
        "foldable-screen": foldable,
        "show": "Always",
    }


def load_devices(path: str = DEVICES_JSON):
    with open(path, "r", encoding="utf-8") as f:
        data = json.load(f)

    user_agents = data.get("user_agents", {})
    obsolete_titles = set(data.get("obsolete_titles", []))
    devices = []

    for entry in data["devices"]:
        ua_key = entry.get("user_agent", "")
        ua = user_agents.get(ua_key, ua_key) if ua_key else ""
        devices.append(
            make_device(
                title=entry["title"],
                dev_type=entry["type"],
                width=entry["width"],
                height=entry["height"],
                dpr=entry["dpr"],
                ua=ua,
                touch=entry.get("touch", True),
                mobile=entry.get("mobile", True),
                foldable=entry.get("foldable", False),
                default_orient=entry.get("default_orient", "vertical"),
            )
        )

    return devices, obsolete_titles


def add_devices_to_prefs(prefs_path: str, devices, obsolete_titles) -> int:
    if not os.path.exists(prefs_path):
        raise FileNotFoundError(f"Could not find Chrome Preferences at {prefs_path}")

    shutil.copy2(prefs_path, prefs_path + ".bak")

    with open(prefs_path, "r", encoding="utf-8") as f:
        prefs = json.load(f)

    devtools_prefs = prefs.setdefault("devtools", {}).setdefault("preferences", {})
    key = (
        "customEmulatedDeviceList"
        if ("customEmulatedDeviceList" in devtools_prefs and "custom-emulated-device-list" not in devtools_prefs)
        else "custom-emulated-device-list"
    )

    existing_devices = json.loads(devtools_prefs.get(key, "[]"))
    managed_titles = {d["title"] for d in devices} | obsolete_titles
    before_titles = {d.get("title") for d in existing_devices}

    non_managed = [d for d in existing_devices if d.get("title") not in managed_titles]
    existing_devices = non_managed + list(devices)

    added = sum(1 for d in devices if d["title"] not in before_titles)
    updated = sum(1 for d in devices if d["title"] in before_titles)

    devtools_prefs[key] = json.dumps(existing_devices)

    with open(prefs_path, "w", encoding="utf-8") as f:
        json.dump(prefs, f, separators=(",", ":"))

    print(f"Updated {updated} existing managed device(s).")
    return added


def main() -> int:
    if chrome_is_running():
        print(
            "ERROR: Google Chrome is currently running.\n"
            "Quit Chrome completely (all windows), then re-run this script.\n"
            "Otherwise Chrome will overwrite Preferences and discard the devices.",
            file=sys.stderr,
        )
        return 1

    if not os.path.exists(DEVICES_JSON):
        print(f"ERROR: devices file not found: {DEVICES_JSON}", file=sys.stderr)
        return 1

    devices, obsolete_titles = load_devices()
    print(f"Loaded {len(devices)} devices from {DEVICES_JSON}")

    chrome_dir = chrome_user_data_dir()
    profile_dir = resolve_profile_dir(chrome_dir)
    prefs_path = os.path.join(profile_dir, "Preferences")
    print(f"Chrome user data: {chrome_dir}")
    print(f"Target profile: {profile_dir}")

    added = add_devices_to_prefs(prefs_path, devices, obsolete_titles)

    with open(prefs_path, "r", encoding="utf-8") as f:
        prefs = json.load(f)
    key = "custom-emulated-device-list"
    if "customEmulatedDeviceList" in prefs.get("devtools", {}).get("preferences", {}):
        if "custom-emulated-device-list" not in prefs["devtools"]["preferences"]:
            key = "customEmulatedDeviceList"
    installed = json.loads(prefs["devtools"]["preferences"].get(key, "[]"))
    titles = {d.get("title") for d in installed}
    missing = [d["title"] for d in devices if d["title"] not in titles]

    print(f"Added {added} new devices to Chrome DevTools.")
    print(f"Custom device count now: {len(installed)}")
    if missing:
        print("WARNING: some expected titles are still missing:", missing, file=sys.stderr)
        return 2

    print("Success. Open Chrome → DevTools → device toolbar → device dropdown.")
    print("Your custom devices should appear (Edit… if you need to toggle visibility).")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
