# Hyprland Config

Modular **Hyprland 0.57+** configuration written in Lua (`hyprland.lua` + `conf/*.lua`), paired with `hypridle`, `hyprlock`, `hyprpaper`, and a unified `wallctl` wallpaper and dynamic theming engine. Integrated with [Quickshell](https://github.com/SenpaiAdri/Quickshell-config).

## Repository Layout

```text
.
├── hyprland.lua              # Main entrypoint; loads cached colors and conf/* modules
├── hypridle.conf             # Idle dim, lock, DPMS off, and suspend schedule
├── hyprlock.conf             # Lock screen with screenshot blur, Inter UI, and fprintd auth
├── hyprpaper.conf            # Minimal hyprpaper config (splash disabled)
├── dim.frag                  # Screen shader fragment file
├── conf/
│   ├── monitors.lua          # Display layout and persistent workspace rules
│   ├── environment.lua       # PATH, cursor theme/size, Qt/Electron Wayland env vars
│   ├── autostart.lua         # Login-only startup apps and daemons
│   ├── appearance.lua        # Gaps, borders, rounding, opacity, shadow, blur, misc
│   ├── animations.lua        # Bezier curves and window/workspace/fade animations
│   ├── layout.lua            # Dwindle and master layout options
│   ├── input.lua             # Keyboard, cursor, and touchpad configuration
│   ├── programs.lua          # Default app and script paths
│   ├── keybinds.lua          # Keybindings and mouse/media bindings
│   └── window-rules.lua      # Floating rules for settings dialogs
├── scripts/
│   ├── toggle-sunset.sh      # Toggles hyprsunset between warm (4000K) and off (6500K)
│   ├── volume-osd.sh         # Volume, mic mute, and brightness wrapper with Quickshell OSD
│   └── wallpaper/
│       ├── wallctl           # Unified CLI entrypoint for wallpaper & theme control
│       ├── config.py         # Paths, supported extensions, and atomic state helpers
│       ├── backend.py        # Daemon fallback (awww -> swww -> hyprpaper) and apply pipeline
│       ├── theme.py          # Material tonal-spot dark palette generator and target reloader
│       ├── thumbs.py         # Path-hashed 480px PNG thumbnail cache and JSON listing builder
│       └── presets.json      # Optional per-filename palette overrides
└── archive/
    └── legacy-hyprlang-2026-10-30-174956/  # Pre-0.57 hyprlang backup (inactive)
```

## Key Features

### Dual-Monitor & Workspaces
- **`eDP-1`** (`1920x1200@60.01`, `0x0`, scale `1`): workspace `1` (default, persistent).
- **`HDMI-A-1`** (`1920x1080@144`, `1920x0`, scale `1`): workspaces `2`–`8` (persistent, `2` default).
- **Fallback**: any other output uses `preferred` mode, `auto` position, scale `1`.

### Wallpaper & Dynamic Theming (`wallctl`)
`scripts/wallpaper/wallctl` manages wallpapers from `~/Pictures/Wallpapers` (override with `WALLPAPER_DIR`) for `.jpg`, `.jpeg`, `.png`, and `.webp` files:

| Command | Description |
| --- | --- |
| `wallctl list [--json]` | List wallpapers, ensure thumbnails, prune stale cache entries |
| `wallctl set <path>` | Persist selection, apply wallpaper, regenerate theme, reload targets, notify |
| `wallctl random` | Apply a random wallpaper (excluding the current one when multiple exist) |
| `wallctl init` | Silently restore the saved wallpaper (or random fallback) on login |
| `wallctl theme <path>` | Regenerate and reload theme colors from an image without changing wallpaper |
| `wallctl prune` | Remove stale cached thumbnail files |

- **Daemon fallback order**: `awww` → `swww` → `hyprpaper`.
- **Palette generation**: Extracts dominant colors with Pillow (or uses per-filename overrides in `scripts/wallpaper/presets.json`), generates a dark tonal-spot palette, and checks top-strip luminance to pick contrasting `bar_fg` text for the Quickshell top bar.
- **Generated outputs**:
  - `~/.cache/wallpaper/colors.lua` (loaded by `hyprland.lua`)
  - `~/.cache/wallpaper/hyprlock-colors.conf` (sourced by `hyprlock.conf`)
  - `~/.cache/wallpaper/palette.json` (`bar_fg`, `bar_top_lum`, `tertiary`, `error` — consumed live by Quickshell's `BarPalette.qml`)
  - `~/.cache/wallpaper/thumbs/` (480px SHA-1-hashed PNG thumbnails)
  - `~/.local/state/wallpaper/current`
  - `~/.config/kitty/colors.conf`
- Reloads Kitty (`SIGUSR1`) and Hyprland (`hyprctl reload`) after applying a theme. Quickshell watches `palette.json` live.

### Idle & Lock
- **`hypridle.conf`**:
  - `1770s` (29m30s): dim screen to `10%` via `brightnessctl`
  - `1800s` (30m): lock session (`loginctl lock-session` / `hyprlock`)
  - `1830s` (30m30s): turn DPMS off
  - `2100s` (35m): `systemctl suspend`
- **`hyprlock.conf`**: blurred screenshot background, `Inter` typography, dynamic colors from `~/.cache/wallpaper/hyprlock-colors.conf`, and `fprintd` fingerprint authentication with PAM password fallback.

### Autostart
`conf/autostart.lua` uses `hl.on("hyprland.start", ...)` so entries run **once at login** (not on config reload):
- `quickshell`, `hyprpaper`, `hypridle`
- `antigravity` (workspace `1 silent`), `brave` (workspace `2`), `cursor` (workspace `3 silent`)
- `wl-paste` watchers for text and image history via `cliphist`
- `wallctl init`

## Keybindings

Defined in `conf/keybinds.lua` using defaults from `conf/programs.lua`.

### Apps & Launcher
| Binding | Action |
| --- | --- |
| `Alt + Q` | Terminal (`kitty -o remember_window_size=no`) |
| `Alt + Y` | File picker (`kitty ... -e yazi`) |
| `Alt + N` | Notes / editor (`mousepad`) |
| `Super + E` | File manager (`nautilus`) |
| `Alt + R` / `Super + D` | Toggle Quickshell app launcher |
| `Super + Shift + C` | Color picker (`hyprpicker -a`) |
| `Print` | Screenshot region (`hyprshot -m region`) |
| `Super + Print` | Screenshot window (`hyprshot -m window`) |

### Windows & Workspaces
| Binding | Action |
| --- | --- |
| `Alt + C` | Close active window |
| `Super + V` | Toggle floating |
| `Alt + h / j / k / l` | Move focus left / down / up / right |
| `Alt + 1..8` | Switch to workspace `1`–`8` |
| `Super + Tab` / `Alt + Tab` | Switch to previous workspace |
| `Super + Shift + 1..8` | Move active window to workspace `1`–`8` |
| `Super + Scroll Down / Up` | Next / previous workspace |
| `Super + S` | Toggle special workspace (`magic`) |
| `Super + Shift + S` | Move window to `special:magic` |
| `Super + Left Drag` | Move window |
| `Super + Right Drag` | Resize window |
| `Super + M` | Exit Hyprland |

### Media & Hardware OSD
| Binding | Action |
| --- | --- |
| `XF86AudioRaiseVolume` / `LowerVolume` | Adjust sink volume ±5% with Quickshell OSD |
| `XF86AudioMute` / `XF86AudioMicMute` | Toggle sink / source mute with Quickshell OSD |
| `XF86MonBrightnessUp` / `Down` | Adjust brightness ±5% with Quickshell OSD |
| `XF86AudioPlay` / `Pause` / `Next` / `Prev` | Media playback control (`playerctl`) |

### Wallpaper, Notifications, Night Light & Power
| Binding | Action |
| --- | --- |
| `Super + W` | Toggle Quickshell wallpaper picker |
| `Super + Shift + W` | Set random wallpaper (`wallctl random`) |
| `Super + N` | Toggle Quickshell notification center |
| `Super + Shift + N` | Toggle night light (`4000K` ↔ `6500K`) |
| `Super + L` / `Super + Shift + L` | Lock screen (`hyprlock`) |
| `Alt + F4` / `Super + P` | Toggle Quickshell power menu |
| `XF86PowerOff` | Lock and suspend |

## Dependencies

- **Core**: `hyprland` (0.57+), `hyprlock`, `hypridle`, `hyprpaper` (or `awww` / `swww`), `hyprsunset`, `hyprshot`, `hyprpicker`
- **Shell & UI**: `quickshell`, `kitty`, `nautilus`, `yazi`, `mousepad`, `Bibata-Modern-Ice` cursor theme, `Inter` font
- **System & Media**: `cliphist`, `wl-clipboard`, `wireplumber` (`wpctl`), `brightnessctl`, `playerctl`, `fprintd`, `libnotify` (`notify-send`)
- **Theming CLI**: `python` 3 with `python-pillow`

## Setup & Usage

```bash
git clone https://github.com/SenpaiAdri/hyprland-configs.git ~/.config/hypr
hyprctl reload
~/.config/hypr/scripts/wallpaper/wallctl init
```

Edit `conf/monitors.lua` and `conf/environment.lua` (notably `PATH`) to match your displays and user directories before starting a session.
