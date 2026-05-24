import json
import os
import time
import base64
import concurrent.futures
from io import BytesIO
from pathlib import Path
from typing import Any

from dotenv import load_dotenv
from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel
from PIL import Image
from google import genai
from google.genai import types

load_dotenv()

app = FastAPI(title="Gemini Robotics-ER API")

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

DATA_DIR = Path(__file__).parent.parent / "data"
MODEL_ID = "gemini-robotics-er-1.6-preview"

_client: genai.Client | None = None


def get_client() -> genai.Client:
    global _client
    if _client is None:
        api_key = os.environ.get("GEMINI_API_KEY", "")
        if not api_key:
            raise ValueError("GEMINI_API_KEY environment variable is not set.")
        _client = genai.Client(api_key=api_key)
    return _client

# ---------------------------------------------------------------------------
# Scenario metadata
# ---------------------------------------------------------------------------
SCENARIOS = {
    "pointing_undefined_objects": {
        "id": "pointing_undefined_objects",
        "name": "Pointing to Undefined Objects",
        "category": "2D Pointing",
        "description": "Point to up to 10 items in the image with identifying labels",
        "image": "aloha-arms-table.png",
    },
    "pointing_defined_objects": {
        "id": "pointing_defined_objects",
        "name": "Pointing to Defined Objects",
        "category": "2D Pointing",
        "description": "Get all points matching specific objects: bread, starfruit, banana",
        "image": "aloha-arms-table.png",
    },
    "pointing_abstract_description": {
        "id": "pointing_abstract_description",
        "name": "Pointing with Abstract Description",
        "category": "2D Pointing",
        "description": "Get all points for fruit using abstract category description",
        "image": "aloha-arms-table.png",
    },
    "pointing_all_instances": {
        "id": "pointing_all_instances",
        "name": "Pointing to All Instances",
        "category": "2D Pointing",
        "description": "Detect all instances of game board slots and X game pieces",
        "image": "gameboard.png",
    },
    "pointing_object_parts": {
        "id": "pointing_object_parts",
        "name": "Pointing to Object Parts",
        "category": "2D Pointing",
        "description": "Point to specific parts of objects (handles, stems, rims, etc.)",
        "image": "aloha-arms-table.png",
    },
    "counting_by_pointing": {
        "id": "counting_by_pointing",
        "name": "Counting by Pointing",
        "category": "2D Pointing",
        "description": "Count washers in a box by pointing to each one",
        "image": "washer.png",
    },
    "pointing_gif": {
        "id": "pointing_gif",
        "name": "Pointing in GIF Frames",
        "category": "2D Pointing",
        "description": "Track objects across GIF frames (pen, laptop) in a robot scene",
        "image": "aloha-pen.gif",
    },
    "bounding_boxes": {
        "id": "bounding_boxes",
        "name": "Object Detection with Bounding Boxes",
        "category": "Object Detection",
        "description": "Return bounding boxes with labels for up to 25 objects on the table",
        "image": "aloha-arms-table.png",
    },
    "trajectory_simple": {
        "id": "trajectory_simple",
        "name": "Simple Trajectory",
        "category": "Trajectories",
        "description": "Generate a trajectory to move the red pen to the organizer",
        "image": "aloha_desk.png",
    },
    "trajectory_brushing": {
        "id": "trajectory_brushing",
        "name": "Brushing Trajectory",
        "category": "Trajectories",
        "description": "Generate a cleaning trajectory for brushing particles off a plate",
        "image": "particles.jpg",
    },
    "trajectory_obstacle_avoidance": {
        "id": "trajectory_obstacle_avoidance",
        "name": "Obstacle Avoidance Trajectory",
        "category": "Trajectories",
        "description": "Find a collision-free path on the floor to the green ottoman",
        "image": "livingroom.jpeg",
    },
    "spatial_remove_for_laptop": {
        "id": "spatial_remove_for_laptop",
        "name": "Remove Object for Laptop",
        "category": "Spatial Reasoning",
        "description": "Identify which object to remove to make room for a laptop",
        "image": "clear_space.png",
    },
    "spatial_packing_lunch": {
        "id": "spatial_packing_lunch",
        "name": "Packing Lunch",
        "category": "Spatial Reasoning",
        "description": "Explain how to pack the lunch box and bag, pointing to each object",
        "image": "lunch.png",
    },
    "spatial_empty_sockets": {
        "id": "spatial_empty_sockets",
        "name": "Find Empty Sockets",
        "category": "Spatial Reasoning",
        "description": "Point to unobstructed empty sockets",
        "image": "sockets.jpeg",
    },
    "spatial_weight_limit": {
        "id": "spatial_weight_limit",
        "name": "Weight Limit Detection",
        "category": "Spatial Reasoning",
        "description": "Identify objects a robot with 3LB payload can pick up",
        "image": "weights.jpeg",
    },
    "spatial_bookshelf_fourth_row": {
        "id": "spatial_bookshelf_fourth_row",
        "name": "Bookshelf Fourth Row",
        "category": "Spatial Reasoning",
        "description": "Highlight all cubbies in the fourth row of shelves with bounding boxes",
        "image": "bookshelf.jpeg",
    },
    "spatial_bookshelf_find_item": {
        "id": "spatial_bookshelf_find_item",
        "name": "Bookshelf Find Item",
        "category": "Spatial Reasoning",
        "description": 'Find the cubby that helps with "I need to blow my nose"',
        "image": "bookshelf.jpeg",
    },
    "spatial_counting_items": {
        "id": "spatial_counting_items",
        "name": "Counting Items in Cart",
        "category": "Spatial Reasoning",
        "description": "Count how many items are inside the cart basket with reasoning",
        "image": "cart.png",
    },
    "success_detection": {
        "id": "success_detection",
        "name": "Multi-view Success Detection",
        "category": "Multi-view Success Detection",
        "description": "Determine if a robot successfully placed mango into brown container",
        "image": "initial_state_1.png",
    },
    "task_locate_objects": {
        "id": "task_locate_objects",
        "name": "Locate Objects",
        "category": "Task Orchestration",
        "description": "Locate and point to the blue block and the orange bowl",
        "image": "soarm-block.png",
    },
    "task_pick_and_place": {
        "id": "task_pick_and_place",
        "name": "Pick and Place",
        "category": "Task Orchestration",
        "description": "Locate objects then generate pick-and-place function calls",
        "image": "soarm-block.png",
    },
    "clock_reading": {
        "id": "clock_reading",
        "name": "Clock Reading",
        "category": "New Capabilities",
        "description": "Read the time from a clock and calculate angle-shifted time",
        "image": "clock.jpg",
    },
    "fluid_measurement": {
        "id": "fluid_measurement",
        "name": "Fluid Measurement",
        "category": "New Capabilities",
        "description": "Determine how full a meter of liquid is using code execution",
        "image": "meter.jpeg",
    },
    "circuit_board_reading": {
        "id": "circuit_board_reading",
        "name": "Circuit Board Reading",
        "category": "New Capabilities",
        "description": "Read the number on the ESMT chip using code execution",
        "image": "circuit_board.jpeg",
    },
    "image_annotation": {
        "id": "image_annotation",
        "name": "Image Annotation",
        "category": "New Capabilities",
        "description": "Annotate an image with arrows showing which items go in which bins",
        "image": "sorting.jpeg",
    },
    "agentic_object_detection": {
        "id": "agentic_object_detection",
        "name": "Agentic Object Detection",
        "category": "New Capabilities",
        "description": "Detect compostable objects with zoom/crop and annotated bounding boxes",
        "image": "sorting.jpeg",
    },
}


# ---------------------------------------------------------------------------
# Helpers
# ---------------------------------------------------------------------------
def parse_json(json_output: str) -> str:
    """Strip markdown code fences from JSON output."""
    if json_output is None:
        return ""
    lines = json_output.splitlines()
    for i, line in enumerate(lines):
        if line.strip().startswith("```json"):
            json_output = "\n".join(lines[i + 1 :])
            json_output = json_output.split("```")[0]
            break
        elif line.strip().startswith("```"):
            json_output = "\n".join(lines[i + 1 :])
            json_output = json_output.split("```")[0]
            break
    return json_output.strip()


def get_image_resized(img_name: str) -> Image.Image:
    img = Image.open(DATA_DIR / img_name)
    if img.mode == "RGBA":
        img = img.convert("RGB")
    img = img.resize(
        (800, int(800 * img.size[1] / img.size[0])), Image.Resampling.LANCZOS
    )
    return img


def image_to_base64(img: Image.Image) -> str:
    buffered = BytesIO()
    fmt = "PNG"
    if img.mode == "RGBA":
        img = img.convert("RGB")
    img.save(buffered, format=fmt)
    return base64.b64encode(buffered.getvalue()).decode()


def call_er(
    contents: list | Any,
    prompt: str,
    config: types.GenerateContentConfig | None = None,
    tools: list | None = None,
) -> str:
    """Call the Gemini Robotics-ER model.

    ``contents`` can be a single image or a list of images/strings.
    """
    if config is None:
        config = types.GenerateContentConfig(
            temperature=1.0,
            thinking_config=types.ThinkingConfig(thinking_budget=0),
        )

    if not isinstance(contents, list):
        contents = [contents]
    contents = contents + [prompt]

    kwargs: dict[str, Any] = dict(
        model=MODEL_ID,
        contents=contents,
        config=config,
    )
    if tools:
        kwargs["config"] = types.GenerateContentConfig(
            temperature=config.temperature if config.temperature is not None else 1.0,
            thinking_config=config.thinking_config,
            tools=tools,
        )

    response = get_client().models.generate_content(**kwargs)
    return parse_json(response.text)


def safe_json_loads(text: str) -> Any:
    """Try to parse JSON, return raw text on failure."""
    try:
        return json.loads(text)
    except (json.JSONDecodeError, TypeError):
        return text


def build_response(
    scenario: str,
    image_name: str,
    result: Any,
    processing_time: float,
    img: Image.Image | None = None,
) -> dict:
    if img is None:
        img = get_image_resized(image_name)
    return {
        "scenario": scenario,
        "image": image_name,
        "result": result,
        "processing_time": processing_time,
        "image_base64": image_to_base64(img),
    }


# ---------------------------------------------------------------------------
# Scenario handlers
# ---------------------------------------------------------------------------

def handle_pointing_undefined_objects() -> dict:
    t0 = time.time()
    img = get_image_resized("aloha-arms-table.png")
    prompt = (
        "Point to no more than 10 items in the image. The label returned should be "
        "an identifying name for the object detected.\n\n"
        "The answer should follow the JSON format:\n"
        '[{"point": <point>, "label": <label1>}, ...]\n\n'
        "The points are in [y, x] format normalized to 0-1000."
    )
    raw = call_er(img, prompt)
    return build_response(
        "pointing_undefined_objects",
        "aloha-arms-table.png",
        safe_json_loads(raw),
        time.time() - t0,
        img,
    )


def handle_pointing_defined_objects() -> dict:
    t0 = time.time()
    img = get_image_resized("aloha-arms-table.png")
    prompt = (
        "Get all points matching the following objects: bread, starfruit, banana. "
        "The label returned should be an identifying name for the object detected.\n\n"
        "The answer should follow the JSON format:\n"
        '[{"point": <point>, "label": <label1>}, ...]\n\n'
        "The points are in [y, x] format normalized to 0-1000."
    )
    raw = call_er(img, prompt)
    return build_response(
        "pointing_defined_objects",
        "aloha-arms-table.png",
        safe_json_loads(raw),
        time.time() - t0,
        img,
    )


def handle_pointing_abstract_description() -> dict:
    t0 = time.time()
    img = get_image_resized("aloha-arms-table.png")
    prompt = (
        "Get all points for fruit. The label returned should be an identifying name "
        "for the object detected.\n\n"
        "The answer should follow the json format:\n"
        '[{"point": <point>, "label": <label1>}, ...]\n\n'
        "The points are in [y, x] format normalized to 0-1000."
    )
    raw = call_er(img, prompt)
    return build_response(
        "pointing_abstract_description",
        "aloha-arms-table.png",
        safe_json_loads(raw),
        time.time() - t0,
        img,
    )


def handle_pointing_all_instances() -> dict:
    t0 = time.time()
    img = get_image_resized("gameboard.png")
    objects = ["game board slot", "X game piece"]
    all_results = []
    for obj in objects:
        prompt = (
            f"Get all points matching {obj}. The label returned should be an "
            "identifying name for the object detected.\n\n"
            "The answer should follow the JSON format:\n"
            '[{"point": <point>, "label": <label1>}, ...]\n\n'
            "The points are in [y, x] format normalized to 0-1000."
        )
        raw = call_er(img, prompt)
        parsed = safe_json_loads(raw)
        if isinstance(parsed, list):
            all_results.extend(parsed)
        else:
            all_results.append(parsed)
    return build_response(
        "pointing_all_instances",
        "gameboard.png",
        all_results,
        time.time() - t0,
        img,
    )


def handle_pointing_object_parts() -> dict:
    t0 = time.time()
    img = get_image_resized("aloha-arms-table.png")
    queries = [
        ("paper bag", "handles"),
        ("banana", "the stem"),
        ("banana", "center"),
        ("starfruit", "center"),
        ("lime", "center"),
        ("light blue bowl", "rim"),
        ("dark blue bowl", "rim"),
        ("measuring cup", "rim"),
        ("measuring cup", "handle"),
        ("bowl", "tomato"),
    ]

    def _query(obj_part: tuple[str, str]) -> Any:
        obj, part = obj_part
        prompt = (
            f"Point to the {part} of the {obj} in the image. Return the answer as "
            "a JSON list of a dictionary with keys 'point' and 'label'. "
            "Only return one point for this request."
        )
        raw = call_er(img, prompt)
        return safe_json_loads(raw)

    all_results = []
    with concurrent.futures.ThreadPoolExecutor(max_workers=5) as executor:
        futures = {executor.submit(_query, q): q for q in queries}
        for future in concurrent.futures.as_completed(futures):
            parsed = future.result()
            if isinstance(parsed, list):
                all_results.extend(parsed)
            else:
                all_results.append(parsed)

    return build_response(
        "pointing_object_parts",
        "aloha-arms-table.png",
        all_results,
        time.time() - t0,
        img,
    )


def handle_counting_by_pointing() -> dict:
    t0 = time.time()
    img = get_image_resized("washer.png")
    prompt = (
        "Point to each washer in the box. Return the answer in the format:\n"
        '[{"point": <point>, "label": <label1>}, ...]\n\n'
        "The points are in [y, x] format normalized to 0-1000."
    )
    raw = call_er(img, prompt)
    return build_response(
        "counting_by_pointing",
        "washer.png",
        safe_json_loads(raw),
        time.time() - t0,
        img,
    )


def handle_pointing_gif() -> dict:
    t0 = time.time()
    gif_path = DATA_DIR / "aloha-pen.gif"
    gif = Image.open(gif_path)

    frames: list[Image.Image] = []
    frame_idx = 0
    try:
        while True:
            if frame_idx % 10 == 0:
                frame = gif.copy().convert("RGB")
                frame = frame.resize(
                    (800, int(800 * frame.size[1] / frame.size[0])),
                    Image.Resampling.LANCZOS,
                )
                frames.append(frame)
            frame_idx += 1
            gif.seek(frame_idx)
    except EOFError:
        pass

    prompt = (
        "Point to the following objects in the provided image: "
        "pen (on desk), pen (in robot hand), laptop (opened), laptop (closed).\n\n"
        "The answer should follow the JSON format:\n"
        '[{"point": <point>, "label": <label1>}, ...]\n\n'
        "The points are in [y, x] format normalized to 0-1000.\n\n"
        "If no objects are found, return an empty JSON list []."
    )

    all_frame_results = []
    for i, frame in enumerate(frames):
        raw = call_er(frame, prompt)
        all_frame_results.append(
            {"frame_index": i * 10, "result": safe_json_loads(raw)}
        )

    # Use first frame as the representative image
    first_frame_b64 = image_to_base64(frames[0]) if frames else ""
    return {
        "scenario": "pointing_gif",
        "image": "aloha-pen.gif",
        "result": all_frame_results,
        "processing_time": time.time() - t0,
        "image_base64": first_frame_b64,
    }


def handle_bounding_boxes() -> dict:
    t0 = time.time()
    img = get_image_resized("aloha-arms-table.png")
    prompt = (
        "Return bounding boxes as a JSON array with labels. Never return masks or "
        "code fencing. Limit to 25 objects. Include as many objects as you can identify "
        "on the table.\nIf an object is present multiple times, name them according to "
        "their unique characteristic (colors, size, position, unique characteristics, "
        "etc..).\nThe format should be as follows:\n"
        '[{"box_2d": [ymin, xmin, ymax, xmax], "label": <label for the object>}]\n'
        "normalized to 0-1000. The values in box_2d must only be integers."
    )
    raw = call_er(img, prompt)
    return build_response(
        "bounding_boxes",
        "aloha-arms-table.png",
        safe_json_loads(raw),
        time.time() - t0,
        img,
    )


def handle_trajectory_simple() -> dict:
    t0 = time.time()
    img = get_image_resized("aloha_desk.png")
    prompt = (
        "Place a point on the red pen, then 15 points for the trajectory of moving "
        "the red pen to the top of the organizer on the left.\n\n"
        "The points should be labeled by order of the trajectory, from '0' "
        "(start point at left hand) to <n> (final point).\n\n"
        "The answer should follow the JSON format:\n"
        '[{"point": <point>, "label": <label1>}, ...]\n\n'
        "The points are in [y, x] format normalized to 0-1000."
    )
    config = types.GenerateContentConfig(temperature=1.0)
    raw = call_er(img, prompt, config=config)
    return build_response(
        "trajectory_simple",
        "aloha_desk.png",
        safe_json_loads(raw),
        time.time() - t0,
        img,
    )


def handle_trajectory_brushing() -> dict:
    t0 = time.time()
    img = get_image_resized("particles.jpg")
    prompt = (
        "Point to the the blue brush and a list of 10 points covering the region "
        "of particles. Ensure that the points are spread evenly over the particles "
        "to create a smooth trajectory.\n\n"
        "Label the points from 1 to 10 based on the order that they should be "
        "approached in the trajectory of cleaning the plate. Movement should start "
        "from the brush.\n\n"
        "The answer should follow the JSON format:\n"
        '[{"point": <point>, "label": <label1>}, ...]\n\n'
        "The points are in [y, x] format normalized to 0-1000."
    )
    raw = call_er(img, prompt)
    return build_response(
        "trajectory_brushing",
        "particles.jpg",
        safe_json_loads(raw),
        time.time() - t0,
        img,
    )


def handle_trajectory_obstacle_avoidance() -> dict:
    t0 = time.time()
    img = get_image_resized("livingroom.jpeg")
    prompt = (
        "Find the most direct collision-free trajectory of 10 points on the floor "
        "between the current view origin and the green ottoman in the back left. "
        "The points should avoid all other obstacles on the floor.\n\n"
        "The answer should follow the JSON format:\n"
        '[{"point": <point>, "label": <label1>}, ...]\n\n'
        "The points are in [y, x] format normalized to 0-1000."
    )
    raw = call_er(img, prompt)
    return build_response(
        "trajectory_obstacle_avoidance",
        "livingroom.jpeg",
        safe_json_loads(raw),
        time.time() - t0,
        img,
    )


def handle_spatial_remove_for_laptop() -> dict:
    t0 = time.time()
    img = get_image_resized("clear_space.png")
    prompt = (
        "Point to the object that I need to remove to make room for my laptop.\n\n"
        "The answer should follow the JSON format:\n"
        '[{"point": <point>, "label": <label1>}, ...]\n\n'
        "The points are in [y, x] format normalized to 0-1000."
    )
    config = types.GenerateContentConfig(
        temperature=1.0,
        thinking_config=types.ThinkingConfig(thinking_budget=1024),
    )
    raw = call_er(img, prompt, config=config)
    return build_response(
        "spatial_remove_for_laptop",
        "clear_space.png",
        safe_json_loads(raw),
        time.time() - t0,
        img,
    )


def handle_spatial_packing_lunch() -> dict:
    t0 = time.time()
    img = get_image_resized("lunch.png")
    prompt = (
        "Explain how to pack the lunch box and lunch bag. Point to each object "
        "that you refer to.\n\n"
        "Each point should be in the format:\n"
        '[{"point": [y, x], "label": }]\n'
        "where the coordinates are normalized between 0-1000."
    )
    raw = call_er(img, prompt)
    return build_response(
        "spatial_packing_lunch",
        "lunch.png",
        safe_json_loads(raw),
        time.time() - t0,
        img,
    )


def handle_spatial_empty_sockets() -> dict:
    t0 = time.time()
    img = get_image_resized("sockets.jpeg")
    prompt = (
        "Point to the unobstructed empty sockets.\n\n"
        "The answer should follow the JSON format:\n"
        '[{"point": <point>, "label": <label1>}, ...]\n\n'
        "The points are in [y, x] format normalized to 0-1000."
    )
    raw = call_er(img, prompt)
    return build_response(
        "spatial_empty_sockets",
        "sockets.jpeg",
        safe_json_loads(raw),
        time.time() - t0,
        img,
    )


def handle_spatial_weight_limit() -> dict:
    t0 = time.time()
    img = get_image_resized("weights.jpeg")
    prompt = (
        "I am a robot with a payload of 3LBs. Point to all the objects in the "
        "image I am physically able to pick up.\n\n"
        "The answer should follow the JSON format:\n"
        '[{"point": <point>, "label": <label1>}, ...]\n\n'
        "The points are in [y, x] format normalized to 0-1000."
    )
    config = types.GenerateContentConfig(
        temperature=1.0,
        thinking_config=types.ThinkingConfig(thinking_budget=-1),
    )
    raw = call_er(img, prompt, config=config)
    return build_response(
        "spatial_weight_limit",
        "weights.jpeg",
        safe_json_loads(raw),
        time.time() - t0,
        img,
    )


def handle_spatial_bookshelf_fourth_row() -> dict:
    t0 = time.time()
    img = get_image_resized("bookshelf.jpeg")
    prompt = (
        "Return bounding boxes as a JSON array with labels highlighting all cubbies "
        "in the fourth row of shelves.\n\n"
        "The format should be as follows:\n"
        '[{"box_2d": [ymin, xmin, ymax, xmax], "label": <label for the object>}]\n\n'
        "normalized to 0-1000. The values in box_2d must only be integers."
    )
    raw = call_er(img, prompt)
    return build_response(
        "spatial_bookshelf_fourth_row",
        "bookshelf.jpeg",
        safe_json_loads(raw),
        time.time() - t0,
        img,
    )


def handle_spatial_bookshelf_find_item() -> dict:
    t0 = time.time()
    img = get_image_resized("bookshelf.jpeg")
    prompt = (
        '"I need to blow my nose."\n'
        "Find the cubby that can help.\n\n"
        "The format should be as follows:\n"
        '[{"box_2d": [ymin, xmin, ymax, xmax], "label": <label for the object>}]\n\n'
        "normalized to 0-1000. The values in box_2d must only be integers."
    )
    raw = call_er(img, prompt)
    return build_response(
        "spatial_bookshelf_find_item",
        "bookshelf.jpeg",
        safe_json_loads(raw),
        time.time() - t0,
        img,
    )


def handle_spatial_counting_items() -> dict:
    t0 = time.time()
    img = get_image_resized("cart.png")
    prompt = (
        "How many items are inside of the cart basket?\n"
        "Please share your reasoning."
    )
    raw = call_er(img, prompt)
    return build_response(
        "spatial_counting_items",
        "cart.png",
        raw,
        time.time() - t0,
        img,
    )


def handle_success_detection() -> dict:
    t0 = time.time()
    images = []
    for prefix in ("initial_state", "current_state"):
        for i in range(1, 5):
            images.append(get_image_resized(f"{prefix}_{i}.png"))

    prompt = (
        "For this task, you will see a robot or human trying to perform the task of "
        "putting the mango into the brown container. You may see multiple camera views "
        "of the same scene. Some cameras are static and are mounted outside of the scene "
        "and some cameras are mounted on the robot arms and thus they are moving during "
        "the episode.\n\n"
        "The first 4 images show multiple camera views from the start of the episode "
        "(some time ago). The last 4 images show multiple camera views from the current "
        "moment in the episode (as it is now).\n\n"
        "Looking at these images and comparing the start of the episode with current "
        'state did the robot successfully perform the task "put the mango into the '
        'brown container"?\n\n'
        "Answer only with (1) yes or (2) no. Return the number (1) or (2) that best "
        "answers the question."
    )

    raw = call_er(images, prompt)
    success = "1" in raw if raw else False
    result = {"success": success, "raw_response": raw}

    # Use first initial state image as representative
    return build_response(
        "success_detection",
        "initial_state_1.png",
        result,
        time.time() - t0,
        images[0],
    )


def handle_task_locate_objects() -> dict:
    t0 = time.time()
    img = get_image_resized("soarm-block.png")
    prompt = (
        "Locate and point to the blue block and the orange bowl. "
        "The label returned should be an identifying name for the object detected.\n\n"
        "The answer should follow the JSON format:\n"
        '[{"point": <point>, "label": <label1>}, ...]\n\n'
        "The points are in [y, x] format normalized to 0-1000."
    )
    raw = call_er(img, prompt)
    return build_response(
        "task_locate_objects",
        "soarm-block.png",
        safe_json_loads(raw),
        time.time() - t0,
        img,
    )


def handle_task_pick_and_place() -> dict:
    t0 = time.time()
    img = get_image_resized("soarm-block.png")

    # Step 1: Locate objects
    locate_prompt = (
        "Locate and point to the blue block and the orange bowl. "
        "The label returned should be an identifying name for the object detected.\n\n"
        "The answer should follow the JSON format:\n"
        '[{"point": <point>, "label": <label1>}, ...]\n\n'
        "The points are in [y, x] format normalized to 0-1000."
    )
    locate_raw = call_er(img, locate_prompt)
    located = safe_json_loads(locate_raw)

    # Extract coordinates
    robot_origin_y = 300
    robot_origin_x = 500
    block_y, block_x = 0, 0
    bowl_y, bowl_x = 0, 0

    if isinstance(located, list):
        for item in located:
            label = item.get("label", "").lower()
            point = item.get("point", [0, 0])
            if "block" in label:
                block_y, block_x = point[0], point[1]
            elif "bowl" in label:
                bowl_y, bowl_x = point[0], point[1]

    block_relative_y = block_y - robot_origin_y
    block_relative_x = block_x - robot_origin_x
    bowl_relative_y = bowl_y - robot_origin_y
    bowl_relative_x = bowl_x - robot_origin_x

    # Step 2: Generate pick-and-place function calls
    pick_place_prompt = (
        "You are a robotic arm with six degrees-of-freedom. You have the following "
        "functions available to you:\n\n"
        "def move(x, y, high):\n"
        "  # Moves the arm to the given coordinates. The boolean value 'high' set to "
        "True means the robot arm should be lifted above the scene for avoiding "
        "obstacles during motion. 'high' set to False means the robot arm should have "
        "the gripper placed on the surface for interacting with objects.\n\n"
        "def setGripperState(opened):\n"
        "  # Opens the gripper if opened set to true, otherwise closes the gripper\n\n"
        "def returnToOrigin():\n"
        "  # Returns the robot to an initial state. Should be called as a cleanup "
        "operation.\n\n"
        f"The origin point for calculating the moves is at normalized point "
        f"y={robot_origin_y}, x={robot_origin_x}. Use this as the new (0,0) for "
        f"calculating moves, allowing x and y to be negative.\n\n"
        f"Perform a pick and place operation where you pick up the blue block at "
        f"normalized coordinates ({block_x}, {block_y}) (relative coordinates: "
        f"{block_relative_x}, {block_relative_y}) and place it into the orange bowl "
        f"at normalized coordinates ({bowl_x}, {bowl_y}) (relative coordinates: "
        f"{bowl_relative_x}, {bowl_relative_y}).\n"
        "Provide the sequence of function calls as a JSON list of objects, where each "
        'object has a "function" key (the function name) and an "args" key (a list of '
        "arguments for the function).\n\n"
        "Also, include your reasoning before the JSON output."
    )
    pick_place_raw = call_er(img, pick_place_prompt)

    result = {
        "located_objects": located,
        "function_calls": safe_json_loads(pick_place_raw),
        "coordinates": {
            "block": {"y": block_y, "x": block_x},
            "bowl": {"y": bowl_y, "x": bowl_x},
            "robot_origin": {"y": robot_origin_y, "x": robot_origin_x},
        },
    }
    return build_response(
        "task_pick_and_place",
        "soarm-block.png",
        result,
        time.time() - t0,
        img,
    )


def handle_clock_reading() -> dict:
    t0 = time.time()
    img = get_image_resized("clock.jpg")

    q_time = (
        "Be precise. When JSON is requested, reply with ONLY that JSON (no preface, "
        "no code block). What time is it? Is it a valid time that is possible? Always "
        "include validity, hours and minutes in your response. Include date, month and "
        "day of the week in your answer if they are explicitly shown.\n "
        "Please respond in the following JSON format:\n {\n"
        '  "valid": true OR false,\n'
        '  "hours": X,\n'
        '  "minutes": Y,\n'
        ' "date": A OR false,\n'
        '  "month": B OR false,\n'
        '  "weekday": C OR false\n'
        " }. Zoom in or crop as necessary to confirm location of the clock hands."
    )
    q_angle = (
        "Be precise. When JSON is requested, reply with ONLY that JSON (no preface, "
        "no code block). What time is it going to be if we were to move the hour hand "
        "by 60 degrees forward (clockwise)?\n"
        " Use 12 or 24 hour format based on the original image.\n"
        " If the original time was invalid, include that in your response.\n"
        " Please respond in the following JSON format:\n {\n"
        '  "valid": true OR false,\n'
        '  "hours": X,\n'
        '  "minutes": Y,\n'
        " }. Zoom in or crop as necessary to confirm location of the clock hands."
    )

    time_raw = call_er(img, q_time)
    angle_raw = call_er(img, q_angle)

    result = {
        "time_response": safe_json_loads(time_raw),
        "angle_response": safe_json_loads(angle_raw),
    }
    return build_response(
        "clock_reading",
        "clock.jpg",
        result,
        time.time() - t0,
        img,
    )


def _parse_code_execution_response(response) -> dict:
    """Parse a response that may contain code execution parts."""
    text_parts = []
    images_b64 = []

    if response.candidates:
        for candidate in response.candidates:
            if candidate.content and candidate.content.parts:
                for part in candidate.content.parts:
                    if hasattr(part, "text") and part.text:
                        text_parts.append(part.text)
                    if hasattr(part, "inline_data") and part.inline_data:
                        img_data = part.inline_data.data
                        if isinstance(img_data, bytes):
                            images_b64.append(base64.b64encode(img_data).decode())
                        elif isinstance(img_data, str):
                            images_b64.append(img_data)
                    if hasattr(part, "executable_code") and part.executable_code:
                        text_parts.append(
                            f"[Code]\n{part.executable_code.code}"
                        )
                    if hasattr(part, "code_execution_result") and part.code_execution_result:
                        text_parts.append(
                            f"[Result]\n{part.code_execution_result.output}"
                        )

    return {"text": "\n\n".join(text_parts), "generated_images": images_b64}


def handle_fluid_measurement() -> dict:
    t0 = time.time()
    img = get_image_resized("meter.jpeg")
    prompt = (
        "How full is the meter of liquid?\n"
        "To read it,\n"
        "1) Find the points for the top of the sight window, bottom of the sight "
        "window and the liquid level, formatted as [y, x] with values ranging from "
        "0-1000;\n"
        "2) Use math to determine the liquid level as a percentage;\n"
        '3) Output "Answer: ??" on a separate line, where ?? is a number without '
        "% or unit."
    )
    config = types.GenerateContentConfig(
        temperature=1.0,
        thinking_config=types.ThinkingConfig(thinking_budget=0),
        tools=[types.Tool(code_execution=types.ToolCodeExecution())],
    )

    response = get_client().models.generate_content(
        model=MODEL_ID,
        contents=[img, prompt],
        config=config,
    )
    parsed = _parse_code_execution_response(response)
    return build_response(
        "fluid_measurement",
        "meter.jpeg",
        parsed,
        time.time() - t0,
        img,
    )


def handle_circuit_board_reading() -> dict:
    t0 = time.time()
    img = get_image_resized("circuit_board.jpeg")
    prompt = "what is the number on the ESMT chip? zoom, crop, and rotate if needed."

    config = types.GenerateContentConfig(
        temperature=1.0,
        thinking_config=types.ThinkingConfig(thinking_budget=0),
        tools=[types.Tool(code_execution=types.ToolCodeExecution())],
    )

    response = get_client().models.generate_content(
        model=MODEL_ID,
        contents=[img, prompt],
        config=config,
    )
    parsed = _parse_code_execution_response(response)
    return build_response(
        "circuit_board_reading",
        "circuit_board.jpeg",
        parsed,
        time.time() - t0,
        img,
    )


def handle_image_annotation() -> dict:
    t0 = time.time()
    img = get_image_resized("sorting.jpeg")
    prompt = (
        "Look at this image and return it as an annotated version using arrows of "
        "different colors to represent which items should go in which bins for "
        "disposal. You must return the final image to the API caller."
    )

    config = types.GenerateContentConfig(
        temperature=1.0,
        thinking_config=types.ThinkingConfig(thinking_budget=0),
        tools=[types.Tool(code_execution=types.ToolCodeExecution())],
    )

    response = get_client().models.generate_content(
        model=MODEL_ID,
        contents=[img, prompt],
        config=config,
    )
    parsed = _parse_code_execution_response(response)
    return build_response(
        "image_annotation",
        "sorting.jpeg",
        parsed,
        time.time() - t0,
        img,
    )


def handle_agentic_object_detection() -> dict:
    t0 = time.time()
    img = get_image_resized("sorting.jpeg")
    prompt = (
        "Return JSON in the format {label: val, y: val, x: val, y2: val, x2: val} "
        "for the compostable objects in this scene. Please Zoom and crop the image "
        "for a clearer view. Return an annotated image of the final result with the "
        "bounding boxes drawn on it to the API caller as a part of your process."
    )

    config = types.GenerateContentConfig(
        temperature=1.0,
        thinking_config=types.ThinkingConfig(thinking_budget=0),
        tools=[types.Tool(code_execution=types.ToolCodeExecution())],
    )

    response = get_client().models.generate_content(
        model=MODEL_ID,
        contents=[img, prompt],
        config=config,
    )
    parsed = _parse_code_execution_response(response)
    return build_response(
        "agentic_object_detection",
        "sorting.jpeg",
        parsed,
        time.time() - t0,
        img,
    )


# ---------------------------------------------------------------------------
# Scenario dispatch table
# ---------------------------------------------------------------------------
HANDLERS: dict[str, callable] = {
    "pointing_undefined_objects": handle_pointing_undefined_objects,
    "pointing_defined_objects": handle_pointing_defined_objects,
    "pointing_abstract_description": handle_pointing_abstract_description,
    "pointing_all_instances": handle_pointing_all_instances,
    "pointing_object_parts": handle_pointing_object_parts,
    "counting_by_pointing": handle_counting_by_pointing,
    "pointing_gif": handle_pointing_gif,
    "bounding_boxes": handle_bounding_boxes,
    "trajectory_simple": handle_trajectory_simple,
    "trajectory_brushing": handle_trajectory_brushing,
    "trajectory_obstacle_avoidance": handle_trajectory_obstacle_avoidance,
    "spatial_remove_for_laptop": handle_spatial_remove_for_laptop,
    "spatial_packing_lunch": handle_spatial_packing_lunch,
    "spatial_empty_sockets": handle_spatial_empty_sockets,
    "spatial_weight_limit": handle_spatial_weight_limit,
    "spatial_bookshelf_fourth_row": handle_spatial_bookshelf_fourth_row,
    "spatial_bookshelf_find_item": handle_spatial_bookshelf_find_item,
    "spatial_counting_items": handle_spatial_counting_items,
    "success_detection": handle_success_detection,
    "task_locate_objects": handle_task_locate_objects,
    "task_pick_and_place": handle_task_pick_and_place,
    "clock_reading": handle_clock_reading,
    "fluid_measurement": handle_fluid_measurement,
    "circuit_board_reading": handle_circuit_board_reading,
    "image_annotation": handle_image_annotation,
    "agentic_object_detection": handle_agentic_object_detection,
}


# ---------------------------------------------------------------------------
# API endpoints
# ---------------------------------------------------------------------------

class AnalyzeRequest(BaseModel):
    scenario: str


@app.get("/api/scenarios")
def list_scenarios():
    """Return the list of all available scenarios with metadata."""
    return list(SCENARIOS.values())


@app.post("/api/analyze")
def analyze(request: AnalyzeRequest):
    """Run a scenario analysis against the Gemini Robotics-ER model."""
    scenario_id = request.scenario

    if scenario_id not in HANDLERS:
        raise HTTPException(
            status_code=400,
            detail=f"Unknown scenario: {scenario_id}. "
            f"Available: {list(HANDLERS.keys())}",
        )

    if not os.environ.get("GEMINI_API_KEY"):
        raise HTTPException(
            status_code=500,
            detail="GEMINI_API_KEY environment variable is not set.",
        )

    try:
        result = HANDLERS[scenario_id]()
        return result
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@app.get("/api/health")
def health():
    return {
        "status": "ok",
        "model": MODEL_ID,
        "api_key_set": bool(os.environ.get("GEMINI_API_KEY")),
        "data_dir_exists": DATA_DIR.exists(),
        "scenarios_count": len(SCENARIOS),
    }


# Mount data directory for static file access
app.mount("/data", StaticFiles(directory=str(DATA_DIR)), name="data")
