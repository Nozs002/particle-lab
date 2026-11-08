"""Compatibility imports; implementations live in the 12 named modules.

New callers should import directly from the corresponding algorithm module.
"""
from src.validation import validate
from src.otsu import otsu
from src.global_threshold import global_threshold
from src.triangle_threshold import triangle
from src.local_threshold import box_mean, sauvola
from src.particle_analysis import particles
from src.evaluation import evaluate

__all__ = ['validate', 'otsu', 'global_threshold', 'triangle', 'box_mean',
           'sauvola', 'particles', 'evaluate']
