# Gemini Robotics-ER Explorer

A full-stack application for testing the **Gemini Robotics-ER** vision-language model across 26 robotics scenarios from the official Google notebook. Select a scenario via radio buttons, preview the input image, and run the analysis to see annotated results.

## Prerequisites

- Python 3.10+
- Node.js 18+
- A valid [Gemini API key](https://ai.google.dev/gemini-api/docs/api-key)

## Project Structure

```
robotics-er-app/
├── data/                  # Pre-downloaded images and GIFs (26 files)
├── backend/               # FastAPI server
│   ├── main.py            # All 26 scenario handlers
│   ├── requirements.txt
│   ├── .env               # GEMINI_API_KEY (not committed)
│   └── .env.example
└── frontend/              # Next.js + React + Tailwind UI
    ├── src/app/
    │   ├── page.tsx        # Main UI with radio buttons and result display
    │   └── scenarios.ts   # Scenario metadata
    └── package.json
```

## Setup

### 1. Backend

```bash
cd robotics-er-app/backend

# Create a virtual environment (optional but recommended)
python3 -m venv .venv
source .venv/bin/activate

# Install dependencies
pip install -r requirements.txt

# Configure the API key
cp .env.example .env
# Edit .env and set your GEMINI_API_KEY
```

### 2. Frontend

```bash
cd robotics-er-app/frontend

npm install
```

## Running

Open two terminal windows:

**Terminal 1 - Backend (port 8000)**

```bash
cd robotics-er-app/backend
uvicorn main:app --reload --reload-dir . --port 8000
```

**Terminal 2 - Frontend (port 3000)**

```bash
cd robotics-er-app/frontend
npm run dev -- --port 3000
```

Open [http://localhost:3000](http://localhost:3000) in your browser.

## Usage

1. Select a scenario from the sidebar using the radio buttons. Scenarios are grouped by category:
   - **2D Pointing** - Point to objects, parts, count items, track across GIF frames
   - **Object Detection** - Bounding box detection
   - **Trajectories** - Simple, brushing, and obstacle-avoidance trajectory planning
   - **Spatial Reasoning** - Remove objects, pack lunch, find sockets, weight limits, bookshelf search, counting
   - **Multi-view Success Detection** - Determine if a robot task succeeded across 8 camera views
   - **Task Orchestration** - Locate objects and generate pick-and-place robot function calls
   - **New Capabilities** - Clock reading, fluid measurement, circuit board reading, image annotation, agentic object detection

2. The correct input image for the selected scenario is displayed automatically.

3. Click **Run Analysis** to send the image to the Gemini Robotics-ER model.

4. View the results:
   - Point overlays drawn on the image (blue dots with labels)
   - Bounding box overlays (colored rectangles)
   - Raw JSON response

## API Endpoints

| Method | Path | Description |
|--------|------|-------------|
| GET | `/api/scenarios` | List all 26 scenarios with metadata |
| POST | `/api/analyze` | Run a scenario: `{"scenario": "<id>"}` |
| GET | `/api/health` | Health check (API key status, data dir) |
| GET | `/data/<filename>` | Serve images from the data directory |

## Scenarios

| ID | Image | Category |
|----|-------|----------|
| `pointing_undefined_objects` | aloha-arms-table.png | 2D Pointing |
| `pointing_defined_objects` | aloha-arms-table.png | 2D Pointing |
| `pointing_abstract_description` | aloha-arms-table.png | 2D Pointing |
| `pointing_all_instances` | gameboard.png | 2D Pointing |
| `pointing_object_parts` | aloha-arms-table.png | 2D Pointing |
| `counting_by_pointing` | washer.png | 2D Pointing |
| `pointing_gif` | aloha-pen.gif | 2D Pointing |
| `bounding_boxes` | aloha-arms-table.png | Object Detection |
| `trajectory_simple` | aloha_desk.png | Trajectories |
| `trajectory_brushing` | particles.jpg | Trajectories |
| `trajectory_obstacle_avoidance` | livingroom.jpeg | Trajectories |
| `spatial_remove_for_laptop` | clear_space.png | Spatial Reasoning |
| `spatial_packing_lunch` | lunch.png | Spatial Reasoning |
| `spatial_empty_sockets` | sockets.jpeg | Spatial Reasoning |
| `spatial_weight_limit` | weights.jpeg | Spatial Reasoning |
| `spatial_bookshelf_fourth_row` | bookshelf.jpeg | Spatial Reasoning |
| `spatial_bookshelf_find_item` | bookshelf.jpeg | Spatial Reasoning |
| `spatial_counting_items` | cart.png | Spatial Reasoning |
| `success_detection` | initial_state_*.png + current_state_*.png | Multi-view |
| `task_locate_objects` | soarm-block.png | Task Orchestration |
| `task_pick_and_place` | soarm-block.png | Task Orchestration |
| `clock_reading` | clock.jpg | New Capabilities |
| `fluid_measurement` | meter.jpeg | New Capabilities |
| `circuit_board_reading` | circuit_board.jpeg | New Capabilities |
| `image_annotation` | sorting.jpeg | New Capabilities |
| `agentic_object_detection` | sorting.jpeg | New Capabilities |
