"""Compatibility entry point for the separate MoLiM and DiLiM modules.

Source attribution and licensing notices: THIRD_PARTY_NOTICES.md.
"""
from src.molim import molim
from src.dilim import dilim


def limited_mean(image, differential=True, force=False):
    return dilim(image, force) if differential else molim(image, force)
