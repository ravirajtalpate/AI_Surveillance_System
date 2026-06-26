from __future__ import annotations

import sys
import time
from pathlib import Path

import cv2
import numpy as np
import streamlit as st

sys.path.insert(0, str(Path(__file__).resolve().parent))

from src.pipeline import SurveillancePipeline
from src.threat_analysis.threat_detector import ThreatSeverity
from src.threat_analysis.zone_manager import SecurityZone
from src.utils.config_loader import load_config

# ---------------------------------------------------------------------------
# Page configuration
# ---------------------------------------------------------------------------
st.set_page_config(
    page_title="AI Surveillance System",
    page_icon="\U0001f512",
    layout="wide",
    initial_sidebar_state="expanded",
)

# ---------------------------------------------------------------------------
# Custom CSS
# ---------------------------------------------------------------------------
st.markdown(
    """
    <style>
    .main-header {
        font-size: 2.2rem;
        font-weight: 700;
        color: #FF4B4B;
        text-align: center;
        margin-bottom: 0.5rem;
    }
    .sub-header {
        font-size: 1.0rem;
        color: #888;
        text-align: center;
        margin-bottom: 1.5rem;
    }
    .metric-card {
        background: linear-gradient(135deg, #1e1e2e 0%, #2d2d44 100%);
        border-radius: 12px;
        padding: 1.2rem;
        text-align: center;
        border: 1px solid #3d3d5c;
    }
    .metric-value {
        font-size: 2rem;
        font-weight: 700;
        color: #fff;
    }
    .metric-label {
        font-size: 0.85rem;
        color: #aaa;
        margin-top: 0.3rem;
    }
    .threat-critical { color: #ff4b4b; font-weight: 700; }
    .threat-high { color: #ff8c00; font-weight: 700; }
    .threat-medium { color: #ffd700; }
    .threat-low { color: #90ee90; }
    .alert-card {
        background: #1a1a2e;
        border-left: 4px solid #ff4b4b;
        border-radius: 8px;
        padding: 0.8rem 1rem;
        margin-bottom: 0.5rem;
    }
    </style>
    """,
    unsafe_allow_html=True,
)


# ---------------------------------------------------------------------------
# Session-state helpers
# ---------------------------------------------------------------------------
def _init_state() -> None:
    defaults = {
        "pipeline": None,
        "config": None,
        "running": False,
        "video_source": "Demo (built-in sample)",
        "custom_source": "",
        "show_trajectories": True,
        "confidence": 0.45,
        "loiter_time": 60,
        "proximity": 80,
        "velocity": 15.0,
        "zones_initialised": False,
        "custom_zones": [],
    }
    for k, v in defaults.items():
        if k not in st.session_state:
            st.session_state[k] = v


_init_state()


def _get_pipeline() -> SurveillancePipeline:
    if st.session_state.pipeline is None:
        cfg = load_config()
        cfg["detection"]["confidence_threshold"] = st.session_state.confidence
        cfg["threat_analysis"]["loitering"]["time_threshold_seconds"] = st.session_state.loiter_time
        cfg["threat_analysis"]["altercation"]["proximity_threshold_pixels"] = st.session_state.proximity
        cfg["threat_analysis"]["altercation"]["velocity_threshold"] = st.session_state.velocity
        st.session_state.config = cfg
        st.session_state.pipeline = SurveillancePipeline(cfg)
    return st.session_state.pipeline


def _reset_pipeline() -> None:
    st.session_state.pipeline = None
    st.session_state.zones_initialised = False


# ---------------------------------------------------------------------------
# Sidebar
# ---------------------------------------------------------------------------
with st.sidebar:
    st.markdown("## \U0001f3af Control Panel")
    st.markdown("---")

    st.markdown("### \U0001f4f9 Video Source")
    source_options = ["Demo (built-in sample)", "Webcam (0)", "RTSP / URL", "Video File"]
    st.session_state.video_source = st.selectbox(
        "Select source", source_options, label_visibility="collapsed"
    )
    if st.session_state.video_source == "RTSP / URL":
        st.session_state.custom_source = st.text_input(
            "Enter RTSP URL or stream URL",
            placeholder="rtsp://user:pass@ip:port/stream",
        )
    elif st.session_state.video_source == "Video File":
        uploaded = st.file_uploader("Upload video", type=["mp4", "avi", "mov", "mkv"])
        if uploaded is not None:
            video_path = Path("assets") / uploaded.name
            video_path.parent.mkdir(exist_ok=True)
            video_path.write_bytes(uploaded.read())
            st.session_state.custom_source = str(video_path)

    st.markdown("---")
    st.markdown("### \u2699\ufe0f Detection Settings")
    new_conf = st.slider("Confidence threshold", 0.1, 1.0, st.session_state.confidence, 0.05)
    if new_conf != st.session_state.confidence:
        st.session_state.confidence = new_conf
        _reset_pipeline()

    st.session_state.show_trajectories = st.checkbox(
        "Show trajectories", value=st.session_state.show_trajectories
    )

    st.markdown("---")
    st.markdown("### \U0001f6a8 Threat Thresholds")
    new_lt = st.slider("Loiter time (sec)", 10, 300, st.session_state.loiter_time, 5)
    if new_lt != st.session_state.loiter_time:
        st.session_state.loiter_time = new_lt
        _reset_pipeline()

    new_prox = st.slider("Proximity (px)", 20, 300, st.session_state.proximity, 10)
    if new_prox != st.session_state.proximity:
        st.session_state.proximity = new_prox
        _reset_pipeline()

    new_vel = st.slider("Velocity threshold", 1.0, 50.0, st.session_state.velocity, 1.0)
    if new_vel != st.session_state.velocity:
        st.session_state.velocity = new_vel
        _reset_pipeline()

    st.markdown("---")
    st.markdown("### \U0001f5fa\ufe0f Security Zones")
    with st.expander("Add custom zone"):
        z_name = st.text_input("Zone name", value="Custom Zone")
        z_type = st.selectbox("Zone type", ["restricted", "monitored", "safe"])
        z_x = st.number_input("Top-left X", value=100, step=10)
        z_y = st.number_input("Top-left Y", value=100, step=10)
        z_w = st.number_input("Width", value=200, step=10)
        z_h = st.number_input("Height", value=200, step=10)
        if st.button("Add Zone"):
            zone_id = f"custom_{len(st.session_state.custom_zones)}"
            st.session_state.custom_zones.append(
                {
                    "name": z_name,
                    "zone_id": zone_id,
                    "points": [
                        (z_x, z_y),
                        (z_x + z_w, z_y),
                        (z_x + z_w, z_y + z_h),
                        (z_x, z_y + z_h),
                    ],
                    "type": z_type,
                }
            )
            _reset_pipeline()
            st.success(f"Zone '{z_name}' added!")

    if st.session_state.custom_zones:
        st.markdown("**Active custom zones:**")
        for cz in st.session_state.custom_zones:
            st.write(f"- {cz['name']} ({cz['type']})")

# ---------------------------------------------------------------------------
# Header
# ---------------------------------------------------------------------------
st.markdown('<div class="main-header">\U0001f512 AI Surveillance System</div>', unsafe_allow_html=True)
st.markdown(
    '<div class="sub-header">Real-time threat detection powered by YOLOv8 &amp; DeepSORT</div>',
    unsafe_allow_html=True,
)

# ---------------------------------------------------------------------------
# Metric cards
# ---------------------------------------------------------------------------
col1, col2, col3, col4 = st.columns(4)


def _metric_card_html(label: str, value: str, icon: str) -> str:
    return f"""
    <div class="metric-card">
        <div style="font-size:1.5rem;">{icon}</div>
        <div class="metric-value">{value}</div>
        <div class="metric-label">{label}</div>
    </div>
    """


metric_ph1 = col1.empty()
metric_ph2 = col2.empty()
metric_ph3 = col3.empty()
metric_ph4 = col4.empty()

metric_ph1.markdown(_metric_card_html("Tracked Objects", "0", "\U0001f464"), unsafe_allow_html=True)
metric_ph2.markdown(_metric_card_html("Active Threats", "0", "\u26a0\ufe0f"), unsafe_allow_html=True)
metric_ph3.markdown(_metric_card_html("Processing FPS", "0.0", "\u26a1"), unsafe_allow_html=True)
metric_ph4.markdown(_metric_card_html("Total Alerts", "0", "\U0001f514"), unsafe_allow_html=True)

st.markdown("---")

# ---------------------------------------------------------------------------
# Main area
# ---------------------------------------------------------------------------
left_col, right_col = st.columns([3, 1])

with left_col:
    st.markdown("### \U0001f4f7 Live Feed")
    video_placeholder = st.empty()

    btn_col1, btn_col2 = st.columns(2)
    with btn_col1:
        start_btn = st.button("\u25b6\ufe0f  Start Surveillance", use_container_width=True)
    with btn_col2:
        stop_btn = st.button("\u23f9\ufe0f  Stop Surveillance", use_container_width=True)

with right_col:
    st.markdown("### \U0001f6a8 Threat Log")
    threat_log_placeholder = st.empty()

# ---------------------------------------------------------------------------
# Video source resolver
# ---------------------------------------------------------------------------

def _resolve_source():
    src = st.session_state.video_source
    if src == "Webcam (0)":
        return 0
    if src in ("RTSP / URL", "Video File"):
        return st.session_state.custom_source or 0
    return "demo"


# ---------------------------------------------------------------------------
# Generate demo frames when no camera is available
# ---------------------------------------------------------------------------

def _generate_demo_frame(
    width: int = 1280, height: int = 720, frame_num: int = 0
) -> np.ndarray:
    frame = np.zeros((height, width, 3), dtype=np.uint8)
    frame[:] = (30, 30, 40)

    # grid
    for x in range(0, width, 80):
        cv2.line(frame, (x, 0), (x, height), (40, 40, 55), 1)
    for y in range(0, height, 80):
        cv2.line(frame, (0, y), (width, y), (40, 40, 55), 1)

    # moving simulated "person" rectangles
    np.random.seed(42)
    num_people = 5
    for i in range(num_people):
        base_x = (i * 230 + 100) % (width - 100)
        base_y = (i * 170 + 80) % (height - 200)
        dx = int(30 * np.sin(frame_num * 0.03 + i * 1.5))
        dy = int(20 * np.cos(frame_num * 0.02 + i * 2.0))
        px, py = base_x + dx, base_y + dy
        pw, ph = 50 + i * 5, 120 + i * 8
        color = (
            100 + (i * 40) % 155,
            80 + (i * 60) % 175,
            60 + (i * 50) % 195,
        )
        cv2.rectangle(frame, (px, py), (px + pw, py + ph), color, -1)
        cv2.rectangle(frame, (px, py), (px + pw, py + ph), (200, 200, 200), 1)
        # head
        hx, hy = px + pw // 2, py - 15
        cv2.circle(frame, (hx, hy), 12, color, -1)
        cv2.circle(frame, (hx, hy), 12, (200, 200, 200), 1)

    cv2.putText(
        frame,
        "DEMO MODE - Simulated Feed",
        (width // 2 - 200, height - 30),
        cv2.FONT_HERSHEY_SIMPLEX,
        0.8,
        (100, 100, 120),
        2,
    )
    return frame


# ---------------------------------------------------------------------------
# Main loop
# ---------------------------------------------------------------------------
if stop_btn:
    st.session_state.running = False

if start_btn:
    st.session_state.running = True
    pipeline = _get_pipeline()

    # initialise zones
    if not st.session_state.zones_initialised:
        fw = int(st.session_state.config["video"]["frame_width"])
        fh = int(st.session_state.config["video"]["frame_height"])
        pipeline.zone_manager.create_default_zones(fw, fh)
        for cz in st.session_state.custom_zones:
            pipeline.zone_manager.add_zone(
                SecurityZone(
                    name=cz["name"],
                    zone_id=cz["zone_id"],
                    polygon_points=cz["points"],
                    zone_type=cz["type"],
                )
            )
        st.session_state.zones_initialised = True

    source = _resolve_source()
    demo_mode = source == "demo"

    cap = None
    if not demo_mode:
        cap = cv2.VideoCapture(source)
        if not cap.isOpened():
            st.warning(
                "Could not open video source. Falling back to demo mode."
            )
            demo_mode = True

    frame_num = 0
    try:
        while st.session_state.running:
            if demo_mode:
                frame = _generate_demo_frame(frame_num=frame_num)
            else:
                ret, frame = cap.read()
                if not ret:
                    st.info("Video stream ended.")
                    break

            annotated, tracked, threats = pipeline.process_frame(frame)

            annotated_rgb = cv2.cvtColor(annotated, cv2.COLOR_BGR2RGB)
            video_placeholder.image(annotated_rgb, channels="RGB", use_container_width=True)

            # update metrics
            history = pipeline.get_alert_history()
            metric_ph1.markdown(_metric_card_html("Tracked Objects", str(len(tracked)), "\U0001f464"), unsafe_allow_html=True)
            metric_ph2.markdown(_metric_card_html("Active Threats", str(len(threats)), "\u26a0\ufe0f"), unsafe_allow_html=True)
            metric_ph3.markdown(_metric_card_html("Processing FPS", f"{pipeline.get_fps():.1f}", "\u26a1"), unsafe_allow_html=True)
            metric_ph4.markdown(_metric_card_html("Total Alerts", str(len(history)), "\U0001f514"), unsafe_allow_html=True)

            # threat log
            if history:
                log_md = ""
                for alert in reversed(history[-20:]):
                    sev = alert["severity"]
                    css_class = f"threat-{sev.lower()}"
                    log_md += (
                        f'<div class="alert-card">'
                        f'<span class="{css_class}">[{sev}]</span> '
                        f'{alert["type"]}<br/>'
                        f'<small>{alert["description"]}</small>'
                        f"</div>"
                    )
                threat_log_placeholder.markdown(log_md, unsafe_allow_html=True)
            else:
                threat_log_placeholder.info("No threats detected yet.")

            frame_num += 1
            time.sleep(0.03)
    finally:
        if cap is not None:
            cap.release()
        st.session_state.running = False

# ---------------------------------------------------------------------------
# Alert history table
# ---------------------------------------------------------------------------
st.markdown("---")
st.markdown("### \U0001f4ca Alert History")
pipeline_obj = st.session_state.pipeline
if pipeline_obj is not None:
    history = pipeline_obj.get_alert_history()
    if history:
        st.dataframe(
            history,
            use_container_width=True,
            column_config={
                "type": st.column_config.TextColumn("Threat Type"),
                "severity": st.column_config.TextColumn("Severity"),
                "description": st.column_config.TextColumn("Description", width="large"),
                "zone": st.column_config.TextColumn("Zone"),
                "timestamp": st.column_config.NumberColumn("Timestamp", format="%.2f"),
            },
        )
    else:
        st.info("No alerts recorded in this session.")
else:
    st.info("Start surveillance to begin monitoring.")
