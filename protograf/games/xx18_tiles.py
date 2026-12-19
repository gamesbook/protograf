# -*- coding: utf-8 -*-
"""
protograf 18XX game tiles

Notes:
    * all arrays, such the hexagons of a board, are (col,row) with 1-based values
    * See "Summary of functions" in xx18_base.py
    * See "Standard, named 18xx colors"  in xx18_base.py
    * Drawing on a tile will be done according to the order in which features
      are provided
"""

# lib
# import json
import math

# third party

# module
from protograf import globals

# from protograf.utils.constants import GRID_SHAPES_WITH_CENTRE
from protograf.utils.messaging import feedback
from protograf.utils.structures import (  # named tuples; enums
    AbstractBoardType,
)
from protograf.utils import tools

# local
from .xx18_settings import DEFAULT_SETTINGS
from .xx18_base import (
    XX18BaseObject,
    XX18_RESOURCES,
    XX18_SYMBOL_SET,
    XX18_FEATURE_SET,
    ALLOWED_POINTY,
    ALLOWED_FLAT,
)
from .xx18_tile_sets import XX18_EXISTING, XX18_MANIFESTS


class XX18TilesObject(XX18BaseObject):
    """Create a XX18TilesObject for a given canvas."""

    def __init__(self, _object=None, canvas=None, **kwargs):
        kwargs["orientation"] = "flat"
        super().__init__(_object=_object, canvas=canvas, **kwargs)
        # ---- 18xx tiles
        self.tiles = self._commons("tiles") or kwargs.get("tiles") or []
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
        self.manifest = self._commons("manifest") or kwargs.get("manifest") or {}
        _bleed = self._commons("bleed") or kwargs.get("bleed") or None
        self.bleed = tools.as_float(_bleed, "bleed", minimum=0.0) if _bleed else None
        # ----  set in create_frames()
        self.u_hex_diameter, self.u_hex_height, self.bleed_diameter = 0.0, 0.0, 0.0
        self.row_space, self.col_space = 0.0, 0.0
        # ---- add in defaults
        if not self.rows:
            self.rows = 1
        if not self.cols:
            self.cols = 1
        self.check_choices()
        if self.manifest and not self.tiles:
            self.set_tiles_from_manifest()

    def game_name_error(self):
        """Generate feedback if incorrect game name used."""

    def check_choices(self) -> bool:
        """Check and reset user choices for valid selections."""
        if self.tiles and self.manifest:
            feedback(
                'There cannot be both "tiles" and "manifest" set for XX18Tiles.',
                True,
                True,
            )
        if not self.tiles and not self.manifest:
            feedback(
                'There must be either "tiles" or "manifest" set for XX18Tiles.',
                True,
                True,
            )
        return True

    def set_tiles_from_manifest(self):
        """Set all tile values from a pre-existing manifest"""
        match self.manifest:
            case "ALL":
                self.tiles = XX18_MANIFESTS.get("XX18_ALL")
            case "1825_unit1" | "1825_Unit1" | "1825-unit1" | "1825-Unit1":
                self.tiles = XX18_MANIFESTS.get("XX18_1825_Unit1")
            case "1825_unit2" | "1825_Unit2" | "1825-unit2" | "1825-Unit2":
                self.tiles = XX18_MANIFESTS.get("XX18_1825_Unit2")
            case "1825_unit3" | "1825_Unit3" | "1825-unit3" | "1825-Unit3":
                self.tiles = XX18_MANIFESTS.get("XX18_1825_Unit3")
            case "1825_unit4" | "1825_Unit4" | "1825-unit4" | "1825-Unit4":
                self.tiles = XX18_MANIFESTS.get("XX18_1825_Unit4")
            case "1828":
                self.tiles = XX18_MANIFESTS.get("XX18_1828")
            case "1830":
                self.tiles = XX18_MANIFESTS.get("XX18_1830")
            case "1870":
                self.tiles = XX18_MANIFESTS.get("XX18_1870")
            case "1882":
                self.tiles = XX18_MANIFESTS.get("XX18_1882")
            case "1889":
                self.tiles = XX18_MANIFESTS.get("XX18_1889")
            case _:
                feedback(
                    f'Sorry, the "{self.manifest}" manifest is not available for XX18Tiles.',
                    True,
                    True,
                )
                self.tiles = []

    def create_frames(self, offset: bool = True):
        """Create placeholder hexagons on a page for all Tiles on a page.

        Args:
            offset (bool): draw odd rows "indented" so edges align for cutting

        Returns:
            list of ShapeGeometry namedtuples

        Notes:
            * Creates dict of hexagon ShapeGeometry tuples, keyed on 1-based col & row
        """
        from protograf.protos import Hexagon

        self.cells = {}  # as for XX18 board, but with different keys
        # ---- game-based defaults
        top_x = self.x if self.kwargs.get("x") else 0
        top_y = self.y if self.kwargs.get("y") else 0
        if self.bleed:
            self.u_hex_height = self.hex_height + self.bleed
            self.u_hex_diameter = 2 * self.u_hex_height / math.sqrt(3)
            self.bleed_diameter = self.u_hex_diameter  # needed to fill hexes on the fly
        else:
            self.u_hex_diameter, self.u_hex_height = self.hex_diameter, self.hex_height
        # ---- calculate space available
        self.col_space = (
            globals.page.width - globals.margins.left - globals.margins.right
        )
        self.row_space = (
            globals.page.height - globals.margins.top - globals.margins.bottom
        )
        self.cols = int(self.col_space / self.u_hex_diameter)
        self.rows = int(self.row_space / self.u_hex_height)
        # print(f'{col_space=} {row_space=} {hex_diameter=} {hex_height=} ')
        # print(f'{self.cols=} {self.rows=}')
        # ---- create & draw hexagons
        for row in range(0, self.rows):
            offset_x = self.u_hex_diameter / 2.0 if (self.odd(row) and offset) else 0.0
            col = 0
            col_space_used = 0.0
            while col_space_used < self.col_space:
                x = top_x + col * self.u_hex_diameter + offset_x
                y = top_y + row * self.u_hex_height
                h = Hexagon(
                    x=x,
                    y=y,
                    orientation="flat",
                    height=self.u_hex_height,
                    fill=None,
                    stroke_transparency=100,
                )
                key = f"C{col + 1}R{row + 1}"  # 1-based col & row
                self.cells[key] = h.geo
                col += 1
                col_space_used += self.u_hex_diameter

    def process_tiles(self):
        """Create each tile's details on the grid"""
        from protograf.protos import Hexagon, Text, PageBreak
        from protograf import BaseShape

        tiles_ids = []  # track all IDs used
        row, col = 1, 1
        col_space_used, row_space_used = self.u_hex_diameter, self.u_hex_height

        for tile_num, tile in enumerate(self.tiles):
            # ---- get Tile ID as str
            tile_id = str(tile.existing) if tile.existing else str(tile.id)
            if not isinstance(tile.copies, int) or tile.copies < 1:
                feedback(
                    f'Tile "ID:{tile_id}" copies property must be a whole number'
                    f' greater than 0; not "{tile.copies}"',
                    True,
                    True,
                )
            # ---- track the Tile ID
            if tile_id in tiles_ids:
                feedback(
                    f'Tile "ID:{tile_id}" ID property must be unique.',
                    True,
                    True,
                )
            else:
                tiles_ids.append(tile_id)
            # ---- process existing
            if tile.existing:
                the_tile = XX18_EXISTING.get(tile_id, None)
                if not the_tile:
                    feedback(
                        f'There is no existing tile associated with "ID:{tile_id}"',
                        True,
                        True,
                    )
                else:
                    try:
                        tile_fill = the_tile["fill"]
                        tile_features = the_tile["features"]
                    except KeyError:
                        feedback(
                            f'The existing tile "ID:{tile_id}" has not been properly defined!',
                            True,
                            True,
                        )
            else:
                tile_fill = tile.fill
                tile_features = tile.features
            # ---- create a tile for each copy
            for copy in range(0, tile.copies):
                # ---- * get placeholder hex
                key = f"C{col}R{row}"  # grid "location"
                hxg = self.cells[key]
                hgs = None
                # ---- * draw filled hexagon in correct color
                if self.bleed:
                    # larger hex with color
                    Hexagon(
                        cx=hxg.c.x,
                        cy=hxg.c.y,
                        orientation="flat",
                        radius=self.bleed_diameter / 2.0,
                        fill=tile_fill,
                        stroke=None,
                    )
                    # smaller hex with pins
                    hgs = Hexagon(
                        cx=hxg.c.x,
                        cy=hxg.c.y,
                        orientation="flat",
                        radius=self.hex_side,
                        fill=tile_fill,
                        stroke=None,
                        pins=True,
                        pins_stroke=self.kwargs.get("pins_stroke", "white"),
                        pins_stroke_width=self.kwargs.get("pins_stroke_width", 0.2),
                        pins_length=self.kwargs.get("pins_length", 0.3),
                    )
                else:
                    Hexagon(
                        cx=hxg.c.x,
                        cy=hxg.c.y,
                        orientation="flat",
                        radius=self.hex_side,
                        fill=tile_fill,
                        stroke=None,
                    )
                # ---- * draw all features
                if tile_features:
                    if not isinstance(tile_features, (list, tuple)):
                        feedback(
                            f'Tile "ID:{tile_id}" features property must be a list.',
                            True,
                            True,
                        )
                    for feature in tile_features:
                        if not isinstance(feature, (tuple, BaseShape)):
                            feedback(
                                f'Tile "ID:{tile_id}" feature "{feature}" must be a set'
                                " (e.g. of strings, shapes)",
                                True,
                                True,
                            )
                        keyed_feature = (key,) + feature
                        self.process_feature(keyed_feature)
                # ---- * draw the tile ID
                hhx = hgs.geo if hgs else hxg  # pick right size
                id_x = hhx.s.x + (hhx.se.x - hhx.s.x) * 2.0 / 3.0
                id_y = hhx.s.y - 0.33 * self.xxs["XX18_TEXT_ID"] / globals.units
                Text(
                    tile_id,
                    x=id_x,
                    y=id_y,
                    font_size=self.xxs["XX18_TEXT_ID"],
                    font_name=self.xxs["XX18_TEXT_FONT"],
                    stroke=self.xxs["XX18_STROKE"],
                )
                # ---- * on to the next tile/copy
                col += 1
                if col_space_used + self.u_hex_diameter > self.col_space:  # check ahead
                    col = 1
                    row += 1
                    col_space_used = (
                        self.u_hex_diameter
                        if self.odd(row)
                        else self.u_hex_diameter + self.u_hex_diameter / 2.0
                    )
                    # print(f"\n&&& tiles RESET  {row=} {col=} {self.col_space=} {col_space_used=}")
                    row_space_used += self.u_hex_height
                    # ---- test if end of tiles
                    if copy == tile.copies - 1 and tile_num == len(self.tiles) - 1:
                        break
                    # ---- test for new page
                    if row_space_used > self.row_space:
                        PageBreak(**self.kwargs)
                        self.cnv = globals.canvas  # new from page break
                        row, col = 1, 1
                        row_space_used = self.u_hex_height
                        col_space_used = (
                            self.u_hex_diameter
                            if self.odd(row)
                            else self.u_hex_diameter + self.u_hex_diameter / 2.0
                        )
                        self.create_frames()  # new page
                else:
                    col_space_used += self.u_hex_diameter

    def draw(self):
        """Draw tiles, with frames, grid marks and bleed."""
        self.create_frames()  # first page
        self.process_tiles()
