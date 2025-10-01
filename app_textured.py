from flask import Flask, render_template, request, jsonify, send_file
import os
from pathlib import Path
from textured_mesh_generator import generate_textured_face

app = Flask(__name__)
app.config['MAX_CONTENT_LENGTH'] = 16 * 1024 * 1024  # 16MB max file size
app.config['UPLOAD_FOLDER'] = 'uploads_textured'
app.config['OUTPUT_FOLDER'] = 'outputs_textured'

# Create necessary directories
Path(app.config['UPLOAD_FOLDER']).mkdir(exist_ok=True)
Path(app.config['OUTPUT_FOLDER']).mkdir(exist_ok=True)

@app.route('/')
def index():
    """Render the main page."""
    return render_template('index_textured.html')

@app.route('/upload', methods=['POST'])
def upload_selfie():
    """Handle selfie upload and process to textured 3D."""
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
        # Process the selfie to textured 3D
        obj_path, texture_path = generate_textured_face(
            filepath,
            app.config['OUTPUT_FOLDER'],
            'face_model'
        )

        return jsonify({
            'success': True,
            'message': 'Textured 3D model generated successfully',
            'obj_url': '/download/obj',
            'mtl_url': '/download/mtl',
            'texture_url': '/download/texture',
            'preview_url': '/preview/obj'
        })

    except Exception as e:
        return jsonify({'error': str(e)}), 500

@app.route('/download/<format>')
def download_model(format):
    """Download the generated 3D model files."""
    if format == 'obj':
        filename = 'face_model_textured.obj'
    elif format == 'mtl':
        filename = 'face_model_textured.mtl'
    elif format == 'texture':
        filename = 'face_model_texture.png'
    else:
        return jsonify({'error': 'Invalid format'}), 400

    filepath = os.path.join(app.config['OUTPUT_FOLDER'], filename)
    if not os.path.exists(filepath):
        return jsonify({'error': f'File not found: {filename}'}), 404

    return send_file(filepath, as_attachment=True, download_name=filename)

@app.route('/preview/<format>')
def preview(format):
    """Get the model file for preview."""
    if format == 'obj':
        filename = 'face_model_textured.obj'
        mimetype = 'model/obj'
    elif format == 'texture':
        filename = 'face_model_texture.png'
        mimetype = 'image/png'
    else:
        return jsonify({'error': 'Invalid format'}), 400

    filepath = os.path.join(app.config['OUTPUT_FOLDER'], filename)
    if not os.path.exists(filepath):
        return jsonify({'error': f'File not found: {filename}'}), 404

    return send_file(filepath, mimetype=mimetype)

if __name__ == '__main__':
    app.run(debug=True, host='0.0.0.0', port=5001)
