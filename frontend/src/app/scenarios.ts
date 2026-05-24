export interface Scenario {
  id: string;
  name: string;
  category: string;
  description: string;
  image: string;
}

export const SCENARIOS: Scenario[] = [
  {
    id: "pointing_undefined_objects",
    name: "Pointing to Undefined Objects",
    category: "2D Pointing",
    description: "Point to up to 10 items in the image with identifying labels",
    image: "aloha-arms-table.png",
  },
  {
    id: "pointing_defined_objects",
    name: "Pointing to Defined Objects",
    category: "2D Pointing",
    description:
      "Get all points matching specific objects: bread, starfruit, banana",
    image: "aloha-arms-table.png",
  },
  {
    id: "pointing_abstract_description",
    name: "Pointing with Abstract Description",
    category: "2D Pointing",
    description: "Get all points for fruit using abstract category description",
    image: "aloha-arms-table.png",
  },
  {
    id: "pointing_all_instances",
    name: "Pointing to All Instances",
    category: "2D Pointing",
    description: "Detect all instances of game board slots and X game pieces",
    image: "gameboard.png",
  },
  {
    id: "pointing_object_parts",
    name: "Pointing to Object Parts",
    category: "2D Pointing",
    description:
      "Point to specific parts of objects (handles, stems, rims, etc.)",
    image: "aloha-arms-table.png",
  },
  {
    id: "counting_by_pointing",
    name: "Counting by Pointing",
    category: "2D Pointing",
    description: "Count washers in a box by pointing to each one",
    image: "washer.png",
  },
  {
    id: "pointing_gif",
    name: "Pointing in GIF Frames",
    category: "2D Pointing",
    description:
      "Track objects across GIF frames (pen, laptop) in a robot scene",
    image: "aloha-pen.gif",
  },
  {
    id: "bounding_boxes",
    name: "Object Detection with Bounding Boxes",
    category: "Object Detection",
    description:
      "Return bounding boxes with labels for up to 25 objects on the table",
    image: "aloha-arms-table.png",
  },
  {
    id: "trajectory_simple",
    name: "Simple Trajectory",
    category: "Trajectories",
    description: "Generate a trajectory to move the red pen to the organizer",
    image: "aloha_desk.png",
  },
  {
    id: "trajectory_brushing",
    name: "Brushing Trajectory",
    category: "Trajectories",
    description:
      "Generate a cleaning trajectory for brushing particles off a plate",
    image: "particles.jpg",
  },
  {
    id: "trajectory_obstacle_avoidance",
    name: "Obstacle Avoidance Trajectory",
    category: "Trajectories",
    description:
      "Find a collision-free path on the floor to the green ottoman",
    image: "livingroom.jpeg",
  },
  {
    id: "spatial_remove_for_laptop",
    name: "Remove Object for Laptop",
    category: "Spatial Reasoning",
    description: "Identify which object to remove to make room for a laptop",
    image: "clear_space.png",
  },
  {
    id: "spatial_packing_lunch",
    name: "Packing Lunch",
    category: "Spatial Reasoning",
    description:
      "Explain how to pack the lunch box and bag, pointing to each object",
    image: "lunch.png",
  },
  {
    id: "spatial_empty_sockets",
    name: "Find Empty Sockets",
    category: "Spatial Reasoning",
    description: "Point to unobstructed empty sockets",
    image: "sockets.jpeg",
  },
  {
    id: "spatial_weight_limit",
    name: "Weight Limit Detection",
    category: "Spatial Reasoning",
    description: "Identify objects a robot with 3LB payload can pick up",
    image: "weights.jpeg",
  },
  {
    id: "spatial_bookshelf_fourth_row",
    name: "Bookshelf Fourth Row",
    category: "Spatial Reasoning",
    description:
      "Highlight all cubbies in the fourth row of shelves with bounding boxes",
    image: "bookshelf.jpeg",
  },
  {
    id: "spatial_bookshelf_find_item",
    name: "Bookshelf Find Item",
    category: "Spatial Reasoning",
    description: 'Find the cubby that helps with "I need to blow my nose"',
    image: "bookshelf.jpeg",
  },
  {
    id: "spatial_counting_items",
    name: "Counting Items in Cart",
    category: "Spatial Reasoning",
    description:
      "Count how many items are inside the cart basket with reasoning",
    image: "cart.png",
  },
  {
    id: "success_detection",
    name: "Multi-view Success Detection",
    category: "Multi-view Success Detection",
    description:
      "Determine if a robot successfully placed mango into brown container",
    image: "initial_state_1.png",
  },
  {
    id: "task_locate_objects",
    name: "Locate Objects",
    category: "Task Orchestration",
    description: "Locate and point to the blue block and the orange bowl",
    image: "soarm-block.png",
  },
  {
    id: "task_pick_and_place",
    name: "Pick and Place",
    category: "Task Orchestration",
    description: "Locate objects then generate pick-and-place function calls",
    image: "soarm-block.png",
  },
  {
    id: "clock_reading",
    name: "Clock Reading",
    category: "New Capabilities",
    description: "Read the time from a clock and calculate angle-shifted time",
    image: "clock.jpg",
  },
  {
    id: "fluid_measurement",
    name: "Fluid Measurement",
    category: "New Capabilities",
    description:
      "Determine how full a meter of liquid is using code execution",
    image: "meter.jpeg",
  },
  {
    id: "circuit_board_reading",
    name: "Circuit Board Reading",
    category: "New Capabilities",
    description: "Read the number on the ESMT chip using code execution",
    image: "circuit_board.jpeg",
  },
  {
    id: "image_annotation",
    name: "Image Annotation",
    category: "New Capabilities",
    description:
      "Annotate an image with arrows showing which items go in which bins",
    image: "sorting.jpeg",
  },
  {
    id: "agentic_object_detection",
    name: "Agentic Object Detection",
    category: "New Capabilities",
    description:
      "Detect compostable objects with zoom/crop and annotated bounding boxes",
    image: "sorting.jpeg",
  },
];

export const CATEGORIES = [
  "2D Pointing",
  "Object Detection",
  "Trajectories",
  "Spatial Reasoning",
  "Multi-view Success Detection",
  "Task Orchestration",
  "New Capabilities",
];
