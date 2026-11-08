"""Circularity derived from area and the chosen perimeter convention."""
import math


def circularity(area, perimeter):
    if perimeter <= 0:
        raise ValueError('perimeter must be positive')
    return float(4 * math.pi * area / perimeter**2)
