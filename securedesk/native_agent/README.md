# Native Host Agent

This folder is reserved for the future opt-in native host agent.

The current browser MVP intentionally does not automate OS-level mouse and keyboard input. A production-grade agent should be implemented separately and reviewed carefully because it changes the risk profile of the project.

## Requirements

- Explicit host consent before every session.
- Persistent on-screen session indicator.
- Immediate local kill switch.
- No stealth startup, hidden persistence, credential harvesting, or unattended control in the default build.
- Platform-specific permission documentation.
- Signed releases.
- Security review before distribution.

## Likely Python Libraries

- `pynput` or platform-native APIs for input intent execution.
- `mss` or platform capture APIs for screen capture if browser capture is insufficient.
- `cryptography` for agent identity and local encrypted state.

These are not added as dependencies yet because the MVP does not need them.
