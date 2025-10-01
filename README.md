# Selfie to 3D Face Generator

Convert your selfie into 3D models using open-source AI models - with two modes!

## Features

### Mode 1: 3D Bust Generator (app.py)
- 📸 Upload selfie photos
- 🤖 Automatic 3D face reconstruction using MediaPipe Face Mesh
- 🎨 Real-time 3D model preview in browser
- 📥 Export as STL (for 3D printing) or OBJ format
- 🖥️ Clean, modern web interface

### Mode 2: Textured 3D Face Generator (app_textured.py) ⭐ NEW
- 🎨 Full color texture mapping
- 📷 Photo-realistic 3D face models
- 🗺️ UV-mapped geometry with texture coordinates
- 📦 Export as OBJ + MTL + PNG texture
- ✨ Enhanced depth and detail

## Technologies Used

- **Backend**: Flask (Python web framework)
- **3D Reconstruction**: MediaPipe Face Mesh (Google's pre-trained model)
- **Mesh Processing**: trimesh
- **3D Visualization**: Three.js
- **Image Processing**: OpenCV, Pillow

## Installation

1. Install Python dependencies:
```bash
pip install -r requirements.txt
```

## Usage

### Option 1: Basic 3D Bust (No Texture)

1. Start the Flask server:
```bash
# Windows
run.bat

# Or manually
venv\Scripts\activate
python app.py
```

2. Open: http://localhost:5000

3. Upload selfie → Generate → Download STL/OBJ

### Option 2: Textured 3D Face (With Color & Texture) ⭐

1. Start the textured version:
```bash
# Windows
run_textured.bat

# Or manually
venv\Scripts\activate
python app_textured.py
```

2. Open: http://localhost:5001

3. Upload selfie → Generate → Download OBJ + Texture files

## Tips for Best Results

- Use a well-lit, frontal face photo
- Make sure your entire face is visible
- Avoid extreme angles or tilted heads
- Higher resolution images work better

## How It Works

### Basic 3D Bust Mode
1. **Face Detection**: MediaPipe detects 468 facial landmarks in 3D space
2. **Mesh Generation**: Landmarks are converted into a 3D mesh using Delaunay triangulation
3. **Bust Creation**: The face mesh is extended backwards to create a solid, printable bust
4. **Export**: The mesh is saved as STL (for 3D printing) and OBJ (for preview)

### Textured 3D Face Mode
1. **Face Detection**: MediaPipe detects 468 facial landmarks in 3D space
2. **3D Mesh Generation**: Creates 3D geometry with enhanced depth
3. **UV Mapping**: Generates normalized texture coordinates for each vertex
4. **Texture Extraction**: Extracts face region from photo and creates 1024x1024 texture
5. **Material Setup**: Creates MTL file with texture references
6. **Export**: Saves OBJ + MTL + PNG texture for photo-realistic rendering

## File Structure

```
selfie-3d/
├── app.py                      # Basic 3D bust generator
├── app_textured.py             # Textured 3D face generator ⭐
├── face_mesh_utils.py          # Shared utilities module
├── textured_mesh_generator.py  # Texture mapping & UV generation
├── requirements.txt            # Python dependencies
├── templates/
│   ├── index.html             # Basic bust interface
│   └── index_textured.html    # Textured face interface
├── run.bat / run_textured.bat # Launch scripts
├── uploads/                   # Uploaded selfies (auto-created)
└── outputs/                   # Generated 3D models (auto-created)
```

## Limitations

- Single face detection only
- Best results with frontal face photos
- Generated models may need minor cleanup in 3D modeling software for optimal printing

## License

Open source - feel free to modify and improve!
