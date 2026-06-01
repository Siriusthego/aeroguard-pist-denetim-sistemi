import os
import trimesh
import numpy as np

mesh_dir = 'src/fod_bringup/models/fod_objects/meshes'
for f in os.listdir(mesh_dir):
    if f.endswith('.glb'):
        try:
            print(f"Normalizing and converting {f}...")
            scene = trimesh.load(os.path.join(mesh_dir, f))
            if isinstance(scene, trimesh.Scene):
                mesh = scene.to_geometry()
            else:
                mesh = scene
            
            # NORMALIZATION: 15cm
            max_extent = np.max(mesh.extents)
            if max_extent > 0:
                scale_factor = 0.15 / max_extent
                mesh.apply_scale(scale_factor)

            # STRIP MATERIALS: Ensure the OBJ has NO material references (no usemtl)
            # This forces Gazebo to use the SDF material.
            mesh.visual = trimesh.visual.ColorVisuals(mesh=mesh) # Resets to default
            
            # Ensure normals
            mesh.vertex_normals
            
            output_path = os.path.join(mesh_dir, f.replace('.glb', '.obj'))
            # Force export without material reference
            mesh.export(output_path, include_normals=True)
            
            # CLEANUP: Remove any .mtl files generated to be safe
            mtl_path = output_path.replace('.obj', '.mtl')
            if os.path.exists(mtl_path):
                os.remove(mtl_path)
                
            print(f"Successfully exported {output_path}")
        except Exception as e:
            print(f"Failed to convert {f}: {e}")
