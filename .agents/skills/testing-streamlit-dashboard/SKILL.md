---
name: testing-streamlit-dashboard
description: Test the AI Surveillance System Streamlit dashboard end-to-end. Use when verifying dashboard UI, live feed rendering, pipeline processing, or sidebar controls.
---

# Testing the AI Surveillance System Dashboard

## Prerequisites

- Python 3.11+ with dependencies installed: `pip install -r requirements.txt`
- No external credentials needed - demo mode uses synthetic frames
- Streamlit server: `streamlit run app.py` from project root

## Running the App

```bash
cd /path/to/AI_Surveillance_System
streamlit run app.py
# Opens at http://localhost:8501
```

## Key Testing Flows

### 1. Dashboard Load
- Navigate to http://localhost:8501
- Verify: Title "AI Surveillance System", 4 metric cards (all 0), Start/Stop buttons, sidebar controls
- Sidebar defaults: Video Source = "Demo (built-in sample)", Confidence = 0.45, Loiter = 60s, Proximity = 80px, Velocity = 15.0

### 2. Demo Mode Surveillance
- Select "Demo (built-in sample)" in sidebar Video Source
- Click "Start Surveillance"
- Wait 3-5 seconds for pipeline to initialize and render frames
- Verify: Dark frame with grid/colored rectangles, "DEMO MODE - Simulated Feed" text, info panel with "Tracked: X | Threats: X | FPS: X.X", zone polygons rendered
- FPS metric updating from 0 to ~10+ proves pipeline is actively processing
- Note: YOLOv8 won't detect synthetic rectangles as people - this is expected in demo mode

### 3. Security Zone Management
- Stop surveillance first (important - zones added while running may not take effect immediately)
- Expand "Add custom zone" in sidebar
- Fill in: zone name, type (restricted/monitored/safe), coordinates (X, Y, W, H)
- Click "Add Zone"
- Verify success message and zone appears in "Active custom zones" list
- Restart surveillance to see zone polygon on frame

### 4. Stop Surveillance
- Click "Stop Surveillance" while feed is running
- Verify: Feed stops, no crash, metrics reset to 0, custom zones persist in session

## Known Issues & Workarounds

### Metrics Stacking Bug (Fixed)
If metrics duplicate/stack on each frame iteration, the fix is to use `.empty()` placeholder containers created before the loop, then update them with `.markdown()` inside the loop. Never call `col.metric()` or `col.markdown()` directly inside the while loop without a placeholder.

### Sidebar Form Fields May Appear Offscreen
When expanding "Add custom zone", form fields might be marked offscreen in the DOM. Use Tab key navigation to reach fields sequentially - functionality is not broken, just layout quirk.

### Streamlit Rerun Behavior
Streamlit reruns the entire script on each interaction. Session state (`st.session_state`) is used to persist:
- `running` (bool): whether surveillance is active
- `custom_zones` (list): user-added security zones
- `alert_history` (list): alert records

## Architecture Notes

- `app.py`: Main Streamlit entry point with dashboard layout
- `src/pipeline.py`: Orchestrates detection -> tracking -> threat analysis -> alerts
- `src/detection/yolo_detector.py`: YOLOv8 wrapper (downloads model on first run)
- `src/tracking/deep_sort_tracker.py`: DeepSORT with Re-ID features
- `src/threat_analysis/`: Loitering, altercation, intrusion detection
- `src/utils/visualizer.py`: Frame annotation, zone rendering, info panel overlay

## Unit Tests

```bash
pytest tests/ -v
# Should pass 10/10 tests covering zone management, threat detection, alert system
```

## Devin Secrets Needed

None - the application runs entirely locally with no external API keys for testing. Email alerts (optional) would need SMTP credentials but are not required for demo mode testing.
