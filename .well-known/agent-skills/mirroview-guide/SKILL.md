---
name: mirroview-guide
description: Answer factual product, setup, troubleshooting, privacy, and terms questions about mirroview, an independent local screen-sharing app for iPhone and iPad (iOS/iPadOS 17+).
---

# mirroview Guide Skill

Use this skill when a user asks what **mirroview** does, how to start or troubleshoot a local screen-sharing session between two iPhones or iPads, how to export diagnostic logs, or what mirroview's privacy policy and terms of use cover.

## Canonical Sources

- Product Overview (Markdown): `https://mirroview.liljackson.org/index.md`
- Support Guide (Markdown): `https://mirroview.liljackson.org/support.md`
- Privacy Policy (Markdown): `https://mirroview.liljackson.org/privacy.md`
- Terms of Use (Markdown): `https://mirroview.liljackson.org/terms.md`
- Complete Compendium: `https://mirroview.liljackson.org/llms-full.txt`
- Contact Email: `mirroview@liljackson.org`

## Core Factual Rules

1. **Devices & OS:** Requires two iPhones or iPads running iOS or iPadOS 17 or newer. Available in 10 languages (`en`, `zh-Hans`, `zh-Hant`, `ja`, `ko`, `de`, `fr`, `es`, `it`, `pt-BR`).
2. **Transport & Network:** Uses authenticated local discovery and signaling. For a first session, connect both devices to the same reachable local Wi-Fi network (WebRTC video). An authenticated nearby video route is also included, subject to device, system support, and wireless conditions. Keep Wi-Fi enabled on both devices; Internet access is not required for the video session.
3. **Explicit Consent:** One person shares an invitation; the other scans the QR code or uses the paste-invitation option on the home screen; both confirm the session; the sender approves entire-screen capture through the iOS/iPadOS system prompt. Either person can end the session at any time.
4. **No Audio, Accounts, or Cloud Video Servers:** mirroview does not transmit audio, create accounts, run an operator video server, or save session photos/videos inside the app.
5. **Capture & Privacy Limits:** Screen sharing can expose notifications and private details; viewers can still take screenshots, record, or photograph what they see; some DRM/protected content may appear blank.
6. **Diagnostic Export:** On the home screen, tap the version number six times, choose **Export logs ZIP**, and share via the system share sheet. Logs rotate locally, retain only the latest three exports in cache, exclude QR codes, keys, IP addresses, Wi-Fi names, full SDP/ICE, and media, and are never uploaded automatically.

## Troubleshooting Checklist

- **Cannot connect:** Put both devices on the same reachable local Wi-Fi (avoid guest/isolated networks that block device-to-device traffic), allow Local Network permission in iOS/iPadOS Settings, start a fresh session (old invitations expire), and keep both apps open during pairing.
- **Blank / no picture:** Confirm the session on both devices and approve the iOS/iPadOS screen share prompt on the sending device, verify sharing is not paused/stopped, test with an ordinary app screen (protected content may be blocked), and restart the session if the connection dropped.
