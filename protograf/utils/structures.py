# -*- coding: utf-8 -*-
"""
Data structures (enum, dataclasses, namedtuples) for protograf
"""

# lib
from collections import namedtuple
from dataclasses import dataclass
from enum import Enum
import logging
from typing import Any, List, NamedTuple

# third-party
from jinja2 import Template

# local
from .constants import MAXIMUM_PAGE_WIDTH, MAXIMUM_PAGE_HEIGHT

log = logging.getLogger(__name__)

# ---- ENUM


class AbstractBoardType(Enum):
    """Constants for each type of Abstract board"""

    GRID = 1
    HEXAGONAL = 2
    TRIANGULAR = 3


class CardFrame(Enum):
    """Constants for types of Card frames"""

    RECTANGLE = 1
    HEXAGON = 2
    CIRCLE = 3


class Corner(Enum):
    """Constants for each corner of an area"""

    TOP_LEFT = 1
    TOP_RIGHT = 2
    BOTTOM_LEFT = 3
    BOTTOM_RIGHT = 4


class DatasetType(Enum):
    """Constants for allowed sources of data"""

    FILE = 1
    DICT = 2
    MATRIX = 3
    IMAGE = 4
    GSHEET = 5


class DirectionGroup(Enum):
    """Constants for groups of directions"""

    CARDINAL = 1
    COMPASS = 2
    HEX_FLAT = 3  # vertex
    HEX_POINTY = 4
    HEX_FLAT_EDGE = 4  # edge
    HEX_POINTY_EDGE = 5
    CIRCULAR = 6
    ORDINAL = 7
    TRIANGULAR = 8
    TRIANGULAR_EDGE = 9
    POLYGONAL = 10
    STAR = 11
    TRIANGULAR_HATCH = 12


class ExportFormat(Enum):
    """Constants for file type being exported"""

    GIF = 1
    PNG = 2
    SVG = 3


class FontStyleType(Enum):
    """Constants for styles of a Font"""

    REGULAR = 1
    BOLD = 2
    ITALIC = 3
    BOLDITALIC = 4


class Placement(Enum):
    """Constants for positions of a label relative to its target"""

    ABOVE = "a"
    ABOVE_LEFT = "al"
    ABOVE_CENTRE = "ac"
    ABOVE_RIGHT = "ar"
    BELOW = "b"
    BELOW_LEFT = "bl"
    BELOW_CENTRE = "bc"
    BELOW_RIGHT = "br"
    LEFT = "l"
    RIGHT = "r"
    OVER = "o"


class RelativeLocation(Enum):
    """Constants for each side of a object"""

    ABOVE = 1
    RIGHT = 2
    LEFT = 3
    BELOW = 4


class HexOrientation(Enum):
    """Constants for a hexagon's upwards orientation"""

    FLAT = 1
    POINTY = 2


class HexOrientationName(Enum):
    """Constants for a hexagon's upwards orientation name"""

    FLAT = "flat"
    POINTY = "pointy"


class HexPathCurve(Enum):
    """Constants for a hexagon's path curve trajectory"""

    FLAT = "flat"
    GENTLE = "gentle"
    TIGHT = "tight"


class TriangleType(Enum):
    """Constants for types of a Triangle"""

    EQUILATERAL = 1
    ISOSCELES = 2
    IRREGULAR = 3


# ---- NAMEDTUPLES

# ---- * ArcSector
# store key Points of an arc
ArcSector = namedtuple(
    "ArcSector",
    ["centre", "start", "end", "clockwise"],
)

# ---- * Bounds
Bounds = namedtuple(
    "Bounds",
    [
        "left",
        "right",
        "bottom",
        "top",
    ],
)

"""
cb_fields = ("fill", "offset_x", "offset_y", "offset_radius")
CardBleed = namedtuple("CardBleed", cb_fields, defaults=(None,) * len(cb_fields))
"""

# ---- * CrossParts
CrossParts = namedtuple(
    "CrossParts",
    ["thickness", "half_thick", "arm", "body", "head"],
)

# track progress of a Deck print (front or back)
DeckPrintState = namedtuple(
    "DeckPrintState",
    [
        "card_count",
        "card_number",
        "copies_done",
        "start_x",  # left-most point of first card
    ],
)

# ---- * GridShape
GridShape = namedtuple(
    "GridShape",
    [
        "label",
        "x",
        "y",
        "shape",
    ],
)

# ---- * GlobalDocument
GlobalDocument = namedtuple(
    "GlobalDocument",
    [
        "archive",
        "base",
        "black",
        "canvas",
        "card_frames",
        "color_model",
        "css",
        "deck",
        "directory",
        "doc_page",
        "document",
        "filename",
        "font_size",
        "margins",
        "page",
        "page_count",
        "paper",
        "units",
        "white",
    ],
)

# ---- * HexGeometry
HexGeometry = namedtuple(
    "HexGeometry",
    [
        "radius",
        "diameter",
        "side",
        "half_side",
        "half_flat",
        "height_flat",
        "z_fraction",
    ],
)

# ---- * HexEdgeResult - use for GridLine edge path
HexEdgeResult = namedtuple(
    "HexEdgeResult",
    [
        "edge",  # compass direction / edge
        "end",  # compass direction / vertex
    ],
)
# ---- * LookupType
LookupType = namedtuple("LookupType", ["column", "lookups"])

# ---- * Link
Link = namedtuple("Link", ["a", "b", "style"])

# ---- * OffsetProperties
OffsetProperties = namedtuple(
    "OffsetProperties",
    [
        "off_x",
        "off_y",
        "delta_x",
        "delta_y",
    ],
)

# ----  PAGEMARGINS
# base margins are in user units
PageMarginsBase = namedtuple(
    "PageMarginsBase",
    [
        "margin",  # default
        "left",
        "right",
        "bottom",
        "top",
        "debug",  # show the margin?
        "units",  # point equivalent of single user unit
        "units_type",  # units name: mm, in, pt
    ],
)


class PageMargins(PageMarginsBase):
    """Page margin's in Points."""

    @property
    def left_u(self):
        """Calculates the margin in point units."""
        return self.units * self.left

    @property
    def right_u(self):
        """Calculates the margin in point units."""
        return self.units * self.right

    @property
    def top_u(self):
        """Calculates the margin in point units."""
        return self.units * self.top

    @property
    def bottom_u(self):
        """Calculates the margin in point units."""
        return self.units * self.bottom


ShapePlace = namedtuple("ShapePlace", ["shape", "rotation"])

Point = namedtuple("Point", ["x", "y"])

PolyGeometry = namedtuple(
    "PolyGeometry", ["x", "y", "radius", "side", "half_flat", "vertices", "sides"]
)

Ray = namedtuple(
    "Ray", ["x", "y", "angle"]
)  # maths term specifing position & direction

ShapeProperties = namedtuple(
    "ShapeProperties",
    [
        "width",
        "color",
        "fill",
        "lineCap",
        "lineJoin",
        "dashes",
        "fill_opacity",
        "stroke_opacity",
        "morph",
        "closePath",
    ],
)

Tetris3D = namedtuple(
    "Tetris3D",
    [
        "inner",
        "outer_tl",
        "outer_br",
        "tribtm",
        "tritop",
    ],
)

UnitProperties = namedtuple(
    "UnitProperties",
    [
        "page_width",
        "page_height",
        "margin_left",
        "margin_right",
        "margin_bottom",
        "margin_top",
        "x",
        "y",
        "cx",
        "cy",
        "height",
        "width",
        "top",
        "radius",
        "diameter",
        "side",
        "length",
        "depth",
        "spacing_x",
        "spacing_y",
        "offset_x",
        "offset_y",
    ],
)

# ---- Parent DATACLASS


@dataclass
class BBox:
    """Spatial bounding box.

    Properties:

    - `tl` is minimum x,y point
    - `br` is maximum x,y point

    Notes:
        * Y-values start at top-left of co-ordinate system
    """

    tl: Point
    br: Point

    @property
    def height(self):
        """Height of Bounding Box."""
        return self.br.y - self.tl.y

    @property
    def width(self):
        """Width of Bounding Box."""
        return self.br.x - self.tl.x


# ---- NAMEDTUPLE CLASS


class AbstractPiece(NamedTuple):
    """Attributes for tracking and displaying a piece for an AbstractGame"""

    col: int | None = None
    row: int | None = None
    name: str | None = None
    shape: object | None = None


class CardBleed(NamedTuple):
    """Attributes for setting bleed color and extent around a Card"""

    fill: Any | None = None
    offset_x: float | None = None
    offset_y: float | None = None
    offset_radius: float | None = None


class ClockGeometry(NamedTuple):
    """Clock-hour locations on the circumference of a Circle"""

    h1: Point | None = None
    h2: Point | None = None
    h3: Point | None = None
    h4: Point | None = None
    h5: Point | None = None
    h6: Point | None = None
    h7: Point | None = None
    h8: Point | None = None
    h9: Point | None = None
    h10: Point | None = None
    h11: Point | None = None
    h12: Point | None = None


class ShapeGeometry(NamedTuple):
    """Key points and spatial attributes of a Shape

    # N = 90, W = 180, S = 270, E = 0
    # NE = 45, NW = 135, SW = 225, SE = 315
    # NNW =
    """

    # points
    centre: Point | None = None
    center: Point | None = None
    c: Point | None = None
    n: Point | None = None
    s: Point | None = None
    e: Point | None = None
    w: Point | None = None
    ne: Point | None = None
    se: Point | None = None
    nw: Point | None = None
    sw: Point | None = None
    nnw: Point | None = None
    nne: Point | None = None
    sse: Point | None = None
    ssw: Point | None = None
    wnw: Point | None = None
    ene: Point | None = None
    ese: Point | None = None
    wsw: Point | None = None
    v: list | None = None
    vertices: list | None = None
    p: Point | None = None
    perbii: list | None = None
    bbox: BBox | None = None
    # lengths
    radius: float | None = None
    r: float | None = None  # alias for radius
    diameter: float | None = None
    side: float | None = None
    length: float | None = None
    width: float | None = None
    wd: float | None = None  # alias for width
    height: float | None = None
    ht: float | None = None  # alias for height
    perimeter: float | None = None
    # other
    area: float | None = None
    sides: int | None = None  # e.g. for a regular Polygon
    # meta
    blank: bool = False  # signals "no Shape drawn here"
    t: str | None = None
    type: str | None = None
    shapetype: str | None = None
    name: str | None = None


class Locale(NamedTuple):
    """Key values and spatial attributes of a Locale

    Note:
        * Typically used for a grid-like or cell location
    """

    col: int | None = None
    row: int | None = None
    x: float | None = None
    y: float | None = None
    xy: Point | None = None
    cxy: Point | None = None
    geo: ShapeGeometry | None = None
    height: float | None = None
    width: float | None = None
    radius: float | None = None
    side: float | None = None
    is_blank: bool = False
    id: int | None = None
    sequence: int | None = None
    corner: bool = False
    label: str | None = None
    page: int | None = None


# ---- DATACLASSES


@dataclass
class DocumentPage:
    """DocumentPage holds settings and properties for pages in a PyMyPDF document"""

    size: tuple  # (width, height) in points; paper => DEFAULT_PAGE_SIZE
    width: float  # user units
    height: float  # user units
    fill: tuple | None  # color (RGB/CYMK); "white"
    grid: float  # grid interval in user units
    grid_dark: float  # dark grid interval in user units
    current: int  # current page number (from 0 on)
    gallery: tuple = (MAXIMUM_PAGE_WIDTH, MAXIMUM_PAGE_HEIGHT)  # maximum extent in pts


@dataclass
class Perbis:
    """Perbis is the centre of an edge of a Shape"""

    point: Point
    direction: str
    v1: Point
    v2: Point
    compass: float
    angle: float


@dataclass
class Radius:
    """Radius is the line from centre to circumference enclosing a Shape"""

    point: Point
    direction: str
    compass: float
    angle: float


@dataclass
class SectorBand:
    """Defining geometry for either a Sector or Annular Sector.

    Properties:

    - `angle_start` is the angle in degrees (anti-clocwkise from east) of start radius
    - `angle_width` is the width angle in degrees of the shape
    - `radius_inner` is length of the radius of the outer bounding line
    - `radius_outer` is length of the radius of the inner bounding line (Annular only)
    - `centre` is the centre point from whch radii lines are drawn
    """

    angle_start: float | None = None
    angle_width: float | None = None
    radius_inner: float | None = None  # Annular Sector (aka "Band") only
    radius_outer: float | None = None
    centre: Point | None = None


# wrapper around a jinja Template to support operations on an Template output
@dataclass
class TemplatingType:
    """Support dynamic object creation from a jinja Template"""

    template: Template
    function: object
    members: List


@dataclass
class Vertex:
    """Vertex is a named point corresponding to a vertex on a Shape"""

    point: Point
    direction: str


@dataclass
class XXTile:
    """Defining properties for an 18xx-series game hexagonal tile

    Properties:

    - id (str): unique identifier for the tile (usually a number)
    - existing (str): unique identifier for existing/pre-defined tile (usually a number)
    - copies (int): how many should be created
    - fill (str): primary fill color for the hexagon (defaults to XX18 tile yellow)
    - features (list): list of strings, each containing the details for a
      different feature
    """

    id: str | None = "1"
    existing: str | None = None
    copies: int | None = 1
    fill: str | None = "xtyellow"
    features: list | None = None


@dataclass
class VirtualHex:
    """VirtualHex is an identified Hex in a HexHexLocations array"""

    centre: Point
    id: int
    ring: int
    counter: int
    spine: int
    zone: str
    orientation: HexOrientation


# ---- "FIXED" DICT

# ---- * Travel outcomes for GridLine edges
HEX_FLAT_EDGE_TRAVEL = {  # startpoint / direction => result
    # travel across edge of a hex
    ("ne", "w"): HexEdgeResult(edge="n", end="nw"),
    ("ne", "ne"): HexEdgeResult(edge="se", end="nw"),
    ("ne", "se"): HexEdgeResult(edge="ne", end="e"),
    ("e", "nw"): HexEdgeResult(edge="ne", end="ne"),
    ("e", "e"): HexEdgeResult(edge="n", end="ne"),
    ("e", "sw"): HexEdgeResult(edge="s", end="se"),
    ("se", "ne"): HexEdgeResult(edge="se", end="e"),
    ("se", "se"): HexEdgeResult(edge="sw", end="sw"),
    ("se", "w"): HexEdgeResult(edge="s", end="sw"),
    ("sw", "e"): HexEdgeResult(edge="s", end="se"),
    ("sw", "nw"): HexEdgeResult(edge="sw", end="w"),
    ("sw", "sw"): HexEdgeResult(edge="se", end="se"),
    ("w", "w"): HexEdgeResult(edge="n", end="nw"),
    ("w", "ne"): HexEdgeResult(edge="nw", end="nw"),
    ("w", "se"): HexEdgeResult(edge="sw", end="sw"),
    ("nw", "e"): HexEdgeResult(edge="n", end="ne"),
    ("nw", "nw"): HexEdgeResult(edge="ne", end="ne"),  # odd cols; travel up&left
    ("nw", "sw"): HexEdgeResult(edge="nw", end="w"),
    # travel across middle of a hex
    ("nw", "ne"): HexEdgeResult(edge="-", end="ne"),
    ("nw", "w"): HexEdgeResult(edge="-", end="w"),
    ("nw", "se"): HexEdgeResult(edge="-", end="se"),
    ("ne", "nw"): HexEdgeResult(edge="-", end="nw"),
    ("ne", "e"): HexEdgeResult(edge="-", end="e"),
    ("ne", "sw"): HexEdgeResult(edge="-", end="sw"),
    ("sw", "ne"): HexEdgeResult(edge="-", end="ne"),
    ("sw", "se"): HexEdgeResult(edge="-", end="se"),
    ("sw", "w"): HexEdgeResult(edge="-", end="w"),
    ("w", "nw"): HexEdgeResult(edge="-", end="nw"),
    ("w", "sw"): HexEdgeResult(edge="-", end="sw"),
    ("w", "e"): HexEdgeResult(edge="-", end="e"),
    ("e", "ne"): HexEdgeResult(edge="-", end="ne"),
    ("e", "se"): HexEdgeResult(edge="-", end="se"),
    ("e", "w"): HexEdgeResult(edge="-", end="w"),
    ("se", "sw"): HexEdgeResult(edge="-", end="sw"),
    ("se", "nw"): HexEdgeResult(edge="-", end="nw"),
    ("se", "e"): HexEdgeResult(edge="-", end="e"),
}
