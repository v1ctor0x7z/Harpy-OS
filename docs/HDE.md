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

## HORÚS AI launcher and embedded chat

The desktop offers both a fixed-terminal HORÚS CLI launcher and an embedded chat panel in HDE. The embedded panel invokes the fixed `/usr/bin/horus` executable through an asynchronous `QProcess`, sends its prompt over stdin, caps input/output, enforces a five-minute timeout, and never routes text through a shell.

The panel starts in **Geral** mode for broad conversation, engineering, mathematics, research, Linux, and defensive-security assistance. The operator can switch to **SOC** mode for alert triage and incident analysis; changing modes clears the in-memory chat history so the role-specific contexts do not mix. The CLI exposes the same selection through `horus chat --mode soc` and `horus ask --mode soc`. The `horus analyze` command always selects SOC mode. Both roles remain operator-assisted and have no autonomous OS action capability.

The HDE's CPU, memory, storage, uptime, nftables, and AppArmor indicators are read-only. The two systemd service-state checks now run asynchronously and only one probe per service may be in flight, so a slow `systemctl` response does not block the UI thread.

## Security boundaries

- HDE system indicators are read-only.
- Application launching is restricted to a compile-time allowlist.
- The desktop shell does not run as root.
- No arbitrary terminal command is accepted through QML controls.
- Power, disk, firewall, and account mutations are not implemented in this prototype.
- Sensitive controls require a separate authorization/Polkit design before implementation.

## Known limitations

This is an initial desktop shell with allowlisted launchers and an embedded HORÚS chat panel. It still needs full Wayland VM validation, UI/accessibility review, display-scaling tests, keyboard navigation, notification integration, session recovery, and a VM test matrix. The module launchers do not imply that every underlying module is production-complete.
