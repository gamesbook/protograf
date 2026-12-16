# -*- coding: utf-8 -*-
"""
Example code for protograf XX18 tiles command

Written by: Derek Hohls
Created on: 12 December 2026

"""
from protograf import *

Create(
    filename="xx18_tiles_manifest.pdf",
    paper="A4-l",
    margin=0.5,
    page_grid=1)

# ---- all 1830 tiles
x30 = XX18Tiles(
    manifest="1830"
    # manifest="ALL"  # see one of each tile
)
XX18State(tiles=x30)

Save(
    output='png',
    dpi=300,
    directory="../docs/source/images/objects",
    names=[
        None,
        'xx18_tiles_1830',
        None,
        None,
    ]
)
