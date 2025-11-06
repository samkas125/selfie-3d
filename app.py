from flask import Flask, render_template, request, jsonify, send_file
import mediapipe as mp
import cv2
import numpy as np
import trimesh
from PIL import Image
import io
import os
from pathlib import Path
from face_mesh_utils import apply_post_processing, enhance_depth

app = Flask(__name__)
app.config['MAX_CONTENT_LENGTH'] = 16 * 1024 * 1024  # 16MB max file size
app.config['UPLOAD_FOLDER'] = 'uploads'
app.config['OUTPUT_FOLDER'] = 'outputs'

# Create necessary directories
Path(app.config['UPLOAD_FOLDER']).mkdir(exist_ok=True)
Path(app.config['OUTPUT_FOLDER']).mkdir(exist_ok=True)

# Initialize MediaPipe Face Mesh
mp_face_mesh = mp.solutions.face_mesh
face_mesh = mp_face_mesh.FaceMesh(
    static_image_mode=True,
    max_num_faces=1,
    refine_landmarks=True,
    min_detection_confidence=0.5
)

def process_selfie_to_3d(image_path):
    """Process a selfie image and generate a 3D mesh."""
    # Read the image
    image = cv2.imread(image_path)
    if image is None:
        raise ValueError("Could not read image")

    # Convert BGR to RGB
    image_rgb = cv2.cvtColor(image, cv2.COLOR_BGR2RGB)
    height, width = image_rgb.shape[:2]

    # Process the image with MediaPipe Face Mesh
    results = face_mesh.process(image_rgb)

    if not results.multi_face_landmarks:
        raise ValueError("No face detected in the image")

    face_landmarks = results.multi_face_landmarks[0]

    # Extract 3D coordinates
    vertices = []
    for landmark in face_landmarks.landmark:
        # Convert normalized coordinates to pixel coordinates
        x = landmark.x * width
        y = landmark.y * height
        z = landmark.z * width  # Scale z to match image dimensions
        vertices.append([x, y, z])

    vertices = np.array(vertices)

    # Apply enhanced depth with feature preservation
    vertices = enhance_depth(vertices, depth_scale=2.5, preserve_landmarks=True)

    # Center the mesh
    vertices -= vertices.mean(axis=0)

    # MediaPipe Face Mesh topology - create triangular faces
    # Using a subset of connections for the face mesh
    faces = []

    # MediaPipe provides 468 landmarks, we'll use Delaunay triangulation
    # to create a mesh from the 2D projection
    from scipy.spatial import Delaunay

    # Use X, Y coordinates for triangulation
    points_2d = vertices[:, :2]
    tri = Delaunay(points_2d)
    faces = tri.simplices

    # Create trimesh object
    mesh = trimesh.Trimesh(vertices=vertices, faces=faces)

    # Apply post-processing for better quality
    print("Applying post-processing to improve mesh quality...")
    mesh = apply_post_processing(
        mesh,
        smooth_iterations=2,
        subdivide_iterations=0,  # Can be increased to 1 for higher quality
        lambda_factor=0.3,
        fix_mesh=True
    )

    # Make the mesh solid by adding a back face
    mesh = make_solid_bust(mesh)

    return mesh

def make_solid_bust(mesh):
    """Convert the face mesh into a solid bust suitable for 3D printing."""
    # Get the convex hull to ensure a closed mesh
    try:
        # Extrude the mesh backwards to create volume
        vertices = mesh.vertices.copy()
        faces = mesh.faces.copy()

        # Create a back layer by pushing vertices backward
        back_vertices = vertices.copy()
        back_vertices[:, 2] -= 30  # Push back by 30 units

        # Combine front and back vertices
        all_vertices = np.vstack([vertices, back_vertices])

        # Create faces connecting front and back
        n = len(vertices)
        new_faces = []

        # Add original front faces
        for face in faces:
            new_faces.append(face)

        # Add back faces (flipped)
        for face in faces:
            new_faces.append([face[0] + n, face[2] + n, face[1] + n])

        # Create a new mesh
        solid_mesh = trimesh.Trimesh(vertices=all_vertices, faces=new_faces)

        # Try to make it watertight
        if not solid_mesh.is_watertight:
            solid_mesh.fill_holes()

        return solid_mesh
    except:
        return mesh

@app.route('/')
def index():
    """Render the main page."""
    return render_template('index.html')

@app.route('/upload', methods=['POST'])
def upload_selfie():
    """Handle selfie upload and process to 3D."""
    if 'selfie' not in request.files:
        return jsonify({'error': 'No file uploaded'}), 400

    file = request.files['selfie']
    if file.filename == '':
        return jsonify({'error': 'No file selected'}), 400

    # Save the uploaded file
    filename = 'selfie.jpg'
    filepath = os.path.join(app.config['UPLOAD_FOLDER'], filename)
    file.save(filepath)

    try:
        # Process the selfie to 3D
        mesh = process_selfie_to_3d(filepath)

        # Save as STL (3D printable format)
        output_filename = 'bust_model.stl'
        output_path = os.path.join(app.config['OUTPUT_FOLDER'], output_filename)
        mesh.export(output_path)

        # Also save as OBJ for web preview
        obj_filename = 'bust_model.obj'
        obj_path = os.path.join(app.config['OUTPUT_FOLDER'], obj_filename)
        mesh.export(obj_path)

        return jsonify({
            'success': True,
            'message': '3D model generated successfully',
            'stl_url': f'/download/stl',
            'obj_url': f'/download/obj',
            'preview_url': f'/preview'
        })

    except Exception as e:
        return jsonify({'error': str(e)}), 500

@app.route('/download/<format>')
def download_model(format):
    """Download the generated 3D model."""
    if format == 'stl':
        filename = 'bust_model.stl'
    elif format == 'obj':
        filename = 'bust_model.obj'
    else:
        return jsonify({'error': 'Invalid format'}), 400

    filepath = os.path.join(app.config['OUTPUT_FOLDER'], filename)
    if not os.path.exists(filepath):
        return jsonify({'error': 'File not found'}), 404

    return send_file(filepath, as_attachment=True, download_name=filename)

@app.route('/preview')
def preview():
    """Get the OBJ file for preview."""
    filepath = os.path.join(app.config['OUTPUT_FOLDER'], 'bust_model.obj')
    if not os.path.exists(filepath):
        return jsonify({'error': 'File not found'}), 404

    return send_file(filepath, mimetype='model/obj')

if __name__ == '__main__':
    app.run(debug=True, host='0.0.0.0', port=5000)
