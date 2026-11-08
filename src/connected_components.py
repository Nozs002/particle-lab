"""Label foreground connected components with 4- or 8-neighbor adjacency."""
from scipy import ndimage


def connected_components(mask, connectivity=8):
    structure = ndimage.generate_binary_structure(2, 1 if connectivity == 4 else 2)
    return ndimage.label(mask, structure)
