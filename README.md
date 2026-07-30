# TwinDesk AI — Intelligent Digital Twin Workspace

An AI-powered system that creates a real-time digital replica of your workspace using computer vision and object tracking.

## Features

- **Real-time Object Detection & Tracking** — YOLO11 + ByteTrack detect and track desk objects (laptop, phone, keyboard, etc.)
- **Movement History** — Track where objects have been and find misplaced items
- **Posture Monitoring** — MediaPipe pose estimation with ergonomic scoring (RULA-inspired)
- **Activity Recognition** — Automatically classifies coding, reading, meetings, breaks
- **Natural Language Queries** — Ask questions about your workspace using an LLM
- **Analytics Dashboard** — Rich visualizations of workspace activity, productivity, and posture

## Tech Stack

| Layer | Technologies |
|-------|-------------|
| Object Detection | YOLO11 (Ultralytics) |
| Object Tracking | ByteTrack |
| Segmentation | SAM2 (on-demand) |
| Pose Estimation | MediaPipe |
| Backend | FastAPI, SQLAlchemy, SQLite/PostgreSQL |
| Frontend | React, Vite, Recharts |
| NLP | Google Gemini API |
| CV Core | OpenCV |

## Quick Start

### Prerequisites
- Python 3.10+
- Node.js 18+
- Webcam
- (Recommended) CUDA-capable GPU

### Backend Setup

```bash
cd backend
python -m venv venv
venv\Scripts\activate        # Windows
# source venv/bin/activate   # Linux/Mac
pip install -r requirements.txt
cp .env.example .env
# Edit .env with your settings
uvicorn app.main:app --reload
```

Backend runs at `http://localhost:8000` — API docs at `http://localhost:8000/docs`

### Frontend Setup

```bash
cd frontend
npm install
npm run dev
```

Frontend runs at `http://localhost:5173`

## Project Structure

```
├── backend/
│   ├── app/
│   │   ├── main.py              # FastAPI app factory
│   │   ├── config.py            # Settings
│   │   ├── database.py          # SQLAlchemy setup
│   │   ├── models/              # ORM models
│   │   ├── schemas/             # Pydantic schemas
│   │   ├── services/            # Business logic
│   │   ├── api/                 # REST + WebSocket routes
│   │   └── cv/                  # Computer vision modules
│   ├── requirements.txt
│   └── .env.example
├── frontend/
│   ├── src/
│   │   ├── components/          # UI components
│   │   ├── pages/               # Route pages
│   │   └── api/                 # API client
│   └── package.json
└── README.md
```

## API Endpoints

| Method | Endpoint | Description |
|--------|----------|-------------|
| WS | `/ws/live` | Live camera feed + detection overlay |
| GET | `/api/detections/current` | Current detected objects |
| GET | `/api/detections/history/{name}` | Object movement history |
| GET | `/api/posture/current` | Latest posture snapshot |
| GET | `/api/posture/history` | Posture over time |
| GET | `/api/activity/current` | Current activity |
| GET | `/api/activity/summary` | Activity breakdown |
| GET | `/api/analytics/dashboard` | Dashboard aggregates |
| POST | `/api/query` | Natural language query |

## License

MIT
