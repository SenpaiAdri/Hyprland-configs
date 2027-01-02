# AGENTS.md

Hyprland 0.57+ Lua configuration rooted at `hyprland.lua`. Apply all Hyprland changes in `hyprland.lua` and `conf/*.lua`; treat `archive/legacy-hyprlang-2026-10-30-174956/` as a read-only pre-0.57 backup.

## Where to Look

- Monitor layout & persistent workspace rules → `conf/monitors.lua`
- `PATH`, cursor theme/size, Qt/Electron Wayland env vars → `conf/environment.lua`
- Login-only autostart (`hl.on("hyprland.start")` runs once at login, not on reload) → `conf/autostart.lua`
- Visuals, borders, blur, animations, layout, input → `conf/appearance.lua`, `conf/animations.lua`, `conf/layout.lua`, `conf/input.lua`
- Keybindings & program/script paths → `conf/keybinds.lua`, `conf/programs.lua`
- Window rules → `conf/window-rules.lua`
- Idle, lock screen, and wallpaper daemon config → `hypridle.conf`, `hyprlock.conf`, `hyprpaper.conf`
- Night light toggle & OSD keybind wrapper → `scripts/toggle-sunset.sh`, `scripts/volume-osd.sh`
- Wallpaper CLI, daemon backend, palette generator, thumbnail cache, presets → `scripts/wallpaper/`

## Runtime Generated Files (Out of Repo)

`wallctl` generates these outside the repo; keep generated artifacts out of git:

- `~/.cache/wallpaper/colors.lua` — loaded by `hyprland.lua` via `pcall(dofile, ...)`
- `~/.cache/wallpaper/hyprlock-colors.conf` — sourced by `hyprlock.conf`
- `~/.cache/wallpaper/palette.json` (`bar_fg`, `bar_top_lum`, `tertiary`, `error` — consumed live by the Quickshell top bar's `BarPalette.qml`) and `~/.cache/wallpaper/thumbs/`
- `~/.local/state/wallpaper/current`
- `~/.config/kitty/colors.conf`

## Cross-Repo Contracts

- **Quickshell IPC (`~/.config/quickshell`)**: `conf/keybinds.lua`, `conf/programs.lua`, and `scripts/volume-osd.sh` call `quickshell ipc call` for targets `launcher`, `powermenu`, `notifs`, `wallpaper`, and `osd` (`popup <kind> <level> <muted>`).
- **WallpaperPicker → `wallctl`**: `~/.config/quickshell/components/WallpaperPicker.qml` invokes `~/.config/hypr/scripts/wallpaper/wallctl list --json` and `wallctl set <path>`. Keep these subcommands and the JSON schema backward-compatible:
  `{"current": "<path>", "items": [{"path": "<path>", "thumb": "<path>", "name": "<stem>"}]}`

## Conventions & Gotchas

- Use the Hyprland 0.57 Lua API: `hl.config(...)`, `hl.bind(...)`, `hl.dsp.*`, `hl.window_rule(...)`, `hl.monitor(...)`, `hl.workspace_rule(...)`.
- In `hypridle.conf`, keep Lua dispatch syntax for DPMS commands: `hyprctl dispatch 'hl.dsp.dpms({ action = "off" })'`.
- `scripts/wallpaper/` is a flat Python 3 + Pillow package executed via `wallctl` (`sys.dont_write_bytecode = True`, inserts its own directory into `sys.path`). Preserve atomic writes (`tempfile.mkstemp` + `os.replace`) for state and thumbnails, and preserve the daemon fallback order (`awww` → `swww` → `hyprpaper`).
- Stage files explicitly by path (never `git add -A`) — `conf/` contains empty hidden directories.
- Use conventional commit prefixes (`feat:`, `refactor:`, `chore:`, `docs:`).

## Verification

```bash
bash -n scripts/*.sh
PYTHONDONTWRITEBYTECODE=1 python3 -m py_compile scripts/wallpaper/*.py scripts/wallpaper/wallctl
./scripts/wallpaper/wallctl --help
# When inside a live Hyprland session:
hyprctl reload
```
