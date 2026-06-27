# Contributing

SecureDesk welcomes contributions that improve consent, privacy, reliability, accessibility, and cross-platform support.

## Good First Contributions

- Test the PWA on different browsers and file compatibility reports.
- Improve mobile layout and touch ergonomics.
- Add TURN server deployment examples.
- Add reverse-proxy examples for Caddy, Nginx, and Traefik.
- Add WebRTC reconnection tests.
- Improve accessibility labels and keyboard navigation.
- Add release packaging docs for Windows, macOS, and Linux.
- Review security assumptions in `SECURITY.md`.

## Development

```bash
python3 -m securedesk.server --host 127.0.0.1 --port 8765
```

Run tests:

```bash
python3 -m unittest discover -s tests
```

For mobile wrapper work:

```bash
npm install
npm run mobile:add:android
npm run mobile:add:ios
npm run mobile:sync
```

## Ground Rules

- Preserve explicit host consent.
- Do not add stealth, persistence, credential capture, or hidden control behavior.
- Keep server-side knowledge minimal; prefer end-to-end encryption.
- Prefer small, auditable changes with tests.
- Document platform permission requirements clearly.

## Pull Request Checklist

- Explain the user-facing behavior change.
- Explain any security/privacy impact.
- Add or update tests when behavior changes.
- Update docs for new commands, permissions, or deployment steps.
- Keep unrelated refactors out of the PR.

## Areas That Need Maintainers

- WebRTC reliability and TURN deployment.
- Android/iOS Capacitor packaging.
- Desktop packaging and signing.
- Native host agent design.
- Security review and threat modeling.
- Accessibility and localization.
