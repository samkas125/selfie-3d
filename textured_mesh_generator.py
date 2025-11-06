"""
Textured 3D face mesh generation with UV mapping
"""
import cv2
import numpy as np
import trimesh
from PIL import Image, ImageEnhance, ImageFilter
from scipy.spatial import Delaunay
from face_mesh_utils import (
    get_face_mesh,
    load_and_preprocess_image,
    extract_face_landmarks,
    landmarks_to_3d_vertices,
    landmarks_to_2d_vertices,
    center_vertices,
    get_face_triangles,
    apply_post_processing,
    enhance_depth
)


class TexturedFaceMeshGenerator:
    """Generate textured 3D face meshes from selfies."""

    def __init__(self):
        self.face_mesh = get_face_mesh()

    def generate_from_image(self, image_path, output_obj_path, output_texture_path,
                           apply_smoothing=True, enhance_quality=True):
        """
        Generate a high-quality textured 3D face mesh from an image.

        Args:
            image_path: Path to the input selfie
            output_obj_path: Path to save the OBJ file
            output_texture_path: Path to save the texture image
            apply_smoothing: Whether to apply mesh smoothing
            enhance_quality: Whether to apply texture enhancement

        Returns:
            Tuple of (vertices, faces, uv_coords)
        """
        # Load image
        image_rgb, (height, width) = load_and_preprocess_image(image_path)

        # Extract face landmarks
        face_landmarks = extract_face_landmarks(image_rgb, self.face_mesh)

        # Get 3D vertices
        vertices_3d = landmarks_to_3d_vertices(face_landmarks, width, height)

        # Get 2D vertices for UV mapping
        vertices_2d = landmarks_to_2d_vertices(face_landmarks, width, height)

        # Apply enhanced depth
        vertices_3d = enhance_depth(vertices_3d, depth_scale=2.5, preserve_landmarks=True)

        # Center the 3D vertices
        vertices_3d = center_vertices(vertices_3d)

        # Create triangular faces using Delaunay triangulation
        tri = Delaunay(vertices_2d)
        faces = tri.simplices

        # Generate UV coordinates (normalized 2D coordinates)
        uv_coords = self.generate_uv_coordinates(vertices_2d, width, height)

        # Create mesh for post-processing
        mesh = trimesh.Trimesh(vertices=vertices_3d, faces=faces)

        # Apply post-processing if requested
        if apply_smoothing:
            print("Applying post-processing...")
            mesh = apply_post_processing(
                mesh,
                smooth_iterations=2,
                subdivide_iterations=0,
                lambda_factor=0.3,
                fix_mesh=True
            )
            vertices_3d = mesh.vertices
            faces = mesh.faces

        # Extract and enhance texture
        texture_image = self.extract_face_texture(
            image_rgb, vertices_2d, width, height,
            enhance=enhance_quality,
            target_size=(2048, 2048)
        )
        cv2.imwrite(str(output_texture_path), cv2.cvtColor(texture_image, cv2.COLOR_RGB2BGR))

        # Extract normals
        normals = mesh.vertex_normals if hasattr(mesh, 'vertex_normals') else None

        # Create and save the textured mesh with enhanced materials
        self.save_textured_obj(
            vertices_3d,
            faces,
            uv_coords,
            output_obj_path,
            output_texture_path,
            normals=normals,
            use_pbr=True
        )

        print(f"Generated high-quality mesh: {len(vertices_3d)} vertices, {len(faces)} faces")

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

    def extract_face_texture(self, image_rgb, vertices_2d, width, height,
                            enhance=True, target_size=(2048, 2048)):
        """
        Extract and optimize the face texture from the image with enhancements.

        Args:
            image_rgb: Source image in RGB
            vertices_2d: 2D face vertices
            width: Image width
            height: Image height
            enhance: Whether to apply texture enhancement
            target_size: Target texture resolution (default 2048x2048)
        """
        # Find bounding box of face with more padding for better context
        padding = 80
        min_x = int(max(0, vertices_2d[:, 0].min() - padding))
        max_x = int(min(width, vertices_2d[:, 0].max() + padding))
        min_y = int(max(0, vertices_2d[:, 1].min() - padding))
        max_y = int(min(height, vertices_2d[:, 1].max() + padding))

        # Crop to face region with padding
        face_texture = image_rgb[min_y:max_y, min_x:max_x]

        # Resize to higher resolution for better quality
        face_texture = cv2.resize(face_texture, target_size, interpolation=cv2.INTER_LANCZOS4)

        if enhance:
            face_texture = self.enhance_texture(face_texture)

        return face_texture

    def enhance_texture(self, texture_rgb):
        """
        Enhance texture quality with various image processing techniques.

        Args:
            texture_rgb: Input texture in RGB format (numpy array)

        Returns:
            Enhanced texture in RGB format
        """
        # Convert to PIL Image for enhancement
        texture_pil = Image.fromarray(texture_rgb)

        # Apply subtle sharpening for better detail
        texture_pil = texture_pil.filter(ImageFilter.UnsharpMask(radius=1.5, percent=120, threshold=3))

        # Enhance color slightly
        color_enhancer = ImageEnhance.Color(texture_pil)
        texture_pil = color_enhancer.enhance(1.1)  # 10% more saturation

        # Enhance contrast slightly
        contrast_enhancer = ImageEnhance.Contrast(texture_pil)
        texture_pil = contrast_enhancer.enhance(1.05)  # 5% more contrast

        # Reduce noise with bilateral filter
        texture_enhanced = np.array(texture_pil)
        texture_enhanced = cv2.bilateralFilter(texture_enhanced, d=5, sigmaColor=50, sigmaSpace=50)

        return texture_enhanced

    def save_textured_obj(self, vertices, faces, uv_coords, obj_path, texture_path,
                         normals=None, use_pbr=True):
        """
        Save a textured OBJ file with enhanced MTL material.

        Args:
            vertices: Vertex positions
            faces: Face indices
            uv_coords: UV texture coordinates
            obj_path: Output OBJ file path
            texture_path: Texture image path
            normals: Optional vertex normals
            use_pbr: Whether to use PBR material properties
        """
        mtl_name = obj_path.replace('.obj', '.mtl')
        texture_name = texture_path.name if hasattr(texture_path, 'name') else str(texture_path).split('/')[-1].split('\\')[-1]

        # Write OBJ file
        with open(obj_path, 'w') as f:
            # Header
            f.write("# High-Quality Textured Face Mesh\n")
            f.write("# Generated with enhanced post-processing\n")
            mtl_filename = mtl_name.split('/')[-1].split('\\')[-1]
            f.write(f"mtllib {mtl_filename}\n\n")

            # Vertices
            f.write("# Vertices\n")
            for v in vertices:
                f.write(f"v {v[0]:.6f} {v[1]:.6f} {v[2]:.6f}\n")

            # Normals (if provided)
            if normals is not None:
                f.write("\n# Vertex normals\n")
                for n in normals:
                    f.write(f"vn {n[0]:.6f} {n[1]:.6f} {n[2]:.6f}\n")

            # Texture coordinates
            f.write("\n# Texture coordinates\n")
            for uv in uv_coords:
                f.write(f"vt {uv[0]:.6f} {uv[1]:.6f}\n")

            # Faces (with texture coordinates and normals)
            f.write("\n# Faces\n")
            f.write("usemtl face_material\n")
            for face in faces:
                # OBJ is 1-indexed
                if normals is not None:
                    f.write(f"f {face[0]+1}/{face[0]+1}/{face[0]+1} "
                           f"{face[1]+1}/{face[1]+1}/{face[1]+1} "
                           f"{face[2]+1}/{face[2]+1}/{face[2]+1}\n")
                else:
                    f.write(f"f {face[0]+1}/{face[0]+1} {face[1]+1}/{face[1]+1} {face[2]+1}/{face[2]+1}\n")

        # Write enhanced MTL file
        with open(mtl_name, 'w') as f:
            f.write("# Enhanced PBR Material for Face Mesh\n\n")
            f.write("newmtl face_material\n")

            if use_pbr:
                # PBR material properties for realistic rendering
                f.write("# Physically-Based Rendering Properties\n")
                f.write("Ka 0.2 0.2 0.2\n")     # Ambient - subtle
                f.write("Kd 1.0 1.0 1.0\n")     # Diffuse - white (texture provides color)
                f.write("Ks 0.15 0.15 0.15\n")  # Specular - subtle skin shine
                f.write("Ke 0.0 0.0 0.0\n")     # Emission - none
                f.write("Ns 25.0\n")             # Shininess - moderate for skin
                f.write("Ni 1.45\n")             # Index of refraction - skin-like
                f.write("d 1.0\n")               # Dissolve - fully opaque
                f.write("illum 2\n")             # Illumination model - highlight on
                f.write("\n# Texture maps\n")
                f.write(f"map_Kd {texture_name}\n")  # Diffuse/albedo texture
            else:
                # Standard material
                f.write("Ka 1.0 1.0 1.0\n")   # Ambient
                f.write("Kd 1.0 1.0 1.0\n")   # Diffuse
                f.write("Ks 0.3 0.3 0.3\n")   # Specular
                f.write("Ns 10.0\n")           # Shininess
                f.write(f"map_Kd {texture_name}\n")

    def generate_full_head_model(self, image_path, output_obj_path, output_texture_path,
                                apply_smoothing=True, smooth_iterations=2,
                                subdivide_iterations=0, enhance_quality=True):
        """
        Generate a high-quality 3D head model with enhanced depth and post-processing.

        Args:
            image_path: Path to input selfie
            output_obj_path: Path to save OBJ file
            output_texture_path: Path to save texture
            apply_smoothing: Whether to apply Laplacian smoothing
            smooth_iterations: Number of smoothing iterations (2-5 recommended)
            subdivide_iterations: Number of subdivision iterations (0-1 recommended)
            enhance_quality: Whether to apply texture enhancement

        Returns:
            Tuple of (vertices, faces, uv_coords)
        """
        # Load image
        image_rgb, (height, width) = load_and_preprocess_image(image_path)

        # Extract face landmarks
        face_landmarks = extract_face_landmarks(image_rgb, self.face_mesh)

        # Get 3D vertices
        vertices_3d = landmarks_to_3d_vertices(face_landmarks, width, height)

        # Get 2D vertices for UV mapping
        vertices_2d = landmarks_to_2d_vertices(face_landmarks, width, height)

        # Apply enhanced depth with feature preservation
        vertices_3d = enhance_depth(vertices_3d, depth_scale=3.5, preserve_landmarks=True)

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

        # Create initial mesh for post-processing
        mesh = trimesh.Trimesh(vertices=all_vertices, faces=all_faces)

        # Apply post-processing if requested
        if apply_smoothing or subdivide_iterations > 0:
            print(f"Applying post-processing (smoothing={apply_smoothing}, subdivisions={subdivide_iterations})...")
            mesh = apply_post_processing(
                mesh,
                smooth_iterations=smooth_iterations if apply_smoothing else 0,
                subdivide_iterations=subdivide_iterations,
                lambda_factor=0.3,  # Moderate smoothing
                fix_mesh=True
            )

            # Update vertices and faces after post-processing
            all_vertices = mesh.vertices
            all_faces = mesh.faces

            # If mesh was subdivided, we need to recompute UV coordinates
            if subdivide_iterations > 0:
                # Extend UV coordinates for new vertices (interpolated)
                # Note: This is a simplified approach; proper UV interpolation
                # would require more sophisticated mapping
                num_new_vertices = len(all_vertices)
                if num_new_vertices > len(all_uv_coords):
                    # Pad with averaged UV coordinates
                    extra_uvs = np.tile(all_uv_coords.mean(axis=0), (num_new_vertices - len(all_uv_coords), 1))
                    all_uv_coords = np.vstack([all_uv_coords, extra_uvs])

        # Extract and enhance texture
        texture_image = self.extract_face_texture(
            image_rgb, vertices_2d, width, height,
            enhance=enhance_quality,
            target_size=(2048, 2048)
        )
        cv2.imwrite(str(output_texture_path), cv2.cvtColor(texture_image, cv2.COLOR_RGB2BGR))

        # Extract normals from mesh
        normals = mesh.vertex_normals if hasattr(mesh, 'vertex_normals') else None

        # Save the textured mesh with enhanced materials
        self.save_textured_obj(
            all_vertices,
            all_faces,
            all_uv_coords,
            output_obj_path,
            output_texture_path,
            normals=normals,
            use_pbr=True
        )

        print(f"Generated high-quality mesh: {len(all_vertices)} vertices, {len(all_faces)} faces")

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
