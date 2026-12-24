# HARPY HDE — Desktop Environment

## Purpose and visual identity

HARPY HDE is the native desktop environment for HARPY OS. Its visual direction is the approved dark graphite interface with forest-green and neon-green accents, Portuguese labels, a compact launcher, system telemetry, a security panel, and a custom Harpy mark.

The official mascot is the Brazilian harpy eagle (Harpia harpyja), not the bald eagle. Artwork must preserve the harpy's slate-grey head, double feather crest, facial disk, strong hooked beak, and dark collar/plumage. The vector artwork in this source tree is an initial original emblem and wallpaper asset; final mascot artwork remains open to refinement.

## Initial implementation

- Wayland compositor: Labwc.
- Desktop shell: native C++ application using Qt 6, Qt Quick, and QML.
- System bridge: a read-only C++ QObject that samples /proc/stat, /proc/meminfo, /proc/uptime, root filesystem capacity, and systemd unit state.
- Application launch: strict allowlist of known application identifiers. The shell does not accept arbitrary shell commands.
- Runtime modules: Qt Quick/QML controls, Qt Wayland, SVG plugin, Foot terminal, Thunar, and selected desktop utilities.
- Session: harpy-hde Wayland session definition, Labwc autostart, and LXQt PolicyKit agent for graphical authorization prompts.

The shell currently exposes CPU, memory, root filesystem use, uptime, nftables service state, and AppArmor service state. Security indicators are local service-state observations only; they are not a complete security audit or a guarantee that the host is secure.

## Build integration

The source lives under hde/. scripts/configure-live-build.sh stages this source into the generated chroot overlay at /usr/src/harpy-hde. The 0300-harpy-hde-build.hook.chroot hook compiles the shell with CMake/Ninja inside the image build and installs the resulting executable and session files. Temporary compiler packages are purged after compilation; runtime Qt and Wayland packages remain installed.

XFCE remains the configured live-session fallback for now. The HDE session is installed as a selectable Wayland session, but the project must not switch the default login session until LightDM/display-manager compatibility, compositor startup, login, lock, suspend, multi-monitor, and fallback behavior have been tested in a disposable VM.

## HORÚS AI launcher integration

The launcher exposes HORÚS AI, ANTSPY, HPM, and the Security Arsenal as explicit application entries. The Arsenal entry opens its read-only tool inventory. ANTSPY opens its read-only local status view; HPM opens the read-only update listing. HORÚS AI opens its interactive chat. The action is allowlisted in the C++ system bridge and starts `/usr/bin/horus chat` inside the fixed terminal executable. QML cannot pass arbitrary executable paths or shell commands. This is a launcher integration, not an embedded chat panel; model/provider setup and interactive session behavior remain part of HORÚS validation.

## Security boundaries

- HDE system indicators are read-only.
- Application launching is restricted to a compile-time allowlist.
- The desktop shell does not run as root.
- No arbitrary terminal command is accepted through QML controls.
- Power, disk, firewall, and account mutations are not implemented in this prototype.
- Sensitive controls require a separate authorization/Polkit design before implementation.

## Known limitations

This is the first source implementation, not a release-ready desktop. It still needs a clean Debian chroot build, Wayland runtime validation, UI/accessibility review, display-scaling tests, keyboard navigation, notification integration, session recovery, and a VM test matrix. HORÚS AI, ANTSPY, HPM, WINBRIDGE, and the full Security Arsenal are not implemented by this desktop shell.
