# -*- coding: utf-8 -*-
"""
protograf 18XX game tiles

Credits:
    * Most symbols are sourced from the Noun Project (https://thenounproject.com)
      and are licensed under CC BY 3.0; see resources/xx18/symbols/CREDITS.md
    * Other icons are sourced as follows:
        *  mountain-silhouette.svg and mountain-silhouette-grey.svg are from
           https://www.freepatternsarea.com/designs/mountain-silhouette-vector-art-designs/

Notes:
    * all arrays, such the hexagons of a board, are (col,row) with 1-based values
    * See "Summary of functions" in xx18_base.py
    * See "Standard, named 18xx colors"  in xx18_base.py
    * Drawing on a tile will be done following the order in which features
      are provided to it
"""

# lib
import json
from importlib.resources import files
import math
import os
from pathlib import Path
from sys import platform

# third party

# module
from protograf import globals
from protograf.base import BaseShape
from protograf.utils import tools, colrs, geoms

# from protograf.utils.constants import GRID_SHAPES_WITH_CENTRE
from protograf.utils.messaging import feedback
from protograf.utils.structures import (  # named tuples; enums
    AbstractBoardType,
    RelativeLocation,
    HexOrientation,
    HexOrientationName,
    Point,
    ShapeGeometry,
)
from protograf.utils.tools import _lower

# local
from .xx18_base import (
    XX18BaseObject,
    DEFAULT_SETTINGS,
    XX18_RESOURCES,
    XX18_SYMBOL_SET,
    XX18_FEATURE_SET,
    ALLOWED_POINTY,
    ALLOWED_FLAT,
)


class XX18TilesObject(XX18BaseObject):
    """Create a XX18TilesObject for a given canvas."""

    def __init__(self, _object=None, canvas=None, **kwargs):
        super().__init__(_object=_object, canvas=canvas, **kwargs)
        # ---- 18xx game
        self.tiles = self._commons("tiles") or kwargs.get("tiles") or []
        # print(f"&&& xx18 {self.features=}")
        self.game_class = "XX18Tiles"
        self.board_type = AbstractBoardType.HEXAGONAL
        self.board_pattern = "hexagonal"
        if self.frame:
            feedback(
                f"The {self.game_class} 'frame' property cannot be used.",
                True,
                True,
            )
        # ---- settings
        settings_file = kwargs.get("settings", None)
        self.xxs = self.load_settings(filepath=settings_file)
        self.hex_side = self.xxs["XX18_HEX_SIDE_TILE"]
        self.hex_height = self.hex_side * math.sqrt(3)  # cm
        self.hex_diameter = 2 * self.hex_side  # cm
        self.cell_size = self.hex_height
        # ---- add in defaults
        if not self.rows:
            self.rows = 8
        if not self.cols:
            self.cols = 8
        self._validate_choices()

    def game_name_error(self):
        """Generate feedback if incorrect game name used."""

    def _validate_choices(self) -> bool:
        """Check and reset user choices for valid selections."""
        return True

    def draw_frames(self) -> list:
        """Draw outlines for all Tiles on a page.

        Returns:
            list of ShapeGeometry tuples
        """
        from protograf.protos import Hexagon

        geometries = []
        # ---- game-based defaults
        # Point(top_x, top_x) is the top-left point of the gris
        top_x = self.x if self.kwargs.get("x") else 0
        top_y = self.y if self.kwargs.get("y") else 0
        hex_color = self.fill if (self.fill or self.fill is None) else self.plain_hex
        # ---- calculate space
        col_space = (
            globals.page.width
            - globals.margins.left
            - globals.margins.right
            - self.hex_side
        )
        row_space = globals.page.height - globals.margins.top - globals.margins.bottom
        cols = int(col_space / self.hex_diameter)
        rows = int(row_space / self.hex_height)
        # breakpoint()
        # ---- draw hexagons
        for row in range(0, rows):
            for col in range(0, cols):
                h = Hexagon()
                geometries.append(h.geo)

        return geometries

    def process_tiles(self):
        """Create each tile's details for the required grid"""

        for tile_num, tile in enumerate(self.tiles):
            pass
            # validate Tile type? or use Tuples?
            # process features on Tile "process_locations", where name is feature type

    def draw(self):
        """Draw tiles, with frames, grid marks and bleed."""
        self.draw_frames()
