# Add Devices to Chrome DevTools

Add a curated set of custom emulated devices (tablets, foldables, phones, notebooks, and ultrawide displays) to **Google Chrome DevTools**.

Device definitions live in [`devices.json`](devices.json). The Python script merges them into your Chrome profile Preferences so they show up in the device toolbar dropdown.

## Requirements

- Google Chrome
- Python 3.8+ (standard library only — no `pip install` needed)

## Install

### 1. Get the project

```bash
git clone https://github.com/getneerajk/add-devices-to-chrome-devtools.git
cd add-devices-to-chrome-devtools
```

Or download the ZIP from GitHub and extract it.

### 2. Quit Chrome completely

Chrome must be fully closed before you run the script. If Chrome is still running, it can overwrite Preferences on exit and your devices will disappear.

- **macOS:** Chrome → Quit Google Chrome (or `Cmd+Q`)
- **Windows:** Close all Chrome windows; check Task Manager that `chrome.exe` is gone
- **Linux:** Close all Chrome windows; confirm with `pgrep -a chrome` if needed

### 3. Run the script

```bash
python3 add_devices.py
```

On Windows you may need:

```bash
python add_devices.py
```

You should see output similar to:

```text
Loaded 12 devices from .../devices.json
Chrome user data: ...
Target profile: ...
Updated N existing managed device(s).
Added N new devices to Chrome DevTools.
Success. Open Chrome → DevTools → device toolbar → device dropdown.
```

### 4. Verify in DevTools

1. Open Chrome again
2. Open DevTools (`F12` or `Ctrl+Shift+I` / `Cmd+Option+I`)
3. Turn on the device toolbar
4. Open the device dropdown — your custom devices should appear

If a device is missing, open the dropdown → **Edit…** and enable it.

## Included devices

| Device | Type | Portrait CSS | DPR |
|--------|------|--------------|-----|
| iPad Pro 12.9-inch (4:3) | tablet | 1024 × 1366 | 2 |
| iPad Pro 13-inch M4 (4:3) | tablet | 1032 × 1376 | 2 |
| iPad mini 6th/7th Gen (~3:2) | tablet | 744 × 1133 | 2 |
| Galaxy Tab S9 11-inch (16:10) | tablet | 800 × 1280 | 2 |
| Galaxy Tab S9+ 12.4-inch (16:10) | tablet | 876 × 1400 | 2 |
| Galaxy Tab S9 Ultra 14.6-inch (16:10) | tablet | 924 × 1480 | 2 |
| Galaxy Z Fold 6 Cover (22:9) | phone | 344 × 882 | 2.625 |
| Pixel 9 Pro Fold Unfolded (~1:1) | tablet | 853 × 910 | 2.625 |
| Sony Xperia 1 VI (19.5:9) | phone | 393 × 851 | 2.75 |
| Surface Pro 9 (3:2) | notebook | 960 × 1440 | 2 |
| MacBook Pro 16-inch (16:10) | notebook | 1117 × 1728 | 2 |
| Odyssey G9 Super Ultrawide (32:9) | notebook | 1440 × 5120 | 1 |

All devices include both portrait and landscape modes so the DevTools rotate control works. Notebooks start in landscape.

> **Note:** Portrait sizes are stored as CSS pixels for the vertical orientation. Landscape is the swapped pair (for example MacBook Pro landscape is **1728 × 1117**).

## Customize devices

Edit [`devices.json`](devices.json), then quit Chrome and re-run `python3 add_devices.py`.

### Device fields

| Field | Required | Description |
|-------|----------|-------------|
| `title` | yes | Name shown in the DevTools dropdown |
| `type` | yes | `phone`, `tablet`, or `notebook` |
| `width` | yes | Portrait CSS width (**must be ≤ height**) |
| `height` | yes | Portrait CSS height |
| `dpr` | yes | Device pixel ratio |
| `user_agent` | no | Key from `user_agents`, a full UA string, or `""` |
| `touch` | no | Default `true` |
| `mobile` | no | Default `true` |
| `foldable` | no | Default `false` |
| `default_orient` | no | `vertical` (default) or `horizontal` — starting orientation |

User-agent shortcuts are defined under `user_agents` in the same file (`ipad`, `android_tab`, `android_phone`).

Example entry:

```json
{
  "title": "My Custom Phone",
  "type": "phone",
  "width": 390,
  "height": 844,
  "dpr": 3,
  "user_agent": "android_phone",
  "default_orient": "vertical"
}
```

## Which Chrome profile is updated?

The script targets the **last used** Chrome profile (from `Local State`). If that cannot be resolved, it uses `Default`.

To confirm your profile path in Chrome, open:

```text
chrome://version
```

and check **Profile Path**.

### Custom Chrome / Chromium data directory

If Chrome stores data somewhere else (portable install, Chromium, company policy path), set:

```bash
# macOS / Linux
export CHROME_USER_DATA_DIR="/path/to/Chrome/User Data"
python3 add_devices.py
```

```powershell
# Windows PowerShell
$env:CHROME_USER_DATA_DIR = "C:\Path\To\Chrome\User Data"
python add_devices.py
```

Default locations when unset:

| OS | Chrome user data directory |
|----|----------------------------|
| Linux | `~/.config/google-chrome` |
| macOS | `~/Library/Application Support/Google/Chrome` |
| Windows | `%LOCALAPPDATA%\Google\Chrome\User Data` |

## Safety

- A backup is written next to Preferences as `Preferences.bak` before changes
- Re-running the script updates devices that share the same `title` and leaves unrelated custom devices alone
- Always quit Chrome before running

## Troubleshooting

**Script says Chrome is running**  
Quit every Chrome window and background process, then try again.

**Devices do not appear**  
1. Confirm you quit Chrome before running the script  
2. Confirm `chrome://version` Profile Path matches the path printed by the script  
3. In DevTools device dropdown → **Edit…** and enable the devices  

**Wrong profile updated**  
Open the Chrome profile you care about once (so it becomes last used), quit Chrome, and run again — or set `CHROME_USER_DATA_DIR` / use the correct user-data root that contains that profile.

**Want to undo**  
Restore from `Preferences.bak` in the same profile folder (with Chrome quit), or remove the devices via DevTools → device dropdown → **Edit…**.

## License

MIT — see [LICENSE](LICENSE).
