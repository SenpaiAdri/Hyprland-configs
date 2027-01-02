local programs = require("conf.programs")

-- This event runs once at login, not on configuration reload.
hl.on("hyprland.start", function()
    hl.exec_cmd("quickshell")
    hl.exec_cmd("antigravity", { workspace = "1 silent" })
    hl.exec_cmd("brave", { workspace = "2" })
    hl.exec_cmd("cursor", { workspace = "3 silent" })
    hl.exec_cmd("hyprpaper")
    hl.exec_cmd("hypridle")
    hl.exec_cmd("wl-paste --type text --watch cliphist store")
    hl.exec_cmd("wl-paste --type image --watch cliphist store")
    hl.exec_cmd(programs.wallpaper .. " init")
end)
