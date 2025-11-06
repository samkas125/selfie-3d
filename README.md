# Selfie to 3D Face Generator

Convert your selfie into **high-quality** 3D models using open-source AI models - with two modes!

## ✨ New in Version 2.0: Enhanced Quality

This version includes major quality improvements:
- 🎨 **2048x2048 high-resolution textures** (4x detail improvement)
- 🔄 **Laplacian mesh smoothing** for natural surfaces
- 🌟 **PBR materials** for realistic rendering
- ✨ **Texture enhancement** (sharpening, color correction, noise reduction)
- 📐 **Enhanced depth processing** with feature preservation
- 🔧 **Automatic mesh validation** and cleanup
- 🎯 **Smooth normals** for better lighting

See [IMPROVEMENTS.md](IMPROVEMENTS.md) for detailed technical documentation.

## Features

### Mode 1: 3D Bust Generator (app.py)
- Upload selfie photos
- Automatic 3D face reconstruction using MediaPipe Face Mesh
- **NEW: Post-processing with mesh smoothing and validation**
- **NEW: Enhanced depth with feature preservation**
- Real-time 3D model preview in browser
- Export as STL (for 3D printing) or OBJ format
- Clean, modern web interface

### Mode 2: Textured 3D Face Generator (app_textured.py)
- Full color texture mapping
- Photo-realistic 3D face models
- **NEW: 2048x2048 high-resolution textures**
- **NEW: 4-stage texture enhancement pipeline**
- **NEW: PBR materials with realistic properties**
- UV-mapped geometry with texture coordinates
- Export as OBJ + MTL + PNG texture
- Enhanced depth and detail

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

### Textured 3D Face Mode (Enhanced v2.0)
1. **Face Detection**: MediaPipe detects 468 facial landmarks in 3D space
2. **3D Mesh Generation**: Creates 3D geometry with enhanced non-linear depth
3. **Post-Processing**: Applies Laplacian smoothing, mesh validation, and normal computation
4. **UV Mapping**: Generates normalized texture coordinates for each vertex
5. **Texture Extraction & Enhancement**:
   - Extracts face region with 80px padding
   - Resizes to 2048x2048 with LANCZOS4 interpolation
   - Applies unsharp masking for detail
   - Enhances color and contrast
   - Reduces noise with bilateral filtering
6. **Material Setup**: Creates PBR-ready MTL file with realistic skin properties
7. **Export**: Saves OBJ + MTL + PNG texture with vertex normals for photo-realistic rendering

## File Structure

```
selfie-3d/
├── app.py                      # Basic 3D bust generator (with post-processing)
├── app_textured.py             # Textured 3D face generator (enhanced)
├── face_mesh_utils.py          # Shared utilities + post-processing functions
├── textured_mesh_generator.py  # Texture mapping, UV generation, enhancement
├── requirements.txt            # Python dependencies
├── README.md                   # This file
├── IMPROVEMENTS.md             # Detailed quality improvements documentation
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
