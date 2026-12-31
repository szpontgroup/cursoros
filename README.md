<div align="center">

<img src="assets/cursoros-logo.webp" alt="CursorOS logo" width="180" />

# CursorOS

### Your system. Your choices.

**An Arch Linux-based operating system built around performance, customization, simplicity, and user control.**

[![License: GPL v3](https://img.shields.io/badge/License-GPLv3-blue.svg)](LICENSE)
![Status: Early development](https://img.shields.io/badge/status-early%20development-orange)
![Base: Arch Linux](https://img.shields.io/badge/base-Arch%20Linux-1793D1?logo=arch-linux&logoColor=white)

*Less running in the background. More control in your hands.*

</div>

---

## ✨ About

CursorOS is a personal operating-system project built on Arch Linux. The goal is to create a polished, configurable Linux experience that stays out of the user's way.

CursorOS is being designed around one simple idea:

> **A computer should run what its user needs, not a pile of unnecessary background tasks.**

The project is at a very early stage. Features described below are goals and plans, not promises that they are already implemented. There is no production-ready installer or ISO yet.

## 🧭 Project principles

| Principle | What it means |
| --- | --- |
| **User choice** | Choose which applications and optional components are installed. |
| **Minimal background activity** | Avoid unnecessary always-running services and explain what each service does. |
| **Transparency** | Make system activity, updates, and background services understandable. |
| **Performance** | Keep the base installation focused and avoid needless resource usage. |
| **Customization** | Give users meaningful control over their desktop and system. |
| **Open source** | Develop the project's own code in the open and welcome constructive feedback. |

## 🖥️ Planned experience

- **Arch Linux base** — a flexible rolling-release foundation.
- **Hyprland** — the planned Wayland compositor.
- **Noctalia** — the planned desktop shell and user interface.
- **GNOME Files** — the planned graphical file manager.
- **Custom installer** — a guided installation with optional application selection.
- **Hardware detection** — identify supported hardware and offer suitable drivers, including NVIDIA where compatible.
- **Lean system services** — start optional components only when needed.
- **Visual identity** — custom CursorOS branding, boot experience, and system styling.

## 📦 Application selection

The installer is planned to let users choose the applications they actually want.

Potential sources:

- **Official Arch repositories** through pacman.
- **Flatpak** applications, where enabled.
- **AUR** packages, clearly identified as community-maintained build recipes.

The installer should show package sources, dependencies, and a final installation summary before making changes. AUR packages will not be presented as official Arch packages.

## ⚙️ System components on the roadmap

| Component | Purpose |
| --- | --- |
| **Cursor Automations** | User-defined actions triggered by events such as power changes or connected devices. |
| **Cursor Hardware Center** | Hardware information, driver guidance, and device diagnostics. |
| **Cursor Doctor** | Help diagnose common system issues and create a local report. |
| **Cursor Recovery** | Explore safe recovery and snapshot options. |
| **Cursor Update Guard** | Check updates and highlight potential problems before installation. |
| **Background Activity** | Show which services are running and why. |

These components are planned. The project will prefer existing, well-maintained Linux facilities over reinventing core system functionality.

## 🛣️ Development status

CursorOS is currently in **early development / planning**. The priorities are to establish the system architecture, build a reliable installation process, and validate the core desktop before adding optional tools.

An experimental, untested first version of the live ISO profile and installer is in [system/](system/README.md) (documentation in Polish).

See [ROADMAP.md](ROADMAP.md) for the current direction.

## 🤝 Community and feedback

Ideas, thoughtful feedback, and bug reports will help shape CursorOS as development progresses.

- Open an **Issue** to report a problem or suggest an improvement.
- Include system details and clear reproduction steps when reporting a bug.
- Please check existing issues before opening a duplicate.
- Be respectful and constructive when discussing proposals.

The project may change direction as ideas are tested. Not every suggestion will become a feature.

## 🔐 Licensing

The original CursorOS project code in this repository is licensed under the **GNU General Public License v3.0**. See [LICENSE](LICENSE).

CursorOS is based on Arch Linux and may include third-party software with separate licenses. Each component retains its own licensing terms; the repository's license does not replace those licenses.

## ⚠️ Disclaimer

CursorOS is an experimental project under active development. It is not currently recommended as a replacement for a working daily-use operating system. Do not install experimental builds on a computer containing important data without a verified backup.

---

<div align="center">

**CursorOS** · Built with care, shaped by its users.

</div>
