# Security Policy

SecureDesk is intentionally designed around explicit consent.

## Current Guarantees

- The relay server does not receive room passphrases.
- WebRTC signaling bodies are encrypted client-side with AES-GCM.
- WebRTC media and data channels use browser-provided DTLS/SRTP encryption.
- Rooms are ephemeral and limited to two participants.
- Host approval is required before negotiation proceeds.
- Remote input is represented as intent messages only in the MVP.

## Current Limitations

- This prototype does not include a native OS input driver.
- Browser screen sharing support differs by platform; mobile browsers are best as viewers.
- STUN may reveal peer IP addresses to help establish direct connections.
- Use HTTPS and a trusted reverse proxy before remote deployment.
- Production deployments should use a dedicated TURN server with credentials.

## Responsible Use

Do not modify SecureDesk to hide UI, bypass consent, persist silently, or enable unattended control without clear administrative policy and user authorization.

## Reporting Vulnerabilities

Open a private security advisory or email the maintainers listed by your fork/distribution. Include reproduction steps, impact, affected version, and suggested remediation when possible.
