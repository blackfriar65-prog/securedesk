# Desktop App Path

SecureDesk can run today from Python. The next desktop packaging step is a single-file or folder app that launches the Python relay and opens the local PWA.

## PyInstaller Build

Install packaging tools in a virtual environment:

```bash
python3 -m pip install -e .
python3 -m pip install pyinstaller
```

Build:

```bash
pyinstaller packaging/pyinstaller/securedesk.spec
```

The resulting app starts the Python server. For a polished release, add platform-specific signing:

- Windows: Authenticode signing
- macOS: Developer ID signing and notarization
- Linux: AppImage, deb, rpm, or Flatpak packaging

## Native Host Agent

Browser-based SecureDesk is the safest MVP. Full AnyDesk-style control needs a separate native host agent that:

- Runs only with explicit user approval.
- Shows a persistent local session indicator.
- Uses OS accessibility/input APIs responsibly.
- Can be stopped immediately by the host.
- Never enables stealth persistence.

See `securedesk/native_agent/README.md`.
