# Mobile App Path

SecureDesk is mobile-friendly today as a PWA and prepared for Android/iOS wrappers through Capacitor.

## Recommended Mobile Roles

- Support/viewer on Android or iOS: good first target.
- Host screen sharing from mobile browser: platform dependent.
- Full mobile device remote control: requires native platform work and explicit OS permissions.

## Prerequisites

- Node.js and npm
- Android Studio for Android builds
- Xcode on macOS for iOS builds
- A deployed HTTPS SecureDesk relay, for example `https://relay.example.com`

## Generate Native Projects

```bash
npm install
npm run mobile:add:android
npm run mobile:add:ios
npm run mobile:sync
```

Open native projects:

```bash
npm run mobile:open:android
npm run mobile:open:ios
```

The mobile app loads the static PWA from `securedesk/web`. In the app, set **Relay URL** to your hosted SecureDesk relay.

## Why Relay URL Matters

A packaged mobile app does not run from the Python server origin. It needs to call a reachable HTTPS relay for:

- `POST /api/rooms`
- `GET /api/health`
- `WS /ws`

The passphrase still stays on the client. The relay only sees encrypted signaling envelopes.

## Store Readiness Checklist

- Add production icons and splash screens.
- Add privacy policy and data handling notes.
- Configure app signing.
- Test WebRTC on physical devices.
- Test poor network reconnection behavior.
- Add a TURN server for restrictive networks.
- Confirm platform permission strings explain screen sharing clearly.
