# Browser demo

A local-camera, browser-only port of the original `../main.py` using OpenCV.js 4.10.0. The original Python application remains unchanged. The same classifiers, face/eye scale factors, minimum sizes, upper 60% ROI, grayscale and histogram equalization, 20 missed-frame threshold, 1 kHz / 0.6 s beep and one-second alarm cooldown are retained. Eye-presence is only a proxy for open eyes, not a measured fatigue score. Timing depends on processed FPS.

## Local testing

```bash
npm ci
npm test
npm run build
python -m http.server 8000 --directory dist
```

Open http://localhost:8000 and grant camera permission. The build verifies the official OpenCV XML classifiers against pinned SHA-256 checksums (downloading from OpenCV only if missing), then bundles all runtime files locally; camera frames never leave the browser. The JavaScript package license and classifier notices are included in the output. Build needs npm and curl with network access.

## Deploy on Vercel

Import `ABISHEK-R05/Drowsiness-detection` as a separate Vercel project. Set Root Directory to `web-demo`, Framework Preset to **Other**, Install Command to `npm ci`, Build Command to `npm run build`, and Output Directory to `dist`. Deploy from the branch containing these files or merge the PR first. Use the public production URL in your portfolio project's `liveUrl`, not a protected preview URL.

Test only while seated safely. This is an educational prototype, not a validated driver-safety system. Lighting, glasses, camera frame rate and head pose can alter detection.
