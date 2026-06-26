# AI Surveillance System

Real-time computer vision surveillance system for automated security threat detection using **YOLOv8** object detection, **DeepSORT** multi-object tracking, and a **Streamlit** interactive dashboard.

## Features

- **Real-time Object Detection** - YOLOv8 for high-speed person detection across live video feeds
- **Multi-Object Tracking** - DeepSORT for continuous identity-preserving tracking with trajectory visualization
- **Threat Detection Engine**
  - **Loitering Detection** - Flags individuals remaining stationary beyond configurable thresholds
  - **Altercation Detection** - Identifies potential physical confrontations based on proximity and velocity analysis
  - **Intrusion Detection** - Monitors restricted security zones for unauthorized entry
- **Interactive Dashboard** - Streamlit-powered UI with live feed visualization, real-time metrics, and threat logs
- **Security Zone Management** - Define restricted, monitored, and safe zones with polygon-based boundaries
- **Automated Alerts** - Event-driven alert system with email notifications, JSON logging, and configurable cooldowns
- **Cloud-Ready** - Docker and Docker Compose for scalable deployment

## Architecture

```
src/
  detection/
    yolo_detector.py      # YOLOv8 object detection wrapper
  tracking/
    deep_sort_tracker.py  # DeepSORT multi-object tracker
  threat_analysis/
    threat_detector.py    # Loitering, altercation, intrusion analysis
    zone_manager.py       # Security zone polygon management
  alerts/
    alert_manager.py      # Alert processing, logging, email triggers
  utils/
    config_loader.py      # YAML configuration loader
    visualizer.py         # Frame annotation and visualization
  pipeline.py             # End-to-end processing pipeline
app.py                    # Streamlit dashboard application
config/
  default_config.yaml     # Default configuration
```

## Quick Start

### Local Installation

```bash
# Clone the repository
git clone https://github.com/ravirajtalpate/AI_Surveillance_System.git
cd AI_Surveillance_System

# Create virtual environment
python -m venv venv
source venv/bin/activate  # Linux/macOS
# venv\Scripts\activate   # Windows

# Install dependencies
pip install -r requirements.txt

# Run the application
streamlit run app.py
```

### Docker Deployment

```bash
# Build and run
docker-compose up --build

# Access the dashboard
# http://localhost:8501
```

## Configuration

Edit `config/default_config.yaml` to customize:

| Parameter | Description | Default |
|-----------|-------------|---------|
| `detection.model` | YOLOv8 model variant | `yolov8n.pt` |
| `detection.confidence_threshold` | Min detection confidence | `0.45` |
| `tracking.max_age` | Frames before track deletion | `30` |
| `threat_analysis.loitering.time_threshold_seconds` | Loiter alert threshold | `60` |
| `threat_analysis.altercation.proximity_threshold_pixels` | Proximity for altercation | `80` |
| `threat_analysis.intrusion.enabled` | Enable zone intrusion alerts | `true` |
| `alerts.cooldown_seconds` | Min seconds between repeated alerts | `30` |

## Video Sources

The dashboard supports multiple input sources:

- **Demo Mode** - Built-in simulated feed for testing
- **Webcam** - Local camera device (index 0)
- **RTSP Stream** - Network camera via `rtsp://` URL
- **Video File** - Upload MP4, AVI, MOV, or MKV files

## Security Zones

Zones can be configured via the sidebar or programmatically:

- **Restricted** - Triggers intrusion alerts on entry (red)
- **Monitored** - Enhanced loitering detection (orange)
- **Safe** - Standard monitoring (green)

## Cloud Deployment

### AWS / GCP / Azure

1. Build the Docker image:
   ```bash
   docker build -t ai-surveillance .
   ```
2. Push to your container registry (ECR, GCR, ACR)
3. Deploy via ECS, Cloud Run, or Azure Container Instances
4. Expose port `8501` and configure your video source URLs

### Environment Variables

| Variable | Description |
|----------|-------------|
| `STREAMLIT_SERVER_MAX_UPLOAD_SIZE` | Max upload size in MB |

## Tech Stack

- **YOLOv8** (Ultralytics) - State-of-the-art object detection
- **DeepSORT** - Real-time multi-object tracking with Re-ID
- **OpenCV** - Video capture and frame processing
- **Streamlit** - Interactive web dashboard
- **Shapely** - Geometric zone boundary calculations
- **Docker** - Containerized deployment
