-- CursorOS: Hyprland + Noctalia
local mod = "SUPER"
local ipc = "noctalia msg "

-- układ klawiatury zapisuje instalator
local ok, localcfg = pcall(dofile, os.getenv("HOME") .. "/.config/hypr/local.lua")
if not ok or type(localcfg) ~= "table" then localcfg = { kb_layout = "pl" } end

local function is_live()
    local f = io.open("/run/cursoros-live", "r")
    if f then f:close() return true end
    return false
end

hl.monitor({ output = "", mode = "preferred", position = "auto", scale = "auto" })

hl.env("XCURSOR_SIZE", "24")
hl.env("XCURSOR_THEME", "Adwaita")

-- tylko NVIDIA (plik tworzy instalator); na laptopach z dwiema kartami nie ustawiamy nic
local nv = io.open("/etc/cursoros-nvidia", "r")
if nv then
    nv:close()
    hl.env("LIBVA_DRIVER_NAME", "nvidia")
    hl.env("__GLX_VENDOR_LIBRARY_NAME", "nvidia")
    hl.env("NVD_BACKEND", "direct")
end

hl.on("hyprland.start", function()
    hl.exec_cmd("dbus-update-activation-environment --systemd WAYLAND_DISPLAY XDG_CURRENT_DESKTOP")
    hl.exec_cmd("gsettings set org.gnome.desktop.interface color-scheme prefer-dark")
    hl.exec_cmd("gsettings set org.gnome.desktop.interface gtk-theme adw-gtk3-dark")
    hl.exec_cmd("xdg-user-dirs-update")
    hl.exec_cmd("noctalia")
    -- najpierw dopasuj ekran, potem otwórz instalator
    if is_live() then
        hl.exec_cmd("cursoros-display; cursoros-installer")
    else
        hl.exec_cmd("cursoros-display")
    end
end)

hl.config({
    general = {
        gaps_in = 5,
        gaps_out = 10,
        border_size = 1,
        layout = "dwindle",
        col = { active_border = "rgba(cba6f7ff)", inactive_border = "rgba(313244ff)" },
    },
    decoration = {
        rounding = 14,
        shadow = { enabled = true, range = 20, render_power = 3, color = 0x99000000 },
        blur = { enabled = true, size = 6, passes = 2 },
    },
    animations = { enabled = true },
    dwindle = { preserve_split = true },
    input = {
        kb_layout = localcfg.kb_layout,
        follow_mouse = 1,
        touchpad = { natural_scroll = true },
    },
    misc = { disable_hyprland_logo = true, force_default_wallpaper = 0, background_color = 0xff000000 },
})

hl.curve("smooth", { type = "bezier", points = { { 0.22, 1 }, { 0.36, 1 } } })
hl.animation({ leaf = "windows", enabled = true, speed = 4, bezier = "smooth", style = "popin 90%" })
hl.animation({ leaf = "fade", enabled = true, speed = 3, bezier = "smooth" })
hl.animation({ leaf = "workspaces", enabled = true, speed = 4, bezier = "smooth", style = "slide" })

hl.gesture({ fingers = 3, direction = "horizontal", action = "workspace" })

hl.window_rule({ match = { class = "dev.noctalia.Noctalia" }, float = true, center = true })

-- aplikacje
hl.bind(mod .. " + Return", hl.dsp.exec_cmd("kitty"))
hl.bind(mod .. " + B", hl.dsp.exec_cmd("firefox"))
hl.bind(mod .. " + E", hl.dsp.exec_cmd("nautilus"))
-- Noctalia
hl.bind(mod .. " + Space", hl.dsp.exec_cmd(ipc .. "panel-toggle launcher"))
hl.bind(mod .. " + A", hl.dsp.exec_cmd(ipc .. "panel-toggle control-center"))
hl.bind(mod .. " + comma", hl.dsp.exec_cmd(ipc .. "settings-toggle"))
hl.bind(mod .. " + L", hl.dsp.exec_cmd(ipc .. "session lock"))
hl.bind("Print", hl.dsp.exec_cmd(ipc .. "screenshot-region"))
-- okna
hl.bind(mod .. " + Q", hl.dsp.window.close())
hl.bind(mod .. " + V", hl.dsp.window.float({ action = "toggle" }))
hl.bind(mod .. " + F", hl.dsp.window.fullscreen())
hl.bind(mod .. " + SHIFT + M", hl.dsp.exit())
for _, d in ipairs({ "left", "right", "up", "down" }) do
    hl.bind(mod .. " + " .. d, hl.dsp.focus({ direction = d }))
end
for i = 1, 10 do
    local key = i % 10
    hl.bind(mod .. " + " .. key, hl.dsp.focus({ workspace = i }))
    hl.bind(mod .. " + SHIFT + " .. key, hl.dsp.window.move({ workspace = i }))
end
hl.bind(mod .. " + mouse:272", hl.dsp.window.drag(), { mouse = true })
hl.bind(mod .. " + mouse:273", hl.dsp.window.resize(), { mouse = true })

hl.bind("XF86AudioRaiseVolume", hl.dsp.exec_cmd(ipc .. "volume-up"), { locked = true, repeating = true })
hl.bind("XF86AudioLowerVolume", hl.dsp.exec_cmd(ipc .. "volume-down"), { locked = true, repeating = true })
hl.bind("XF86AudioMute", hl.dsp.exec_cmd(ipc .. "volume-mute"), { locked = true })
hl.bind("XF86MonBrightnessUp", hl.dsp.exec_cmd(ipc .. "brightness-up"), { locked = true, repeating = true })
hl.bind("XF86MonBrightnessDown", hl.dsp.exec_cmd(ipc .. "brightness-down"), { locked = true, repeating = true })
hl.bind("XF86AudioPlay", hl.dsp.exec_cmd("playerctl play-pause"), { locked = true })
