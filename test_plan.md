# AI Surveillance System - E2E Test Plan

## What Changed
Full project implementation: YOLOv8 + DeepSORT surveillance pipeline with Streamlit dashboard.
The PR adds setup.py and LICENSE; the main code is on the base branch.

## What We're Testing
The Streamlit dashboard end-to-end: loading, starting surveillance in demo mode, verifying live feed renders, and sidebar controls work.

## Environment
- Local: `streamlit run app.py` on `http://localhost:8501`
- No credentials needed
- Demo mode uses synthetic frames (YOLOv8 won't detect rectangles as people - expected)

---

## Test 1: Dashboard Initial Load
**Goal:** Verify all UI elements render correctly on page load.

**Steps:**
1. Navigate to http://localhost:8501
2. Observe the main page

**Pass/Fail Criteria:**
- Title text contains "AI Surveillance System" (exact match in header)
- Subtitle contains "Real-time threat detection powered by YOLOv8 & DeepSORT"
- Four metric cards visible: "Tracked Objects", "Active Threats", "Processing FPS", "Total Alerts" - all showing value "0"
- "Start Surveillance" button is visible
- "Stop Surveillance" button is visible
- "Live Feed" section header visible
- "Threat Log" section header visible
- Sidebar shows "Control Panel" heading
- Sidebar shows "Video Source" section with dropdown defaulting to "Demo (built-in sample)"
- Sidebar shows "Detection Settings" with confidence slider (default 0.45)
- Sidebar shows "Threat Thresholds" with Loiter time (60), Proximity (80), Velocity (15.0) sliders
- Sidebar shows "Security Zones" section with "Add custom zone" expander

**Why this is adversarial:** If the app crashes on import (e.g., missing dependency, broken import path), none of these elements render. A broken layout or missing section proves a code defect.

---

## Test 2: Start Surveillance - Demo Mode Live Feed
**Goal:** Verify clicking "Start Surveillance" in demo mode renders animated frames with the pipeline overlay.

**Steps:**
1. With "Demo (built-in sample)" selected in sidebar
2. Click "Start Surveillance" button
3. Wait 3-5 seconds for frames to render

**Pass/Fail Criteria:**
- Live feed area displays a rendered frame (not blank/empty)
- Frame shows dark background with grid pattern and colored rectangles (simulated people)
- Frame contains "DEMO MODE - Simulated Feed" text at the bottom
- Info panel overlay at top of frame shows "Tracked: X | Threats: X | FPS: X.X" format
- Security zone overlays are drawn on the frame (colored polygons - "Entry Gate" monitored zone and "Restricted Area" restricted zone from default zones)
- FPS metric card updates to a non-zero value (evidence pipeline is processing)
- "Threat Log" area shows "No threats detected yet." (since YOLOv8 can't detect synthetic shapes)

**Why this is adversarial:** If the pipeline initialization fails (e.g., YOLOv8 model download issue, zone manager error), no frames render. If the main loop crashes, the feed goes blank. The FPS updating from 0 to non-zero proves the pipeline is actively processing.

---

## Test 3: Sidebar Control Interaction - Add Security Zone
**Goal:** Verify sidebar controls are functional by adding a custom security zone and seeing it reflected.

**Steps:**
1. Stop surveillance if running (click "Stop Surveillance")
2. In sidebar, expand "Add custom zone" section
3. Enter zone name: "Test Restricted Zone"
4. Select zone type: "restricted"
5. Set Top-left X: 200, Top-left Y: 200, Width: 300, Height: 300
6. Click "Add Zone" button
7. Click "Start Surveillance" again

**Pass/Fail Criteria:**
- After clicking "Add Zone": success message "Zone 'Test Restricted Zone' added!" appears
- Sidebar shows "Active custom zones:" section listing "Test Restricted Zone (restricted)"
- After restarting surveillance: the new zone polygon is visible on the rendered frame as an additional colored overlay

**Why this is adversarial:** If zone state management is broken (session_state not persisting, polygon creation failing), the zone won't appear in the list or on the frame. This tests the full state→pipeline→render chain.

---

## Test 4: Stop Surveillance
**Goal:** Verify the stop button halts the feed processing.

**Steps:**
1. With surveillance running (live feed updating)
2. Click "Stop Surveillance" button

**Pass/Fail Criteria:**
- Feed stops updating (frame becomes static or returns to empty state)
- The page does not crash or show an error

**Why this is adversarial:** If the stop mechanism doesn't properly set session_state.running = False, the loop continues indefinitely or crashes.
