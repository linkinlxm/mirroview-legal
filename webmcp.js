/**
 * Progressive, read-only WebMCP tool registration for mirroview.liljackson.org.
 * Complete no-op in regular browsers when `navigator.modelContext.registerTool` is absent.
 */
(function () {
  "use strict";

  if (
    typeof navigator === "undefined" ||
    !navigator.modelContext ||
    typeof navigator.modelContext.registerTool !== "function"
  ) {
    return;
  }

  var OVERVIEW = {
    name: "mirroview",
    url: "https://mirroview.liljackson.org/",
    markdownUrl: "https://mirroview.liljackson.org/index.md",
    contactEmail: "mirroview@liljackson.org",
    summary:
      "Independent iPhone and iPad app that lets two people share a live screen locally with explicit consent on both devices.",
    requirements: {
      devices: "Two iPhones or iPads running iOS or iPadOS 17 or newer.",
      network:
        "For your first connection, use the same reachable local Wi-Fi network (WebRTC video) with Wi-Fi enabled on both devices. An authenticated nearby video route is also available when device, system support, and wireless conditions permit. Internet access is not required for the local video session."
    },
    workflow: [
      "One person shares a short-lived invitation from the sending device.",
      "The viewer scans the QR code or pastes the invitation on the home screen.",
      "Both people confirm the session on their devices.",
      "The sender approves entire-screen capture through the iOS or iPadOS system prompt and can then open another app, including Camera, to show its screen.",
      "Either device can end the session at any time."
    ],
    limitations: [
      "Does not transmit audio.",
      "Does not create user accounts, operate a video server, or save session photos/videos inside the app.",
      "Screen sharing can reveal notifications and other private information.",
      "A viewer may still take screenshots, record their screen, or photograph what they see.",
      "Some DRM or protected content may appear blank."
    ],
    languages: [
      "en",
      "zh-Hans",
      "zh-Hant",
      "ja",
      "ko",
      "de",
      "fr",
      "es",
      "it",
      "pt-BR"
    ]
  };

  var SUPPORT = {
    url: "https://mirroview.liljackson.org/support.html",
    markdownUrl: "https://mirroview.liljackson.org/support.md",
    contactEmail: "mirroview@liljackson.org",
    lastUpdated: "2026-10-18",
    startSessionSteps: [
      "Use two iPhones or iPads running iOS or iPadOS 17 or newer, connected to the same reachable local Wi-Fi network for your first session (keep Wi-Fi enabled on both devices).",
      "On the sending device, choose to share. The main share button starts an entire-screen session.",
      "On the viewing device, choose to watch and scan the invitation QR code, or use the paste-invitation option on the home screen.",
      "Check the invitation and confirm on both devices. The sender must also approve the iOS or iPadOS screen capture prompt."
    ],
    exportDiagnostics:
      "On the home screen, tap the version number six times, choose Export logs ZIP, and use the system share sheet. Export from both devices after a failure, include the approximate time and whether each device was connected to a router, and do not post diagnostic files publicly.",
    troubleshooting: {
      cannotConnect: [
        "Connect both devices to the same reachable local Wi-Fi and confirm that the network allows device-to-device communication (guest or isolated networks may block it).",
        "Allow Local Network access for mirroview in iOS or iPadOS Settings.",
        "Start a fresh session and scan or paste the new invitation (old invitations expire).",
        "Keep both apps open during pairing and try again if the network changes."
      ],
      noPicture: [
        "Confirm the session on both devices and approve the iOS or iPadOS screen share prompt on the sending device.",
        "Check that the sender has not paused or stopped sharing.",
        "Try showing an ordinary app screen; some protected content cannot be captured.",
        "End the session and start a new one if the connection drops."
      ]
    },
    whatToIncludeWhenEmailing:
      "Include the app version, both iPhone or iPad models, iOS or iPadOS versions, what you were trying to share, and whether pairing failed or video was blank after both people confirmed. Do not email invitation QR codes, passwords, private screen images, or diagnostic archives unless you intend to share them."
  };

  var PRIVACY = {
    url: "https://mirroview.liljackson.org/privacy.html",
    markdownUrl: "https://mirroview.liljackson.org/privacy.md",
    contactEmail: "mirroview@liljackson.org",
    effectiveDate: "2026-10-02",
    lastUpdated: "2026-10-18",
    accountsAndServers:
      "No user accounts, no operator video server, no session video uploaded to us, and no in-app saving of session photos or videos.",
    audio: "mirroview does not transmit audio.",
    permissions: {
      localNetwork: "Finds and connects to the other device on your local network.",
      camera:
        "Scans an invitation QR code when you choose to scan. Watching a screen does not require camera access.",
      screenCapture:
        "iOS or iPadOS asks the sender to authorize an entire-screen share; the app cannot silently grant this permission.",
      deviceOrientation:
        "Uses captured-frame orientation metadata to display shared content."
    },
    diagnostics: {
      storedLocally: true,
      autoUploaded: false,
      retainedExportsInCache: 3,
      includedFields: [
        "app and iOS or iPadOS versions",
        "device model",
        "connection stages",
        "numeric errors",
        "media counters",
        "per-launch random process identifier (not a persistent device identifier)"
      ],
      excludedFields: [
        "invitation QR codes",
        "keys",
        "IP addresses",
        "Wi-Fi names",
        "full SDP/ICE",
        "media"
      ]
    },
    website:
      "No analytics, advertising, tracking pixels, or contact forms on these pages."
  };

  var tools = [
    {
      name: "get_mirroview_overview",
      description:
        "Return factual product overview, device/OS requirements, workflow, supported languages, and limitations for the mirroview iPhone and iPad app.",
      inputSchema: { type: "object", properties: {}, additionalProperties: false },
      annotations: { readOnlyHint: true, idempotentHint: true },
      execute: function () {
        return OVERVIEW;
      }
    },
    {
      name: "get_mirroview_support",
      description:
        "Return mirroview setup steps, troubleshooting guidance, local diagnostic ZIP export steps, and support contact email.",
      inputSchema: { type: "object", properties: {}, additionalProperties: false },
      annotations: { readOnlyHint: true, idempotentHint: true },
      execute: function () {
        return SUPPORT;
      }
    },
    {
      name: "get_mirroview_privacy_summary",
      description:
        "Return a factual summary of the mirroview privacy policy, iOS/iPadOS permissions, local diagnostic bounds, and website privacy posture.",
      inputSchema: { type: "object", properties: {}, additionalProperties: false },
      annotations: { readOnlyHint: true, idempotentHint: true },
      execute: function () {
        return PRIVACY;
      }
    }
  ];

  for (var i = 0; i < tools.length; i++) {
    try {
      navigator.modelContext.registerTool(tools[i]);
    } catch (_err) {
      // Ignore registration failures in partial or experimental implementations.
    }
  }
})();
