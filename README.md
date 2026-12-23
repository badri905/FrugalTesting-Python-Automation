# Frugal Testing – Q1 to Q3 Python Automation Projects

Candidate: **Badri Sainath**  
Track: **AI-Native Software Engineer Intern**  
Implementation: Python 3.11+, Playwright, FastAPI, pytest, HTTPX

This repository contains three **local, reproducible engineering demonstrations** mapped to the assignment requirements. They are intentionally run against local test applications rather than production systems. The README and test output distinguish implemented behavior from any production-platform claim.

## Folder structure

```text
FrugalTesting_Q1_Q3_Python_Automation/
├── README.md
├── requirements.txt
├── .gitignore
├── Q1_canvas_websocket/
│   ├── app.py
│   ├── test_canvas.py
│   └── static/index.html
├── Q2_hmac_replay_api/
│   ├── app.py
│   └── test_replay.py
└── Q3_shadow_dom_accessibility/
    ├── app.py
    ├── test_shadow_dom.py
    └── static/index.html
```

## 1. Environment setup (Windows 11 / PowerShell)

Open PowerShell in the extracted project folder:

```powershell
py -3.11 -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install --upgrade pip
pip install -r requirements.txt
python -m playwright install chromium
```

If PowerShell blocks activation, run this once in the current terminal and activate again:

```powershell
Set-ExecutionPolicy -Scope Process -ExecutionPolicy Bypass
.\.venv\Scripts\Activate.ps1
```

## 2. Run Q1 – Canvas state, WebSocket jitter and race-safe interaction

Terminal 1:

```powershell
uvicorn Q1_canvas_websocket.app:app --host 127.0.0.1 --port 8001
```

Terminal 2 (same project root, virtual environment active):

```powershell
pytest -q Q1_canvas_websocket/test_canvas.py
```

What the demonstration covers:
- A local HTML5 canvas whose active target is rendered from WebSocket state.
- A Playwright WebSocket route that delays server-to-browser messages using a capped Fibonacci-based schedule (1, 1, 2, 3, 5, 8 seconds; capped at 8 seconds).
- Browser-side `requestAnimationFrame` pixel-state observation; no fixed sleep is used to decide when the target becomes active.
- Coordinate recalculation and bounded retry/circuit-breaker behavior before a hover → 15 px drag → click sequence.
- A malformed balance value sent over the stream; the client rejects it and raises a structured alert instead of rendering corrupted state.

The test uses a shortened jitter schedule so it remains practical to execute. Set `JITTER_SCALE=1` for the full assignment-scale delays; this can make the test take longer.

## 3. Run Q2 – HMAC-SHA512, nonce state and replay rejection

Terminal 1:

```powershell
uvicorn Q2_hmac_replay_api.app:app --host 127.0.0.1 --port 8002
```

Terminal 2:

```powershell
pytest -q Q2_hmac_replay_api/test_replay.py
```

The test dynamically:
1. Creates a transaction and reads its ID from the response header.
2. Reads the server challenge, timestamp and salt sequence.
3. Builds the exact raw request body and calculates HMAC-SHA512.
4. Sends the update once, then resends the identical body, timestamp and MAC immediately.
5. Asserts the first request succeeds and the replay is rejected with HTTP 409.

This is a local teaching mock, not a production payment-security implementation. Production systems should use a reviewed canonical signing format, key rotation, TLS, durable nonce storage, clock-skew policy, and constant-time MAC comparison.

## 4. Run Q3 – Nested Shadow DOM and accessibility-oriented targeting

Terminal 1:

```powershell
uvicorn Q3_shadow_dom_accessibility.app:app --host 127.0.0.1 --port 8003
```

Terminal 2:

```powershell
pytest -q Q3_shadow_dom_accessibility/test_shadow_dom.py
```

The page has nested custom elements and an intentionally closed shadow root. The test installs a **test-only** `attachShadow` instrumentation script before page scripts execute, retaining references to closed roots in a private registry. It then locates the action using semantic properties (`role`, `aria-label`, and state), not generated class names, IDs, XPath, or visible-text matching.

Important platform limitation: a closed Shadow DOM root cannot be traversed by ordinary page JavaScript or standard external automation after it has been created. The test-only instrumentation works only because it is installed before the component creates its root. For a real product, prefer accessible role/name contracts, supported component test hooks, or an explicit test adapter. Do not weaken production encapsulation merely to make a test pass.

## 5. Evidence and required submission folders

Create these three Google Drive folders, each with **Anyone with the link – Viewer** permission:

```text
FrugalTesting_Submission/
├── Q1_Canvas_WebSocket/
│   ├── source/                 # Q1_canvas_websocket folder
│   ├── test-results.txt
│   └── Q1_walkthrough.mp4
├── Q2_HMAC_Replay/
│   ├── source/                 # Q2_hmac_replay_api folder
│   ├── test-results.txt
│   └── Q2_walkthrough.mp4
└── Q3_ShadowDOM_Accessibility/
    ├── source/                 # Q3_shadow_dom_accessibility folder
    ├── test-results.txt
    └── Q3_walkthrough.mp4
```

For each walkthrough, show all three checkpoints requested in the assignment:
1. Running output / terminal test result.
2. Complete source folder and scripts in the IDE.
3. Your actual AI prompt and debugging history.

Do not fabricate execution screenshots, prompt history, or videos. Record the real run on your machine. After uploading, set link access to **Anyone with the link – Viewer**, then paste the three real folder URLs into the final PDF.

## 6. Troubleshooting

- `uvicorn` not found: confirm `.venv` is active and run `python -m pip install -r requirements.txt`.
- Browser missing: run `python -m playwright install chromium`.
- Port in use: stop the previous server or change the port in the command and test URL.
- Tests cannot connect: keep the server terminal running while pytest executes in the second terminal.
- WebSocket API missing: upgrade Playwright with `python -m pip install --upgrade playwright` and reinstall Chromium.

## 7. Integrity note

The projects are local demonstrations of the requested engineering concepts. Run them yourself, inspect the source, understand the logic, and capture genuine evidence. A successful local test is not evidence that a third-party production system was tested.

## 8. Run all tests

From the project root, activate the virtual environment:

```powershell
.\.venv\Scripts\Activate.ps1
