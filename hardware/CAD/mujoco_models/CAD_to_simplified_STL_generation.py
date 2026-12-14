# import trimesh

# # Importer le modèle
# mesh = trimesh.load("underwater_drone_assembly.obj")

# # Calculer l'enveloppe convexe
# hull = mesh.convex_hull

# # Exporter
# hull.export("robot_convex_hull.obj")

import trimesh
import numpy as np

from scipy import ndimage
from skimage.measure import marching_cubes

# Import du modèle
mesh = trimesh.load("underwater_drone_assembly_full.stl", force="mesh")

# Centre géométrique du modèle
center = mesh.bounds.mean(axis=0)

# Translation vers l'origine
mesh.apply_translation(-center)

print("Bounds:", mesh.bounds)
print("Dimensions:", mesh.extents)
print("Nombre de triangles:", len(mesh.faces))
print("Watertight:", mesh.is_watertight)
print("Winding consistent:", mesh.is_winding_consistent)
print("Number of components:", len(mesh.split()))



# ==========================================
# 2. ECHANTILLONNAGE DE LA SURFACE
# ==========================================

points, _ = trimesh.sample.sample_surface(mesh, 100000)

# ==========================================
# 3. PCA
# ==========================================

# Centre géométrique des points échantillonnés
centroid = points.mean(axis=0)

# Matrice de covariance
centered = points - centroid
covariance = np.cov(centered, rowvar=False)

# Décomposition en valeurs propres
eigenvalues, eigenvectors = np.linalg.eigh(covariance)

# Tri décroissant des valeurs propres
order = np.argsort(eigenvalues)[::-1]

eigenvalues = eigenvalues[order]
eigenvectors = eigenvectors[:, order]

print("Eigenvalues:", eigenvalues)

# ==========================================
# 4. CONSTRUCTION DU NOUVEAU REPERE
# ==========================================

# Les colonnes représentent les axes PCA
basis = eigenvectors.copy()

# Assurer un repère direct (main droite)
if np.linalg.det(basis) < 0:
    basis[:, 2] *= -1

# Transformation de l'ancien repère vers le nouveau
R = basis.T

# ==========================================
# 5. CENTRAGE ET ROTATION
# ==========================================

# Centre de la bounding box
center = mesh.bounds.mean(axis=0)

# Matrice homogène de transformation
T = np.eye(4)
T[:3, :3] = R
T[:3, 3] = -R @ center

mesh.apply_transform(T)

# ==========================================
# 6. EXPORT
# ==========================================

# mesh.export("robot_PCA_oriented.stl")

# print("New dimensions:", mesh.extents)
# print("New bounds:", mesh.bounds)
# print("Export completed.")




# Voxelisation
pitch = 2.0  # 5 mm
voxels = mesh.voxelized(pitch).fill()

volume = voxels.matrix

# Morphological closing
radius = 1
x, y, z = np.ogrid[-radius:radius+1,
                   -radius:radius+1,
                   -radius:radius+1]

structure = x*x + y*y + z*z <= radius*radius

closed = ndimage.binary_closing(
    volume,
    structure=structure
)

# Reconstruction de surface
vertices, faces, normals, values = marching_cubes(
    closed.astype(float),
    level=0.5,
    spacing=(pitch, pitch, pitch)
)

# Export
result = trimesh.Trimesh(
    vertices=vertices,
    faces=faces
)

result.export(f"robot_full_oriented_centered_pitch_{pitch}_radius_{radius}.stl")

# mesh.export(f"robot_oriented_centered.stl")