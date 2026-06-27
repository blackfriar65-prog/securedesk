# Roadmap

SecureDesk is an alpha project. The goal is a secure, consent-first remote support tool that can evolve without normalizing stealthy remote access patterns.

## Phase 1: Open Alpha

- Stabilize Python relay behavior.
- Improve WebRTC connection recovery.
- Add TURN server deployment guide.
- Add HTTPS reverse-proxy guides.
- Add browser compatibility reports.
- Add accessibility pass.

## Phase 2: Mobile Apps

- Generate Android/iOS Capacitor projects.
- Add production app icons and splash screens.
- Test physical devices.
- Document app store privacy disclosures.
- Add QR-code invite flow.

## Phase 3: Desktop Builds

- Build PyInstaller desktop packages.
- Add app signing docs.
- Add auto-open local app shell.
- Add platform permission documentation.
- Add release checksums.

## Phase 4: Native Host Agent

- Design Python native host agent.
- Add local kill switch and persistent session indicator.
- Add signed agent identity.
- Add platform-specific permission prompts.
- Complete security review before enabling OS input execution.

## Phase 5: Production Hardening

- Rate-limit room creation and WebSocket joins.
- Add abuse monitoring that preserves message privacy.
- Add WebAuthn/passkey identity for known supporters.
- Add encrypted local audit log.
- Add independent security audit.
