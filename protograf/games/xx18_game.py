# -*- coding: utf-8 -*-
"""
protograf 18XX game board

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
    * Drawing will be done following the order in which features are provided.
    * Setting of an off-board, colored, rectangular, or polyshape area - typically
      red and extending from the edge of the board hexagons - is not handled
      directly by XX18Game.  There is too much variation in how such areas are
      drawn to use a common formula.  What is possible is to use the cell grid
      references and hexagon geometry to set the vertices of such shapes relative
      to the board.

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


class XX18GameObject(XX18BaseObject):
    """Create a XX18GameObject for a given canvas."""

    def __init__(self, _object=None, canvas=None, **kwargs):
        super().__init__(_object=_object, canvas=canvas, **kwargs)
        # ---- 18xx game
        self.features = self._commons("features") or kwargs.get("features") or []
        # print(f"&&& xx18 {self.features=}")
        self.game_class = "XX18Game"
        self.board_type = AbstractBoardType.HEXAGONAL
        self.board_pattern = "hexagonal"
        if self.frame:
            feedback(
                f"The {self.game_class} 'frame' property cannot be used.",
                True,
                True,
            )
        # ---- labels
        self.label_locations = []
        _label_locations = (
            self._commons("label_locations") or kwargs.get("label_locations") or ""
        )
        if not _label_locations:
            _label_locations = ""  # avoid invalid, non-string
        if not _label_locations and self.label is True:
            _label_locations = "AL"  # set default
        try:
            if "A" in _label_locations or "a" in _label_locations:
                self.label_locations.append(RelativeLocation.ABOVE.value)
            if "L" in _label_locations or "l" in _label_locations:
                self.label_locations.append(RelativeLocation.LEFT.value)
            if "B" in _label_locations or "b" in _label_locations:
                self.label_locations.append(RelativeLocation.BELOW.value)
            if "R" in _label_locations or "r" in _label_locations:
                self.label_locations.append(RelativeLocation.RIGHT.value)
        except (TypeError, ValueError):
            feedback(
                f'Invalid label_locations "{_label_locations}" for XX18Game;'
                " this should be a string with any or all of A, L, B, or R.",
                True,
                True,
            )
        # ---- offset
        if self.hex_offset not in ["odd", "even"]:
            feedback(
                f'Invalid hex_offset "{self.hex_offset}" for XX18Game;'
                ' choose from "odd" or "even".',
                True,
                True,
            )
        # ---- settings
        settings_file = kwargs.get("settings", None)
        self.xxs = self.load_settings(filepath=settings_file)
        self.hex_side = self.xxs["XX18_HEX_SIDE"]
        self.hex_height = self.hex_side * math.sqrt(3)  # cm
        self.hex_diameter = 2 * self.hex_side  # cm
        self.cell_size = self.hex_height
        # ---- add in defaults
        if not self.rows:
            self.rows = 8
        if not self.cols:
            self.cols = 8
        self._validate_choices()
        # ---- setup
        self.setup_board()
        self.setup_pieces()  # none as yet

    def game_name_error(self):
        """Generate feedback if incorrect game name used."""

    def _validate_choices(self) -> bool:
        """Check and reset user choices for valid selections."""
        return True

    def load_settings(self, filepath: str = None) -> dict:
        """Load settings to override dfaults from a JSON file."""
        config = DEFAULT_SETTINGS.copy()  # copy of the defaults
        if filepath:
            path = Path(filepath)
            if not path.exists():
                # relative paths
                if not os.path.isabs(filepath):
                    script_path = tools.script_path()
                    file_local = os.path.join(script_path, filepath)
                # check image exists
                if platform == "linux" or platform == "linux2":
                    file_local = os.path.normpath(
                        file_local.replace("\\", "/")
                    ).replace(os.sep, "/")
                path = Path(file_local)
                if not path.exists():
                    feedback(
                        f'The settings file "{filepath}" cannot be found.',
                        " Reverting to the default settings.",
                        False,
                        True,
                    )
                    return config
            try:
                with path.open("r", encoding="utf-8") as file:
                    user_settings = json.load(file)
                    config.update(user_settings)  # override defaults with file values
            except json.JSONDecodeError as err:
                feedback(
                    f'Invalid JSON syntax in "{filepath}" ({err}).',
                    " Reverting to the default settings.",
                    False,
                    True,
                )
        return config

    def draw_debug_labels(self):
        """Draw Hexagon labels overlays"""
        from protograf.protos import Text

        def get_label(row, col):
            for key, locale in enumerate(self.board_layout.locales):
                if locale.col == col and locale.row == row:
                    return self.board_layout.locales[key].label

        if not self.debug:
            return

        lkeys = {}
        _label_size = self.hex_side * self.units * self.xxs["XX18_DEBUG_FONT_FRACTION"]
        lkeys["font_name"] = self.xxs["XX18_DEBUG_FONT_NAME"]
        lkeys["font_size"] = _label_size
        lkeys["stroke"] = self.debug_color
        lkeys["stroke_transparency"] = 50
        lkeys["align"] = "centre"
        if self.xxs["XX18_DEBUG_FONT_OFFSET_Y"]:
            offset_y = self.xxs["XX18_DEBUG_FONT_OFFSET_Y"]
        else:
            offset_y = _label_size / self.units / 2.5

        end_col, end_row = self.cols + 1, self.rows + 1
        for col_no in range(1, end_col):
            for row_no in range(1, end_row):
                cell = self.board_layout.cells[(col_no, row_no)]
                label = get_label(row_no - 1, col_no - 1)
                Text(
                    label,
                    x=cell.c.x + self.xxs["XX18_DEBUG_FONT_OFFSET_X"],
                    y=cell.c.y + offset_y,
                    **lkeys,
                )

    def draw_labels(self):
        """Draw row and column labels at the board edges."""
        from protograf.protos import Text

        if not self.label:
            return

        # ---- label settings
        end_col, end_row = self.cols + 1, self.rows + 1
        _label_col = self._p2v(self.label_size) * 0.5  # user-units
        _label_row = self._p2v(self.label_size) * 0.75  # user-units
        lbl_offset = self.label_offset if self.label_offset else None
        if lbl_offset:
            _label_col, _label_col = lbl_offset, lbl_offset
        else:
            _label_col = self._p2v(self.label_size) * 0.5  # user-units
            _label_row = self._p2v(self.label_size) * 0.75  # user-units
        lbl_offset_col = self.label_offset_col if self.label_offset_col else _label_col
        lbl_offset_row = self.label_offset_row if self.label_offset_row else _label_row
        lkeys = {}
        lkeys["font_name"] = self.label_font
        lkeys["font_size"] = self.label_size
        lkeys["stroke"] = self.label_stroke
        lkeys["align"] = "centre"
        font_offset = self.label_size / self.units / 2.0

        # ---- POINTY grid
        if self.orientation == HexOrientationName.POINTY.value:
            # ---- * column labels
            for col_no in range(1, end_col):
                col_value = 2 * col_no - 1
                if RelativeLocation.ABOVE.value in self.label_locations:
                    cell = self.board_layout.cells[(col_no, 1)]
                    # first label
                    x = cell.n.x if self.hex_offset == "even" else cell.nw.x
                    y = cell.n.y - lbl_offset_col
                    Text(str(col_value), x=x, y=y, **lkeys)
                    # second label
                    x = cell.ne.x if self.hex_offset == "even" else cell.n.x
                    y = cell.n.y - lbl_offset_col
                    Text(str(col_value + 1), x=x, y=y, **lkeys)
                if RelativeLocation.BELOW.value in self.label_locations:
                    cell = self.board_layout.cells[(col_no, self.rows)]
                    # first label
                    x = cell.s.x if self.hex_offset == "even" else cell.sw.x
                    y = cell.s.y + lbl_offset_col + font_offset
                    Text(str(col_value), x=x, y=y, **lkeys)
                    # second label
                    x = cell.se.x if self.hex_offset == "even" else cell.s.x
                    y = cell.s.y + lbl_offset_col + font_offset
                    Text(str(col_value + 1), x=x, y=y, **lkeys)
            # ---- * row labels
            for row_no in range(1, end_row):
                row_value = tools.alpha_column(row_no, lower=False)
                if RelativeLocation.LEFT.value in self.label_locations:
                    cell = self.board_layout.cells[(1, row_no)]
                    if self.even(row_no) and self.hex_offset == "even":
                        x = cell.w.x - lbl_offset_row - self.cell_size / 2.0
                    elif self.odd(row_no) and self.hex_offset == "odd":
                        x = cell.w.x - lbl_offset_row - self.cell_size / 2.0
                    else:
                        x = cell.w.x - lbl_offset_row
                    y = cell.w.y
                    Text(row_value, x=x, y=y, **lkeys)
                if RelativeLocation.RIGHT.value in self.label_locations:
                    cell = self.board_layout.cells[(self.cols, row_no)]
                    if self.odd(row_no) and self.hex_offset == "even":
                        x = cell.e.x + lbl_offset_row + self.cell_size / 2.0
                    elif self.even(row_no) and self.hex_offset == "odd":
                        x = cell.e.x + lbl_offset_row + self.cell_size / 2.0
                    else:
                        x = cell.e.x + lbl_offset_row
                    y = cell.e.y
                    Text(row_value, x=x, y=y, **lkeys)

        # ---- FLAT grid
        elif self.orientation == HexOrientationName.FLAT.value:
            # ---- * column labels
            for col_no in range(1, end_col):
                col_value = tools.alpha_column(col_no, lower=False)
                if RelativeLocation.ABOVE.value in self.label_locations:
                    cell = self.board_layout.cells[(col_no, 1)]
                    x = cell.n.x
                    if self.even(col_no) and self.hex_offset == "even":
                        y = cell.n.y - lbl_offset_col - self.cell_size / 2.0
                    elif self.odd(col_no) and self.hex_offset == "odd":
                        y = cell.n.y - lbl_offset_col - self.cell_size / 2.0
                    else:
                        y = cell.n.y - lbl_offset_col
                    Text(col_value, x=x, y=y, **lkeys)
                if RelativeLocation.BELOW.value in self.label_locations:
                    cell = self.board_layout.cells[(col_no, self.rows)]
                    x = cell.n.x
                    if self.odd(col_no) and self.hex_offset == "even":
                        y = (
                            cell.s.y
                            + lbl_offset_col
                            + self.cell_size / 2.0
                            + font_offset
                        )
                    elif self.even(col_no) and self.hex_offset == "odd":
                        y = (
                            cell.s.y
                            + lbl_offset_col
                            + self.cell_size / 2.0
                            + font_offset
                        )
                    else:
                        y = cell.s.y + lbl_offset_col + font_offset
                    Text(col_value, x=x, y=y, **lkeys)
            # ---- * row labels
            for row_no in range(1, end_row):
                row_value = 2 * row_no - 1
                if RelativeLocation.LEFT.value in self.label_locations:
                    cell = self.board_layout.cells[(1, row_no)]
                    # first label
                    x = cell.w.x
                    y = (
                        cell.w.y + font_offset
                        if self.hex_offset == "even"
                        else cell.nw.y + font_offset
                    )
                    x = x - lbl_offset_row
                    Text(str(row_value), x=x, y=y, **lkeys)
                    # second label
                    x = cell.w.x
                    y = (
                        cell.sw.y + font_offset
                        if self.hex_offset == "even"
                        else cell.w.y + font_offset
                    )
                    x = x - lbl_offset_row
                    Text(str(row_value + 1), x=x, y=y, **lkeys)
                if RelativeLocation.RIGHT.value in self.label_locations:
                    cell = self.board_layout.cells[(self.cols, row_no)]
                    # first label
                    x = cell.e.x
                    y = (
                        cell.ne.y + font_offset
                        if self.hex_offset == "even"
                        else cell.e.y + font_offset
                    )
                    x = x + lbl_offset_row
                    Text(str(row_value), x=x, y=y, **lkeys)
                    # second label
                    x = cell.e.x
                    y = (
                        cell.e.y + font_offset
                        if self.hex_offset == "even"
                        else cell.se.y + font_offset
                    )
                    x = x + lbl_offset_row
                    Text(str(row_value + 1), x=x, y=y, **lkeys)

    def set_locale_label(self, row: int, col: int, label: str):
        """Set a locale label attribute for the board's locales."""
        for key, locale in enumerate(self.board_layout.locales):
            if locale.col == col and locale.row == row:
                self.board_layout.locales[key] = self.board_layout.locales[
                    key
                ]._replace(label=label)
                break

    def setup_board(self):
        """Create board_layout for the required grid"""
        from protograf.protos import Hexagons

        # ---- game-based defaults
        # Point(top_x, top_x) is the top-left point of the VirtualLocations (grid points)
        top_x = self.x if self.kwargs.get("x") else 0
        top_y = self.y if self.kwargs.get("y") else 0
        hex_color = self.fill if (self.fill or self.fill is None) else self.plain_hex
        x_offset = 0
        # x_offset = -0.5 * self.cell_size
        self.board_layout = Hexagons(
            cols=self.cols,
            rows=self.rows,
            x=top_x + x_offset,
            y=top_y,
            hex_offset=self.hex_offset,
            orientation=self.orientation,  # default: pointy
            _draw_grid=False,
            pattern=self.pattern,
            user=f"{self.game_class}",
            # single hexagon properties:-
            height=self.cell_size,
            stroke=self.stroke,
            stroke_width=self.stroke_width_xx,
            fill=hex_color,
            debug=self.debug,
            # hex_shape=self.cell_shape,  # insert centre_image into hex?
        )
        # print(f'&&& -XX18 BOARD {self.board_layout.cells.keys()=}')

        # ---- * track non-blank hexagons
        for row in range(1, self.rows + 1):
            non_blank = []
            for col in range(1, self.cols + 1):
                try:
                    cell_geo = self.board_layout.cells[(col, row)]
                    if not cell_geo.blank:
                        non_blank.append((col, row))
                except Exception as err:
                    feedback(
                        f"Unable to set properties for {col=}/{row=} ({err})",
                        True,
                        True,
                    )
            self.cells_non_blank.append(non_blank)  # per-row list of non-blank

        # ---- * set cell attributes (plus label)
        for row in range(1, self.rows + 1):
            for col in range(1, self.cols + 1):
                try:
                    cell_geo = self.board_layout.cells[(col, row)]
                    if self.orientation == HexOrientationName.POINTY.value:
                        row_alpha = tools.as_excel(row, False)
                        if self.hex_offset == "even":
                            if self.odd(row):
                                col_num = col * 2 - 1
                            else:
                                col_num = col * 2
                        else:
                            if self.odd(row):
                                col_num = col * 2
                            else:
                                col_num = col * 2 - 1
                        cell_id = f"{row_alpha}{col_num}"
                    elif self.orientation == HexOrientationName.FLAT.value:
                        col_alpha = tools.as_excel(col, False)
                        if self.hex_offset == "even":
                            if self.even(col):
                                row_num = row * 2
                            else:
                                row_num = row * 2 - 1
                        else:
                            if self.even(col):
                                row_num = row * 2 - 1
                            else:
                                row_num = row * 2
                        cell_id = f"{col_alpha}{row_num}"
                    else:
                        cell_id = ""
                    cell_geo_label = cell_geo._replace(name=cell_id)
                    # print(f"&&& HEX {row=} {col=} name={cell_id}")
                    setattr(self, cell_id, cell_geo_label)
                    self.set_locale_label(row - 1, col - 1, cell_id)
                    self.cells[cell_id] = cell_geo
                except Exception as err:
                    feedback(
                        f"Unable to process hexagon at: {col=} {row=} ({err})",
                        True,
                        True,
                    )
