# Publishing SecureDesk

This checklist prepares SecureDesk for a public GitHub alpha release.

## Create The Repository

```bash
git init
git add .
git commit -m "Initial SecureDesk alpha"
git branch -M main
```

Create a new empty GitHub repository named `securedesk`, then connect it:

```bash
git remote add origin git@github.com:YOUR_USERNAME/securedesk.git
git push -u origin main
```

Or with GitHub CLI:

```bash
gh repo create YOUR_USERNAME/securedesk --public --source=. --remote=origin --push
```

## Suggested Repository Description

Consent-first encrypted remote support MVP built with Python, WebRTC, and a mobile-friendly PWA.

## Suggested Topics

```text
remote-support
webrtc
python
pwa
capacitor
security
open-source
encrypted
```

## First GitHub Issues To Create

- Add TURN server deployment guide.
- Test Android Capacitor wrapper on real devices.
- Test iOS Capacitor wrapper on real devices.
- Add Caddy HTTPS deployment example.
- Add QR-code invite flow.
- Add WebRTC reconnect flow.
- Design native Python host agent threat model.
- Add PyInstaller build verification on Windows.
- Add macOS signing and notarization docs.
- Add accessibility review.

## Release Naming

Start with `v0.1.0-alpha.1`.

## Public Contribution Message

SecureDesk is looking for contributors who care about safer remote support. Useful help includes WebRTC reliability, TURN deployment, Android/iOS packaging, desktop signing, accessibility testing, security review, and native host-agent design. The project explicitly does not accept stealth access, persistence, credential capture, or hidden-control features.
