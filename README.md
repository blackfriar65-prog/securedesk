# SecureDesk

SecureDesk is an open-source, consent-first remote support prototype inspired by tools like AnyDesk, with a stricter security posture by default.

It runs as a Python signaling server plus a browser/PWA client, so it works on desktops, laptops, tablets, and phones without native installers. The host shares their screen through the browser, and the supporter can view the session and send pointer/keyboard intent over an encrypted WebRTC data channel.

> This is an MVP, not a production remote-control replacement yet. Browser security rules intentionally prevent arbitrary OS control. A native host agent is the next step for full keyboard/mouse automation.

## Security Model

- No unattended access in the MVP.
- Host must explicitly start screen sharing.
- Rooms expire automatically.
- Signaling messages are encrypted in the browser before they reach the Python relay.
- WebRTC media and data channels are encrypted by DTLS/SRTP.
- Pairing uses a room code plus a separate passphrase.
- The server never receives the passphrase or plaintext signaling payloads.
- The UI shows session state, peer approval, and a shared verification code.

## Quick Start

From this folder:

```bash
python3 -m securedesk.server --host 127.0.0.1 --port 8765
```

Or install it in editable mode:

```bash
python3 -m pip install -e .
securedesk --host 127.0.0.1 --port 8765
```

Open:

```text
http://127.0.0.1:8765
```

For phone testing on the same network, bind to all interfaces:

```bash
python3 -m securedesk.server --host 0.0.0.0 --port 8765
```

Use HTTPS before exposing beyond localhost. Browser screen capture and service workers require secure contexts except on localhost.

## How To Use

1. On the host computer, open SecureDesk and choose **Host**.
2. Create a room, set a strong passphrase, and share both with the supporter over a trusted channel.
3. On the supporter device, choose **Support**, enter the room and passphrase, then connect.
4. The host starts screen sharing and accepts the peer.
5. Both sides compare the displayed verification code.

## Project Layout

```text
securedesk/
  native_agent/
    README.md          Future native host agent requirements
  server/
    __main__.py        Python entrypoint
    app.py             HTTP + WebSocket signaling relay
    websocket.py       Minimal RFC 6455 server helpers
  web/
    index.html         PWA shell
    app.js             Encrypted signaling + WebRTC client
    styles.css         Responsive UI
    manifest.webmanifest
    service-worker.js
tests/
  test_server.py
docs/
  desktop.md           Desktop packaging path
  mobile.md            Android/iOS wrapper path
  publishing.md        GitHub release checklist
```

## Mobile App

SecureDesk includes Capacitor configuration for Android and iOS wrappers. See [docs/mobile.md](docs/mobile.md).

```bash
npm install
npm run mobile:add:android
npm run mobile:add:ios
npm run mobile:sync
```

Use a hosted HTTPS relay URL inside the app, for example `https://relay.example.com`.

## Desktop App

SecureDesk includes a PyInstaller scaffold for desktop builds. See [docs/desktop.md](docs/desktop.md).

```bash
python3 -m pip install -e .
python3 -m pip install pyinstaller
pyinstaller packaging/pyinstaller/securedesk.spec
```

## Contributing

We want help from security reviewers, Python developers, WebRTC developers, mobile developers, accessibility testers, and documentation writers. Start with [CONTRIBUTING.md](CONTRIBUTING.md) and [ROADMAP.md](ROADMAP.md).

## Production Roadmap

- Add TLS automation and reverse-proxy examples.
- Add TURN server deployment docs for restrictive networks.
- Add accountless invite links with QR codes.
- Add native Python host agent for opt-in OS input control.
- Add platform permission hardening for macOS, Windows, Linux, Android, and iOS.
- Add WebAuthn/passkey identity for known technicians.
- Add signed releases and reproducible builds.
- Add audit logging with local-only encrypted storage.

## License

MIT. See [LICENSE](LICENSE).
