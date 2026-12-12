# -*- coding: utf-8 -*-
"""
protograf 18XX games base class

Credits:
    * Most symbols are sourced from the Noun Project (https://thenounproject.com)
      and are licensed under CC BY 3.0; see resources/xx18/symbols/CREDITS.md
    * Other icons are sourced as follows:
        *  mountain-silhouette.svg and mountain-silhouette-grey.svg are from
           https://www.freepatternsarea.com/designs/mountain-silhouette-vector-art-designs/

Notes:
    * all arrays, such the hexagons of a board, are (col,row) with 1-based values

Summary of functions:

The 18xx "blueprint" feature covers depiction of:

* towns as filled-in, black circles, or rectangles
* cities (different sizes) as white circles; may include
  the railroad logo or a custom shape or text inset into it
* revenue as an open (default) circle with an amount
* track:-
  * curved or straight (with optional styles)
  * with a rectangle town somewhere along it
  * extending from a point to an edge
  * extending from the centre to an edge
* terminal spikes running off-board (short, medium and long)
* a highlighted hex as a yellow band inside of all hex edges
* private railways; either in-hex or across hexes
* icons for common in-hex features; including mountains
  (two sizes), hills, and rivers
* symbols for special features such as: coal, desert, factory, fish,
  flag, forest, hills, lock, mine, noentry, oil, pennant, port,
  swamp, swamps, train, tree, tunnel
* a custom shape in a hex
* a single piece of text
* a whole, colored-in hex

Any or all locations are referenced by the commonly-used 18xx game grid
coordinates, where letters, starting at "A", appear next to flat hexagon
edges and numbers, starting at "1", appear next to the hexagon vertices.

This blueprint will also provide:

* standard, named 18xx colors
* ability to load different map font names & sizes, or colors to use, from
  a settings file
* ability to put labels next to icons, symbols, towns, private railroads
  or cities (above, below, left-of, right-of)

In-hex features, for example, cities, towns, icons, symbols or lettering will,
by default, appear at the centre of a hex. These can be repositioned using a
combination of direction (in degrees clockwise from east) and distance (as a
fraction of the hex radius).

Positioning of features, such as lines, spikes, bumps or numbered circles, on
hex edges will be done using standard compass directions; "ne" for northeast,
"s" for south, etc., and will be centred on that edge.

Drawing will be done following the order in which features are provided.


Standard, named 18xx colors
===========================

Tile Phase        Classic (Avalon Hill) HEX Code  Modern (Lookout/Mayfair) HEX Code
----------------- ------------------------------- ---------------------------------
Yellow (Phase 2)  #FFD200 (Bright Golden Yellow)  #F1C40F (Muted/Warm Yellow)
Green (Phase 3)   #00A651 (Rich Kelly Green)      #27AE60 (Mid-tone Emerald)
Brown (Phase 5)   #7A4B1B (Deep Chocolate Brown)  #7E5109 (Clay/Dark Ochre)
Gray (Phase 7)    #7F8C8D (Medium Neutral Gray)   #95A5A6 (Light Slate Gray)
----------------- ------------------------------- ---------------------------------

Hex Type / Phase   HEX Code UI Design Purpose
------------------ -------- ----------------------------------------------------
Map Background     #EAEAEA  Neutral light gray to offset active hexes
Plain Hex (Base)   #FFFFFF  Stark white or a pale off-white (#F9F9F9)
Yellow Phase Hex   #F1E351  Warm digital yellow
Green Phase Hex    #4CAF50  Vibrant emerald green for clear route tracking
Brown Phase Hex    #8D6E63  Balanced medium brown
Gray Phase Hex     #B0BEC5  Cool, light slate gray
Barrier            #757575  Dark neutral gray for mountain edges or grid borders
Off-Board Red Hex  #EF5350  Soft digital crimson for red-zone revenue endpoints

Coastal Water      #5A8CAF  Often used near the coastline; water for artwork & land
Avalon Hill Water  #4A7F9D  Slightly green-tinted teal-blue
Modern 18xx Water  #A9CBE2  Very pale sky-blue. Desaturated, pastel light-blue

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
    RelativeLocation,
    HexOrientation,
    HexOrientationName,
    Point,
    Placement,
    ShapeGeometry,
)
from protograf.utils.tools import _lower

# local
from .core_game import CoreGameObject

DEFAULT_SETTINGS = {
    # ---- size constants
    "XX18_HEX_SIDE": 2.3864,  # cm
    "XX18_HEX_SIDE_TILE": 2.3,  # cm
    "XX18_CITY_DIAMETER": 1.45,  # cm
    "XX18_CITY_BACKGROUND_FILL": "white",
    "XX18_TOWN_DIAMETER": 0.45,  # cm
    "XX18_TOWN_BORDER_DIAMETER": 0.55,  # cm; outer-circle
    "XX18_TOWN_HEIGHT": 0.7,  # cm
    "XX18_TOWN_HEIGHT_OUTER": 0.8,  # cm
    "XX18_TOWN_WIDTH": 0.3,  # cm
    "XX18_TOWN_WIDTH_OUTER": 0.4,  # cm
    "XX18_TOWN_STROKE": "black",
    "XX18_TOWN_FILL": "black",
    "XX18_PRIVATE_DIAMETER": 0.4,  # cm
    "XX18_PRIVATE_STROKE": "black",
    "XX18_PRIVATE_FILL": None,
    "XX18_REVENUE_DIAMETER": 0.8,  # cm
    "XX18_REVENUE_STROKE": "black",
    "XX18_REVENUE_FILL": "white",
    "XX18_TRACK_SOLID_WIDTH": 0.3,  # cm
    "XX18_TRACK_DASHED_WIDTH": 0.3,  # cm
    "XX18_TRACK_INNER_WIDTH": 0.4,  # cm
    "XX18_TRACK_OUTER_WIDTH": 0.5,  # cm
    "XX18_TRACK_INNER_THIN_WIDTH": 0.1,  # cm
    "XX18_TRACK_OUTER_THIN_WIDTH": 0.15,  # cm
    "XX18_TRACK_INNER_FILL": "black",
    "XX18_TRACK_OUTER_FILL": "white",
    "XX18_TRACK_SOLID_FILL": "white",
    "XX18_TRACK_DASHED_FILL": "white",
    "XX18_TRACK_DASHED_RATIO": 2.0 / 3.0,  # ratio of width:height
    "XX18_MOUNTAIN_SIDE": 0.6,  # cm; side of triangle
    "XX18_MOUNTAIN_FILL": "black",  # inside triangle
    "XX18_BRIDGE_LENGTH": 1.2,  # cm; side of rectangle
    "XX18_SPIKE_FRACTION_SHORT": 0.1,  # fraction of hex
    "XX18_SPIKE_FRACTION_MEDIUM": 0.25,  # fraction of hex
    "XX18_SPIKE_FRACTION_LONG": 0.45,  # fraction of hex
    "XX18_SPIKE_BASE_OUTER": 0.5,  # cm - match XX18_TRACK_OUTER_WIDTH
    "XX18_SPIKE_BASE_INNER": 0.4,  # cm - match XX18_TRACK_INNER_WIDTH
    "XX18_RIVER_LINE": "#01A0D6",  # color - match XX18_HEX_RIVER
    "XX18_RIVER_LINE_WAVE_HEIGHT": 0.15,  # cm
    "XX18_PHASE_REVENUE_BOX": 0.7,  # cm
    # text: font and stroke
    "XX18_DEBUG_FONT_FRACTION": 0.75,
    "XX18_DEBUG_FONT_OFFSET_X": 0.0,
    "XX18_DEBUG_FONT_OFFSET_Y": 0.0,
    "XX18_DEBUG_FONT_NAME": "Helvetica",
    "XX18_STROKE": "black",
    "XX18_STROKE_WIDTH": 1,  # points
    "XX18_STROKE_WIDTH_BLOCK": 7,  # points
    "XX18_STROKE_WIDTH_HIGHLIGHT": 8,  # points
    "XX18_STROKE_TRANSPARENCY_HIGHLIGHT": 50,  # percent
    "XX18_TEXT_STROKE": "black",
    # text: offboard
    "XX18_OFFBOARD_TEXT_STROKE": "black",
    "XX18_OFFBOARD_TEXT_SIZE": 16,  # points
    "XX18_OFFBOARD_TEXT_FONT": "Times-Bold",
    # text: size
    "XX18_TEXT_XXS": 7,  # points
    "XX18_TEXT_XS": 9,  # points
    "XX18_TEXT_SMALL": 11,  # points
    "XX18_TEXT_MEDIUM": 13,  # points
    "XX18_TEXT_LARGE": 16,  # points
    "XX18_TEXT_XL": 20,  # points
    "XX18_TEXT_XXL": 24,  # points
    "XX18_TEXT_XXXL": 28,  # points
    "XX18_TEXT_ID": 10,  # points
    "XX18_TEXT_FONT": "Times-Roman",
    "XX18_TEXT_FONT_BOLD": "Times-Bold",
    # ---- color constants
    "XX18_TILE_YELLOW": "#FFD200",
    "XX18_TILE_GREEN": "#00A651",
    "XX18_TILE_BROWN": "#7A4B1B",
    "XX18_TILE_GRAY": "#7F8C8D",
    "XX18_TILE_GREY": "#7F8C8D",
    "XX18_TILE_YELLOW_MF": "#F1C40F",
    "XX18_TILE_GREEN_MF": "#27AE60",
    "XX18_TILE_BROWN_MF": "#7E5109",
    "XX18_TILE_GRAY_MF": "#95A5A6",
    "XX18_TILE_GREY_MF": "#95A5A6",
    "XX18_HEX_BACK": "#EAEAEA",
    "XX18_HEX_PLAIN": "#FFFFFF",
    "XX18_HEX_PLAIN_OFF": "#F9F9F9",
    "XX18_HEX_YELLOW": "#F1E351",
    "XX18_HEX_GREEN": "#4CAF50",
    "XX18_HEX_BROWN": "#8D6E63",
    "XX18_HEX_GRAY": "#B0BEC5",
    "XX18_HEX_GREY": "#B0BEC5",
    "XX18_HEX_BARRIER": "#757575",
    "XX18_HEX_OFFBOARD": "#EF5350",
    "XX18_HEX_WATER": "#4A7F9D",
    "XX18_HEX_RIVER": "#01A0D6",
    "XX18_HEX_SEA": "#C1E6FD",
    # ---- shades of grey
    "XX18_GRY_YELLOW": "#D4D4D4",
    "XX18_GRY_GREEN": "#B4B4B4",
    "XX18_GRY_GRAY": "#909090",
    "XX18_GRY_GREY": "#909090",
    "XX18_GRY_BROWN": "#636363",
    "XX18_GRY_OFFBOARD": "#494848",
}

# ---- fixed/derived constants
XX18_RESOURCES = "resources/xx18/symbols/"
XX18_SYMBOL_SET = [
    "coal",
    "desert",
    "factory",
    "fish",
    "flag",
    "forest",
    "hills",
    "lock",
    "mine",
    "mountains",
    "mountain-silhouette",
    "mountain-silhouette-grey",
    "noentry",
    "oil",
    "pennant",
    "port",
    "river",
    "swamp",
    "swamps",
    "train",
    "tree",
    "tunnel",
]
XX18_FEATURE_SET = XX18_SYMBOL_SET + [
    "town",
    "town_border",
    "town-border",
    "city",
    "cityx1",
    "cityx2",
    "cityx2v",
    "cityx3",
    "cityx4",
    "bridge",
    "mountain",
    "private",
    "revenue",
    "offboard_label",
    "phase_revenue",
    "phase-revenue",
    "tile_letter",
    "tile-letter",
    "hex_fill",
    "highlight",
    "block",
    "spike",
    "track",
    "track_edge",
    "track-edge",
    "track_points",
    "track-points",
    "river_line",
    "river-line",
]
ALLOWED_POINTY = ["ne", "e", "se", "sw", "w", "nw", ""]
ALLOWED_FLAT = ["n", "ne", "se", "s", "sw", "nw", ""]


class XX18BaseObject(CoreGameObject):
    """Create a XX18GameObject for a given canvas."""

    def __init__(self, _object=None, canvas=None, **kwargs):
        super().__init__(_object=_object, canvas=canvas, **kwargs)
        # ---- class props
        self.debug = self._commons("debug") or kwargs.get("debug") or False
        self.cells = {}  # track cell geo by grid-reference key
        # ---- orientation
        self.orientation = (
            self._commons("orientation") or kwargs.get("orientation") or "pointy"
        )
        if self.orientation == "pointy":
            self.orientation = HexOrientationName.POINTY.value
        elif self.orientation == "flat":
            self.orientation = HexOrientationName.FLAT.value
        else:
            feedback(
                f'Invalid orientation "{self.orientation}" for XX18;'
                ' choose from "flat" or "pointy".',
                True,
                True,
            )
        # ---- settings
        settings_file = kwargs.get("settings", None)
        self.xxs = self.load_settings(filepath=settings_file)
        # self.hex_side = self.xxs["XX18_HEX_SIDE"]
        # self.hex_height = self.hex_side * math.sqrt(3)  # cm
        # self.hex_diameter = 2 * self.hex_side  # cm
        # self.cell_size = self.hex_height
        # ---- fonts
        self.stroke_width_xx = kwargs.get("stroke_width", self.xxs["XX18_STROKE_WIDTH"])
        self.label_font = (
            self._commons("label_font")
            or kwargs.get("label_font")
            or self.xxs["XX18_TEXT_FONT"]
        )
        self._validate_choices()
        # ---- 18xx default colors
        self.plain_hex = self.xxs["XX18_HEX_PLAIN"]
        self.ground_hex = self.xxs["XX18_HEX_PLAIN_OFF"]
        self.yellow_hex = self.xxs["XX18_HEX_YELLOW"]
        self.green_hex = self.xxs["XX18_HEX_GREEN"]
        self.brown_hex = self.xxs["XX18_HEX_BROWN"]
        self.gray_hex = self.xxs["XX18_HEX_GRAY"]
        self.grey_hex = self.xxs["XX18_HEX_GRAY"]
        self.barrier_hex = self.xxs["XX18_HEX_BARRIER"]
        self.offboard_hex = self.xxs["XX18_HEX_OFFBOARD"]
        self.background = self.xxs["XX18_HEX_BACK"]
        self.water_hex = self.xxs["XX18_HEX_WATER"]
        self.sea_hex = self.xxs["XX18_HEX_SEA"]
        # self. = self._commons("") or kwargs.get("") or COLORS_18XX['']
        if kwargs.get("greys"):
            self.yellow_hex = self.xxs["XX18_GRY_YELLOW"]
            self.green_hex = self.xxs["XX18_GRY_GREEN"]
            self.grey_hex = self.xxs["XX18_GRY_GREY"]
            self.gray_hex = self.xxs["XX18_GRY_GRAY"]
            self.brown_hex = self.xxs["XX18_GRY_BROWN"]
            self.offboard_hex = self.xxs["XX18_GRY_OFFBOARD"]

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

    def process_locations(self, location: str = None, name: str = None) -> list:
        """Extract one or more location(s) from a string.

        Args:
            location (str): grid reference or references for one or more hexagons
            name (str): the name of the feature at the location(s)
        """
        if not location:
            return []
        if location is not None and not isinstance(location, str):
            _loc = "Location(s)"
            if name:
                _loc = f"The {name} location(s)"
            feedback(
                f"{_loc} must be a string; not '{location}'.",
                True,
                True,
            )
        if " " in location:
            _locations = tools.split(location, separator=" ", clean=True)
        else:
            _locations = [location]
        # ---- check each location exists in the grid
        for _loc in _locations:
            if _loc not in self.cells.keys():
                feedback(
                    f'The hexagon reference "{_loc}" is not available.',
                    True,
                    True,
                )
        return _locations

    def city_rotation(self, city: str = None) -> tuple:
        """Extract city size and rotation from a string.

        Args:
            city (str): a shortcut name starting with 'city'

        Returns:
            tuple (int, float): city size and rotation
        """
        if not city:
            return 0, 0.0
        if not isinstance(city, str) or not city.startswith("city"):
            feedback(f'Cannot evaluate "{city}" as a city.', True, True)
        if "x" in city:
            _, spec = city.split("x")
        else:
            return 1, 0.0
        try:
            count = int(spec)
            return count, 0.0
        except ValueError:
            pass
        if "2" not in spec:
            feedback(f'Cannot rotate a "{city}"', True, True)
        # ---- rotation via compass for #2 city
        rotation = 0.0
        if self.orientation == HexOrientationName.POINTY.value:
            if "ne" in spec:
                rotation = 60.0
            elif "se" in spec:
                rotation = 300.0
            elif "sw" in spec:
                rotation = 240.0
            elif "nw" in spec:
                rotation = 120.0
            elif "e" in spec:
                rotation = 0.0
            elif "w" in spec:
                rotation = 180.0
            elif "v" in spec:
                rotation = 90.0
            else:
                feedback(f'Invalid city rotation direction: "{city}".', True, True)
        elif self.orientation == HexOrientationName.FLAT.value:
            if "ne" in spec:
                rotation = 60.0
            elif "se" in spec:
                rotation = 330.0
            elif "sw" in spec:
                rotation = 240.0
            elif "nw" in spec:
                rotation = 150.0
            elif "n" in spec:
                rotation = 90.0
            elif "s" in spec:
                rotation = 270.0
            elif "v" in spec:
                rotation = 90.0
            else:
                feedback(f'Invalid city rotation direction: "{city}".', True, True)
        return 2, rotation

    def feature_position(
        self, position: tuple | str = None, hexagon: str = None
    ) -> tuple:
        """Extract either (direction, distance) tuple or string from a string."""
        if not position:
            return None, None
        if isinstance(position, (list, tuple)):
            if len(position) < 2:
                feedback(
                    f"Position must contain at least two values; not '{position}'.",
                    True,
                    True,
                )
            direction, distance = 0, 0
            _fdir = position[0]
            direction = tools.as_float(_fdir, "direction")
            if len(position) >= 1:
                _fdist = position[1]
                distance = tools.as_float(_fdist, "distance")
            return direction, distance
        elif isinstance(position, str):
            return position, None
        else:
            feedback(
                "The position must be a set of two numbers or a hex side,"
                f' not "{position}" in {hexagon}"',
                True,
                True,
            )
            return None, None

    def process_feature(self, feature: tuple = None) -> list:
        """Process a feature from its tuple

        Args:
            location (str): grid reference or references for one or more hexagons

        Notes:
            * The feature (tuple) can contain in this order:
                  * cellID (str): the grid coordinate of the hexagon
                  * position (tuple | str):
                      either a tuple of
                        direction (float): optional, degrees
                        distance (float): optional, fraction
                      or a string of:
                        hex-side directions
                      or None
                  * label (str): a label for the feature or symbol (default "")
                  * label_location (str): the position for label
                    (above, below, left, right)
                  * shapes (BaseShape): a list of one or more shape to be drawn
                    inside the feature; usually inside a city or, if multiple items
                    in the list, one shape per city circle in a compound city -
                    this could be to add color, or text or an Image e.g. a logo

            * For a private railroad, which has a start and end hex, the
              start settings are the ones above, and then the following extras
              need to be supplied:
                cellID (str): the alphanumeric grid coordinate of the end hex
                direction (float): optional, degrees (default zero) in end hex
                distance (float): optional, fraction (default zero) in end hex
              It is possible for start end hex to be the same

        """

        # ---- validate input
        def is_city(name: str) -> bool:
            if not isinstance(name, str):
                return False
            if len(name) >= 4 and name[:4] == "city":
                return True
            return False

        if not feature:
            return []
        if feature is not None and not isinstance(feature, (tuple, list)):
            feedback(
                f"Feature must contain a set of values; not '{feature}'.",
                True,
                True,
            )
        if len(feature) < 2:
            feedback(
                f"Feature must contain at least two values; not '{feature}'.",
                True,
                True,
            )
        fhexagon = feature[0]
        self.process_locations(fhexagon)  # sanity check
        # ---- feature property values
        kwargs = {}
        ftype = feature[1]
        if (
            ftype not in XX18_FEATURE_SET
            and not isinstance(ftype, BaseShape)
            and not callable(ftype)
            and not is_city(ftype)
        ):
            feedback(
                f"The feature '{ftype}' is not available for an XX18Game; "
                f"choose from: \n{XX18_FEATURE_SET} or supply a shape.",
                True,
                True,
            )
        flabel, fdirection, fdistance, fshapes = "", None, None, []
        if len(feature) >= 3:
            if ftype not in ["river_line", "river-line"]:
                fdirection, fdistance = self.feature_position(
                    feature[2], hexagon=fhexagon
                )
            else:
                fdirection = feature[2]  # mix of hexagons and edges
        if len(feature) >= 4:
            flabel = str(feature[3])
        if len(feature) >= 5 and ftype in ["phase_revenue", "phase-revenue"]:
            # see below; phase_revenue overloads
            kwargs["colors"] = feature[4]
        if len(feature) >= 5 and ftype not in [
            "private",
            "track_points",
            "track-points",
        ]:
            # see below; private & track_points overloads
            kwargs["label_location"] = feature[4]
        if len(feature) >= 6 and ftype not in [
            "private",
            "track_points",
            "track-points",
        ]:
            # see below; private overloads
            fshapes = feature[5]
            if not isinstance(fshapes, (tuple, list)):
                feedback(
                    f"The setting '{fshapes}' for {fhexagon} must be a list.",
                    True,
                    True,
                )
            for fshape in fshapes:
                if fshape is not None and not isinstance(fshape, BaseShape):
                    feedback(
                        f"The item '{fshape}' in the list for {fhexagon} is not a "
                        "protograf shape.",
                        True,
                        True,
                    )
        # ---- feature to function
        feature_type = ftype
        if ftype in XX18_SYMBOL_SET:
            feature_type = "SYMBOL"
        if isinstance(ftype, BaseShape):
            feature_type = "SHAPE"
        match feature_type:
            case "hex_fill":
                self.hex_fill(
                    location=fhexagon,
                    color=flabel,
                    **kwargs,
                )
            case "highlight":
                self.highlight(
                    location=fhexagon,
                    color=flabel,
                    **kwargs,
                )
            # case "city" | "cityx1" | "cityx2" | "cityx2v" | "cityx3" | "cityx4":
            case str(feature_type) if feature_type.startswith("city"):
                rotation = None
                if "x" in ftype:
                    _, count = ftype.split("x")
                else:
                    count = 1
                count, rotation = self.city_rotation(ftype)
                self.city(
                    location=fhexagon,
                    label=flabel,
                    direction=fdirection,
                    distance=fdistance,
                    count=count,
                    shapes=fshapes,
                    rotation=rotation,
                    **kwargs,
                )
            case "town":
                self.town(
                    location=fhexagon,
                    label=flabel,
                    direction=fdirection,
                    distance=fdistance,
                    **kwargs,
                )
            case "town_border" | "town-border":
                self.town(
                    location=fhexagon,
                    label=flabel,
                    direction=fdirection,
                    distance=fdistance,
                    border=True,
                    **kwargs,
                )
            case "track":
                self.track(
                    location=fhexagon,
                    label=flabel,
                    position=fdirection,
                    **kwargs,
                )
            case "track_points" | "track-points":
                height = None
                if len(feature) >= 4:
                    if feature[3] is not None:
                        height = tools.as_float(feature[3], "height", default=0.0)
                if len(feature) >= 5:
                    fdirection1, fdistance1 = self.feature_position(
                        feature[4], hexagon=fhexagon
                    )
                else:
                    fdirection1, fdistance1 = None, None
                self.track_points(
                    location=fhexagon,
                    direction=fdirection,
                    distance=fdistance,
                    height=height,
                    direction1=fdirection1,
                    distance1=fdistance1,
                    **kwargs,
                )
            case "track_edge" | "track-edge":
                if len(feature) >= 5:
                    height = tools.as_float(feature[4], "height", default=0.0)
                else:
                    height = 0.0
                self.track_edge(
                    location=fhexagon,
                    position=flabel,
                    direction=fdirection,
                    distance=fdistance,
                    height=height,
                    **kwargs,
                )
            case "river_line" | "river-line":
                self.river_line(
                    location=fhexagon,
                    position=fdirection,
                    stroke=flabel,
                    breadth="medium",  # all thicknesses: medium/m; narrow/n; wide/w
                    **kwargs,
                )
            case "bridge":
                rotate = tools.as_float(flabel, "bridge rotation") if flabel else 0.0
                self.bridge(
                    location=fhexagon,
                    rotation=rotate,
                    direction=fdirection,
                    distance=fdistance,
                    **kwargs,
                )
            case "mountain":
                self.mountain(
                    location=fhexagon,
                    label=flabel,
                    direction=fdirection,
                    distance=fdistance,
                    **kwargs,
                )
            case "private":
                flocation1, fdirection1, fdistance1 = "", 0, 0
                if len(feature) >= 5:
                    flocation1 = str(feature[4])
                    if flocation1 in ["", None]:
                        flocation1 = fhexagon
                if len(feature) >= 6:
                    fdirection1, fdistance1 = self.feature_position(
                        feature[5], hexagon=fhexagon
                    )
                if len(feature) >= 7:
                    kwargs["label_location"] = feature[6]
                # print(f"&&& private {flocation1=} {fdirection1=} {fdistance1=}")
                self.private(
                    location=fhexagon,
                    direction=fdirection,
                    distance=fdistance,
                    location1=flocation1,
                    direction1=fdirection1,
                    distance1=fdistance1,
                    label=flabel,
                    **kwargs,
                )
            case "revenue":
                self.revenue(
                    location=fhexagon,
                    label=flabel,
                    direction=fdirection,
                    distance=fdistance,
                    **kwargs,
                )
            case "phase_revenue" | "phase-revenue":
                self.phase_revenue(
                    location=fhexagon,
                    income=flabel,
                    direction=fdirection,
                    distance=fdistance,
                    **kwargs,
                )
            case "tile_letter" | "tile-letter" | "tileletter":
                self.tile_letter(
                    location=fhexagon,
                    label=flabel,
                    direction=fdirection,
                    distance=fdistance,
                    **kwargs,
                )
            case "offboard_label" | "offboard-label" | "offboardlabel":
                self.offboard_label(
                    location=fhexagon,
                    label=flabel,
                    direction=fdirection,
                    distance=fdistance,
                    **kwargs,
                )
            case "block":
                self.block(
                    location=fhexagon,
                    position=fdirection,
                    stroke=flabel,
                    **kwargs,
                )
            case "spike":
                self.spike(
                    location=fhexagon,
                    size=flabel,
                    position=fdirection,
                    **kwargs,
                )
            # ---- built-in symbols
            case "SYMBOL":
                self.symbol(
                    location=fhexagon,
                    label=flabel,
                    direction=fdirection,
                    distance=fdistance,
                    name=ftype,
                    **kwargs,
                )
            # ---- custom shape
            case "SHAPE":
                # print(f"&&& {fhexagon=} {ftype=} {fdirection=} {fdistance=} {flabel=} ")
                eposition = fdirection if isinstance(fdirection, str) else None  # edge
                self.figure(
                    location=fhexagon,
                    label=flabel,
                    direction=fdirection,
                    distance=fdistance,
                    position=eposition,
                    thing=ftype,
                    **kwargs,
                )
            case _:
                # ---- custom function
                if callable(ftype):
                    fkwargs = {}
                    locs = self.process_locations(fhexagon, ftype.__name__)
                    fkwargs["hexes"] = [self.cells.get(_loc) for _loc in locs]
                    fkwargs["locations"] = locs
                    fkwargs["label"] = flabel
                    fkwargs["direction"] = fdirection
                    fkwargs["distance"] = fdistance
                    ftype(**fkwargs)
                else:
                    feedback(
                        f"The feature '{ftype}' is not available yet; "
                        f"choose from: \n{XX18_FEATURE_SET} or supply a shape.",
                        True,
                        True,
                    )

    def feature_location(
        self, geo: ShapeGeometry, direction: float = None, distance: float = None
    ) -> Point:
        """Get a feature's centre Point."""
        if direction is not None and distance is not None:
            length = distance * self.hex_side  # fraction of radius
            fcentre = geoms.point_from_angle(geo.centre, length, direction)
        else:
            fcentre = geo.centre
        return fcentre

    def geo_from_location(
        self, geo: ShapeGeometry, edge: str = None, feature: str = "feature"
    ) -> tuple:
        """Get a set of hexagon geometries in a given compass direction

        Args:
            geo (ShapeGeometry):  hexagon geometry
            edge (str): the compass direction of the hexagon edge
            feature (str): the name of the feature requesting the geometries

        Returns:
            tuple: start, end and middle points of the edge line
        """
        start, end, mid = None, None, None
        if self.orientation == HexOrientationName.POINTY.value:
            match _lower(edge):
                case "ne":
                    start = geo.n
                    end = geo.ne
                    mid = geo.nne
                case "e":
                    start = geo.ne
                    end = geo.se
                    mid = geo.e
                case "se":
                    start = geo.se
                    end = geo.s
                    mid = geo.sse
                case "sw":
                    start = geo.s
                    end = geo.sw
                    mid = geo.ssw
                case "w":
                    start = geo.sw
                    end = geo.nw
                    mid = geo.w
                case "nw":
                    start = geo.nw
                    end = geo.n
                    mid = geo.nnw
                case _:
                    feedback(
                        f'The {feature} position "{edge}" is not a valid one.',
                        True,
                        True,
                    )
        elif self.orientation == HexOrientationName.FLAT.value:
            match _lower(edge):
                case "n":
                    start = geo.nw
                    end = geo.ne
                    mid = geo.n
                case "ne":
                    start = geo.ne
                    end = geo.e
                    mid = geo.ene
                case "se":
                    start = geo.e
                    end = geo.se
                    mid = geo.ese
                case "s":
                    start = geo.se
                    end = geo.sw
                    mid = geo.s
                case "sw":
                    start = geo.sw
                    end = geo.w
                    mid = geo.wsw
                case "nw":
                    start = geo.w
                    end = geo.nw
                    mid = geo.wnw
                case _:
                    feedback(
                        f'The {feature} position "{edge}" is not a valid one.',
                        True,
                        True,
                    )
        return start, end, mid

    def validate_edge(
        self, feature: str, location: str, position: str, multi: bool = False
    ):
        "Ensure a hexagon edge location is correct."
        if multi:
            if position not in ALLOWED_POINTY and position not in ALLOWED_FLAT:
                feedback(
                    f"The {feature} edge point '{position}' is not valid for '{location}'.",
                    True,
                    True,
                )
            return
        if self.orientation == HexOrientationName.POINTY.value:
            if position not in ALLOWED_POINTY:
                feedback(
                    f"The {feature} edge point must be chosen from '{ALLOWED_POINTY}';",
                    f" the option '{position}' is not valid for '{location}'.",
                    True,
                    True,
                )
        elif self.orientation == HexOrientationName.FLAT.value:
            if position not in ALLOWED_FLAT:
                feedback(
                    f"The {feature} edge point must be chosen from '{ALLOWED_FLAT}';",
                    f" the option '{position}' is not valid for '{location}'.",
                    True,
                    True,
                )

    '''
    DEPRECATED
    def get_relative_location(self, location: str = None) -> int:
        """Convert a string into a RelativeLocation value."""
        if not location:
            return None
        if not isinstance(location, str):
            feedback(
                "The location must be a string;",
                f" the option '{location}' is not allowed.",
                True,
                True,
            )
        match _lower(location):
            case "a" | "above":
                return RelativeLocation.ABOVE.value
            case "b" | "below":
                return RelativeLocation.BELOW.value
            case "l" | "left":
                return RelativeLocation.LEFT.value
            case "r" | "right":
                return RelativeLocation.RIGHT.value
            case _:
                feedback(
                    "The location must be one of A, B, L, R;",
                    f" the option '{location}' is not allowed.",
                    True,
                    True,
                )
    '''

    def process_color(self, color: str = None, default: str = None) -> str:
        """Get a normal or XX18 color string."""
        _color = None
        if color and "XX18_" in color:
            try:
                _color = self.xxs[color]
            except KeyError:
                feedback(
                    f"{color} is not a defined XX18 color usable for a fill.",
                    False,
                    True,
                )
        else:
            _color = color if color else default
        if _color:
            the_color = colrs.get_color(_color)
            return the_color
        return None

    def process_text_size(self, text_size: float | str = None) -> float:
        """Create a valid font size from a name or value.

        Args:
            size (float|str): the size name or value
        """
        if isinstance(text_size, (float, int)):
            font_size = text_size
        else:
            match text_size:
                case "tiny" | "i" | "xs" | "xsmall" | "extrasmall":
                    font_size = self.xxs["XX18_TEXT_XS"]
                case "small" | "s":
                    font_size = self.xxs["XX18_TEXT_SMALL"]
                case "medium" | "m" | "med" | None:
                    font_size = self.xxs["XX18_TEXT_MEDIUM"]
                case "large" | "l":
                    font_size = self.xxs["XX18_TEXT_LARGE"]
                case "extra" | "e" | "x" | "xl" | "xlarge" | "extralarge":
                    font_size = self.xxs["XX18_TEXT_XL"]
                case "tower" | "towering" | "o" | "xxl" | "xxlarge":
                    font_size = self.xxs["XX18_TEXT_XXL"]
                case _:
                    font_size = 0.0
                    feedback(
                        f'The text, or label, size "{text_size}" is not available.',
                        True,
                        True,
                    )
        return font_size

    def get_feature_label_placement(self, place: str) -> Placement:
        """Determine relative label placement from string description."""
        if not isinstance(place, str):
            feedback(
                "The label location must be a string;",
                f" the option '{place}' is not allowed.",
                True,
                True,
            )
            return None
        match _lower(place):
            case "a" | "above":
                return Placement.ABOVE
            case "b" | "below":
                return Placement.BELOW
            case "l" | "left":
                return Placement.LEFT
            case "r" | "right":
                return Placement.RIGHT
            case "al" | "aboveleft" | "above_left" | "above_left":
                return Placement.ABOVE_LEFT
            case "ar" | "aboveright" | "above_right" | "above_right":
                return Placement.ABOVE_RIGHT
            case (
                "ac"
                | "abovecentre"
                | "above_centre"
                | "above_centre"
                | "abovecenter"
                | "above_center"
                | "above_center"
            ):
                return Placement.ABOVE_CENTRE
            case "bl" | "belowleft" | "below_left" | "below_left":
                return Placement.BELOW_LEFT
            case "br" | "belowright" | "below_right" | "below_right":
                return Placement.BELOW_RIGHT
            case (
                "bc"
                | "belowcentre"
                | "below_centre"
                | "below_centre"
                | "belowcenter"
                | "below_center"
                | "below_center"
            ):
                return Placement.BELOW_CENTRE
            case "o" | "over" | "on" | "ontop":
                return Placement.OVER
            case "":
                return Placement.BELOW  # default
            case _:
                feedback(
                    f"The label location option '{place}' is not supported.",
                    True,
                    True,
                )
                return None

    def process_label_settings(
        self,
        label: str,
        location: Placement = Placement.BELOW,
        base_shift: float = 0.0,
        text_size: str = "medium",
    ) -> dict:
        """Create label and heading and title properties for a feature or symbol."""
        kwargs = {}
        heading, title, _label = "", "", ""
        label_align = "centre"
        font_size = self.process_text_size(text_size)

        if label:
            match location:
                case Placement.ABOVE:
                    heading = label
                case Placement.BELOW:
                    title = label
                case _:
                    _label = label  # handled via place_feature_label()
        else:
            label = ""

        kwargs["heading"] = heading
        kwargs["heading_size"] = font_size
        kwargs["heading_font"] = self.xxs["XX18_TEXT_FONT"]
        kwargs["heading_stroke"] = self.xxs["XX18_TEXT_STROKE"]

        kwargs["title"] = title
        kwargs["title_size"] = font_size
        kwargs["title_font"] = self.xxs["XX18_TEXT_FONT"]
        kwargs["title_stroke"] = self.xxs["XX18_TEXT_STROKE"]

        kwargs["label"] = _label
        kwargs["label_align"] = label_align
        kwargs["label_size"] = font_size
        kwargs["label_font"] = self.xxs["XX18_TEXT_FONT"]
        kwargs["label_stroke"] = self.xxs["XX18_TEXT_STROKE"]
        return kwargs

    def place_feature_label(
        self,
        label: str = None,
        feature_centre: Point = None,
        feature_size: float = None,
        place: Placement = None,
        direction: float = 0.0,
        distance: float = 0.0,
        **kwargs,
    ):
        """Create a Text label for a feature at a relative or absolute location.

        Args:
            label (str): the text to be drawn above/below the line
            feature_centre (Point): centre point of the feature
            feature_size (float): radius of a circle around the feature's extent
            place (Placement): placement of label relative to feature's centre
            direction (float): degrees clockwise from East
            distance (float): distance from feature's centre
            kwargs (dict): details of label_ styling e.g. size, font, stroke
        """
        from protograf.protos import Text

        if not label or not isinstance(label, str):
            feedback(
                "The label is missing or is not a string that can be drawn.", True, True
            )
        if not place and feature_centre is None:
            feedback(
                "A label cannot be drawn without a place or the feature's centre.",
                True,
                True,
            )
        # ---- define styling
        font_size = kwargs.get("label_size", self.text_size)
        # stroke_width = kwargs.get("stroke_width", self.text_stroke_width)
        stroke = kwargs.get("label_stroke", self.text_stroke)
        font = kwargs.get("label_font", self.label_font)
        # ---- calculate location
        off_x, off_y = 0.0, 0.0
        text_align = "centre"
        if place:
            the_centre = feature_centre
            _off_x = feature_size + font_size / 2.0 / globals.units
            _off_y = feature_size + font_size / 2.0 / globals.units
            nudge_y = font_size / 4.0 / globals.units
            match place:
                case Placement.ABOVE_LEFT:
                    off_x = -0.5 * _off_x
                    off_y = -_off_y
                    text_align = "right"
                case Placement.ABOVE_CENTRE:
                    off_y = -1.0 * _off_y
                case Placement.ABOVE_RIGHT:
                    off_x = 0.5 * _off_x
                    off_y = -1.0 * _off_y
                    text_align = "left"
                case Placement.BELOW_LEFT:
                    off_x = -_off_x
                    off_y = _off_y + nudge_y
                    text_align = "right"
                case Placement.BELOW_CENTRE:
                    off_y = _off_y + font_size / 2.0 / globals.units
                case Placement.BELOW_RIGHT:
                    off_x = _off_x
                    off_y = _off_y + nudge_y
                    text_align = "left"
                case Placement.LEFT:
                    off_x = -_off_x
                    off_y = font_size / 4.0 / globals.units
                    text_align = "right"
                case Placement.RIGHT:
                    off_x = _off_x
                    off_y = font_size / 4.0 / globals.units
                    text_align = "left"
                case Placement.OVER:
                    pass  # uses defaults
                case Placement.ABOVE | Placement.BELOW:
                    feedback(
                        "Label placement cannot be used for 'above' or 'below'.",
                        True,
                        True,
                    )
                case _:
                    raise ValueError(f"Cannot handle place value {place}.")
        elif feature_centre:
            length = distance * self.hex_side  # fraction of radius
            the_centre = geoms.point_from_angle(feature_centre, length, direction)
        # ---- draw label
        Text(
            label,
            x=the_centre.x + off_x,
            y=the_centre.y + off_y,
            align=text_align,
            font_size=font_size,
            font_name=font,
            stroke=stroke,
        )

    def process_track_town(
        self, hexagon: object, path_pair: list, fraction: float = 0.5
    ) -> tuple:
        """Determine where on a hexagon's path a rotated shape should be located.

        Args:
            hexagon (Hexagon): a pre-drawn Hexagon shape
            path_pair (list): list of two strings (start and end compass directions)
            fraction: where on the path to draw the shape

        Returns:
            tuple: location (Point), rotation (float)

        Notes:
            * units must be user units
        """
        location, rotation = Point(0, 0), 0
        path_id = f"path_{path_pair[0]}_{path_pair[1]}"
        arc_sector = getattr(hexagon, path_id, None)
        if arc_sector:
            # ---- curved path
            if arc_sector.centre is not None:
                location = geoms.point_at_arc_fraction(
                    arc_sector.centre,
                    arc_sector.start,
                    arc_sector.end,
                    fraction,
                    clockwise=arc_sector.clockwise,
                )
                rotation = (
                    geoms.angle_between_points(arc_sector.centre, location) - 90.0
                )
            # ---- straight path
            else:
                location = geoms.fraction_along_line(
                    arc_sector.start, arc_sector.end, fraction
                )
                if hexagon.ORIENTATION == HexOrientation.FLAT:
                    match path_pair:
                        case ["nw", "se"] | ["se", "nw"] | ["nw", "c"] | ["se", "c"]:
                            rotation = 330
                        case ["ne", "sw"] | ["sw", "ne"] | ["sw", "c"] | ["ne", "c"]:
                            rotation = 30
                        case ["n", "s"] | ["s", "n"] | ["n", "c"] | ["s", "c"]:
                            rotation = 90
                        case _:
                            pass
                elif hexagon.ORIENTATION == HexOrientation.POINTY:
                    match path_pair:
                        case ["ne", "sw"] | ["sw", "ne"] | ["sw", "c"] | ["ne", "c"]:
                            rotation = 60
                        case ["e", "w"] | ["w", "e"] | ["w", "c"] | ["e", "c"]:
                            rotation = 0
                        case ["nw", "se"] | ["se", "nw"] | ["nw", "c"] | ["se", "c"]:
                            rotation = 300
                        case _:
                            pass
        # ---- alter units
        _location = Point(
            location.x / globals.units - globals.margins.left,
            location.y / globals.units - globals.margins.top,
        )
        return _location, rotation

    def process_track_style(self, style: str = None) -> tuple:
        """Determine what size / width a track should be.

        Args:
            style (str): the name of the style for the track (thin; dashed; solid)

        Returns:
            tuple (float, float, float, float): inner, outer, dashed, solid width of track
        """
        inner, outer, dashed, solid = None, None, None, None
        if style is None:
            inner = self.xxs["XX18_TRACK_INNER_WIDTH"] * self.units
            outer = self.xxs["XX18_TRACK_OUTER_WIDTH"] * self.units
        elif isinstance(style, str) and _lower(style) in [
            "t",
            "thin",
            "c",
            "constrained",
        ]:
            inner = self.xxs["XX18_TRACK_INNER_THIN_WIDTH"] * self.units
            outer = self.xxs["XX18_TRACK_OUTER_THIN_WIDTH"] * self.units
        elif isinstance(style, str) and _lower(style) in [
            "d",
            "dash",
            "dashed",
            "narrow",
            "n",
        ]:
            inner = self.xxs["XX18_TRACK_INNER_WIDTH"] * self.units
            outer = self.xxs["XX18_TRACK_OUTER_WIDTH"] * self.units
            dashed = self.xxs["XX18_TRACK_DASHED_WIDTH"] * self.units
        elif isinstance(style, str) and _lower(style) in ["s", "solid", "dual", "d"]:
            inner = self.xxs["XX18_TRACK_INNER_WIDTH"] * self.units
            outer = self.xxs["XX18_TRACK_OUTER_WIDTH"] * self.units
            solid = self.xxs["XX18_TRACK_SOLID_WIDTH"] * self.units
        else:
            feedback(
                f'The track style "{style}" is not one that is available; use "dashed" or "thin".',
                True,
                True,
            )

        return inner, outer, dashed, solid

    def track(
        self,
        location: str = None,
        label: str = None,
        position: str = None,
        town: float = None,
        color: str = None,
        style: str = None,
        **kwargs,
    ):
        """Draw track between hexsides at hex location(s).

        Args:
            location (str): grid reference or references for one or more hexagons
            position (str): hex edge compass reference or references
            label (str): the text to be drawn above/below the line
            town (float): fractional position of a town "block" on the track
            color (str): the name of color to use for the track
            style (str): the name of the style for the track (thin; dashed; solid)
        """
        from protograf.protos import Hexagon, Rectangle, Text

        def set_edges(edges: str):
            if not edges or not isinstance(edges, str):
                return "", "", None
            town_fraction = None
            result = tools.split(edges, separator=",", clean=True)
            if len(result) == 1:
                start, end, town = result[0], "", None
            if len(result) == 2:
                if result[1] == "t":
                    start, end, town = result[0], "", 0.5
                else:
                    start, end, town = result[0], result[1], None
            if len(result) == 3:
                if result[1] == "t":
                    town_fraction = tools.as_float(result[2], "town fraction")
                    start, end, town = result[0], "", town_fraction
                else:
                    start, end, town = result[0], result[1], 0.5
            if len(result) >= 4:
                town_fraction = tools.as_float(result[3], "town fraction")
                start, end, town = result[0], result[1], town_fraction
            if town_fraction is not None and town_fraction <= 0:
                feedback(
                    "Town fraction must be greater than zero"
                    f" - i.e. not {town_fraction}.",
                    True,
                    True,
                )
            return start, end, town

        _locations = self.process_locations(location, "track")
        if position is None:
            position = []
        _positions = tools.split(position, separator=" ", clean=True, no_blanks=True)
        track_outer_fill = self.process_color(None, self.xxs["XX18_TRACK_OUTER_FILL"])
        track_inner_fill = self.process_color(color, self.xxs["XX18_TRACK_INNER_FILL"])
        width_inner, width_outer, width_dashed, width_solid = self.process_track_style(
            style
        )
        paths = []
        perbii = ""

        for _loc in _locations:
            geo = self.cells.get(_loc)
            for edges in _positions:
                start, end, town = set_edges(edges)
                # ---- validate allowed track directions
                if self.orientation == HexOrientationName.POINTY.value:
                    if start not in ALLOWED_POINTY or end not in ALLOWED_POINTY:
                        feedback(
                            f"The track start and end must be chosen from '{ALLOWED_POINTY}';",
                            f" the option '{edges}' is not allowed for {_loc}.",
                            True,
                            True,
                        )
                elif self.orientation == HexOrientationName.FLAT.value:
                    if start not in ALLOWED_FLAT or end not in ALLOWED_FLAT:
                        feedback(
                            f"The track start and end must be chosen from '{ALLOWED_FLAT}';",
                            f" the option '{edges}' is not allowed for {_loc}.",
                            True,
                            True,
                        )
                if start and end:
                    paths.append(f"{start} {end}")
                elif start:
                    perbii = perbii + " " + start
                    end = "c"
                if paths or perbii:
                    hxw = Hexagon(  # underlying white
                        cxy=geo.centre,
                        height=self.hex_height,
                        fill=None,
                        stroke="white",
                        stroke_width=0.1,
                        stroke_transparency=100,
                        orientation=self.orientation,
                        paths_stroke=track_outer_fill,
                        paths_stroke_width=width_outer,
                        paths=paths,
                        perbii=perbii,
                        perbii_stroke=track_outer_fill,
                        perbii_stroke_width=width_outer,
                        **kwargs,
                    )
                    # ---- town-on-track
                    if town:
                        ccentre, rotate = self.process_track_town(
                            hxw, [start, end], town
                        )
                        # print(f"&n& {start=} {end=} {town=} => {ccentre=} {rotate=}")
                        label_size = kwargs.get("label_size", "medium")
                        _label_loc = kwargs.get("label_location", "below")
                        relative_location = self.get_feature_label_placement(_label_loc)
                        lwargs = self.process_label_settings(
                            label,
                            relative_location,
                            self.xxs["XX18_TOWN_DIAMETER"] / 2.0,
                            label_size,
                        )
                        lblwargs = {}
                        if relative_location in [Placement.ABOVE, Placement.BELOW]:
                            lblwargs = lwargs  # only use Rect. label if above/below
                        Rectangle(
                            cxy=ccentre,
                            height=self.xxs["XX18_TOWN_HEIGHT_OUTER"],
                            width=self.xxs["XX18_TOWN_WIDTH_OUTER"],
                            fill_stroke=track_outer_fill,
                            stroke_width=self.stroke_width_xx,
                            rotation=rotate,
                            **{**kwargs, **lblwargs},
                        )
                        # ---- place town-on-track label
                        if relative_location not in [Placement.ABOVE, Placement.BELOW]:
                            feature_size = min(
                                self.xxs["XX18_TOWN_HEIGHT_OUTER"],
                                self.xxs["XX18_TOWN_WIDTH_OUTER"],
                            )
                            self.place_feature_label(
                                # label=label,  # set in lwargs
                                feature_centre=ccentre,
                                feature_size=feature_size,
                                place=relative_location,
                                direction=None,
                                distance=None,
                                **lwargs,
                            )

                    Hexagon(  # overlying black
                        cxy=geo.centre,
                        height=self.hex_height,
                        fill=None,
                        stroke="white",
                        stroke_width=0.1,
                        stroke_transparency=100,
                        orientation=self.orientation,
                        paths_stroke=track_inner_fill,
                        paths_stroke_width=width_inner,
                        paths=paths,
                        perbii=perbii,
                        perbii_stroke=track_inner_fill,
                        perbii_stroke_width=width_inner,
                        **kwargs,
                    )
                    if width_dashed is not None:
                        a_dash = (
                            self.xxs["XX18_TRACK_DASHED_RATIO"]
                            * self.xxs["XX18_TRACK_DASHED_WIDTH"]
                        )
                        Hexagon(  # overlying dashed
                            cxy=geo.centre,
                            height=self.hex_height,
                            fill=None,
                            stroke="white",
                            stroke_width=0.1,
                            stroke_transparency=100,
                            orientation=self.orientation,
                            paths_stroke=self.xxs["XX18_TRACK_DASHED_FILL"],
                            paths_stroke_width=width_dashed,
                            paths_dashed=[a_dash, a_dash],
                            paths=paths,
                            perbii=perbii,
                            perbii_stroke=self.xxs["XX18_TRACK_DASHED_FILL"],
                            perbii_stroke_width=width_dashed,
                            perbii_dashed=[a_dash, a_dash],
                            **kwargs,
                        )
                    if width_solid is not None:
                        Hexagon(  # overlying solid
                            cxy=geo.centre,
                            height=self.hex_height,
                            fill=None,
                            stroke="white",
                            stroke_width=0.1,
                            stroke_transparency=100,
                            orientation=self.orientation,
                            paths_stroke=self.xxs["XX18_TRACK_SOLID_FILL"],
                            paths_stroke_width=width_solid,
                            paths=paths,
                            perbii=perbii,
                            perbii_stroke=self.xxs["XX18_TRACK_SOLID_FILL"],
                            perbii_stroke_width=width_solid,
                            **kwargs,
                        )
                    if town:
                        Rectangle(
                            cxy=ccentre,  # as set for white above
                            height=self.xxs["XX18_TOWN_HEIGHT"],
                            width=self.xxs["XX18_TOWN_WIDTH"],
                            fill_stroke=track_inner_fill,
                            stroke_width=self.stroke_width_xx,
                            rotation=rotate,  # as set for white above
                            **kwargs,
                        )
                else:
                    feedback(
                        f"The track '{position}' for '{location}' cannot be drawn;",
                        " please check the directions used.",
                        False,
                        alert=True,
                    )

    def track_points(
        self,
        location: str = None,
        direction: float = None,
        distance: float = None,
        height: float = None,
        direction1: float = None,
        distance1: float = None,
        color: str = None,
        style: str = None,
        **kwargs,
    ):
        """Draw track between two hex location(s); curved if a height is set

        Args:
            location (str): grid reference or references for one or more hexagons
            direction (float): degrees clockwise from East for curve start
            distance (float): distance from hex centre for curve start
            height (float): height of the curve above the baseline joining end points
            direction1 (float): degrees clockwise from East for curve end
            distance1 (float): distance from hex centre for curve end
            color (str): the name of color to use for the track
            style (str): the name of the style for the track (thin; dashed; solid)

        Notes:
            * If direction1 and distance1 are not set, then second point is set
              at an equal distance away from the centre, but at 180 degrees from
              the first point i.e. start and end are equidistant from the centre
              on a line passing through it.
            * If height is set, then track is curved.
        """
        from protograf.protos import Line

        _locations = self.process_locations(location, "track_points")
        track_outer_fill = self.process_color(None, self.xxs["XX18_TRACK_OUTER_FILL"])
        track_inner_fill = self.process_color(color, self.xxs["XX18_TRACK_INNER_FILL"])
        width_inner, width_outer, width_dashed, width_solid = self.process_track_style(
            style
        )
        if height is None:
            height = 0.0
        if not isinstance(height, float):
            feedback(
                f"The track_points at {location} requires a floating number for height.",
                True,
                True,
            )

        for _loc in _locations:
            geo = self.cells.get(_loc)
            ccentre = self.feature_location(geo, direction, distance)
            if direction1 and distance1:
                bcentre = self.feature_location(geo, direction1, distance1)
            else:
                half_length = geoms.length_of_line(geo.centre, ccentre)
                bcentre = geoms.point_beyond_line(ccentre, geo.centre, half_length)
            # ---- draw curve track
            Line(  # underlying white
                xy=bcentre,
                xy1=ccentre,
                stroke=track_outer_fill,
                stroke_width=width_outer,
                curve=height,
                **kwargs,
            )
            Line(  # overlying black
                xy=bcentre,
                xy1=ccentre,
                stroke=track_inner_fill,
                stroke_width=width_inner,
                curve=height,
                **kwargs,
            )
            if width_dashed is not None:
                a_dash = (
                    self.xxs["XX18_TRACK_DASHED_RATIO"]
                    * self.xxs["XX18_TRACK_DASHED_WIDTH"]
                )
                Line(  # overlying dashed
                    xy=bcentre,
                    xy1=ccentre,
                    stroke=self.xxs["XX18_TRACK_DASHED_FILL"],
                    stroke_width=width_dashed,
                    curve=height,
                    dashed=[a_dash, a_dash],
                    **kwargs,
                )
            if width_solid is not None:
                Line(  # overlying solid
                    xy=bcentre,
                    xy1=ccentre,
                    stroke=self.xxs["XX18_TRACK_SOLID_FILL"],
                    stroke_width=width_solid,
                    curve=height,
                    **kwargs,
                )

    def track_edge(
        self,
        location: str = None,
        position: str = None,
        direction: float = None,
        distance: float = None,
        height: float = None,
        color: str = None,
        style: str = None,
        **kwargs,
    ):
        """Draw track between a hexside and a point at a hex location(s).

        Args:
            location (str): grid reference or references for one or more hexagons
            position (str): hex edge compass reference for start point
            direction (float): degrees clockwise from East to end point
            distance (float): distance from hex centre to end point
            height (float): height of the curve above the baseline joining its points
            color (str): the name of color to use for the track
            style (str): the name of the style for the track (thin; dashed; solid)
        """
        from protograf.protos import Line

        _locations = self.process_locations(location, "track_edge")
        if position is None:
            position = []
        _positions = tools.split(position, separator=" ", clean=True, no_blanks=True)
        track_outer_fill = self.process_color(None, self.xxs["XX18_TRACK_OUTER_FILL"])
        track_inner_fill = self.process_color(color, self.xxs["XX18_TRACK_INNER_FILL"])
        width_inner, width_outer, width_dashed, width_solid = self.process_track_style(
            style
        )

        # ---- validate allowed track position
        for pos in _positions:
            self.validate_edge("track_edge", location, pos)
        for _loc in _locations:
            geo = self.cells.get(_loc)
            start = self.feature_location(geo, direction, distance)
            for pos in _positions:
                # ---- get end with correct internal compass for  hex
                if self.orientation == HexOrientationName.POINTY.value:
                    if pos in ["ne", "nw"]:
                        pos = "n" + pos
                    if pos in ["se", "sw"]:
                        pos = "s" + pos
                elif self.orientation == HexOrientationName.FLAT.value:
                    if pos in ["ne", "se"]:
                        pos = "e" + pos
                    if pos in ["nw", "sw"]:
                        pos = "w" + pos
                end = getattr(geo, pos, None)
                # print(f"&&& track point {location=} {pos=} {end=}")
                width_inner, width_outer, width_dashed, width_solid = (
                    self.process_track_style(style=style)
                )
                # ---- draw curve track
                Line(  # underlying white
                    xy=start,
                    xy1=end,
                    stroke=track_outer_fill,
                    stroke_width=width_outer,
                    curve=height,
                    **kwargs,
                )
                Line(  # overlying black
                    xy=start,
                    xy1=end,
                    stroke=track_inner_fill,
                    stroke_width=width_inner,
                    curve=height,
                    **kwargs,
                )
                if width_dashed is not None:
                    a_dash = (
                        self.xxs["XX18_TRACK_DASHED_RATIO"]
                        * self.xxs["XX18_TRACK_DASHED_WIDTH"]
                    )
                    Line(  # overlying dashed
                        xy=start,
                        xy1=end,
                        stroke=self.xxs["XX18_TRACK_DASHED_FILL"],
                        stroke_width=width_dashed,
                        curve=height,
                        dashed=[a_dash, a_dash],
                        **kwargs,
                    )
                if width_solid is not None:
                    Line(  # overlying solid
                        xy=start,
                        xy1=end,
                        stroke=self.xxs["XX18_TRACK_SOLID_FILL"],
                        stroke_width=width_solid,
                        curve=height,
                        **kwargs,
                    )

    def river_line(
        self,
        location: str = None,
        position: str = None,
        stroke: str = None,
        breadth: str = None,
        color: str = None,
        **kwargs,
    ):
        """Draw river path along/between hexsides starting at hex location(s).

        Args:
            location (str): grid reference or references for the start cell
            position (str): cell and hex compass reference(s) for the path
            stroke (str): the name of a color (defaults to self.river)
            breadth (str): thickness of the river line; medium/m; narrow/n; wide/w
        """
        from protograf.protos import Line

        _locations = self.process_locations(location, "river_line")
        if position is None:
            position = [
                None,
            ]
        _positions = tools.split(position, separator=" ", clean=True, no_blanks=True)
        if len(_positions) < 2:
            feedback(
                f"The river_line at {location} needs at least two positions!.",
                True,
                True,
            )
        river_stroke = self.process_color(color, self.xxs["XX18_RIVER_LINE"])
        # start point
        self.validate_edge("river_line", _locations[0], _positions[0], True)
        _geo = self.cells.get(_locations[0])
        start_point = getattr(_geo, _positions[0])

        # set styles
        match breadth:
            case "narrow" | "n":
                _river_width = 2
            case "medium" | "m":
                _river_width = 4
            case "wide" | "w":
                _river_width = 6

        # loop-through-points
        for _pos in _positions[1:]:
            hexagon, edge = None, None
            result = tools.split(_pos, separator=",", clean=True, no_blanks=True)
            if len(result) < 2:
                feedback(
                    f"Each position in river_line at {location} needs a cell and edge",
                    f' joined with a comma; "{_pos}" is not valid.',
                    True,
                    True,
                )
            else:
                hexagon, edge = result
            if not hexagon and edge:
                feedback(
                    f"Each position in river_line at {location} needs a cell and edge",
                    f' reference; "{_pos}" is not valid.',
                    True,
                    True,
                )
            _hexes = self.process_locations(hexagon, "river_line")
            self.validate_edge("river_line", hexagon, edge, True)
            geo = self.cells.get(_hexes[0])
            current_point = getattr(geo, edge)  # Point
            if self.xxs["XX18_RIVER_LINE_WAVE_HEIGHT"]:
                Line(
                    xy=start_point,
                    xy1=current_point,
                    stroke=river_stroke,
                    stroke_width=_river_width,
                    stroke_ends="rounded",
                    wave_style="wave",
                    wave_height=self.xxs["XX18_RIVER_LINE_WAVE_HEIGHT"],
                )
            else:
                Line(
                    xy=start_point,
                    xy1=current_point,
                    stroke=river_stroke,
                    stroke_width=_river_width,
                    stroke_ends="rounded",
                )
            start_point = current_point

    def town(
        self,
        location: str = None,
        label: str = None,
        direction: float = None,
        distance: float = None,
        border: bool = False,
        style: str = "circle",  # or rectangle
        rotation: float = 0.0,
        color: str = None,
        stroke: str = None,
        **kwargs,
    ):
        """Draw Town shape at hex location(s).

        Args:
            location (str): grid reference or references for one or more hexagons
            label (str): the name of the town
            direction (float): degrees clockwise from East
            distance (float): distance from hex centre
            border (bool): if True, then outline the town
            style (str): circle or rectangle
            rotation (float): degrees of rotation of rectangular town
            color (str): the name of color to use for the town fill
            stroke (str): the name of color to use for the town border
        """
        from protograf.protos import Circle, Rectangle

        _locations = self.process_locations(location, "town")
        town_fill = self.process_color(color, self.xxs["XX18_TOWN_FILL"])
        if border:
            _stroke = "white"
        else:
            _stroke = self.xxs["XX18_TOWN_STROKE"]
        town_stroke = self.process_color(stroke, _stroke)
        for _loc in _locations:
            geo = self.cells.get(_loc)
            ccentre = self.feature_location(geo, direction, distance)
            # ---- handle label
            label_location = kwargs.get("label_location", "below")  # could be dir/dist
            label_size = kwargs.get("label_size", "medium")
            relative_location = self.get_feature_label_placement(label_location)
            lwargs = self.process_label_settings(
                label,
                relative_location,
                self.xxs["XX18_TOWN_DIAMETER"] / 2.0,
                label_size,
            )
            lblwargs = {}
            if relative_location in [Placement.ABOVE, Placement.BELOW]:
                lblwargs = lwargs  # only use Circle/Rect. label if above/below
            # ---- town style
            if not isinstance(style, str):
                feedback(
                    "The town style must be a string;",
                    f" the value '{style}' is not allowed.",
                    True,
                    True,
                )
            feature_size = 0.0
            match _lower(style):
                case "c" | "circle" | "circular" | "round":
                    # ---- * circle
                    Circle(
                        cxy=ccentre,
                        radius=self.xxs["XX18_TOWN_DIAMETER"] / 2.0,
                        fill=town_fill,
                        stroke=town_stroke,
                        stroke_width=self.stroke_width_xx,
                        **{**kwargs, **lblwargs},
                    )
                    feature_size = self.xxs["XX18_TOWN_DIAMETER"] / 2.0
                case "r" | "rect" | "rectangle" | "rectangular" | "flat":
                    # ---- * rectangle
                    Rectangle(
                        cxy=ccentre,
                        height=self.xxs["XX18_TOWN_HEIGHT"],
                        width=self.xxs["XX18_TOWN_WIDTH"],
                        fill=self.xxs["XX18_TRACK_INNER_FILL"],
                        stroke=self.xxs["XX18_TRACK_OUTER_FILL"],
                        stroke_width=self.stroke_width_xx,
                        rotation=rotation,
                        **{**kwargs, **lblwargs},
                    )
                    feature_size = max(
                        self.xxs["XX18_TOWN_HEIGHT"], self.xxs["XX18_TOWN_WIDTH"]
                    )
            # ---- place the label
            if relative_location not in [Placement.ABOVE, Placement.BELOW]:
                self.place_feature_label(
                    # label=label,  # set in lwargs
                    feature_centre=ccentre,
                    feature_size=feature_size,
                    place=relative_location,
                    direction=None,
                    distance=None,
                    **lwargs,
                )

    def city(
        self,
        location: str = None,
        label: str = None,
        direction: float = None,
        distance: float = None,
        count: str | int = None,
        rotation: float = None,
        shapes: list = None,  # list of BaseShapes
        color: str = None,
        **kwargs,
    ):
        """Draw City shape at hex location(s).

        Args:
            location (str): grid reference or references for one or more hexagons
            label (str): the name of the city
            direction (float): degrees clockwise from East
            distance (float): distance from hex centre
            count (str|int): number of circles in the city
            rotation (float): the angle at which the city is drawn
            shapes (list): a list of shapes to be drawn inside the city circle(s)
        """
        from protograf.protos import Circle, Rectangle, Triangle, Polyshape

        _locations = self.process_locations(location, "city")
        _radius = self.xxs["XX18_CITY_DIAMETER"] / 2.0
        city_diameter = self.xxs["XX18_CITY_DIAMETER"]
        if count:
            city_count = tools.as_int(count, "city count", maximum=6, minimum=1)
        else:
            city_count = 1
        for _loc in _locations:
            geo = self.cells.get(_loc)
            ccentre = self.feature_location(geo, direction, distance)
            label_location = kwargs.get("label_location", "below")
            if city_count > 1:
                if label_location not in ["above", "below"]:
                    label_location = "below"
            if city_count == 3:
                label_location = "below"
            label_size = kwargs.get("label_size", "medium")
            relative_location = self.get_feature_label_placement(label_location)
            lwargs = self.process_label_settings(
                label, relative_location, _radius, label_size
            )
            cwargs = {}
            cwargs["radius"] = _radius
            cwargs["fill"] = "white"
            cwargs["stroke"] = "black"
            cwargs["stroke_width"] = self.stroke_width_xx
            cwargs["centre_shape"] = shapes
            match city_count:
                # ---- city 1
                case 1:
                    if shapes and len(shapes) > 0:
                        cwargs["centre_shape"] = shapes[0]
                    else:
                        cwargs["centre_shape"] = None
                    relative_location = self.get_feature_label_placement(label_location)
                    lwargs = self.process_label_settings(
                        label,
                        relative_location,
                        _radius,
                        label_size,
                    )
                    lblwargs = {}
                    if relative_location in [Placement.ABOVE, Placement.BELOW]:
                        lblwargs = lwargs  # only use Circle/Rect. label if above/below
                    Circle(
                        cxy=ccentre,
                        **{**kwargs, **lblwargs, **cwargs},
                    )
                    # ---- place City 1 label
                    if relative_location not in [Placement.ABOVE, Placement.BELOW]:
                        self.place_feature_label(
                            # label=label,  # set in lwargs
                            feature_centre=ccentre,
                            feature_size=_radius,
                            place=relative_location,
                            direction=None,
                            distance=None,
                            **lwargs,
                        )
                # ---- city 2
                case 2:
                    cw = Point(ccentre.x - _radius, ccentre.y)
                    ce = Point(ccentre.x + _radius, ccentre.y)
                    if rotation:
                        _rotation = tools.as_float(rotation, "town rotation")
                        cw = geoms.rotate_point_around_point(cw, ccentre, _rotation)
                        ce = geoms.rotate_point_around_point(ce, ccentre, _rotation)
                    else:
                        _rotation = 0.0
                    Rectangle(
                        height=city_diameter,
                        width=city_diameter,
                        cxy=ccentre,
                        fill=self.xxs["XX18_CITY_BACKGROUND_FILL"],
                        stroke="black",
                        stroke_width=self.stroke_width_xx,
                        rotation=_rotation,
                        **{**kwargs, **lwargs},
                    )
                    if shapes and len(shapes) > 0:
                        cwargs["centre_shape"] = shapes[0]
                    else:
                        cwargs["centre_shape"] = None
                    Circle(
                        cxy=cw,
                        **{**kwargs, **cwargs},
                    )
                    if shapes and len(shapes) > 1:
                        cwargs["centre_shape"] = shapes[1]
                    Circle(
                        cxy=ce,
                        **{**kwargs, **cwargs},
                    )
                # ---- city 3
                case 3:
                    ccentre = geo
                    rwargs = {}
                    rwargs["fill"] = self.xxs["XX18_CITY_BACKGROUND_FILL"]
                    rwargs["stroke"] = "black"
                    rwargs["stroke_width"] = self.stroke_width_xx
                    # fill background
                    tri = Triangle(
                        cx=geo.centre.x,
                        cy=geo.centre.y,
                        side=city_diameter,
                        **{**kwargs, **rwargs},
                    )
                    csw = tri.geo.sw
                    cse = tri.geo.se
                    cn = tri.geo.n
                    Polyshape(
                        x=cn.x,
                        y=cn.y,
                        snail=f"a30 {_radius} r90 {city_diameter} r90 {_radius} r90 {city_diameter}",
                        **{**kwargs, **rwargs},
                    )
                    Polyshape(
                        x=cn.x,
                        y=cn.y,
                        snail=f"a150 {_radius} l90 {city_diameter} l90 {_radius} l90 {city_diameter}",
                        **{**kwargs, **rwargs},
                    )
                    # label below csw-cse rectangle
                    Rectangle(
                        height=_radius,
                        width=city_diameter,
                        x=csw.x,
                        y=csw.y,
                        # title=label,
                        **{**kwargs, **lwargs, **rwargs},
                    )
                    # draw city circles
                    if shapes and len(shapes) > 0:
                        cwargs["centre_shape"] = shapes[0]
                    else:
                        cwargs["centre_shape"] = None
                    Circle(
                        cxy=cn,
                        **{**kwargs, **cwargs},
                    )
                    if shapes and len(shapes) > 1:
                        cwargs["centre_shape"] = shapes[1]
                    else:
                        cwargs["centre_shape"] = None
                    Circle(
                        cxy=cse,
                        **{**kwargs, **cwargs},
                    )
                    if shapes and len(shapes) > 2:
                        cwargs["centre_shape"] = shapes[2]
                    else:
                        cwargs["centre_shape"] = None
                    Circle(
                        cxy=csw,
                        **{**kwargs, **cwargs},
                    )
                # ---- city 4
                case 4:
                    ccentre = geo
                    cx1 = ccentre.centre.x - _radius
                    cy1 = ccentre.centre.y - _radius
                    cx2 = ccentre.centre.x + _radius
                    cy2 = ccentre.centre.y - _radius
                    cx3 = ccentre.centre.x + _radius
                    cy3 = ccentre.centre.y + _radius
                    cx4 = ccentre.centre.x - _radius
                    cy4 = ccentre.centre.y + _radius
                    rwargs = {}
                    rwargs["fill"] = self.xxs["XX18_CITY_BACKGROUND_FILL"]
                    rwargs["stroke"] = "black"
                    rwargs["stroke_width"] = self.stroke_width_xx
                    Rectangle(
                        height=2 * city_diameter,
                        width=city_diameter,
                        cx=ccentre.centre.x,
                        cy=ccentre.centre.y,
                        **{**kwargs, **rwargs, **lwargs},
                    )
                    Rectangle(
                        height=city_diameter,
                        width=2 * city_diameter,
                        cx=ccentre.centre.x,
                        cy=ccentre.centre.y,
                        **{**kwargs, **rwargs},
                    )
                    if shapes and len(shapes) > 0:
                        cwargs["centre_shape"] = shapes[0]
                    else:
                        cwargs["centre_shape"] = None
                    Circle(
                        cx=cx1,
                        cy=cy1,
                        **{**kwargs, **cwargs},
                    )
                    if shapes and len(shapes) > 1:
                        cwargs["centre_shape"] = shapes[1]
                    else:
                        cwargs["centre_shape"] = None
                    Circle(
                        cx=cx2,
                        cy=cy2,
                        **{**kwargs, **cwargs},
                    )
                    if shapes and len(shapes) > 2:
                        cwargs["centre_shape"] = shapes[2]
                    else:
                        cwargs["centre_shape"] = None
                    Circle(
                        cx=cx3,
                        cy=cy3,
                        **{**kwargs, **cwargs},
                    )
                    if shapes and len(shapes) > 3:
                        cwargs["centre_shape"] = shapes[3]
                    else:
                        cwargs["centre_shape"] = None
                    Circle(
                        cx=cx4,
                        cy=cy4,
                        **{**kwargs, **cwargs},
                    )
                case _:
                    feedback(
                        f"Unable to draw a City of size '{city_count}';",
                        " choose from sizes 1, 2, 3 or 4",
                        True,
                        True,
                    )

    def revenue(
        self,
        location: str = None,
        label: str = None,
        direction: float = None,
        distance: float = None,
        color: str = None,
        **kwargs,
    ):
        """Draw Revenue shape at hex location(s).

        Args:
            location (str): grid reference or references for one or more hexagons
            label (str): the value of the revenue
            direction (float): degrees clockwise from East
            distance (float): distance from hex centre
            color (str): the fill color for the revenue circle
        """
        from protograf.protos import Circle

        _locations = self.process_locations(location, "revenue")
        revenue_fill = self.process_color(color, self.xxs["XX18_REVENUE_FILL"])
        text_size = kwargs.get("label_size", self.xxs["XX18_TEXT_MEDIUM"])
        label_size = self.process_text_size(text_size)

        for _loc in _locations:
            geo = self.cells.get(_loc)
            ccentre = self.feature_location(geo, direction, distance)
            Circle(
                cxy=ccentre,
                radius=self.xxs["XX18_REVENUE_DIAMETER"] / 2.0,
                fill=revenue_fill,
                stroke=self.xxs["XX18_REVENUE_STROKE"],
                stroke_width=self.stroke_width_xx,
                label=label if label else "",
                label_size=label_size,
            )

    def spike(
        self,
        location: str = None,
        position: str = None,
        size: str = None,
        color: str = None,
        **kwargs,
    ):
        """Draw inset triangle(s) on hexside(s) at hex location(s).

        Args:
            location (str): grid reference or references for one or more hexagons
            position (str): hex edge compass reference or references
            size (str): short, medium or long (defaults to medium)
            color (str): the inner color of the spike
        """
        from protograf.protos import Hexagon

        _locations = self.process_locations(location, "spike")
        if size:
            if not isinstance(size, str) or _lower(size) not in [
                "short",
                "medium",
                "long",
                "s",
                "m",
                "l",
            ]:
                feedback(
                    f'"{size}" is an invalid size for {_locations};'
                    " - use short, medium or long.",
                    True,
                    True,
                )
        else:
            size = "medium"

        if position is None:
            if self.orientation == HexOrientationName.POINTY.value:
                position = ["ne", "e", "se", "sw", "w", "nw"]
            elif self.orientation == HexOrientationName.FLAT.value:
                position = ["n", "ne", "se", "s", "sw", "nw"]
        _positions = tools.split(position, separator=" ", clean=True)
        spike_fill = color or self.xxs["XX18_TRACK_INNER_FILL"]
        height_shrink = (
            self.xxs["XX18_TRACK_OUTER_WIDTH"] - self.xxs["XX18_TRACK_INNER_WIDTH"]
        )
        match _lower(size):
            case "short" | "s":
                height = (
                    self.hex_diameter * self.xxs["XX18_SPIKE_FRACTION_SHORT"]
                )  # 0.1
            case "medium" | "m":
                height = (
                    self.hex_diameter * self.xxs["XX18_SPIKE_FRACTION_MEDIUM"]
                )  # 0.25
            case "long" | "l":
                height = self.hex_diameter * self.xxs["XX18_SPIKE_FRACTION_LONG"]  # 0.5
        for _loc in _locations:
            geo = self.cells.get(_loc)
            Hexagon(
                cxy=geo.centre,
                height=self.hex_height,
                fill=None,
                stroke="white",
                stroke_width=0.1,
                stroke_transparency=100,
                orientation=self.orientation,
                spikes=_positions,
                spikes_stroke=self.xxs["XX18_TRACK_OUTER_FILL"],
                spikes_fill=self.xxs["XX18_TRACK_OUTER_FILL"],
                spikes_width=self.xxs["XX18_SPIKE_BASE_OUTER"],
                spikes_height=-height,
            )
            Hexagon(
                cxy=geo.centre,
                height=self.hex_height,
                fill=None,
                stroke="white",
                stroke_width=0.1,
                stroke_transparency=100,
                orientation=self.orientation,
                spikes=_positions,
                spikes_stroke=spike_fill,
                spikes_fill=spike_fill,
                spikes_width=self.xxs["XX18_SPIKE_BASE_INNER"],
                spikes_height=-(height - height_shrink),
            )

    def block(
        self,
        location: str = None,
        position: str = None,
        stroke: object = None,
        **kwargs,
    ):
        """Draw thick line on hexside(s) at hex location(s).

        Args:
            location (str): grid reference or references for one or more hexagons
            position (str): hex edge compass reference or references
            stroke: the name of a color (defaults to self.barrier)
        """
        from protograf.protos import Line

        _locations = self.process_locations(location, "block")
        if position is None:
            if self.orientation == HexOrientationName.POINTY.value:
                position = ["ne", "e", "se", "sw", "w", "nw"]
            elif self.orientation == HexOrientationName.FLAT.value:
                position = ["n", "ne", "se", "s", "sw", "nw"]
        _positions = tools.split(position, separator=" ", clean=True)

        block_stroke = self.process_color(stroke, self.xxs["XX18_HEX_BARRIER"])
        for _loc in _locations:
            geo = self.cells.get(_loc)
            for edge in _positions:
                start, end, _ = self.geo_from_location(geo, edge, "block line")
                if start and end:
                    kwargs["stroke_ends"] = "rounded"
                    if kwargs.get("stroke_width"):
                        kwargs["stroke_width"] = kwargs.get("stroke_width")
                    else:
                        kwargs["stroke_width"] = self.xxs["XX18_STROKE_WIDTH_BLOCK"]
                    Line(
                        xy=start,
                        xy1=end,
                        stroke=block_stroke,
                        **kwargs,
                    )

    def tile_letter(
        self,
        location: str = None,
        label: str = None,
        direction: float = None,
        distance: float = None,
        stroke: str = None,
        **kwargs,
    ):
        """Draw Tile Letter at hex location(s).

        Args:
            location (str): grid reference or references for one or more hexagons
            label (str): the character for the tile letter
            direction (float): degrees clockwise from East
            distance (float): distance from hex centre
            stroke (str): the name of a color (defaults to black)
        """
        from protograf.protos import Text

        _locations = self.process_locations(location, "tile_letter")
        letter_stroke = self.process_color(stroke, self.xxs["XX18_TEXT_STROKE"])
        text_size = kwargs.get("label_size", self.xxs["XX18_TEXT_XXL"])
        label_size = self.process_text_size(text_size)

        for _loc in _locations:
            geo = self.cells.get(_loc)
            ccentre = self.feature_location(geo, direction, distance)
            letter = label if label else ""
            Text(
                text=letter,
                xy=ccentre,
                stroke=letter_stroke,
                stroke_width=self.stroke_width_xx,
                font_size=label_size,
                font_name=self.xxs["XX18_TEXT_FONT_BOLD"],
            )

    def offboard_label(
        self,
        location: str = None,
        label: str = None,
        direction: float = None,
        distance: float = None,
        stroke: str = None,
        **kwargs,
    ):
        """Draw offboard Text at hex location(s).

        Args:
            location (str): grid reference or references for one or more hexagons
            label (str): the character for the offboard text
            direction (float): degrees clockwise from East
            distance (float): distance from hex centre
            stroke (str): the name of a color (defaults to black)
        """
        from protograf.protos import Text

        _locations = self.process_locations(location, "offboard_label")
        text_stroke = self.process_color(stroke, self.xxs["XX18_OFFBOARD_TEXT_STROKE"])
        text_size = kwargs.get("label_size", self.xxs["XX18_OFFBOARD_TEXT_SIZE"])
        text_font = kwargs.get("label_font", self.xxs["XX18_OFFBOARD_TEXT_FONT"])
        label_size = self.process_text_size(text_size)

        for _loc in _locations:
            geo = self.cells.get(_loc)
            ccentre = self.feature_location(geo, direction, distance)
            letter = label if label else ""
            Text(
                text=letter,
                xy=ccentre,
                stroke=text_stroke,
                font_size=label_size,
                font_name=text_font,
            )

    def hex_fill(
        self,
        location: str = None,
        color: object = None,
        **kwargs,
    ):
        """Fill in a hexagon with a single color at grid location(s).

        Args:
            location (str): grid reference or references for one or more hexagons
            color (color): a color reference
        """
        from protograf.protos import Hexagon

        _locations = self.process_locations(location, "hex_fill")
        if color:
            if "XX18_" in color:
                try:
                    color = self.xxs[color]
                except KeyError:
                    feedback(
                        f"{color} is not a defined XX18 color usable for a fill.",
                        False,
                        True,
                    )
            the_color = colrs.get_color(color)
            for _loc in _locations:
                geo = self.cells.get(_loc)
                ccentre = geo.centre
                Hexagon(
                    cxy=ccentre,
                    height=self.hex_height,
                    fill=the_color,
                    stroke="black",
                    stroke_width=self.stroke_width_xx,
                    orientation=self.orientation,
                )
        else:
            feedback("No color has been set for the hexagon fill!", alert=True)

    def highlight(
        self,
        location: str = None,
        color: object = None,
        width: float = None,
        **kwargs,
    ):
        """Draw an inner outline hexagon in color at hex location(s).

        Args:
            location (str): grid reference or references for one or more hexagons
            color (color): a color reference (default to 18XX yellow)
            width (float): stroke width in points
        """
        from protograf.protos import Hexagon

        _locations = self.process_locations(location, "highlight")
        the_color = self.process_color(color, self.xxs["XX18_HEX_YELLOW"])
        if width:
            highlight_width = tools.as_float(width, "width")
        else:
            highlight_width = self.xxs["XX18_STROKE_WIDTH_HIGHLIGHT"]
        _height = self.hex_height - self.xxs["XX18_STROKE_WIDTH_HIGHLIGHT"] / self.units

        for _loc in _locations:
            geo = self.cells.get(_loc)
            ccentre = geo.centre
            Hexagon(
                cxy=ccentre,
                height=_height,
                fill=None,
                stroke=the_color,
                stroke_width=highlight_width,
                stroke_transparency=self.xxs["XX18_STROKE_TRANSPARENCY_HIGHLIGHT"],
                orientation=self.orientation,
            )

    def bridge(
        self,
        location: str = None,
        direction: float = None,
        distance: float = None,
        rotation: float = None,
        **kwargs,
    ):
        """Draw Bridge shape at hex location(s).

        Args:
            location (str): grid reference or references for one or more hexagons
            direction (float): degrees clockwise from East
            distance (float): distance from hex centre
            rotation (str): degrees of rotation (anti-clockwise from East)
        """
        from protograf.protos import Rectangle

        _locations = self.process_locations(location, "bridge")

        for _loc in _locations:
            geo = self.cells.get(_loc)
            ccentre = self.feature_location(geo, direction, distance)
            bheight = self.xxs["XX18_BRIDGE_LENGTH"] or 1.2
            bwidth = bheight / 2.0
            outer = 1.6  # points
            inner = 1.0  # points
            # ---- white section
            Rectangle(
                cx=ccentre.x,
                cy=ccentre.y,
                height=bwidth,
                width=bwidth,
                stroke_width=outer,
                stroke="white",
                fill=None,
                hatches_count=1,
                hatches="d",
                hatches_stroke_width=outer,
                hatches_stroke="white",
                rotation=rotation,
            )
            Rectangle(
                cx=ccentre.x,
                cy=ccentre.y,
                height=bheight,
                width=bwidth,
                stroke_width=outer,
                stroke="white",
                fill=None,
                rotation=rotation,
                **kwargs,
            )
            # ---- black section overlay
            Rectangle(
                cx=ccentre.x,
                cy=ccentre.y,
                height=bwidth,
                width=bwidth,
                stroke_width=inner,
                stroke="black",
                fill=None,
                hatches_count=1,
                hatches="d",
                hatches_stroke_width=inner,
                hatches_stroke="black",
                rotation=rotation,
            )
            Rectangle(
                cx=ccentre.x,
                cy=ccentre.y,
                height=bheight,
                width=bwidth,
                stroke_width=inner,
                stroke="black",
                fill=None,
                rotation=rotation,
                **kwargs,
            )

    def mountain(
        self,
        location: str = None,
        label: str = None,
        direction: float = None,
        distance: float = None,
        **kwargs,
    ):
        """Draw Mountain shape at hex location(s).

        Args:
            location (str): grid reference or references for one or more hexagons
            label (str): the cost of the mountain
            direction (float): degrees clockwise from East
            distance (float): distance from hex centre
        """
        from protograf.protos import Triangle

        _locations = self.process_locations(location, "mountain")
        label_size = kwargs.get("label_size", "small")

        for _loc in _locations:
            geo = self.cells.get(_loc)
            ccentre = self.feature_location(geo, direction, distance)
            label_location = kwargs.get("label_location", "below")
            relative_location = self.get_feature_label_placement(label_location)
            lwargs = self.process_label_settings(
                label,
                relative_location,
                self.xxs["XX18_MOUNTAIN_SIDE"] / 2.0,
                label_size,
            )
            lblwargs = {}
            if relative_location in [Placement.ABOVE, Placement.BELOW]:
                lblwargs = lwargs  # only use Rect. label if above/below
            Triangle(
                cx=ccentre.x,
                cy=ccentre.y,
                side=self.xxs["XX18_MOUNTAIN_SIDE"],
                stroke_width=self.stroke_width_xx,
                fill=self.xxs["XX18_MOUNTAIN_FILL"],
                **{**kwargs, **lblwargs},
            )
            # ---- place town-on-track label
            if relative_location not in [Placement.ABOVE, Placement.BELOW]:
                self.place_feature_label(
                    # label=label,  # set in lwargs
                    feature_centre=ccentre,
                    feature_size=0.5 * self.xxs["XX18_MOUNTAIN_SIDE"],
                    place=relative_location,
                    direction=None,
                    distance=None,
                    **lwargs,
                )

    def phase_revenue(
        self,
        location: str = None,
        income: str = None,
        direction: float = None,
        distance: float = None,
        orientation: str = None,
        colors: list = None,
        **kwargs,
    ):
        """Draw a Phase Revenue table at hex location(s).

        Args:
            location (str): grid reference or references for one or more hexagons
            income (str): the phase revenue incomes (two to four values)
            direction (float): degrees clockwise from East
            distance (float): distance from hex centre
            orientation (str):
                the table layout; either vertical (v) or horizontal (h)
            colors (list): the colors to use for the different incomes
        """
        from protograf.protos import Rectangle

        _locations = self.process_locations(location, "phase_revenue")
        if colors:
            if not isinstance(colors, (tuple, list)):
                feedback(
                    f"The phase_revenue setting '{colors}' for {location}"
                    f' must be a list, not "{colors}"',
                    True,
                    True,
                )
            for _colr in colors:
                colrs.get_color(_colr)
            colors_default = False
        else:
            colors = [
                self.xxs["XX18_HEX_YELLOW"],
                self.xxs["XX18_HEX_GREEN"],
                self.xxs["XX18_HEX_BROWN"],
                self.xxs["XX18_HEX_GREY"],
            ]
            colors_default = True
        # ---- determine orientation
        if not orientation:
            if self.orientation == "flat":
                orientation = "horizontal"
            if self.orientation == "pointy":
                orientation = "vertical"
        if not isinstance(orientation, str) or _lower(orientation) not in [
            "v",
            "vertical",
            "h",
            "horizontal",
        ]:
            feedback(
                f'The phase_revenue orientation "{orientation}" is invalid for {_locations};'
                " - use vertical (v) or horizontal (h).",
                True,
                True,
            )
        table_orientation = "V" if _lower(orientation) in ["v", "vertical"] else "H"
        # ---- income and colors
        incomes = tools.split(income, separator=" ", clean=True, no_blanks=True)
        if not incomes or len(incomes) < 2:
            feedback(
                f'The phase_revenue income "{income}" is invalid for {_locations};'
                " - at least two, space-separated values are required.",
                True,
                True,
            )
        if len(incomes) > len(colors):
            feedback(
                f"Each phase_revenue income for {_locations} must have a matching color",
                True,
                True,
            )
        if len(incomes) == 2 and colors_default:
            colors = [self.xxs["XX18_HEX_YELLOW"], self.xxs["XX18_HEX_BROWN"]]
        # ---- table sizes
        box_width = self.xxs["XX18_PHASE_REVENUE_BOX"]
        box_height = self.xxs["XX18_PHASE_REVENUE_BOX"] * 0.8
        if table_orientation == "H":
            offset = box_width * len(incomes) / 2.0
        else:
            offset = box_height * len(incomes) / 2.0

        # ---- draw tables
        for _loc in _locations:
            geo = self.cells.get(_loc)
            ccentre = self.feature_location(geo, direction, distance)
            x1 = (
                ccentre.x - offset
                if table_orientation == "H"
                else ccentre.x - self.xxs["XX18_PHASE_REVENUE_BOX"] / 2.0
            )
            y1 = (
                ccentre.y - offset
                if table_orientation == "V"
                else ccentre.y - self.xxs["XX18_PHASE_REVENUE_BOX"] / 2.0
            )
            x, y = x1, y1
            for key, inc in enumerate(incomes):
                Rectangle(
                    x=x,
                    y=y,
                    height=box_height,
                    width=box_width,
                    fill_stroke=colors[key],
                    label=inc,
                    label_font=self.xxs["XX18_TEXT_FONT"],
                    label_stroke=self.xxs["XX18_TEXT_STROKE"],
                    **kwargs,
                )
                x = x + box_width if table_orientation == "H" else x
                y = y + box_height if table_orientation == "V" else y
            if table_orientation == "H":
                Rectangle(
                    x=x1,
                    y=y1,
                    height=box_height,
                    width=box_width * len(incomes),
                    fill=None,
                    stroke="black",
                    stroke_width=self.stroke_width_xx,
                )
            else:
                Rectangle(
                    x=x1,
                    y=y1,
                    height=box_height * len(incomes),
                    width=box_width,
                    fill=None,
                    stroke="black",
                    stroke_width=self.stroke_width_xx,
                )

    def private(
        self,
        location: str = None,
        direction: float = None,
        distance: float = None,
        location1: str = None,
        direction1: float = None,
        distance1: float = None,
        label: str = None,
        label_location: str = None,
        color: str = None,
        curve: float = None,
        **kwargs,
    ):
        """Draw a Private Railroad at hex location(s).

        Args:
            location (str): grid reference or references for start cell
            direction (float): degrees clockwise from East in start cell
            distance (float): distance from hex centre in start cell
            location1 (str): grid reference or references for end cell
            direction1 (float): degrees clockwise from East in end cell
            distance1 (float): distance from hex centre in end cell
            label (str): the name of the Private Railroad
            label_location (str): the relative location of the label
            color (str): fill color name for the Private Railroad circles
            curve (float): height of the Private Railroad above the horizontal
        """
        from protograf.protos import Circle, Line, text

        _locations_s = self.process_locations(location, "private-start")
        _locations_e = self.process_locations(location1, "private-end")
        private_fill = self.process_color(color, self.xxs["XX18_PRIVATE_FILL"])

        if _locations_s and _locations_e:
            _loc_s = _locations_s[0]
            _loc_e = _locations_e[0]
            geo = self.cells.get(_loc_s)
            geo1 = self.cells.get(_loc_e)
            c_s = self.feature_location(geo, direction, distance)  # start
            c_e = self.feature_location(geo1, direction1, distance1)  # end
            # ---- private label settings
            # above: heading for upper-circle; above: title for lower-circle;
            # left: above line; right: below line;
            pce_heading, pce_title, pcs_heading, pcs_title = "", "", "", ""
            relative_label_location = None
            text_size = kwargs.get("label_size", self.xxs["XX18_TEXT_SMALL"])
            label_size = self.process_text_size(text_size)
            text_offset = self.xxs["XX18_TEXT_SMALL"] / self.units * 0.75
            lwargs = {}
            if label:
                lwargs["font_name"] = self.xxs["XX18_TEXT_FONT"]
                lwargs["font_size"] = label_size
                kwargs["stroke"] = self.xxs["XX18_TEXT_STROKE"]
                lwargs["heading_font"] = self.xxs["XX18_TEXT_FONT"]
                lwargs["heading_size"] = label_size
                kwargs["heading_stroke"] = self.xxs["XX18_TEXT_STROKE"]
                lwargs["title_font"] = self.xxs["XX18_TEXT_FONT"]
                lwargs["title_size"] = label_size
                kwargs["title_stroke"] = self.xxs["XX18_TEXT_STROKE"]

                relative_label_location = self.get_feature_label_placement(
                    label_location
                )
                match relative_label_location:
                    case Placement.LEFT:
                        if c_s.x <= c_e.x:
                            if c_s.y < c_e.y:
                                pcs_heading = label
                            else:
                                pcs_title = label
                        else:
                            if c_s.y > c_e.y:
                                pce_heading = label
                            else:
                                pce_title = label
                    case Placement.RIGHT:
                        if c_s.x >= c_e.x:
                            if c_s.y < c_e.y:
                                pcs_heading = label
                            else:
                                pcs_title = label
                        else:
                            if c_e.y < c_s.y:
                                pce_heading = label
                            else:
                                pce_title = label
                    case Placement.BELOW:
                        text_offset = -1 * text_offset
                    case Placement.ABOVE:
                        pass
                    case _:
                        feedback(
                            f'The label_location "{label_location}" cannot be'
                            " used for a private railroad. Choose from:"
                            ' "above", "below", "left", or "right".',
                            True,
                            True,
                        )

            # ---- private circles (with label?)
            pcs = Circle(
                cxy=c_s,
                radius=self.xxs["XX18_PRIVATE_DIAMETER"] / 2.0,
                fill=private_fill,
                stroke=self.xxs["XX18_PRIVATE_STROKE"],
                stroke_width=self.stroke_width_xx,
                title=pcs_title,
                heading=pcs_heading,
                **lwargs,
            )
            pce = Circle(
                cxy=c_e,
                radius=self.xxs["XX18_PRIVATE_DIAMETER"] / 2.0,
                fill=private_fill,
                stroke=self.xxs["XX18_PRIVATE_STROKE"],
                stroke_width=self.stroke_width_xx,
                title=pce_title,
                heading=pce_heading,
                **lwargs,
            )
            # ---- private line (with label?)
            match relative_label_location:
                case Placement.ABOVE | Placement.BELOW:
                    if pcs.x < pce.x:
                        pleft, pright = pcs, pce
                    else:
                        pleft, pright = pce, pcs
                    Line(
                        links=[pleft, pright],
                        stroke_width=self.stroke_width_xx,
                        centre_shapes=[text(label, **lwargs)],
                        centre_shapes_offset=text_offset,
                        centre_shapes_rotated=True,
                        curve=curve or 0.0,
                        **lwargs,
                    )
                case Placement.RIGHT | Placement.LEFT | None:
                    Line(
                        links=[pcs, pce],
                        stroke_width=self.stroke_width_xx,
                        curve=curve or 0.0,
                        **lwargs,
                    )

    def symbol(
        self,
        location: str = None,
        label: str = None,
        direction: float = None,
        distance: float = None,
        name: str = None,
        **kwargs,
    ):
        """Draw a symbol/shape at hex location(s).

        Args:
            location (str): grid reference or references for one or more hexagons
            label (str): the label for the symbol
            direction (float): degrees clockwise from East
            distance (float): distance from hexagon centre
            name (str): the name of the symbol
        """
        from protograf.protos import Image

        match name:
            case "coal":
                _file = files("protograf").joinpath(f"{XX18_RESOURCES}/coal.svg")
            case "hills":
                _file = files("protograf").joinpath(f"{XX18_RESOURCES}/hills.svg")
            case "desert":
                _file = files("protograf").joinpath(f"{XX18_RESOURCES}/desert.svg")
            case "mine":
                _file = files("protograf").joinpath(f"{XX18_RESOURCES}/mine.svg")
            case "mountains":
                _file = files("protograf").joinpath(f"{XX18_RESOURCES}/mountains.svg")
            case "mountain-silhouette":
                _file = files("protograf").joinpath(
                    f"{XX18_RESOURCES}/mountain-silhouette.svg"
                )
                if not kwargs.get("width"):
                    kwargs["width"] = 5
            case "mountain-silhouette-grey" | "mountain-silhouette-gray":
                _file = files("protograf").joinpath(
                    f"{XX18_RESOURCES}/mountain-silhouette-grey.svg"
                )
                if not kwargs.get("width"):
                    kwargs["width"] = 5
            case "oil":
                _file = files("protograf").joinpath(f"{XX18_RESOURCES}/oil.svg")
            case "port":
                _file = files("protograf").joinpath(f"{XX18_RESOURCES}/port.svg")
            case "river":
                _file = files("protograf").joinpath(f"{XX18_RESOURCES}/river.svg")
            case "swamp":
                _file = files("protograf").joinpath(f"{XX18_RESOURCES}/swamp.svg")
            case "swamps":
                _file = files("protograf").joinpath(f"{XX18_RESOURCES}/swamps.svg")
            case "factory":
                _file = files("protograf").joinpath(f"{XX18_RESOURCES}/factory.svg")
            case "fish":
                _file = files("protograf").joinpath(f"{XX18_RESOURCES}/fish.svg")
            case "flag":
                _file = files("protograf").joinpath(f"{XX18_RESOURCES}/flag.svg")
            case "forest":
                _file = files("protograf").joinpath(f"{XX18_RESOURCES}/forest.svg")
            case "lock":
                _file = files("protograf").joinpath(f"{XX18_RESOURCES}/lock.svg")
            case "noentry":
                _file = files("protograf").joinpath(f"{XX18_RESOURCES}/noentry.svg")
            case "pennant":
                _file = files("protograf").joinpath(f"{XX18_RESOURCES}/pennant.svg")
            case "train":
                _file = files("protograf").joinpath(f"{XX18_RESOURCES}/train.svg")
            case "tree":
                _file = files("protograf").joinpath(f"{XX18_RESOURCES}/tree.svg")
            case "tunnel":
                _file = files("protograf").joinpath(f"{XX18_RESOURCES}/tunnel.svg")

            case _:
                feedback(
                    f"The symbol 'name' property cannot be '{name}';",
                    f" choose from: {XX18_SYMBOL_SET}.",
                    True,
                    True,
                )
        _locations = self.process_locations(location, f"{name} symbol")
        for _loc in _locations:
            geo = self.cells.get(_loc)
            ccentre = self.feature_location(geo, direction, distance)
            label_size = kwargs.get("label_size", "small")
            image_size = 1.0
            label_location = kwargs.get("label_location", "below")
            relative_location = self.get_feature_label_placement(label_location)
            lwargs = self.process_label_settings(
                label,
                relative_location,
                1,
                label_size,
            )
            lblwargs = {}
            if relative_location in [Placement.ABOVE, Placement.BELOW]:
                lblwargs = lwargs  # only use Image label if above/below
            Image(_file, cxy=ccentre, **{**kwargs, **lblwargs})
            if relative_location not in [Placement.ABOVE, Placement.BELOW]:
                self.place_feature_label(
                    # label=label,  # set in lwargs
                    feature_centre=ccentre,
                    feature_size=image_size / 2.0,
                    place=relative_location,
                    direction=None,
                    distance=None,
                    **lwargs,
                )

    def figure(
        self,
        location: str = None,
        direction: float = None,
        distance: float = None,
        position: str = None,
        thing: object = None,
        **kwargs,
    ):
        """Draw a protograf shape at hex location(s).

        Args:
            location (str): grid reference or references for one or more hexagons
            label (str): the label for the symbol
            direction (float): degrees clockwise from East
            distance (float): distance from hex centre
            position (str): hex edge compass reference or references
            thing (object): a protograf shape
        """
        if not isinstance(thing, BaseShape):
            feedback(
                f"The figure 'thing' property cannot be a '{type(thing).__name__}';",
                " it must be protograf Shape.",
                True,
                True,
            )
        _locations = self.process_locations(location, "figure")
        for _loc in _locations:
            geo = self.cells.get(_loc)
            if position is not None:
                _positions = tools.split(position, separator=" ", clean=True)
                for edge in _positions:
                    _, _, mid = self.geo_from_location(geo, edge, "figure")
                    cx = (mid.x + self.margin_left) * globals.units
                    cy = (mid.y + self.margin_top) * globals.units
                    thing.draw(_abs_cx=cx, _abs_cy=cy, use_abs_c=True)
            else:
                ccentre = self.feature_location(geo, direction, distance)
                cx = (ccentre.x + self.margin_left) * globals.units
                cy = (ccentre.y + self.margin_top) * globals.units
                thing.draw(_abs_cx=cx, _abs_cy=cy, use_abs_c=True)
