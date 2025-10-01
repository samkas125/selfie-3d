"""
Textured 3D face mesh generation with UV mapping
"""
import cv2
import numpy as np
import trimesh
from PIL import Image
from scipy.spatial import Delaunay
from face_mesh_utils import (
    get_face_mesh,
    load_and_preprocess_image,
    extract_face_landmarks,
    landmarks_to_3d_vertices,
    landmarks_to_2d_vertices,
    center_vertices,
    get_face_triangles
)


class TexturedFaceMeshGenerator:
    """Generate textured 3D face meshes from selfies."""

    def __init__(self):
        self.face_mesh = get_face_mesh()

    def generate_from_image(self, image_path, output_obj_path, output_texture_path):
        """
        Generate a textured 3D face mesh from an image.

        Args:
            image_path: Path to the input selfie
            output_obj_path: Path to save the OBJ file
            output_texture_path: Path to save the texture image
        """
        # Load image
        image_rgb, (height, width) = load_and_preprocess_image(image_path)

        # Extract face landmarks
        face_landmarks = extract_face_landmarks(image_rgb, self.face_mesh)

        # Get 3D vertices
        vertices_3d = landmarks_to_3d_vertices(face_landmarks, width, height)

        # Get 2D vertices for UV mapping
        vertices_2d = landmarks_to_2d_vertices(face_landmarks, width, height)

        # Center the 3D vertices
        vertices_3d = center_vertices(vertices_3d)

        # Create triangular faces using Delaunay triangulation
        tri = Delaunay(vertices_2d)
        faces = tri.simplices

        # Generate UV coordinates (normalized 2D coordinates)
        uv_coords = self.generate_uv_coordinates(vertices_2d, width, height)

        # Save the texture image (cropped to face region)
        texture_image = self.extract_face_texture(image_rgb, vertices_2d, width, height)
        cv2.imwrite(str(output_texture_path), cv2.cvtColor(texture_image, cv2.COLOR_RGB2BGR))

        # Create and save the textured mesh
        self.save_textured_obj(
            vertices_3d,
            faces,
            uv_coords,
            output_obj_path,
            output_texture_path
        )

        return vertices_3d, faces, uv_coords

    def generate_uv_coordinates(self, vertices_2d, width, height):
        """
        Generate UV coordinates from 2D vertex positions.
        UV coordinates are normalized to [0, 1] range.
        """
        # Normalize to [0, 1] range
        uv_coords = vertices_2d.copy()
        uv_coords[:, 0] = uv_coords[:, 0] / width
        uv_coords[:, 1] = 1.0 - (uv_coords[:, 1] / height)  # Flip Y for texture

        return uv_coords

    def extract_face_texture(self, image_rgb, vertices_2d, width, height):
        """
        Extract and optimize the face texture from the image.
        """
        # Find bounding box of face
        min_x = int(max(0, vertices_2d[:, 0].min() - 50))
        max_x = int(min(width, vertices_2d[:, 0].max() + 50))
        min_y = int(max(0, vertices_2d[:, 1].min() - 50))
        max_y = int(min(height, vertices_2d[:, 1].max() + 50))

        # Crop to face region with padding
        face_texture = image_rgb[min_y:max_y, min_x:max_x]

        # Resize to power of 2 for better compatibility
        target_size = (1024, 1024)
        face_texture = cv2.resize(face_texture, target_size, interpolation=cv2.INTER_LANCZOS4)

        return face_texture

    def save_textured_obj(self, vertices, faces, uv_coords, obj_path, texture_path):
        """
        Save a textured OBJ file with MTL material.
        """
        mtl_name = obj_path.replace('.obj', '.mtl')
        texture_name = texture_path.name if hasattr(texture_path, 'name') else str(texture_path).split('/')[-1].split('\\')[-1]

        # Write OBJ file
        with open(obj_path, 'w') as f:
            # Header
            f.write("# Textured Face Mesh\n")
            f.write(f"mtllib {mtl_name.split('/')[-1].split('\\')[-1]}\n\n")

            # Vertices
            f.write("# Vertices\n")
            for v in vertices:
                f.write(f"v {v[0]:.6f} {v[1]:.6f} {v[2]:.6f}\n")

            # Texture coordinates
            f.write("\n# Texture coordinates\n")
            for uv in uv_coords:
                f.write(f"vt {uv[0]:.6f} {uv[1]:.6f}\n")

            # Faces (with texture coordinates)
            f.write("\n# Faces\n")
            f.write("usemtl material_0\n")
            for face in faces:
                # OBJ is 1-indexed
                f.write(f"f {face[0]+1}/{face[0]+1} {face[1]+1}/{face[1]+1} {face[2]+1}/{face[2]+1}\n")

        # Write MTL file
        with open(mtl_name, 'w') as f:
            f.write("# Material file\n")
            f.write("newmtl material_0\n")
            f.write("Ka 1.0 1.0 1.0\n")  # Ambient
            f.write("Kd 1.0 1.0 1.0\n")  # Diffuse
            f.write("Ks 0.3 0.3 0.3\n")  # Specular
            f.write("Ns 10.0\n")  # Shininess
            f.write(f"map_Kd {texture_name}\n")  # Texture map

    def generate_full_head_model(self, image_path, output_obj_path, output_texture_path):
        """
        Generate a more complete 3D head model with enhanced depth.
        """
        # Load image
        image_rgb, (height, width) = load_and_preprocess_image(image_path)

        # Extract face landmarks
        face_landmarks = extract_face_landmarks(image_rgb, self.face_mesh)

        # Get 3D vertices
        vertices_3d = landmarks_to_3d_vertices(face_landmarks, width, height)

        # Get 2D vertices for UV mapping
        vertices_2d = landmarks_to_2d_vertices(face_landmarks, width, height)

        # Enhance depth by scaling Z coordinates
        vertices_3d[:, 2] *= 3.0  # Increase depth

        # Center the 3D vertices
        vertices_3d = center_vertices(vertices_3d)

        # Create back of head vertices
        back_vertices = vertices_3d.copy()
        back_vertices[:, 2] -= 80  # Push back

        # Combine front and back
        all_vertices = np.vstack([vertices_3d, back_vertices])

        # Create triangular faces
        tri = Delaunay(vertices_2d)
        front_faces = tri.simplices

        # Create back faces (reversed winding)
        num_front = len(vertices_3d)
        back_faces = front_faces.copy()
        back_faces = back_faces[:, [0, 2, 1]]  # Reverse winding
        back_faces += num_front  # Offset indices

        # Combine faces
        all_faces = np.vstack([front_faces, back_faces])

        # Generate UV coordinates (only for front vertices)
        uv_coords = self.generate_uv_coordinates(vertices_2d, width, height)
        # Back vertices use same UV (will be less visible)
        all_uv_coords = np.vstack([uv_coords, uv_coords])

        # Save the texture image
        texture_image = self.extract_face_texture(image_rgb, vertices_2d, width, height)
        cv2.imwrite(str(output_texture_path), cv2.cvtColor(texture_image, cv2.COLOR_RGB2BGR))

        # Save the textured mesh
        self.save_textured_obj(
            all_vertices,
            all_faces,
            all_uv_coords,
            output_obj_path,
            output_texture_path
        )

        return all_vertices, all_faces, all_uv_coords


def generate_textured_face(image_path, output_dir, model_name='face'):
    """
    Convenience function to generate a textured face mesh.

    Args:
        image_path: Path to input selfie
        output_dir: Directory to save outputs
        model_name: Base name for output files

    Returns:
        Paths to the generated OBJ and texture files
    """
    from pathlib import Path

    output_dir = Path(output_dir)
    output_dir.mkdir(exist_ok=True)

    obj_path = output_dir / f"{model_name}_textured.obj"
    texture_path = output_dir / f"{model_name}_texture.png"

    generator = TexturedFaceMeshGenerator()
    generator.generate_full_head_model(image_path, str(obj_path), str(texture_path))

    return str(obj_path), str(texture_path)
