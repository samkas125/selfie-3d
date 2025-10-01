"""
Shared utilities for face mesh processing
"""
import cv2
import numpy as np
import mediapipe as mp
from pathlib import Path

# Initialize MediaPipe Face Mesh
mp_face_mesh = mp.solutions.face_mesh

def get_face_mesh(static_mode=True, max_faces=1, refine_landmarks=True):
    """Get MediaPipe Face Mesh instance."""
    return mp_face_mesh.FaceMesh(
        static_image_mode=static_mode,
        max_num_faces=max_faces,
        refine_landmarks=refine_landmarks,
        min_detection_confidence=0.5
    )

def load_and_preprocess_image(image_path):
    """Load and preprocess an image for face detection."""
    image = cv2.imread(str(image_path))
    if image is None:
        raise ValueError(f"Could not read image at {image_path}")

    # Convert BGR to RGB
    image_rgb = cv2.cvtColor(image, cv2.COLOR_BGR2RGB)
    return image_rgb, image.shape[:2]

def extract_face_landmarks(image_rgb, face_mesh):
    """Extract face landmarks from an image."""
    results = face_mesh.process(image_rgb)

    if not results.multi_face_landmarks:
        raise ValueError("No face detected in the image")

    return results.multi_face_landmarks[0]

def landmarks_to_3d_vertices(face_landmarks, image_width, image_height):
    """Convert MediaPipe landmarks to 3D vertices."""
    vertices = []
    for landmark in face_landmarks.landmark:
        x = landmark.x * image_width
        y = landmark.y * image_height
        z = landmark.z * image_width  # Scale z to match image dimensions
        vertices.append([x, y, z])

    return np.array(vertices)

def landmarks_to_2d_vertices(face_landmarks, image_width, image_height):
    """Convert MediaPipe landmarks to 2D vertices (for UV mapping)."""
    vertices_2d = []
    for landmark in face_landmarks.landmark:
        x = landmark.x * image_width
        y = landmark.y * image_height
        vertices_2d.append([x, y])

    return np.array(vertices_2d)

def center_vertices(vertices):
    """Center vertices around origin."""
    return vertices - vertices.mean(axis=0)

def ensure_directory(directory):
    """Ensure a directory exists."""
    Path(directory).mkdir(exist_ok=True)

# MediaPipe Face Mesh topology connections
# These define which landmarks connect to form triangles
FACE_MESH_TRIANGLES = [
    # Face oval
    (10, 338, 297), (10, 297, 332), (332, 297, 284), (332, 284, 251),
    (251, 284, 389), (251, 389, 356), (356, 389, 454), (356, 454, 323),
    (323, 454, 361), (323, 361, 288), (288, 361, 397), (288, 397, 365),
    (365, 397, 379), (365, 379, 378), (378, 379, 400), (378, 400, 377),
    (377, 400, 152), (377, 152, 148), (148, 152, 176), (148, 176, 149),
    (149, 176, 150), (149, 150, 136), (136, 150, 172), (136, 172, 58),
    (58, 172, 132), (58, 132, 93), (93, 132, 234), (93, 234, 127),
    (127, 234, 162), (127, 162, 21), (21, 162, 54), (21, 54, 103),
    (103, 54, 67), (103, 67, 109), (109, 67, 10), (109, 10, 338),

    # Nose
    (4, 5, 195), (4, 195, 197), (197, 195, 248), (197, 248, 281),
    (281, 248, 456), (281, 456, 360), (360, 456, 420), (360, 420, 279),
    (279, 420, 358), (279, 358, 294), (294, 358, 439), (294, 439, 278),
    (278, 439, 457), (278, 457, 275), (275, 457, 274), (275, 274, 19),
    (19, 274, 1), (19, 1, 4), (4, 1, 5),

    # Left eye
    (33, 246, 161), (161, 246, 160), (160, 246, 159), (159, 246, 158),
    (158, 246, 157), (157, 246, 173), (173, 246, 133), (133, 246, 155),
    (155, 246, 154), (154, 246, 153), (153, 246, 145), (145, 246, 144),
    (144, 246, 163), (163, 246, 7), (7, 33, 163),

    # Right eye
    (263, 466, 388), (388, 466, 387), (387, 466, 386), (386, 466, 385),
    (385, 466, 384), (384, 466, 398), (398, 466, 362), (362, 466, 382),
    (382, 466, 381), (381, 466, 380), (380, 466, 374), (374, 466, 373),
    (373, 466, 390), (390, 466, 249), (249, 263, 390),

    # Lips
    (61, 146, 91), (91, 146, 181), (181, 146, 84), (84, 146, 17),
    (17, 146, 314), (314, 146, 405), (405, 146, 321), (321, 146, 375),
    (375, 78, 191), (191, 78, 80), (80, 78, 81), (81, 78, 82),
    (82, 78, 13), (13, 78, 312), (312, 78, 311), (311, 78, 310),
    (310, 78, 415), (415, 78, 308), (308, 61, 78), (78, 61, 191),
]

def get_face_triangles():
    """Get predefined face mesh triangles."""
    return FACE_MESH_TRIANGLES
