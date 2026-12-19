# -*- coding: utf-8 -*-
"""
Base shape class for protograf
"""

# lib
import copy
from enum import Enum
import functools
import json
import io
import logging
import math
import os
from pathlib import Path, PosixPath
from sys import platform
from urllib.parse import urlparse

# third party
import cairosvg
import jinja2
from jinja2.environment import Template
import requests
from PIL import Image, UnidentifiedImageError
import pymupdf
from pymupdf import (
    Document as muDocument,
    Font as muFont,
    Matrix,
    Point as muPoint,
    Page as muPage,
    Rect as muRect,
    Shape as muShape,
)
from pymupdf import (
    TEXT_ALIGN_CENTER,
    TEXT_ALIGN_RIGHT,
    TEXT_ALIGN_JUSTIFY,
    TEXT_ALIGN_LEFT,
)

# local
from protograf.utils import colrs, geoms, imaging, tools, support
from protograf.utils.tools import _lower
from protograf.utils.constants import (
    CACHE_DIRECTORY,
    CMYK_DEBUG_COLOR,
    RGB_DEBUG_COLOR,
    DEFAULT_FONT,
    DEFAULT_MARGIN_SIZE,
    DEFAULT_PAGE_SIZE,
    GRID_SHAPES_WITH_CENTRE,
)
from protograf.globals import unit
from protograf.utils.messaging import feedback
from protograf.utils.structures import (
    Bounds,
    DirectionGroup,
    GridShape,
    OffsetProperties,
    Point,
    LookupType,
    ShapeGeometry,
    TemplatingType,
    UnitProperties,
)
from protograf import globals

log = logging.getLogger(__name__)

DEBUG = False
WIDTH = 0.1


def get_cache(**kwargs):
    """Get and/or set a cache directory for to save file images."""
    default_cache = Path(Path.home(), CACHE_DIRECTORY, "images")
    default_cache.mkdir(parents=True, exist_ok=True)
    cache_directory = kwargs.get("cache_directory", str(default_cache))
    if not os.path.exists(cache_directory):
        feedback(
            "Unable to create or find the cache directory:" f" {str(cache_directory)}",
            True,
        )
    return cache_directory


class BaseCanvas:
    """Wrapper/extension for a PyMuPDF Page."""

    def __init__(
        self,
        document: muDocument,
        paper: str | None = None,  # e.g. "A4", "Letter"
        defaults: dict = None,
        **kwargs,
    ):
        """Create self.doc_page as Page-equivalent."""
        self.jsonfile = kwargs.get("defaults", None)
        self.document = document
        self.doc_page = None
        self.defaults = {}
        # print(f"### {kwargs=}")
        # ---- setup defaults
        if self.jsonfile:
            try:
                with open(self.jsonfile) as data_file:
                    self.defaults = json.load(data_file)
            except (IOError, ValueError):
                filepath = tools.script_path()
                _jsonfile = os.path.join(filepath, self.jsonfile)
                try:
                    with open(_jsonfile) as data_file:
                        self.defaults = json.load(data_file)
                except (IOError, ValueError):
                    feedback(
                        f'Unable to find or load the file "{self.jsonfile}"'
                        f' - also checked in "{filepath}".',
                        True,
                    )
        # ---- override file defaults with BaseCanvas kwargs
        if kwargs:
            _kwargs = kwargs.get("kwargs", [])
            for kwarg in _kwargs:
                self.defaults[kwarg] = _kwargs[kwarg]
            # print(f"### {self.defaults=}")
        # ---- constants
        self.default_length = 1
        self.show_id = False
        # ---- general
        self.shape = None
        self.shape_id = None
        self.common = None
        self.sequence = self.defaults.get("sequence", [])  # e.g. card numbers
        self.data = []  # list of list data (direct or load from file e.g. CSV)
        self.dataset = []  # list of dict data (loaded from file)
        self.members = []  # card IDs, of which current card is a member
        self.bbox = None
        self._objects = None
        self.kwargs = kwargs
        self.run_debug = False
        _units = self.defaults.get("units", unit.cm)
        self.units = support.to_units(_units)
        # print(f'### {self.units=} {self.defaults=} {self.defaults.get("margin")=}')
        self.page_number = None
        # ---- paper
        _default_paper = globals.paper if globals.paper else DEFAULT_PAGE_SIZE
        _paper = paper or self.defaults.get("paper", _default_paper)
        if isinstance(_paper, tuple) and len(_paper) == 2:
            self.paper = _paper
        else:
            try:
                self.paper = pymupdf.paper_size(_paper)  # (width, height) in points
                if self.paper == (-1, -1):  # pymupdf fallback ...
                    raise ValueError
            except Exception:
                feedback(f"Unable to use {_paper} as paper size!", True)
        # ---- paper size overrides
        self.paper_width = self.defaults.get("paper_width", self.paper[0])
        self.paper_height = self.defaults.get("paper_height", self.paper[1])
        # ---- paper size in units & margins
        self.page_width = self.paper[0] / self.units  # user-units e.g. cm
        self.page_height = self.paper[1] / self.units  # user-units e.g. cm
        _default_margin = (
            globals.margins.margin if globals.margins else DEFAULT_MARGIN_SIZE
        )
        self.margin = self.defaults.get("margin", _default_margin / self.units)
        # print(f"###BaseCanvas {self.page_height=} {self.page_width=} {self.margin=} {self.units=}")
        self.margin_top = self.defaults.get("margin_top", self.margin)
        self.margin_bottom = self.defaults.get("margin_bottom", self.margin)
        self.margin_left = self.defaults.get("margin_left", self.margin)
        self.margin_right = self.defaults.get("margin_right", self.margin)
        # ---- sizes
        self.row = self.defaults.get("row", None)
        self.col = self.defaults.get("col", self.defaults.get("column", None))
        self.side = self.defaults.get("side", 1.0)  # square,rhombus,tri
        self.height = self.defaults.get("height", 1.0)
        self.width = self.defaults.get("width", 1.0)
        self.thickness = self.defaults.get("thickness", None)  # cross
        self.top = self.defaults.get("width", self.width * 0.5)
        self.depth = self.defaults.get("depth", self.side)  # diamond
        self.scaling = self.defaults.get("scaling", None)  # SVG; snail
        self.dot_width = self.defaults.get("dot_width", 3.0)  # points
        # ---- positions
        self.x = self.defaults.get("x", self.defaults.get("left", 1.0))
        self.y = self.defaults.get("y", self.defaults.get("top", 1.0))
        self.xy = self.defaults.get("xy", Point(self.x, self.y))
        self.cx = self.defaults.get("cx", None)  # NB! not 0; needed for internal check
        self.cy = self.defaults.get("cy", None)  # NB! not 0; needed for internal check
        self.cxy = self.defaults.get("cxy", None)
        self.ptl = self.defaults.get("ptl", None)  # top-left Point
        self.ptr = self.defaults.get("ptr", None)  # top-right Point
        self.pbl = self.defaults.get("pbl", None)  # bottom-left Point
        self.pbr = self.defaults.get("pbr", None)  # bottom-right Point
        # ---- to be calculated ...
        self.area = None
        self.vertexes = []
        # ---- repeats
        self.fill_pattern = self.defaults.get("fill_pattern", None)
        self.repeat = self.defaults.get("repeat", True)
        self.interval = self.defaults.get("interval", 0)
        self.interval_x = self.defaults.get("interval_x", self.interval)
        self.interval_y = self.defaults.get("interval_y", self.interval)
        # ---- rotation / position /elevation
        self.rotation = self.defaults.get("rotation", 0.0)  # degrees
        self.rotation_point = self.defaults.get("rotation_point", "centre")
        self.direction = self.defaults.get("direction", "north")
        self.position = self.defaults.get("position", None)
        self.flip = self.defaults.get("flip", None)  # north/south
        self.elevation = self.defaults.get("elevation", "horizontal")
        self.facing = self.defaults.get("facing", "out")  # out/in
        # ---- fill color
        fill = (
            self.defaults.get("fill", self.defaults.get("fill_color")) or globals.white
        )
        self.fill_transparency = self.defaults.get(
            "fill_transparency", 1
        )  # NOT transparent
        self.fill = colrs.get_color(fill)
        self.fill_stroke = self.defaults.get("fill_stroke", None)
        self.stroke_fill = self.defaults.get("stroke_fill", None)  # alias
        # ---- stroke
        stroke = (
            self.defaults.get("stroke", self.defaults.get("stroke_color"))
            or globals.black
        )
        self.stroke = colrs.get_color(stroke)
        self.stroke_width = self.defaults.get("stroke_width", WIDTH)
        self.stroke_width_border = self.defaults.get("stroke_width_border", None)
        # use for pymupdf lineCap: 0 = line ends in sharp edge; 1 = semi-circle at end
        self.stroke_ends = self.defaults.get("stroke_ends", None)
        self.stroke_transparency = self.defaults.get(
            "stroke_transparency", 1
        )  # NOT transparent
        self.outline = self.defaults.get("outline", None)
        self.outlined = self.defaults.get("outlined", False)
        # ---- overwrite fill & stroke
        if self.stroke_fill:  # alias
            self.stroke = self.stroke_fill
            self.fill = self.stroke_fill
        if self.fill_stroke:
            self.stroke = self.fill_stroke
            self.fill = self.fill_stroke
        # ---- debug color & transparency
        DEBUG_COLOR = (
            CMYK_DEBUG_COLOR if globals.color_model == "CMYK" else RGB_DEBUG_COLOR
        )
        debug_color = self.defaults.get("debug_color", DEBUG_COLOR)
        self.debug_color = colrs.get_color(debug_color)
        self.transparency = self.defaults.get("transparency", 1)  # NOT transparent
        # ---- font
        self.font_name = self.defaults.get("font_name", DEFAULT_FONT)
        self.font_file = self.defaults.get("font_file", None)
        self.font_size = self.defaults.get("font_size", 12.0)
        self.font_style = self.defaults.get("font_style", None)
        self.font_directory = self.defaults.get("font_directory", None)
        self.style = self.defaults.get("style", None)  # HTML/CSS style
        self.wrap = self.defaults.get("wrap", False)
        self.align = self.defaults.get("align", "centre")  # centre,left,right,justify
        self.valign = self.defaults.get("valign", None)  # centre(middle),top,bottom
        self._alignment = TEXT_ALIGN_LEFT  # see to_alignment()
        # ---- icon font
        self.icon_font_name = self.defaults.get("font_name", DEFAULT_FONT)
        self.icon_font_file = self.defaults.get("font_file", None)
        self.icon_font_size = self.defaults.get("font_size", None)
        self.icon_font_style = self.defaults.get("font_style", None)
        # ---- grid cut marks
        self.grid_marks = self.defaults.get("grid_marks_marks", False)
        grid_marks_stroke = self.defaults.get("grid_marks_stroke", "gray")
        self.grid_marks_ends = self.defaults.get("grid_marks_ends", None)
        self.grid_marks_stroke = colrs.get_color(grid_marks_stroke)
        self.grid_marks_stroke_width = self.defaults.get(
            "grid_marks_stroke_width", self.stroke_width
        )
        self.grid_marks_transparency = self.defaults.get("grid_marks_transparency", 1.0)
        self.grid_marks_length = self.defaults.get(
            "grid_marks_length", 0.85
        )  # 1/3 inch
        self.grid_marks_offset = self.defaults.get("grid_marks_offset", 0.0)
        self.grid_marks_dotted = self.defaults.get("grid_marks_dotted", False)
        self.grid_marks_style = self.defaults.get("grid_marks_style", "edge")
        # ---- pin lines (at hexagon vertices)
        self.pins = self.defaults.get("pins_marks", False)
        pins_stroke = self.defaults.get("pins_stroke", "gray")
        self.pins_ends = self.defaults.get("pins_ends", None)
        self.pins_stroke = colrs.get_color(pins_stroke)
        self.pins_stroke_width = self.defaults.get(
            "pins_stroke_width", 2 * self.stroke_width
        )
        self.pins_transparency = self.defaults.get("pins_transparency", 1.0)
        self.pins_length = self.defaults.get("pins_length", 0.318)  # 1/8 inch
        self.pins_offset = self.defaults.get("pins_offset", 0.0)
        self.pins_dotted = self.defaults.get("pins_dotted", False)
        # self.pins_style = self.defaults.get("pins_style", "edge")
        # ---- line style
        self.line_stroke = self.defaults.get("line_stroke", WIDTH)
        self.line_width = self.defaults.get("line_width", self.stroke_width)
        self.line_ends = self.defaults.get("line_ends", None)
        self.dotted = self.defaults.get("dotted", self.defaults.get("dotted", False))
        self.dashed = self.defaults.get("dashed", None)
        # ---- order  (hex, circle, rect)
        self.order_all = self.defaults.get("order_all", None)
        self.order_first = self.defaults.get("order_first", None)
        self.order_last = self.defaults.get("order_last", None)
        # ---- attrs  (hex, circle, rect)
        self.calculated_left = self.defaults.get("calculated_left", None)
        self.calculated_top = self.defaults.get("calculated_top", None)
        self.grid = self.defaults.get("grid", None)
        self.coord_text = self.defaults.get("coord_text", None)
        # ---- text: base
        self.text = self.defaults.get("text", "")
        self.text_size = self.defaults.get("text_size", self.font_size)
        text_stroke = self.defaults.get("text_stroke", self.stroke)
        self.text_stroke = colrs.get_color(text_stroke)
        self.text_stroke_width = self.defaults.get("text_stroke_width", 0.05)  # pymu
        self.invisible = self.defaults.get("invisible", False)
        # ---- text: label
        self.label = self.defaults.get("label", "")
        self.label_size = self.defaults.get("label_size", self.font_size)
        self.label_font = self.defaults.get("label_font", self.font_name)
        label_stroke = self.defaults.get("label_stroke", self.stroke)
        self.label_stroke = colrs.get_color(label_stroke)
        self.label_stroke_width = self.defaults.get(
            "label_stroke_width", self.stroke_width
        )
        self.label_align = self.defaults.get(
            "label_align", "centre"
        )  # centre,left,right,justify
        self.label_transparency = self.defaults.get("label_transparency", 1.0)
        self.label_mx = self.defaults.get("label_mx", 0.0)
        self.label_my = self.defaults.get("label_my", 0.0)
        self.label_rotation = self.defaults.get("label_rotation", 0.0)
        # ---- text: title
        self.title = self.defaults.get("title", "")
        self.title_size = self.defaults.get("title_size", self.font_size)
        self.title_font = self.defaults.get("title_font", self.font_name)
        title_stroke = self.defaults.get("title_stroke", self.stroke)
        self.title_stroke = colrs.get_color(title_stroke)
        self.title_stroke_width = self.defaults.get(
            "title_stroke_width", self.stroke_width
        )
        self.title_transparency = self.defaults.get("title_transparency", 1.0)
        self.title_mx = self.defaults.get("title_mx", 0.0)
        self.title_my = self.defaults.get("title_my", 0.0)
        self.title_rotation = self.defaults.get("title_rotation", 0.0)
        # ---- text: heading
        self.heading = self.defaults.get("heading", "")
        self.heading_size = self.defaults.get("heading_size", self.font_size)
        self.heading_font = self.defaults.get("heading_font", self.font_name)
        heading_stroke = self.defaults.get("heading_stroke", self.stroke)
        self.heading_stroke = colrs.get_color(heading_stroke)
        self.heading_stroke_width = self.defaults.get(
            "heading_stroke_width", self.stroke_width
        )
        self.heading_transparency = self.defaults.get("heading_transparency", 1.0)
        self.heading_mx = self.defaults.get("heading_mx", 0.0)
        self.heading_my = self.defaults.get("heading_my", 0.0)
        self.heading_rotation = self.defaults.get("heading_rotation", 0.0)
        # ---- text box (wrap/HTML)
        self.leading = self.defaults.get("leading", self.font_size)
        self.transform = self.defaults.get("transform", None)
        self.html = self.defaults.get("html", False)
        self.css = self.defaults.get("css", None)
        # ---- polyomino / text outline
        self.outline_stroke = self.defaults.get("outline_stroke", None)
        self.outline_width = self.defaults.get("outline_width", 0.0)
        self.outline_dashed = self.defaults.get("outline_dashed", None)
        self.outline_dotted = self.defaults.get("outline_dotted", False)
        self.outline_transparency = self.defaults.get("outline_transparency", 1.0)
        # if self.outlined:
        #     self.stroke = self.outline_stroke
        #     self.fill = None
        self.blank_fill = self.defaults.get("blank_fill", None)
        self.blank_stroke = self.defaults.get("blank_stroke", None)
        # ---- text box rectangle
        self.box_fill = self.defaults.get("box_fill", None)
        self.box_stroke = self.defaults.get("box_stroke", None)
        self.box_stroke_width = self.defaults.get("box_stroke_width", 0.0)
        self.box_stroke_transparency = self.defaults.get("box_stroke_transparency", 1.0)
        self.box_dashed = self.defaults.get("box_dashed", None)
        self.box_dotted = self.defaults.get("box_dotted", False)
        self.box_transparency = self.defaults.get("box_transparency", 1.0)
        # ---- image / file
        self.source = self.defaults.get("source", None)  # file or http://
        self.cache_directory = None  # should be a pathlib.Path object
        self.sliced = ""
        self.align_vertical = self.defaults.get("align_vertical", None)
        self.align_horizontal = self.defaults.get("align_horizontal", None)
        self.image_location = None
        self.operation = None  # operation on image
        self.auto_frame = self.defaults.get("auto_frame", None)
        # ---- line / ellipse / bezier / sector / polygon / pod
        self.length = self.defaults.get("length", self.default_length)
        self.angle = self.defaults.get("angle", 0.0)  # also triangle
        self.angle_width = self.defaults.get("angle_width", 90.0)
        self.angle_start = self.defaults.get("angle_start", 0.0)
        # ---- chord
        self.angle_1 = self.defaults.get("angle1", 0.0)
        # ---- arc / sector
        self.filled = self.defaults.get("filled", False)
        # ---- arrow shape: head and tail
        self.points_offset = self.defaults.get("points_offset", 0.0)
        self.head_height = self.defaults.get("head_height", self.height)
        self.head_width = self.defaults.get("head_width", 2.0 * self.width)
        self.tail_width = self.defaults.get("tail_width", 0.0)  # adjusted in ArrowShape
        self.tail_notch = self.defaults.get("tail_notch", 0.0)
        # ---- arrowhead (on-a-line)
        self.arrow = self.defaults.get("arrow", False)
        self.arrow_double = self.defaults.get("arrow_double", False)
        self.arrow_style = self.defaults.get("arrow_style", None)
        self.arrow_position = self.defaults.get("arrow_position", None)  # 1 => end
        self.arrow_width = self.defaults.get("arrow_width", None)
        self.arrow_height = self.defaults.get("arrow_height", None)
        self.arrow_stroke = self.defaults.get(
            "arrow_stroke", None
        )  # see draw_arrowhead()
        self.arrow_fill = self.defaults.get("arrow_fill", None)  # see draw_arrowhead()
        # ---- polyline / polyshape
        self.snail = self.defaults.get("snail", None)
        self.x_c = self.defaults.get("x_c", None)
        self.y_c = self.defaults.get("y_c", None)
        # ---- line
        self.curve = self.defaults.get("curve", 0.0)
        # ---- line / bezier
        self.x_1 = self.defaults.get("x1", 0.0)
        self.y_1 = self.defaults.get("y1", 0.0)
        self.xy1 = self.defaults.get("xy1", None)  # will be set by BaseShape
        # ---- line / hex
        self.links = self.defaults.get("links", None)
        self.links_style = self.defaults.get("links_style", None)
        # ---- bezier
        self.x_2 = self.defaults.get("x2", 1.0)
        self.y_2 = self.defaults.get("y2", 1.0)
        self.x_3 = self.defaults.get("x3", 1.0)
        self.y_3 = self.defaults.get("y3", 1.0)
        # ---- pod
        self.dx_1 = self.defaults.get("dx1", None)
        self.dy_1 = self.defaults.get("dy1", None)
        self.dx_2 = self.defaults.get("dx2", None)
        self.dy_2 = self.defaults.get("dy2", None)
        # ---- pod / domino
        self.centre_line = self.defaults.get("centre_line", False)
        self.centre_line_stroke = self.defaults.get("centre_line_stroke", self.stroke)
        self.centre_line_stroke_width = self.defaults.get(
            "centre_line_stroke_width", self.stroke_width
        )
        self.centre_line_transparency = self.defaults.get(
            "centre_line_transparency", 1.0
        )
        self.centre_line_length = self.defaults.get("centre_line_length", 0.5)
        self.centre_line_dotted = self.defaults.get("centre_line_dotted", self.dotted)
        self.centre_line_dashed = self.defaults.get("centre_line_dashed", self.dashed)
        self.centre_line_ends = self.defaults.get("centre_line_ends", self.line_ends)
        # ---- rectangle / card
        self.rounding = self.defaults.get("rounding", 0.0)
        self.rounded = self.defaults.get("rounded", False)  # also line end
        self.notch = self.defaults.get("notch", 0.0)
        self.notch_directions = self.defaults.get("notch_directions", "sw nw ne se")
        self.notch_x = self.defaults.get("notch_x", 0.0)
        self.notch_y = self.defaults.get("notch_y", 0.0)
        self.notch_style = self.defaults.get("notch_style", "snip")
        self.chevron = self.defaults.get("chevron", "")
        self.chevron_height = kwargs.get("chevron_height", 0.0)
        self.corners = self.defaults.get("corners", 0.0)
        self.corners_directions = self.defaults.get("corners_directions", "sw nw ne se")
        self.corners_x = self.defaults.get("corners_x", 0.0)
        self.corners_y = self.defaults.get("corners_y", 0.0)
        self.corners_style = self.defaults.get("corners_style", "line")
        self.corners_stroke = self.defaults.get("corners_stroke", self.stroke)
        self.corners_fill = self.defaults.get("corners_fill", self.fill)
        self.corners_stroke_width = self.defaults.get(
            "corners_stroke_width", self.stroke_width
        )
        self.corners_ends = self.defaults.get("corners_ends", self.line_ends)
        self.corners_dots = self.defaults.get("corners_dots", None)
        self.corners_dashed = self.defaults.get("corners_dashed", None)  # ---- OTHER

        self.peaks = kwargs.get("peaks", [])
        self.peaks_dict = {}
        self.prows = kwargs.get("prows", [])
        self.prows_dict = {}
        self.borders = kwargs.get("borders", [])
        self.borders_header = kwargs.get("borders_header", [])
        self.borders_footer = kwargs.get("borders_footer", [])
        self.rounded_radius = self.defaults.get(
            "rounded_radius", 0.05
        )  # fraction of smallest side
        # ---- slices (rect, rhombus, hex, circle)
        self.slices = self.defaults.get("slices", [])
        self.slices_fractions = self.defaults.get("slices_fractions", [])
        self.slices_angles = self.defaults.get("slices_angles", [])
        self.slices_line = self.defaults.get("slices_line", 0.0)
        self.slices_line_mx = self.defaults.get("slices_line_mx", 0.0)
        self.slices_line_my = self.defaults.get("slices_line_my", 0.0)
        self.slices_stroke = self.defaults.get("slices_stroke", None)
        self.slices_transparency = self.defaults.get(
            "slices_transparency", 1
        )  # NOT transparent
        self.slices_ends = self.defaults.get("slices_ends", None)
        self.slices_stroke_width = self.defaults.get("slices_stroke_width", None)
        self.slices_stroke_transparency = self.defaults.get(
            "slices_stroke_transparency", 1.0
        )
        self.slices_reverse = self.defaults.get("slices_reverse", False)
        self.slices_dashed = self.defaults.get("slices_dashed", None)
        self.slices_dotted = self.defaults.get("slices_dotted", False)
        # ---- stadium
        self.edges = self.defaults.get("edges", "E W")
        # ---- table layout
        self.padding = self.defaults.get("padding", 0.0)  # inside cells
        # ---- grid layout
        self.grid = None  # some Shapes can auto-generate a GridShape; some load one
        self.rows = self.defaults.get("rows", 0)
        self.cols = self.defaults.get("cols", self.defaults.get("columns", 0))
        self.offset = self.defaults.get("offset", 0.0)  # from margin
        self.offset_x = self.defaults.get("offset_x", self.offset)
        self.offset_y = self.defaults.get("offset_y", self.offset)
        self.spacing = self.defaults.get("spacing", 0.0)  # between cards
        self.spacing_x = self.defaults.get("spacing_x", self.spacing)
        self.spacing_y = self.defaults.get("spacing_y", self.spacing)
        self.grouping = self.defaults.get("grouping", 1)  # no. of cards in a set
        self.grouping_rows = self.defaults.get("grouping_rows", self.grouping)
        self.grouping_cols = self.defaults.get("grouping_cols", self.grouping)
        self.lines = self.defaults.get("lines", "all")  # which direction to draw
        self.margin_fit = self.defaults.get("margin_fit", True)  # respect margin?
        # ---- frame
        self.frame = self.defaults.get("frame", "rectangle")
        self.frame_stroke = self.defaults.get("frame_stroke", self.stroke)
        self.frame_stroke_transparency = self.defaults.get(
            "frame_stroke_transparency", 1.0
        )
        self.frame_fill = self.defaults.get("frame_fill", None)
        self.frame_width = self.defaults.get("frame_width", self.stroke_width)
        self.frame_dotted = self.defaults.get("frame_dotted", False)
        self.frame_dashed = self.defaults.get("frame_dashed", None)  # ---- OTHER
        self.frame_transparency = self.defaults.get("frame_transparency", 1.0)
        # use for pymupdf lineCap: 0 = line ends in sharp edge; 1 = semi-circle at end
        self.frame_ends = self.defaults.get("frame_ends", None)
        # ---- HexHex grid
        self.rings = self.defaults.get("rings", 1)
        self.locations = self.defaults.get("locations", None)
        self.ranges = self.defaults.get("ranges", None)
        self.shapes = None
        self.gridlines = self.defaults.get("gridlines", False)
        self.gridlines_stroke = self.defaults.get("gridlines_stroke", self.stroke)
        self.gridlines_fill = self.defaults.get("gridlines_fill", None)
        self.gridlines_ends = self.defaults.get("gridlines_ends", None)
        self.gridlines_stroke_width = self.defaults.get(
            "gridlines_stroke_width", self.stroke_width
        )
        self.gridlines_stroke_transparency = self.defaults.get(
            "gridlines_stroke_transparency", 1.0
        )
        self.gridlines_transparency = self.defaults.get("gridlines_transparency", 1.0)
        self.gridlines_dotted = self.defaults.get("gridlines_dotted", False)
        self.gridlines_dashed = self.defaults.get("gridlines_dashed", None)
        # ---- circle / star / polygon
        self.diameter = self.defaults.get("diameter", 1)
        self.radius = self.defaults.get("radius", self.diameter / 2.0)
        self.vertices = self.defaults.get("vertices", 5)
        self.sides = self.defaults.get("sides", 6)
        self.points = self.defaults.get("points", [])
        self.steps = self.defaults.get("steps", [])
        self.x_c = self.defaults.get("xc", 0.0)
        self.y_c = self.defaults.get("yc", 0.0)
        # ---- star
        self.rays = self.defaults.get("rays", 5)
        self.inner_fraction = self.defaults.get("inner_fraction", 0.5)
        self.show_radii = self.defaults.get("show_radii", False)
        # ---- radii (circle, hex, rect, polygon)
        self.radii = self.defaults.get("radii", [])
        self.radii_stroke = self.defaults.get("radii_stroke", self.stroke)
        self.radii_stroke_width = self.defaults.get(
            "radii_stroke_width", self.stroke_width
        )
        self.radii_transparency = self.defaults.get("radii_transparency", 1.0)
        self.radii_length = self.defaults.get(
            "radii_length", None
        )  # default: circle radius
        self.radii_offset = self.defaults.get("radii_offset", 0.0)
        self.radii_label = self.defaults.get("radii_label", None)
        self.radii_labels = self.defaults.get("radii_labels", "")
        self.radii_labels_size = self.defaults.get("radii_labels_size", self.font_size)
        self.radii_labels_font = self.defaults.get("radii_labels_font", self.font_name)
        radii_labels_stroke = self.defaults.get("radii_labels_stroke", self.stroke)
        self.radii_labels_stroke = colrs.get_color(radii_labels_stroke)
        self.radii_labels_stroke_width = self.defaults.get(
            "radii_labels_stroke_width", self.stroke_width
        )
        self.radii_labels_transparency = self.defaults.get(
            "radii_labels_transparency", 1.0
        )
        self.radii_labels_rotation = self.defaults.get("radii_labels_rotation", 0.0)
        self.radii_labels_my = self.defaults.get("radii_labels_my", 0.0)
        self.radii_labels_mx = self.defaults.get("radii_labels_mx", 0.0)
        self.radii_ends = self.defaults.get("radii_ends", None)
        self.radii_dotted = self.defaults.get("radii_dotted", self.dotted)
        self.radii_dashed = self.defaults.get("radii_dashed", self.dashed)
        self.radii_wave_style = self.defaults.get("radii_wave_style", None)
        self.radii_wave_height = self.defaults.get("radii_wave_height", 0.0)
        # ---- stripes (circle, hex, rect)
        self.stripes = self.defaults.get("stripes", 0)
        self.stripes_directions = self.defaults.get(
            "stripes_directions", "n"
        )  # compass for hex; angle for circle
        self.stripes_fill = self.defaults.get("stripes_fill", self.fill)
        self.stripes_flush = self.defaults.get("stripes_flush", False)
        self.stripes_stroke = self.defaults.get("stripes_stroke", self.stroke)
        self.stripes_stroke_width = self.defaults.get(
            "stripes_stroke_width", self.stroke_width
        )
        self.stripes_transparency = self.defaults.get(
            "stripes_transparency", 1
        )  # NOT transparent
        self.stripes_stroke_transparency = self.defaults.get(
            "stripes_stroke_transparency", 1.0
        )  # NOT transparent
        self.stripes_breadth = self.defaults.get("stripes_breadth", None)
        self.stripes_buffer = self.defaults.get("stripes_buffer", None)
        self.stripes_dotted = self.defaults.get("stripes_dotted", False)
        self.stripes_dashed = self.defaults.get("stripes_dashed", None)
        # ---- strip (circle)
        self.strip_fill = self.defaults.get("strip_fill", self.fill)
        self.strip_stroke = self.defaults.get("strip_stroke", self.stroke)
        self.strip_fill_stroke = self.defaults.get(
            "strip_fill_stroke", self.fill_stroke
        )
        self.strip_stroke_width = self.defaults.get(
            "strip_stroke_width", self.stroke_width
        )
        self.strip_transparency = self.defaults.get(
            "strip_transparency", 1
        )  # NOT transparent
        self.strip_stroke_transparency = self.defaults.get(
            "strip_stroke_transparency", 1.0
        )  # NOT transparent
        self.strip_breadth = self.defaults.get("strip_breadth", None)
        self.strip_angles = self.defaults.get("strip_angles", [0])  # horizontal strip
        self.strip_ends = self.defaults.get("strip_ends", None)
        self.strip_dotted = self.defaults.get("strip_dotted", self.dotted)
        self.strip_dashed = self.defaults.get("strip_dashed", self.dashed)
        # ---- petals - circle
        self.nested = self.defaults.get("nested", None)
        self.petals = self.defaults.get("petals", 0)
        self.petals_style = self.defaults.get("petals_style", "triangle")
        self.petals_height = self.defaults.get("petals_height", 1.0)
        self.petals_offset = self.defaults.get("petals_offset", 0.0)
        self.petals_stroke = self.defaults.get("petals_stroke", self.stroke)
        self.petals_ends = self.defaults.get("petals_ends", self.stroke_ends)
        self.petals_stroke_width = self.defaults.get(
            "petals_stroke_width", self.stroke_width
        )
        self.petals_stroke_transparency = self.defaults.get(
            "petals_stroke_transparency", 1.0
        )
        self.petals_transparency = self.defaults.get("petals_transparency", 1.0)
        self.petals_fill = self.defaults.get("petals_fill", None)
        self.petals_dotted = self.defaults.get("petals_dotted", self.dotted)
        self.petals_dashed = self.defaults.get("petals_dashed", self.dashed)
        # ---- compass
        self.perimeter = self.defaults.get("perimeter", "circle")
        self.directions = self.defaults.get("directions", None)
        # ---- triangle
        self.triangle_type = self.defaults.get("triangle_type", None)
        self.rotation_point = self.defaults.get("rotation_point", "centre")
        self.centroid = None
        self.pivot = self.defaults.get("pivot", 0.0)
        self.side2 = self.defaults.get("side2", None)
        self.side3 = self.defaults.get("side3", None)
        # ---- triangle / trapezoid / polyomino
        self.flip = self.defaults.get("flip", None)
        # ---- triangle / polyomino
        self.hand = self.defaults.get("hand", None)
        # ---- shapes with vertices (hex, circle, rect, rhombus, poly, ellipse, star)
        self.vertex_shapes = self.defaults.get("vertex_shapes", [])
        self.vertex_shapes_rotated = self.defaults.get(
            "self.vertex_shapes_rotated", False
        )
        # ---- shapes with centre (hex, circle, rect, rhombus, poly, ellipse, star, domino)
        self.centre_shapes = self.defaults.get("centre_shapes", [])
        self.centre_shapes_rotated = self.defaults.get("centre_shapes_rotated", False)
        self.centre_shapes_offset = self.defaults.get("centre_shapes_offset", 0.0)
        # ---- single centre shape
        self.centre_shape = self.defaults.get("centre_shape", "")
        self.centre_shape_mx = self.defaults.get("centre_shape_mx", 0.0)
        self.centre_shape_my = self.defaults.get("centre_shape_my", 0.0)
        self.dot = self.defaults.get("dot", 0.0)
        dot_stroke = self.defaults.get("dot_stroke", self.stroke)
        self.dot_stroke = colrs.get_color(dot_stroke)
        self.dot_stroke_width = self.defaults.get("dot_stroke_width", self.stroke_width)
        self.dot_fill = self.defaults.get("dot_fill", self.dot_stroke)  # colors match
        # ---- cross (DEPRECATED?)
        self.cross = self.defaults.get("cross", 0.0)
        cross_stroke = self.defaults.get("cross_stroke", self.stroke)
        self.cross_ends = self.defaults.get("cross_ends", self.stroke_ends)
        self.cross_stroke = colrs.get_color(cross_stroke)
        self.cross_stroke_width = self.defaults.get(
            "cross_stroke_width", self.stroke_width
        )
        self.cross_transparency = self.defaults.get("cross_transparency", 1.0)
        # ---- perbii (hex, rect, polygon)
        self.orientation = self.defaults.get("orientation", "flat")  # flat|pointy
        self.perbii = self.defaults.get("perbii", None)  # directions
        self.perbii_stroke = self.defaults.get("perbii_stroke", self.stroke)
        self.perbii_stroke_width = self.defaults.get(
            "perbii_stroke_width", self.stroke_width
        )
        self.perbii_transparency = self.defaults.get("perbii_transparency", 1.0)
        self.perbii_length = self.defaults.get("perbii_length", None)
        self.perbii_offset = self.defaults.get("perbii_offset", 0.0)
        self.perbii_offset_x = self.defaults.get(
            "perbii_offset_x", self.perbii_offset
        )  # Rectangle
        self.perbii_offset_y = self.defaults.get(
            "perbii_offset_y", self.perbii_offset
        )  # Rectangle
        self.perbii_ends = self.defaults.get("perbii_ends", None)
        self.perbii_dotted = self.defaults.get("perbii_dotted", self.dotted)
        self.perbii_dashed = self.defaults.get("perbii_dashed", self.dashed)
        self.perbii_wave_style = self.defaults.get("paths_wave_style", None)
        self.perbii_wave_height = self.defaults.get("paths_wave_height", 0.0)
        # ---- hexagon
        self.caltrops = self.defaults.get("caltrops", None)
        self.caltrops_invert = self.defaults.get("caltrops_invert", False)
        self.links = self.defaults.get("links", None)
        self.link_stroke_width = self.defaults.get(
            "link_stroke_width", self.stroke_width
        )
        self.link_transparency = self.defaults.get("link_transparency", 1.0)
        self.link_stroke = self.defaults.get("link_stroke", self.stroke)
        self.link_ends = self.defaults.get("link_ends", self.line_ends)
        self.shades = self.defaults.get("shades", [])
        self.shades_stroke = self.defaults.get("shades_stroke", None)
        self.shades_stroke_width = self.defaults.get("shades_stroke_width", None)
        self.paths = self.defaults.get("paths", [])
        self.paths_stroke = self.defaults.get("paths_stroke", self.stroke)
        self.paths_stroke_width = self.defaults.get(
            "paths_stroke_width", self.stroke_width
        )
        self.paths_transparency = self.defaults.get("paths_transparency", 1.0)
        self.paths_length = self.defaults.get("paths_length", None)
        self.paths_ends = self.defaults.get("paths_ends", None)
        self.paths_dotted = self.defaults.get("paths_dotted", self.dotted)
        self.paths_dashed = self.defaults.get("paths_dashed", self.dashed)
        self.paths_wave_style = self.defaults.get("paths_wave_style", None)
        self.paths_wave_height = self.defaults.get("paths_wave_height", 0.0)
        self.perbii_shapes = self.defaults.get("perbii_shapes", [])
        self.perbii_shapes_rotated = self.defaults.get(
            "self.perbii_shapes_rotated", False
        )
        self.radii_shapes = self.defaults.get("radii_shapes", [])
        self.radii_shapes_rotated = self.defaults.get(
            "self.radii_shapes_rotated", False
        )
        # ---- hexagons
        self.hid = self.defaults.get("id", "")  # HEX ID
        self.hex_rows = self.defaults.get("hex_rows", 0)
        self.hex_cols = self.defaults.get("hex_cols", 0)
        self.hex_offset = self.defaults.get("hex_offset", "even")  # even|odd
        self.hex_layout = self.defaults.get("hex_layout", "rectangle")  # rectangle
        # ---- hexagons: coord
        self.coord_type_x = self.defaults.get("coord_type_x", "number")  # number|letter
        self.coord_type_y = self.defaults.get("coord_type_y", "number")  # number|letter
        self.coord_start_x = self.defaults.get("coord_start_x", 0.0)
        self.coord_start_y = self.defaults.get("coord_start_y", 0.0)
        self.coord_elevation = self.defaults.get(
            "coord_elevation", None
        )  # top|middle|bottom
        self.coord_offset = self.defaults.get("coord_offset", 0.0)
        self.coord_font_name = self.defaults.get("coord_font_name", DEFAULT_FONT)
        self.coord_font_size = self.defaults.get(
            "coord_font_size", int(self.font_size * 0.5)
        )
        coord_stroke = self.defaults.get("coord_stroke", globals.black)
        self.coord_stroke = colrs.get_color(coord_stroke)
        self.coord_transparency = self.defaults.get("coord_transparency", 1.0)
        self.coord_padding = self.defaults.get("coord_padding", 2)
        self.coord_separator = self.defaults.get("coord_separator", "")
        self.coord_prefix = self.defaults.get("coord_prefix", "")
        self.coord_suffix = self.defaults.get("coord_suffix", "")
        self.coord_style = self.defaults.get("coord_style", "")
        self.hidden = self.defaults.get("hidden", [])
        # ---- hexagon: spikes
        self.spikes = self.defaults.get("spikes", [])
        self.spikes_height = self.defaults.get("spikes_height", 0.0)
        self.spikes_width = self.defaults.get("spikes_width", 0.0)
        self.spikes_fill = self.defaults.get("spikes_fill", self.fill)
        self.spikes_stroke = self.defaults.get("spikes_stroke", globals.black)
        self.spikes_stroke_width = self.defaults.get(
            "spikes_stroke_width", self.stroke_width
        )
        self.spikes_transparency = self.defaults.get("spikes_transparency", 1.0)
        self.spikes_ends = self.defaults.get("spikes_ends", None)
        self.spikes_dotted = self.defaults.get("spikes_dotted", False)
        self.spikes_dashed = self.defaults.get("spikes_dashed", None)
        # ---- hexagon: bubbles
        self.bubbles = self.defaults.get("bubbles", [])
        self.bubbles_offset = self.defaults.get("bubbles_offset", 0.0)
        self.bubbles_partial = self.defaults.get("bubbles_partial", False)
        self.bubbles_chord = self.defaults.get("bubbles_chord", False)
        self.bubbles_diameter = self.defaults.get("bubbles_diameter", 0.0)
        self.bubbles_fill = self.defaults.get("bubbles_fill", self.fill)
        self.bubbles_stroke = self.defaults.get("bubbles_stroke", globals.black)
        self.bubbles_stroke_width = self.defaults.get(
            "bubbles_stroke_width", self.stroke_width
        )
        self.bubbles_transparency = self.defaults.get("bubbles_transparency", 1.0)
        self.bubbles_stroke_transparency = self.defaults.get(
            "bubbles_stroke_transparency", 1.0
        )
        self.bubbles_ends = self.defaults.get("bubbles_ends", None)
        self.bubbles_dotted = self.defaults.get("bubbles_dotted", False)
        self.bubbles_dashed = self.defaults.get("bubbles_dashed", None)
        # ---- starfield
        self.enclosure = None
        self.colors = [globals.white]
        self.sizes = [self.defaults.get("stroke_width", WIDTH)]
        self.density = self.defaults.get("density", 10.0)
        self.star_pattern = "random"
        self.seeding = self.defaults.get("seeding", None)
        # ---- dice / domino
        self.pip_stroke = self.defaults.get("pip_stroke", self.stroke)
        self.pip_fill = self.defaults.get("pip_fill", self.stroke)  # see draw_piphead()
        self.pip_shape = self.defaults.get("pip_shape", "circle")
        self.pip_fraction = self.defaults.get("pip_fraction", 0.2)
        # ---- cross
        self.arm_fraction = self.defaults.get("arm_fraction", 0.5)
        # ---- mesh
        self.mesh = self.defaults.get("mesh", None)
        self.mesh_ends = self.defaults.get("mesh_ends", self.line_ends)
        # ---- hatches (hex, circle, rect, rhombus)
        self.hatches_count = self.defaults.get("hatches_count", 0)
        self.hatches = self.defaults.get("hatches", "*")
        self.hatches_stroke = self.defaults.get("hatches_stroke", self.stroke)
        self.hatches_stroke_width = self.defaults.get(
            "hatches_stroke_width", self.stroke_width
        )
        self.hatches_transparency = self.defaults.get("hatches_transparency", 1.0)
        self.hatches_dotted = self.defaults.get("hatches_dotted", False)
        self.hatches_ends = self.defaults.get("hatches_ends", self.line_ends)
        self.hatches_dashed = self.defaults.get("hatches_dashed", None)  # ---- OTHER
        # defaults for attributes called/set elsewhere e.g. in draw()
        self.use_abs = False
        self.use_abs_1 = False
        self.use_abs_c = False
        self.clockwise = True
        # ---- deck
        self.deck_data = []
        # ---- cardbox
        self.fold = self.defaults.get("fold_marks", False)
        fold_stroke = self.defaults.get("fold_stroke", "dimgray")  # gray is too light
        self.fold_stroke = colrs.get_color(fold_stroke)
        self.fold_stroke_width = self.defaults.get(
            "fold_stroke_width", self.stroke_width
        )
        self.fold_transparency = self.defaults.get("fold_transparency", 1.0)
        self.fold_dashed = self.defaults.get("fold_dashed", None)
        self.fold_dotted = self.defaults.get("fold_dotted", True)
        self.padding_width = self.defaults.get("padding_width", None)
        self.padding_height = self.defaults.get("padding_width", None)
        # ---- racetrack: band /rectangle
        self.no_ends = self.defaults.get(
            "no_ends", False
        )  # overdraw end lines with fill
        self.lanes = self.defaults.get("lanes", None)
        self.lanes_stroke = self.defaults.get("lanes_stroke", self.stroke)
        self.lanes_fill = self.defaults.get("lanes_fill", None)
        self.lanes_ends = self.defaults.get("lanes_ends", None)
        self.lanes_stroke_width = self.defaults.get(
            "lanes_stroke_width", self.stroke_width
        )
        self.lanes_transparency = self.defaults.get("lanes_transparency", 1.0)
        self.lanes_dotted = self.defaults.get("lanes_dotted", False)
        self.lanes_dashed = self.defaults.get("lanes_dashed", None)
        self.sections = self.defaults.get("sections", None)
        self.sections_stroke = self.defaults.get("sections_stroke", self.stroke)
        self.sections_fill = self.defaults.get("sections_fill", None)
        self.sections_ends = self.defaults.get("sections_ends", None)
        self.sections_stroke_width = self.defaults.get(
            "sections_stroke_width", self.stroke_width
        )
        self.sections_transparency = self.defaults.get("sections_transparency", 1.0)
        self.sections_dotted = self.defaults.get("sections_dotted", False)
        self.sections_dashed = self.defaults.get("sections_dashed", None)

    def get_page(self, name="A4"):
        """Get a paper format by name from a pre-defined dictionary."""
        return pymupdf.paper_size(name)


class BaseShape:
    """Base class for objects drawn on a given canvas aka a pymupdf_utils_Shape"""

    def __init__(self, _object: muShape = None, canvas: BaseCanvas = None, **kwargs):
        # feedback(f'### BaseShape 1 {type(self).__name__} {kwargs=}')
        # inject and then override kwargs supplied by DefaultShape aka user defaults
        if kwargs.get("default"):
            try:
                shape_default = kwargs.get("default")
                if shape_default:
                    if isinstance(shape_default, list):
                        all_kwargs = {}
                        for item in shape_default:
                            all_kwargs = all_kwargs | item._default_kwargs
                        self.kwargs = all_kwargs | kwargs
                    else:
                        self.kwargs = shape_default._default_kwargs | kwargs
            except Exception:
                self.kwargs = kwargs
        else:
            self.kwargs = kwargs
        self.kwargs.pop("default", None)
        # feedback(f'### BaseShape 2 {type(self).__name__} {self.kwargs=}')
        # inject and overwrite Shape's own kwargs with those set by CommonShape
        try:
            if kwargs.get("common"):
                self.kwargs = kwargs | kwargs["common"]._common_kwargs
        except AttributeError:
            pass  # ignore, for example, CommonShape
        # ---- reset kwargs for processing
        kwargs = self.kwargs
        # feedback(f'### BaseShape 3 {type(self).__name__} {canvas=} {kwargs=}')
        # ---- constants
        self.default_length = 1
        self.show_id = False  # True
        # ---- KEY
        self.doc_page = globals.doc_page
        # print(f"### BASE-774 {self.doc_page=} {globals.page=}")
        self.page_number = globals.page_count + 1
        self.canvas = canvas or globals.canvas  # pymupdf Shape
        base = _object or globals.base  # protograf BaseCanvas
        # print(f"### TYPES  {type(self.canvas)=} {type(cnv)=} {type(base=)}")
        # print(f"### ACTUAL {self.canvas=} {cnv=} {base=}")
        self.shape_id = None
        self.sequence = kwargs.get("sequence", [])  # e.g. card numbers
        self.data = []  # list of list data (direct or load from file e.g. CSV)
        self.dataset = []  # list of dict data (loaded from file)
        self.members = []  # card IDs, of which current card is a member
        self._objects = None  # used by e.g. SequenceShape
        self.bbox = None
        # ---- general
        self.common = kwargs.get("common", None)
        self.shape = kwargs.get("shape", base.shape)
        self.run_debug = kwargs.get("debug", base.run_debug)
        _units = kwargs.get("units", base.units)
        self.units = support.to_units(_units)
        # print(f"### {self.units=}")
        # ---- paper
        _paper = kwargs.get("paper", base.paper)
        if isinstance(_paper, tuple) and len(_paper) == 2:
            self.paper = _paper
        else:
            try:
                self.paper = pymupdf.paper_size(_paper)  # (width, height) in points
                if self.paper == (-1, -1):  # pymupdf fallback ...
                    raise ValueError
            except Exception:
                feedback(f"Unable to use {_paper} as paper size!", True)
        # ---- paper overrides
        self.paper_width = self.kw_float(kwargs.get("paper_width", base.paper_width))
        self.paper_height = self.kw_float(kwargs.get("paper_height", base.paper_height))
        self.paper = (self.paper_width * self.units, self.paper_height * self.units)
        # ---- paper size in units
        self.page_width = self.paper[0] / self.units  # user-units e.g. cm
        self.page_height = self.paper[1] / self.units  # user-units e.g. cm
        # print(f"### {self.page_height=} {self.page_width=}")
        # ---- margins
        self.margin = self.kw_float(kwargs.get("margin", base.margin))
        self.margin_top = self.kw_float(kwargs.get("margin_top", self.margin))
        self.margin_bottom = self.kw_float(kwargs.get("margin_bottom", self.margin))
        self.margin_left = self.kw_float(kwargs.get("margin_left", self.margin))
        self.margin_right = self.kw_float(kwargs.get("margin_right", self.margin))
        # print(f"###BaseShape/pre  {self.margin=} {self.margin_left=}")
        if globals.override and globals.margins:
            self.margin = globals.margins.margin
            self.margin_top = globals.margins.top
            self.margin_bottom = globals.margins.bottom
            self.margin_left = globals.margins.left
            self.margin_right = globals.margins.right
            # print(f"###BaseShape/post {self.margin=} {self.margin_left=}")
        # ---- grid marks
        self.grid_marks = self.kw_bool(kwargs.get("grid_marks", base.grid_marks))
        self.grid_marks_stroke = kwargs.get("grid_marks_stroke", base.grid_marks_stroke)
        self.grid_marks_ends = kwargs.get("grid_marks_ends", base.grid_marks_ends)
        self.grid_marks_stroke_width = self.kw_float(
            kwargs.get("grid_marks_stroke_width", base.grid_marks_stroke_width)
        )
        self.grid_marks_transparency = self.kw_float(
            kwargs.get("grid_marks_transparency", base.grid_marks_transparency)
        )
        self.grid_marks_length = self.kw_float(
            kwargs.get("grid_marks_length", base.grid_marks_length)
        )
        self.grid_marks_offset = self.kw_float(
            kwargs.get("grid_marks_offset", base.grid_marks_offset)
        )
        self.grid_marks_dotted = self.kw_bool(
            kwargs.get("grid_marks_dotted", base.grid_marks_dotted)
        )
        self.grid_marks_style = kwargs.get("grid_marks_style", base.grid_marks_style)
        # ---- pin lines (at hexagon vertices)
        self.pins = self.kw_bool(kwargs.get("pins", base.pins))
        self.pins_stroke = kwargs.get("pins_stroke", base.pins_stroke)
        self.pins_ends = kwargs.get("pins_ends", base.pins_ends)
        self.pins_stroke_width = self.kw_float(
            kwargs.get("pins_stroke_width", base.pins_stroke_width)
        )
        self.pins_transparency = self.kw_float(
            kwargs.get("pins_transparency", base.pins_transparency)
        )
        self.pins_length = self.kw_float(kwargs.get("pins_length", base.pins_length))
        self.pins_offset = self.kw_float(kwargs.get("pins_offset", base.pins_offset))
        self.pins_dotted = self.kw_bool(kwargs.get("pins_dotted", base.pins_dotted))
        # self.pins_style = kwargs.get("pins_style", base.pins_style)
        # ---- sizes
        self.row = kwargs.get("row", base.row)
        self.col = self.kw_int(kwargs.get("col", kwargs.get("column", base.col)), "col")
        self.side = self.kw_float(kwargs.get("side", base.side))
        self.height = self.kw_float(kwargs.get("height", base.height))  # was self.side
        self.width = self.kw_float(kwargs.get("width", base.width))  # was self.side
        self.thickness = kwargs.get("thickness", base.thickness)  # cross
        self.top = self.kw_float(kwargs.get("top", base.top))
        self.depth = self.kw_float(
            kwargs.get("depth", base.depth)
        )  # was self.side > diamond?
        self.dot_width = self.kw_float(
            kwargs.get("dot_width", base.dot_width)
        )  # units are points!
        self.scaling = self.kw_float(kwargs.get("scaling", None))  # SVG; snail
        # ---- positions
        __x, __y, __cx, __cy = None, None, None, None
        self.xy = kwargs.get("xy", base.xy)
        if self.xy is not None and isinstance(self.xy, Point):
            __x, __y = self.xy.x, self.xy.y
        self.x = self.kw_float(
            kwargs.get("x", __x if __x is not None else kwargs.get("left", base.x))
        )
        self.y = self.kw_float(
            kwargs.get("y", __y if __y is not None else kwargs.get("top", base.y))
        )
        self.cxy = kwargs.get("cxy", base.cxy)
        if self.cxy is not None and isinstance(self.cxy, Point):
            __cx, __cy = self.cxy.x, self.cxy.y
        self.cx = self.kw_float(
            kwargs.get("cx", __cx if __cx is not None else base.cx)
        )  # centre (for some shapes)
        self.cy = self.kw_float(
            kwargs.get("cy", __cy if __cy is not None else base.cy)
        )  # centre (for some shapes)
        # print(f"{self.xy=} {self.x=} {self.y=} {self.cx=} {self.cy=}")
        self.ptl = kwargs.get("ptl", base.ptl)  # top-left Point
        self.ptr = kwargs.get("ptr", base.ptr)  # top-right Point
        self.pbl = kwargs.get("pbl", base.pbl)  # bottom-left Point
        self.pbr = kwargs.get("pbr", base.pbr)  # bottom-right Point
        # ---- to be calculated ...
        self.area = base.area
        self.vertexes = base.vertexes  # list of shape's "points"
        self._abs_x = None
        self._abs_y = None
        self._abs_x1 = None
        self._abs_y1 = None
        self._abs_cx = None
        self._abs_cy = None
        # ---- repeats
        self.fill_pattern = kwargs.get("fill_pattern", base.fill_pattern)
        self.repeat = kwargs.get("repeat", base.repeat)
        self.interval = self.kw_float(kwargs.get("interval", base.interval))
        self.interval_x = kwargs.get("interval_x", base.interval_x)
        self.interval_y = kwargs.get("interval_y", base.interval_y)
        # ---- rotation / position /elevation
        self.rotation = self.kw_float(
            kwargs.get("rotation", kwargs.get("rotation", base.rotation))
        )  # degrees anti-clockwise for text
        self.rotation_point = kwargs.get("rotation_point", None)
        self._rotation_theta = math.radians(self.rotation or 0.0)  # radians
        self.direction = kwargs.get("direction", base.direction)
        self.position = kwargs.get("position", base.position)
        self.elevation = kwargs.get("elevation", base.elevation)
        self.facing = kwargs.get("facing", base.facing)
        # ---- line style
        self.line_width = self.kw_float(kwargs.get("line_width", base.line_width))
        self.line_ends = kwargs.get("line_ends", base.line_ends)
        self.dotted = kwargs.get("dotted", kwargs.get("dotted", base.dotted))
        self.dashed = kwargs.get("dashed", base.dashed)
        # ---- fill color
        self.fill = kwargs.get("fill", kwargs.get("fill_color", base.fill))
        self.fill_transparency = kwargs.get("fill_transparency", base.fill_transparency)
        # ---- stroke
        self.stroke = kwargs.get("stroke", kwargs.get("stroke_color", base.stroke))
        self.stroke_transparency = kwargs.get(
            "stroke_transparency", base.stroke_transparency
        )
        self.fill_stroke = kwargs.get("fill_stroke", base.fill_stroke)
        self.outline = kwargs.get("outline", base.outline)
        self.outlined = kwargs.get("outlined", base.outlined)
        self.stroke_width = self.kw_float(kwargs.get("stroke_width", base.stroke_width))
        self.stroke_width_border = self.kw_float(
            kwargs.get("stroke_width_border", base.stroke_width_border)
        )
        self.stroke_ends = kwargs.get("stroke_ends", base.stroke_ends)
        # ---- overwrite fill&stroke colors
        if self.fill_stroke and self.outline:
            feedback("Cannot set 'fill_stroke' and 'outline' together!", True)
        if self.fill_stroke:
            self.stroke = self.fill_stroke
            self.fill = self.fill_stroke
        # ---- debug color & transparency
        self.debug_color = kwargs.get("debug_color", base.debug_color)
        self.transparency = self.kw_float(kwargs.get("transparency", base.transparency))
        # ---- font
        self.font_name = kwargs.get("font_name", base.font_name)
        self.font_file = kwargs.get("font_file", base.font_file)
        self.font_size = self.kw_float(kwargs.get("font_size", base.font_size))
        self.font_style = kwargs.get("font_style", base.font_style)
        self.font_directory = kwargs.get("font_directory", base.font_directory)
        self.style = kwargs.get("style", base.style)  # HTML/CSS style
        self.wrap = kwargs.get("wrap", base.wrap)
        self.align = kwargs.get("align", base.align)  # centre,left,right,justify
        self.valign = kwargs.get("valign", base.valign)  # centre,top,bottom
        self._alignment = TEXT_ALIGN_LEFT  # see to_alignment()
        # ---- icon font
        self.icon_font_name = kwargs.get("icon_font_name", base.icon_font_name)
        self.icon_font_file = kwargs.get("icon_font_file", base.icon_font_file)
        self.icon_font_size = self.kw_float(
            kwargs.get("icon_font_size", base.icon_font_size)
        )
        self.icon_font_style = kwargs.get("icon_font_style", base.icon_font_style)
        # ---- order (hex, circle, rect)
        self.order_all = kwargs.get("order_all", base.order_all)
        self.order_first = kwargs.get("order_first", base.order_first)
        self.order_last = kwargs.get("order_last", base.order_last)
        # ---- attrs  (hex, circle, rect)
        self.calculated_left = kwargs.get("calculated_left", None)
        self.calculated_top = kwargs.get("calculated_top", None)
        self.grid = kwargs.get("grid", None)
        self.coord_text = kwargs.get("coord_text", None)
        # ---- text: base
        self.text = kwargs.get("text", base.text)
        self.text_size = self.kw_float(kwargs.get("text_size", base.text_size))
        self.text_stroke = kwargs.get("text_stroke", base.text_stroke)
        self.text_stroke_width = self.kw_float(
            kwargs.get("text_stroke_width", base.text_stroke_width)
        )
        self.invisible = self.kw_bool(kwargs.get("invisible", base.invisible))
        # ---- text: label
        self.label = kwargs.get("label", base.label)
        self.label_size = self.kw_float(kwargs.get("label_size", self.font_size))
        self.label_font = kwargs.get("label_font", self.font_name)
        self.label_stroke = kwargs.get("label_stroke", self.stroke)
        self.label_stroke_width = self.kw_float(
            kwargs.get("label_stroke_width", self.stroke_width)
        )
        self.label_align = kwargs.get(
            "label_align", "centre"
        )  # centre,left,right,justify
        self.label_transparency = self.kw_float(kwargs.get("label_transparency", 1.0))
        self.label_mx = self.kw_float(kwargs.get("label_mx", 0.0))
        self.label_my = self.kw_float(kwargs.get("label_my", 0.0))
        self.label_rotation = self.kw_float(kwargs.get("label_rotation", 0.0))
        # ---- text: title
        self.title = kwargs.get("title", base.title)
        self.title_size = self.kw_float(kwargs.get("title_size", self.font_size))
        self.title_font = kwargs.get("title_font", self.font_name)
        self.title_stroke = kwargs.get("title_stroke", self.stroke)
        self.title_stroke_width = self.kw_float(
            kwargs.get("title_stroke_width", self.stroke_width)
        )
        self.title_transparency = self.kw_float(kwargs.get("title_transparency", 1.0))
        self.title_mx = self.kw_float(kwargs.get("title_mx", 0.0))
        self.title_my = self.kw_float(kwargs.get("title_my", 0.0))
        self.title_rotation = self.kw_float(kwargs.get("title_rotation", 0.0))
        # ---- text: heading
        self.heading = kwargs.get("heading", base.heading)
        self.heading_size = self.kw_float(kwargs.get("heading_size", self.font_size))
        self.heading_font = kwargs.get("heading_font", self.font_name)
        self.heading_stroke = kwargs.get("heading_stroke", self.stroke)
        self.heading_stroke_width = self.kw_float(
            kwargs.get("heading_stroke_width", self.stroke_width)
        )
        self.heading_transparency = self.kw_float(
            kwargs.get("heading_transparency", 1.0)
        )
        self.heading_mx = self.kw_float(kwargs.get("heading_mx", 0.0))
        self.heading_my = self.kw_float(kwargs.get("heading_my", 0.0))
        self.heading_rotation = self.kw_float(kwargs.get("heading_rotation", 0.0))
        # ---- text block
        self.transform = kwargs.get("transform", base.transform)
        self.html = self.kw_bool(kwargs.get("html", base.html))
        self.css = kwargs.get("css", base.css)
        self.leading = self.kw_float(kwargs.get("leading", self.font_size))
        # ---- polyomino / text outline
        self.outline_stroke = kwargs.get("outline_stroke", base.outline_stroke)
        self.outline_width = self.kw_float(
            kwargs.get("outline_width", base.outline_width)
        )
        self.outline_transparency = kwargs.get(
            "outline_transparency", base.outline_transparency
        )
        self.outline_dashed = kwargs.get("outline_dashed", base.outline_dashed)
        self.outline_dotted = kwargs.get("outline_dotted", base.outline_dotted)
        # if self.outlined:
        #     self.stroke = self.outline_stroke
        #     self.fill = None
        self.blank_fill = kwargs.get("blank_fill", base.blank_fill)
        self.blank_stroke = kwargs.get("blank_stroke", base.blank_stroke)
        # ---- text block
        self.box_stroke = kwargs.get("box_stroke", base.box_stroke)
        self.box_fill = kwargs.get("box_fill", base.box_fill)
        self.box_stroke_width = self.kw_float(
            kwargs.get("box_stroke_width", base.box_stroke_width)
        )
        self.box_dashed = kwargs.get("box_dashed", base.box_dashed)
        self.box_dotted = kwargs.get("box_dotted", base.box_dotted)
        self.box_transparency = kwargs.get("box_transparency", base.box_transparency)
        self.box_stroke_transparency = kwargs.get(
            "box_stroke_transparency", base.box_stroke_transparency
        )
        # feedback(f"### BShp:"
        # f"{self} {kwargs.get('fill')=} {self.fill=} {kwargs.get('fill_color')=}")
        # ---- image / file
        self.source = kwargs.get("source", base.source)  # file or http://
        self.sliced = ""
        self.image_location = kwargs.get("image_location", base.image_location)
        self.align_vertical = kwargs.get("align_vertical", base.align_vertical)
        self.align_horizontal = kwargs.get("align_horizontal", base.align_horizontal)
        self.auto_frame = self.kw_bool(kwargs.get("auto_frame", base.auto_frame))
        self.operation = kwargs.get("operation", base.operation)  # operation on image
        # ---- line / ellipse / bezier / arc / polygon / pod
        self.length = self.kw_float(kwargs.get("length", base.length))
        self.angle = self.kw_float(
            kwargs.get("angle", base.angle)
        )  # anti-clockwise from flat
        self.angle_width = self.kw_float(
            kwargs.get("angle_width", base.angle_width)
        )  # delta degrees
        self.angle_start = self.kw_float(
            kwargs.get("angle_start", base.angle_start)
        )  # degrees anti-clockwise from flat
        self._angle_theta = math.radians(self.angle)
        # ---- image
        self.cache_directory = None  # should be a pathlib.Path object
        # ---- chord
        self.angle_1 = self.kw_float(
            kwargs.get("angle1", base.angle_1)
        )  # anti-clockwise from flat
        self._angle_1_theta = math.radians(self.angle_1)
        # ---- arc / sector
        self.filled = self.kw_bool(kwargs.get("filled", base.filled))
        # ---- arrow shape: head, points and tail
        self.points_offset = self.kw_float(
            kwargs.get("points_offset", base.points_offset)
        )
        self.head_height = self.kw_float(kwargs.get("head_height", base.head_height))
        self.head_width = self.kw_float(kwargs.get("head_width", base.head_width))
        self.tail_width = self.kw_float(kwargs.get("tail_width", base.tail_width))
        self.tail_notch = self.kw_float(kwargs.get("tail_notch", base.tail_notch))
        # ---- arrowhead (on-a-line)
        self.arrow = self.kw_bool(kwargs.get("arrow", base.arrow))
        self.arrow_double = self.kw_bool(kwargs.get("arrow_double", base.arrow_double))
        self.arrow_style = kwargs.get("arrow_style", base.arrow_style)
        self.arrow_position = kwargs.get("arrow_position", base.arrow_position)
        self.arrow_width = kwargs.get("arrow_width", base.arrow_width)
        self.arrow_height = kwargs.get("arrow_height", base.arrow_height)
        self.arrow_stroke = kwargs.get("arrow_stroke", base.arrow_stroke)
        self.arrow_fill = kwargs.get("arrow_fill", base.arrow_fill)
        # ---- polyline / polyshape
        self.snail = kwargs.get("snail", base.snail)
        self.x_c = kwargs.get("x_c", base.x_c)
        self.y_c = kwargs.get("y_c", base.y_c)
        # ---- line
        self.curve = self.kw_float(kwargs.get("curve", base.curve))
        # ---- line / bezier / sector
        __x1, __y1 = None, None
        self.xy1 = kwargs.get("xy1", base.xy1)
        if self.xy1 and isinstance(self.xy1, Point):
            __x1, __y1 = self.xy1.x, self.xy1.y
        self.x_1 = self.kw_float(kwargs.get("x1", __x1 or base.x_1))
        self.y_1 = self.kw_float(kwargs.get("y1", __y1 or base.y_1))
        # ---- line / hex
        self.links = kwargs.get("links", base.links)
        self.links_style = kwargs.get("links_style", base.links_style)
        # ---- bezier / sector
        self.x_2 = self.kw_float(kwargs.get("x2", base.x_2))
        self.y_2 = self.kw_float(kwargs.get("y2", base.y_2))
        self.x_3 = self.kw_float(kwargs.get("x3", base.x_3))
        self.y_3 = self.kw_float(kwargs.get("y3", base.y_3))
        # ---- pod
        self.dx_1 = kwargs.get("dx1", base.dx_1)
        self.dy_1 = kwargs.get("dy1", base.dy_1)
        self.dx_2 = kwargs.get("dx2", base.dx_2)
        self.dy_2 = kwargs.get("dy2", base.dy_2)
        # ---- pod / domino
        self.centre_line = kwargs.get(
            "centre_line", kwargs.get("center_line", base.centre_line)
        )
        self.centre_line_stroke = kwargs.get("centre_line_stroke", self.stroke)
        self.centre_line_stroke_width = self.kw_float(
            kwargs.get("centre_line_stroke_width", base.centre_line_stroke_width)
        )
        self.centre_line_length = self.kw_float(
            kwargs.get("centre_line_length", base.centre_line_length)
        )
        self.centre_line_transparency = self.kw_float(
            kwargs.get("centre_line_transparency", base.centre_line_transparency)
        )
        self.centre_line_ends = kwargs.get("centre_line_ends", base.centre_line_ends)
        self.centre_line_dotted = kwargs.get("centre_line_dotted", base.dotted)
        self.centre_line_dashed = kwargs.get("centre_line_dashed", self.dashed)
        # ---- rectangle / card
        self.rounding = self.kw_float(kwargs.get("rounding", base.rounding))
        self.rounded = kwargs.get("rounded", base.rounded)  # also line end
        self.notch = self.kw_float(kwargs.get("notch", base.notch))
        self.notch_directions = kwargs.get("notch_directions", base.notch_directions)
        self.notch_x = self.kw_float(kwargs.get("notch_x", base.notch_x))
        self.notch_y = self.kw_float(kwargs.get("notch_y", base.notch_y))
        self.notch_style = kwargs.get("notch_style", base.notch_style)
        self.chevron = kwargs.get("chevron", base.chevron)
        self.chevron_height = self.kw_float(
            kwargs.get("chevron_height", base.chevron_height)
        )
        self.corners = self.kw_float(kwargs.get("corners", base.corners))
        self.corners_directions = kwargs.get(
            "corners_directions", base.corners_directions
        )
        self.corners_x = self.kw_float(kwargs.get("corners_x", base.corners_x))
        self.corners_y = self.kw_float(kwargs.get("corners_y", base.corners_y))
        self.corners_style = kwargs.get("corners_style", base.corners_style)
        self.corners_stroke = kwargs.get("corners_stroke", base.corners_stroke)
        self.corners_fill = kwargs.get("corners_fill", base.corners_fill)
        self.corners_stroke_width = kwargs.get(
            "corners_stroke_width", base.corners_stroke_width
        )
        self.corners_ends = kwargs.get("corners_ends", base.corners_ends)
        self.corners_dots = kwargs.get("corners_dots", base.corners_dots)
        self.corners_dashed = kwargs.get(
            "corners_dashed", base.corners_dashed
        )  # ---- OTHER
        self.peaks = kwargs.get("peaks", base.peaks)
        self.peaks_dict = {}
        self.prows = kwargs.get("prows", base.prows)
        self.prows_dict = {}
        self.borders = kwargs.get("borders", base.borders)
        self.borders_header = kwargs.get("borders_header", base.borders_header)
        self.borders_footer = kwargs.get("borders_footer", base.borders_footer)
        self.rounded_radius = base.rounded_radius
        # ---- slices (rect, rhombus, hex, circle)
        self.slices = kwargs.get("slices", base.slices)
        self.slices_fractions = kwargs.get("slices_fractions", base.slices_fractions)
        self.slices_angles = kwargs.get("slices_angles", base.slices_angles)
        self.slices_line = kwargs.get("slices_line", base.slices_line)
        self.slices_line_mx = kwargs.get("slices_line_mx", base.slices_line_mx)
        self.slices_line_my = kwargs.get("slices_line_my", base.slices_line_my)
        self.slices_reverse = kwargs.get("slices_reverse", base.slices_reverse)
        self.slices_stroke = kwargs.get("slices_stroke", base.slices_stroke)
        self.slices_ends = kwargs.get("slices_ends", base.slices_ends)
        self.slices_stroke_width = kwargs.get(
            "slices_stroke_width", base.slices_stroke_width
        )
        self.slices_transparency = self.kw_float(
            kwargs.get("slices_transparency"), base.slices_transparency
        )
        self.slices_stroke_transparency = self.kw_float(
            kwargs.get("slices_stroke_transparency"), base.slices_stroke_transparency
        )
        self.slices_dotted = kwargs.get("slices_dotted", base.slices_dotted)
        self.slices_dashed = kwargs.get("slices_dashed", base.slices_dashed)
        # ---- stadium
        self.edges = kwargs.get("edges", base.edges)
        # ---- table layout / cardbox
        self.padding = self.kw_float(kwargs.get("padding", base.padding))
        # ---- grid layout
        _rows = kwargs.get("rows", base.rows)
        if not isinstance(_rows, list):
            self.rows = self.kw_int(_rows, "rows")
        else:
            self.rows = _rows
        _cols = kwargs.get("cols", base.cols)
        if not isinstance(_cols, list):
            self.cols = self.kw_int(_cols, "cols")
        else:
            self.cols = _cols
        self.offset = self.kw_float(kwargs.get("offset", base.offset))
        self.offset_x = self.kw_float(kwargs.get("offset_x", self.offset))
        self.offset_y = self.kw_float(kwargs.get("offset_y", self.offset))
        self.spacing = self.kw_float(kwargs.get("spacing", base.spacing))
        self.spacing_x = self.kw_float(kwargs.get("spacing_x", self.spacing))
        self.spacing_y = self.kw_float(kwargs.get("spacing_y", self.spacing))
        self.grouping = self.kw_int(
            kwargs.get("grouping", 1), "grouping"
        )  # no. of cards in a set
        self.grouping_rows = self.kw_int(
            kwargs.get("grouping_rows", self.grouping), "grouping_rows"
        )
        self.grouping_cols = self.kw_int(
            kwargs.get("grouping_cols", self.grouping), "grouping_cols"
        )
        self.lines = kwargs.get("lines", base.lines)
        self.margin_fit = self.kw_bool(
            kwargs.get("margin_fit", base.margin_fit)
        )  # respect margin?
        # ---- frame
        self.frame = kwargs.get("frame", base.frame)
        self.frame_stroke = kwargs.get("frame_stroke", base.frame_stroke)
        self.frame_fill = kwargs.get("frame_fill", base.frame_fill)
        self.frame_transparency = kwargs.get(
            "frame_transparency", base.frame_transparency
        )
        self.frame_stroke_transparency = kwargs.get(
            "frame_stroke_transparency", base.frame_stroke_transparency
        )
        self.frame_width = self.kw_float(kwargs.get("frame_width", base.frame_width))
        self.frame_dashed = kwargs.get("frame_dashed", base.frame_dashed)
        self.frame_dotted = kwargs.get("frame_dotted", base.frame_dotted)
        self.frame_ends = kwargs.get("frame_ends", base.frame_ends)
        # ---- HexHex grid
        self.rings = kwargs.get("rings", base.rings)
        self.locations = kwargs.get("locations", base.locations)
        self.ranges = kwargs.get("ranges", base.ranges)
        self.shapes = kwargs.get("shapes", base.shapes)
        self.gridlines = self.kw_bool(kwargs.get("gridlines", base.gridlines))
        self.gridlines_fill = kwargs.get("gridlines_fill", None)
        self.gridlines_stroke = kwargs.get("gridlines_stroke", base.gridlines_stroke)
        self.gridlines_stroke_width = self.kw_float(
            kwargs.get("gridlines_stroke_width", base.gridlines_stroke_width)
        )
        self.gridlines_stroke_transparency = kwargs.get(
            "gridlines_stroke_transparency", base.gridlines_stroke_transparency
        )
        self.gridlines_ends = kwargs.get("gridlines_ends", base.gridlines_ends)
        self.gridlines_dotted = self.kw_bool(
            kwargs.get("gridlines_dotted", base.gridlines_dotted)
        )
        self.gridlines_dashed = self.kw_bool(
            kwargs.get("gridlines_dashed", base.gridlines_dashed)
        )
        # ---- circle / star / polygon
        self.diameter = self.kw_float(kwargs.get("diameter", base.diameter))
        self.radius = self.kw_float(kwargs.get("radius", base.radius))
        self.vertices = self.kw_int(kwargs.get("vertices", base.vertices), "vertices")
        self.sides = kwargs.get("sides", base.sides)
        self.points = kwargs.get("points", base.points)
        self.steps = kwargs.get("steps", base.steps)
        # ---- star
        self.rays = self.kw_int(kwargs.get("rays", base.rays))
        self.inner_fraction = self.kw_float(
            kwargs.get("inner_fraction", base.inner_fraction)
        )  # star
        self.show_radii = self.kw_bool(kwargs.get("show_radii", base.show_radii))
        # ---- radii (circle, hex, polygon, rect, compass)
        self.radii = kwargs.get("radii", base.radii)
        self.radii_stroke = kwargs.get("radii_stroke", self.stroke)
        self.radii_stroke_width = self.kw_float(
            kwargs.get("radii_stroke_width", base.radii_stroke_width)
        )
        self.radii_length = self.kw_float(kwargs.get("radii_length", base.radii_length))
        self.radii_transparency = self.kw_float(
            kwargs.get("radii_length", base.radii_transparency)
        )
        self.radii_offset = self.kw_float(kwargs.get("radii_offset", base.radii_offset))
        self.radii_ends = kwargs.get("radii_ends", base.radii_ends)
        self.radii_dotted = kwargs.get("radii_dotted", base.dotted)
        self.radii_dashed = kwargs.get("radii_dashed", self.dashed)
        self.radii_labels = kwargs.get("radii_labels", base.radii_labels)
        self.radii_labels_size = self.kw_float(
            kwargs.get("radii_labels_size", self.font_size)
        )
        self.radii_labels_font = kwargs.get("radii_labels_font", self.font_name)
        self.radii_labels_stroke = kwargs.get("radii_labels_stroke", self.stroke)
        self.radii_labels_stroke_width = self.kw_float(
            kwargs.get("radii_labels_stroke_width", self.stroke_width)
        )
        self.radii_labels_transparency = self.kw_float(
            kwargs.get("radii_labels_transparency", base.radii_labels_transparency)
        )
        self.radii_labels_rotation = self.kw_float(
            kwargs.get("radii_labels_rotation", 0.0)
        )
        self.radii_wave_style = kwargs.get("radii_wave_style", base.radii_wave_style)
        self.radii_wave_height = kwargs.get("radii_wave_height", base.radii_wave_height)
        self.radii_labels_my = self.kw_float(kwargs.get("radii_labels_my", 0.0))
        self.radii_labels_mx = self.kw_float(kwargs.get("radii_labels_mx", 0.0))
        # ---- stripes (circle, hex, rect)
        self.stripes = self.kw_int(kwargs.get("stripes", base.stripes))
        self.stripes_directions = kwargs.get(
            "stripes_directions", base.stripes_directions
        )  # compass for hex; angle for circle
        self.stripes_flush = kwargs.get("stripes_flush", base.stripes_flush)
        self.stripes_fill = kwargs.get("stripes_fill", base.fill)
        self.stripes_transparency = self.kw_float(
            kwargs.get("stripes_transparency"), base.stripes_transparency
        )
        self.stripes_stroke = kwargs.get(
            "stripes_stroke", kwargs.get("stripes_fill", base.stroke)
        )
        self.stripes_stroke_width = self.kw_float(
            kwargs.get("stripes_stroke_width", base.stripes_stroke_width)
        )
        self.stripes_stroke_transparency = self.kw_float(
            kwargs.get("stripes_stroke_transparency"), base.stripes_stroke_transparency
        )
        self.stripes_breadth = kwargs.get("stripes_breadth", base.stripes_breadth)
        self.stripes_buffer = kwargs.get("stripes_buffer", base.stripes_buffer)
        self.stripes_dotted = kwargs.get("stripes_dotted", base.dotted)
        self.stripes_dashed = kwargs.get("stripes_dashed", self.dashed)
        # ---- strip (circle)
        self.strip_fill = kwargs.get("strip_fill", base.fill)
        self.strip_fill_stroke = kwargs.get("strip_fill_stroke", base.fill_stroke)
        self.strip_stroke = kwargs.get(
            "strip_stroke", kwargs.get("strip_fill", base.stroke)
        )
        if self.strip_fill_stroke:
            self.strip_stroke = self.strip_fill_stroke
            self.strip_fill = self.strip_fill_stroke
        self.strip_stroke_width = self.kw_float(
            kwargs.get("strip_stroke_width", base.strip_stroke_width)
        )
        self.strip_transparency = self.kw_float(
            kwargs.get("strip_transparency"), base.strip_transparency
        )
        self.strip_stroke_transparency = self.kw_float(
            kwargs.get("strip_stroke_transparency"), base.strip_stroke_transparency
        )
        self.strip_breadth = kwargs.get("strip_breadth", base.strip_breadth)
        self.strip_angles = kwargs.get("strip_angles", base.strip_angles)
        self.strip_ends = kwargs.get("strip_ends", base.strip_ends)
        self.strip_dotted = kwargs.get("strip_dotted", base.dotted)
        self.strip_dashed = kwargs.get("strip_dashed", self.dashed)
        # ---- petals (circle)
        self.nested = kwargs.get("nested", base.nested)
        self.petals = self.kw_int(kwargs.get("petals", base.petals), "petals")
        self.petals_style = kwargs.get("petals_style", base.petals_style)
        self.petals_height = self.kw_float(
            kwargs.get("petals_height", base.petals_height)
        )
        self.petals_offset = self.kw_float(
            kwargs.get("petals_offset", base.petals_offset)
        )
        self.petals_stroke = kwargs.get("petals_stroke", base.petals_stroke)
        self.petals_ends = kwargs.get("petals_ends", base.petals_ends)
        self.petals_stroke_width = self.kw_float(
            kwargs.get("petals_stroke_width", base.petals_stroke_width)
        )
        self.petals_fill = kwargs.get("petals_fill", base.petals_fill)
        self.petals_transparency = kwargs.get(
            "petals_transparency", base.petals_transparency
        )
        self.petals_stroke_transparency = kwargs.get(
            "petals_stroke_transparency", base.petals_stroke_transparency
        )
        self.petals_dotted = kwargs.get("petals_dotted", base.petals_dotted)
        self.petals_dashed = kwargs.get("petals_dashed", self.dashed)
        # ---- compass
        self.perimeter = kwargs.get("perimeter", "circle")  # circle|rectangle|hexagon
        self.directions = kwargs.get("directions", None)
        # ---- triangle
        self.centroid = None
        self.triangle_type = None
        self.rotation_point = kwargs.get("rotation_point", base.rotation_point)
        self.pivot = kwargs.get("pivot", base.pivot)
        self.side2 = kwargs.get("side2", base.side2)
        self.side3 = kwargs.get("side3", base.side3)
        # ---- trapezoid / polyomino
        self.flip = kwargs.get("flip", base.flip)
        # ---- polyomino
        self.hand = kwargs.get("hand", base.hand)
        # ---- shapes with vertices (hex, circle, rect, rhombus, poly, ellipse, star)
        self.vertex_shapes = kwargs.get("vertex_shapes", [])
        self.vertex_shapes_rotated = self.kw_bool(
            kwargs.get("vertex_shapes_rotated", False)
        )
        # ---- shapes with centre hex, circle, rect, rhombus, poly, ellips, star, equtri
        self.centre_shapes = kwargs.get(
            "centre_shapes", kwargs.get("center_shapes", [])
        )
        self.centre_shapes_offset = self.kw_float(
            kwargs.get(
                "centre_shapes_offset",
                kwargs.get("center_shapes_offset", base.centre_shapes_offset),
            )
        )
        self.centre_shapes_rotated = self.kw_bool(
            kwargs.get("centre_shapes_rotated", base.centre_shapes_rotated)
        )
        # ---- single centre shape
        self.centre_shape = kwargs.get("centre_shape", kwargs.get("center_shapes", ""))
        self.centre_shape_mx = self.kw_float(
            kwargs.get(
                "centre_shape_mx", kwargs.get("center_shape_mx", base.centre_shape_mx)
            )
        )
        self.centre_shape_my = self.kw_float(
            kwargs.get(
                "centre_shape_my", kwargs.get("center_shape_my", base.centre_shape_my)
            )
        )
        self.dot_stroke = kwargs.get("dot_stroke", self.stroke)
        self.dot_stroke_width = self.kw_float(
            kwargs.get("dot_stroke_width", base.dot_stroke_width)
        )
        self.dot_fill = kwargs.get("dot_fill", self.stroke)
        self.dot = self.kw_float(kwargs.get("dot", base.dot))
        self.cross_stroke = kwargs.get("cross_stroke", self.stroke)
        self.cross_stroke_width = self.kw_float(
            kwargs.get("cross_stroke_width", base.cross_stroke_width)
        )
        self.cross_transparency = self.kw_float(
            kwargs.get("cross_transparency", base.cross_transparency)
        )
        self.cross = self.kw_float(kwargs.get("cross", base.cross))
        self.cross_ends = kwargs.get("cross_ends", base.cross_ends)
        # ---- perbii (hex, rect, polygon)
        self.orientation = kwargs.get("orientation", base.orientation)
        self.perbii = kwargs.get("perbii", base.perbii)  # directions
        self.perbii_stroke = kwargs.get("perbii_stroke", base.perbii_stroke)
        self.perbii_stroke_width = self.kw_float(
            kwargs.get("perbii_stroke_width", base.perbii_stroke_width)
        )
        self.perbii_transparency = self.kw_float(
            kwargs.get("perbii_transparency", base.perbii_transparency)
        )
        self.perbii_length = self.kw_float(
            kwargs.get("perbii_length", base.perbii_length)
        )
        self.perbii_offset = self.kw_float(
            kwargs.get("perbii_offset", base.perbii_offset)
        )
        self.perbii_offset_x = self.kw_float(
            kwargs.get("perbii_offset_x", base.perbii_offset_x)
        )  # Rectangle
        self.perbii_offset_y = self.kw_float(
            kwargs.get("perbii_offset_y", base.perbii_offset_y)
        )  # Rectangle
        self.perbii_ends = kwargs.get("perbii_ends", base.perbii_ends)
        self.perbii_dotted = kwargs.get("perbii_dotted", base.dotted)
        self.perbii_dashed = kwargs.get("perbii_dashed", self.dashed)
        # ---- hexagon
        self.caltrops = self.kw_float(kwargs.get("caltrops", base.caltrops))
        self.caltrops_invert = self.kw_bool(
            kwargs.get("caltrops_invert", base.caltrops_invert)
        )
        self.link_stroke_width = self.kw_float(
            kwargs.get("link_stroke_width", base.link_stroke_width)
        )
        self.link_transparency = self.kw_float(
            kwargs.get("link_transparency", base.link_transparency)
        )
        self.link_stroke = kwargs.get("link_stroke", base.stroke)
        self.link_ends = kwargs.get("link_ends", base.link_ends)
        self.shades = kwargs.get("shades", base.shades)
        self.shades_stroke = kwargs.get("shades_stroke", base.shades_stroke)
        self.shades_stroke_width = kwargs.get(
            "shades_stroke_width", base.shades_stroke_width
        )
        self.paths = kwargs.get("paths", base.paths)
        self.paths_stroke = kwargs.get("paths_stroke", self.stroke)
        self.paths_stroke_width = self.kw_float(
            kwargs.get("paths_stroke_width", base.paths_stroke_width)
        )
        self.paths_transparency = self.kw_float(
            kwargs.get("paths_transparency", base.paths_transparency)
        )
        self.paths_length = self.kw_float(kwargs.get("paths_length", base.paths_length))
        self.paths_ends = kwargs.get("paths_ends", base.paths_ends)
        self.paths_dotted = kwargs.get("paths_dotted", base.dotted)
        self.paths_dashed = kwargs.get("paths_dashed", self.dashed)
        self.paths_wave_style = kwargs.get("paths_wave_style", base.paths_wave_style)
        self.paths_wave_height = kwargs.get("paths_wave_height", base.paths_wave_height)
        self.perbii_shapes = kwargs.get("perbii_shapes", [])
        self.perbii_shapes_rotated = self.kw_bool(
            kwargs.get("perbii_shapes_rotated", False)
        )
        self.radii_label = None
        self.radii_shapes = kwargs.get("radii_shapes", [])
        self.radii_shapes_rotated = self.kw_bool(
            kwargs.get("radii_shapes_rotated", False)
        )
        # ---- hexagons
        self.hid = kwargs.get("id", base.hid)  # HEX ID
        self.hex_rows = self.kw_int(kwargs.get("hex_rows", base.hex_rows), "hex_rows")
        self.hex_cols = self.kw_int(kwargs.get("hex_cols", base.hex_cols), "hex_cols")
        self.hex_layout = kwargs.get(
            "hex_layout", base.hex_layout
        )  # rectangle|circle|diamond|triangle
        self.hex_offset = kwargs.get("hex_offset", base.hex_offset)  # even|odd
        self.coord_type_x = kwargs.get(
            "coord_type_x", base.coord_type_x
        )  # number|letter
        self.coord_type_y = kwargs.get(
            "coord_type_y", base.coord_type_y
        )  # number|letter
        self.coord_start_x = self.kw_int(
            kwargs.get("coord_start_x", base.coord_start_x), "coord_start_x"
        )
        self.coord_start_y = self.kw_int(
            kwargs.get("coord_start_y", base.coord_start_y), "coord_start_y"
        )
        self.coord_elevation = kwargs.get(
            "coord_elevation", base.coord_elevation
        )  # top|middle|bottom
        self.coord_offset = self.kw_float(kwargs.get("coord_offset", base.coord_offset))
        self.coord_font_name = kwargs.get("coord_font_name", base.coord_font_name)
        self.coord_font_size = self.kw_float(
            kwargs.get("coord_font_size", base.coord_font_size)
        )
        self.coord_stroke = kwargs.get("coord_stroke", base.coord_stroke)
        self.coord_transparency = self.kw_float(
            kwargs.get("coord_transparency", base.coord_transparency)
        )
        self.coord_padding = self.kw_int(
            kwargs.get("coord_padding", base.coord_padding), "coord_padding"
        )
        self.coord_separator = kwargs.get("coord_separator", base.coord_separator)
        self.coord_prefix = kwargs.get("coord_prefix", base.coord_prefix)
        self.coord_suffix = kwargs.get("coord_suffix", base.coord_suffix)
        self.coord_style = kwargs.get("coord_style", "")  # linear|diagonal
        self.hidden = kwargs.get("hidden", base.hidden)
        # ---- spikes - Hexagon
        self.spikes = kwargs.get("spikes", base.spikes)
        self.spikes_fill = kwargs.get("spikes_fill", base.spikes_fill)
        self.spikes_stroke = kwargs.get("spikes_stroke", base.spikes_stroke)
        self.spikes_stroke_width = self.kw_float(
            kwargs.get("spikes_stroke_width", base.spikes_stroke_width)
        )
        self.spikes_transparency = self.kw_float(
            kwargs.get("spikes_transparency", base.spikes_transparency)
        )
        self.spikes_height = self.kw_float(
            kwargs.get("spikes_height", base.spikes_height)
        )
        self.spikes_width = self.kw_float(kwargs.get("spikes_width", base.spikes_width))
        self.spikes_ends = kwargs.get("spikes_ends", base.spikes_ends)
        self.spikes_dotted = kwargs.get("spikes_dotted", base.dotted)
        self.spikes_dashed = kwargs.get("spikes_dashed", self.dashed)
        # ---- bubbles - Hexagon
        self.bubbles = kwargs.get("bubbles", base.bubbles)
        self.bubbles_fill = kwargs.get("bubbles_fill", base.bubbles_fill)
        self.bubbles_stroke = kwargs.get("bubbles_stroke", base.bubbles_stroke)
        self.bubbles_stroke_width = self.kw_float(
            kwargs.get("bubbles_stroke_width", base.bubbles_stroke_width)
        )
        self.bubbles_stroke_transparency = self.kw_float(
            kwargs.get("bubbles_stroke_transparency", base.bubbles_stroke_transparency)
        )
        self.bubbles_transparency = self.kw_float(
            kwargs.get("bubbles_transparency", base.bubbles_transparency)
        )
        self.bubbles_partial = self.kw_bool(
            kwargs.get("bubbles_partial", base.bubbles_partial)
        )
        self.bubbles_chord = self.kw_bool(
            kwargs.get("bubbles_chord", base.bubbles_chord)
        )
        self.bubbles_offset = self.kw_float(
            kwargs.get("bubbles_offset", base.bubbles_offset)
        )
        self.bubbles_diameter = self.kw_float(
            kwargs.get("bubbles_diameter", base.bubbles_diameter)
        )
        self.bubbles_ends = kwargs.get("bubbles_ends", base.bubbles_ends)
        self.bubbles_dotted = kwargs.get("bubbles_dotted", base.dotted)
        self.bubbles_dashed = kwargs.get("bubbles_dashed", base.dashed)
        # ---- starfield
        self.enclosure = kwargs.get("enclosure", base.enclosure)
        self.colors = kwargs.get("colors", base.colors)
        self.sizes = kwargs.get("sizes", base.sizes)
        self.density = self.kw_int(kwargs.get("density", base.density), "density")
        self.star_pattern = kwargs.get("star_pattern", base.star_pattern)
        self.seeding = kwargs.get("seeding", base.seeding)
        # ---- dice / domino
        self.pip_stroke = kwargs.get("pip_stroke", base.pip_stroke)
        self.pip_fill = kwargs.get("pip_fill", base.pip_fill)
        self.pip_shape = kwargs.get("pip_shape", base.pip_shape)
        self.pip_fraction = self.kw_float(
            kwargs.get("pip_fraction", base.pip_fraction), "pip_fraction"
        )
        # ---- cross
        self.arm_fraction = self.kw_float(
            kwargs.get("arm_fraction", base.arm_fraction), "arm_fraction"
        )
        # ---- mesh
        self.mesh = kwargs.get("mesh", base.mesh)
        self.mesh_ends = kwargs.get("mesh_ends", base.mesh_ends)
        # ---- hatches (hex, rect, circle)
        self.hatches_count = kwargs.get("hatches_count", base.hatches_count)
        self.hatches = kwargs.get("hatches", base.hatches)
        self.hatches_stroke_width = self.kw_float(
            kwargs.get("hatches_stroke_width", base.hatches_stroke_width)
        )
        self.hatches_stroke = kwargs.get("hatches_stroke", base.stroke)
        self.hatches_transparency = self.kw_float(
            kwargs.get("hatches_transparency", base.hatches_transparency)
        )
        self.hatches_ends = kwargs.get("hatches_ends", base.hatches_ends)
        self.hatches_dotted = kwargs.get("hatches_dotted", base.dotted)
        self.hatches_dashed = kwargs.get("hatches_dashed", self.dashed)
        # ---- deck
        self.deck_data = kwargs.get("deck_data", [])  # list of dicts
        # ---- cardbox
        self.fold = self.kw_bool(kwargs.get("fold", base.fold))
        self.fold_dotted = kwargs.get("fold_dotted", base.fold_dotted)
        self.fold_dashed = kwargs.get("fold_dashed", base.fold_dashed)
        self.fold_stroke = kwargs.get("fold_stroke", base.fold_stroke)
        self.fold_transparency = self.kw_float(
            kwargs.get("fold_transparency", base.fold_transparency)
        )
        self.fold_stroke_width = kwargs.get("fold_stroke_width", base.fold_stroke_width)
        self.padding_width = kwargs.get("padding_width", base.padding_width)
        self.padding_height = kwargs.get("padding_height", base.padding_height)
        # ---- racetrack: band / rectangle
        self.no_ends = self.kw_bool(kwargs.get("no_ends", base.no_ends))
        self.lanes = kwargs.get("lanes", base.lanes)
        self.lanes_fill = kwargs.get("lanes_fill", None)  # lanes are JUST lines
        self.lanes_stroke = kwargs.get("lanes_stroke", base.lanes_stroke)
        self.lanes_stroke_width = self.kw_float(
            kwargs.get("lanes_stroke_width", base.lanes_stroke_width)
        )
        self.lanes_transparency = self.kw_float(
            kwargs.get("lanes_transparency", base.lanes_transparency)
        )
        self.lanes_ends = kwargs.get("lanes_ends", base.lanes_ends)
        self.lanes_dotted = self.kw_bool(kwargs.get("lanes_dotted", base.lanes_dotted))
        self.lanes_dashed = self.kw_bool(kwargs.get("lanes_dashed", base.lanes_dashed))
        self.sections = kwargs.get("sections", base.sections)
        self.sections_fill = kwargs.get("sections_fill", None)
        self.sections_stroke = kwargs.get("sections_stroke", base.sections_stroke)
        self.sections_stroke_width = self.kw_float(
            kwargs.get("sections_stroke_width", base.sections_stroke_width)
        )
        self.sections_transparency = self.kw_float(
            kwargs.get("sections_transparency", base.sections_transparency)
        )
        self.sections_ends = kwargs.get("sections_ends", base.sections_ends)
        self.sections_dotted = self.kw_bool(
            kwargs.get("sections_dotted", base.sections_dotted)
        )
        self.sections_dashed = self.kw_bool(
            kwargs.get("sections_dashed", base.sections_dashed)
        )
        # ---- OTHER
        # defaults for attributes called/set elsewhere e.g. in draw()
        self.use_abs = False
        self.use_abs_1 = False
        self.use_abs_c = False
        # ---- CHECK ALL
        correct, issue = self.check_settings()
        if not correct:
            _issues = "; ".join(issue)
            feedback(f"Problem with settings: {_issues}", alert=True)
        # ---- UPDATE SELF WITH COMMON
        if self.common:
            try:
                attrs = vars(self.common)
            except TypeError:
                feedback(
                    f'Cannot process the Common property "{self.common}"'
                    " - please check!",
                    True,
                )
            for attr in attrs.keys():
                if (
                    attr not in ["canvas", "common", "stylesheet", "kwargs"]
                    and attr[0] != "_"
                ):
                    # print(f'### Common {attr=} {base=} {type(base)=} {common_attr=}')
                    common_attr = getattr(self.common, attr, None)
                    base_attr = getattr(base, attr, None)
                    if common_attr != base_attr:
                        # print(f"### Common {attr=} {base_attr=}")
                        setattr(self, attr, common_attr)

        # ---- SET offset properties to correct units
        self._o = self.set_offset_props()
        # ---- SET UNIT PROPS (last!)
        self.set_unit_properties()

    def __str__(self):
        try:
            return f"{self.__class__.__name__}::{self.kwargs}"
        except:
            return f"{self.__class__.__name__}"

    def simple_name(self, shape_object: object = None) -> str:
        """Return user-friendly name for a shape."""
        try:
            if shape_object:
                cshape_name = shape_object.__class__.__name__
                return cshape_name.replace("Shape", "")
            cshape_name = self.__class__.__name__
            return cshape_name.replace("Shape", "")
        except:
            return "Shape"

    @property
    def geo(self) -> ShapeGeometry:
        """Geometry of BaseShape in user units; set properties in child class"""
        return ShapeGeometry()

    @property
    def geometry(self) -> ShapeGeometry:
        """Geometry of BaseShape - alias for geo."""
        return self.geo

    def kw_float(self, value, label: str = ""):
        return tools.as_float(value, label) if value is not None else value

    def kw_int(self, value, label: str = ""):
        return tools.as_int(value, label) if value is not None else value

    def kw_bool(self, value):
        return tools.as_bool(value) if value is not None else value

    def is_kwarg(self, value) -> bool:
        """Validate if value is in direct kwargs OR in Common _kwargs."""
        if value in self.kwargs:
            return True
        if "common" in self.kwargs:
            try:
                if value in self.kwargs.get("common")._kwargs:
                    return True
            except AttributeError:
                feedback(
                    "Unable to process Common properties"
                    " - has the Common command been set?",
                    True,
                )
        return False

    def clean_kwargs(self, remove_margins=True, **kwargs) -> bool:
        """Remove margins from kwargs"""
        if not remove_margins:
            return kwargs
        kwargs.pop("margin", None)
        kwargs.pop("margin_left", None)
        kwargs.pop("margin_right", None)
        kwargs.pop("margin_top", None)
        kwargs.pop("margin_bottom", None)
        return kwargs

    def unit(
        self, item, units: str | None = None, skip_none: bool = False, label: str = ""
    ):
        """Convert an item into the appropriate unit system."""
        log.debug("units %s %s :: label: %s", units, self.units, label)
        if item is None and skip_none:
            return None
        units = support.to_units(units) if units is not None else self.units
        try:
            _item = tools.as_float(item, label)
            return _item * units
        except (TypeError, ValueError):
            _label = f" {label}" if label else ""
            feedback(
                f"Unable to set unit value for{_label}: {item}."
                " Please check that this is a valid value.",
                stop=True,
            )

    def set_unit_properties(self):
        """Convert base properties into unit-based values."""
        # set a "width" value for use in calculations e.g. Track
        if self.radius and not self.width:
            self.width = 2.0 * self.radius
            self.diameter = 2.0 * self.radius
        if self.diameter and not self.width:
            self.width = self.diameter
        if self.diameter and not self.radius:
            self.radius = self.diameter / 2.0
        if self.width and not self.top:
            self.top = 0.5 * self.width

        self._u = UnitProperties(
            self.paper[0],  # width, in points
            self.paper[1],  # height, in points
            self.unit(self.margin_left) if self.margin_left is not None else None,
            self.unit(self.margin_right) if self.margin_right is not None else None,
            self.unit(self.margin_bottom) if self.margin_bottom is not None else None,
            self.unit(self.margin_top) if self.margin_top else None,
            self.unit(self.x) if self.x is not None else None,
            self.unit(self.y) if self.y is not None else None,
            self.unit(self.cx) if self.cx is not None else None,
            self.unit(self.cy) if self.cy is not None else None,
            self.unit(self.height) if self.height is not None else None,
            self.unit(self.width) if self.width is not None else None,
            self.unit(self.top) if self.top is not None else None,
            self.unit(self.radius) if self.radius is not None else None,
            self.unit(self.diameter) if self.diameter is not None else None,
            self.unit(self.side) if self.side is not None else None,
            self.unit(self.length) if self.length is not None else None,
            self.unit(self.depth) if self.depth is not None else None,
            self.unit(self.spacing_x) if self.spacing_x is not None else None,
            self.unit(self.spacing_y) if self.spacing_y is not None else None,
            self.unit(self.offset_x) if self.offset_x is not None else None,
            self.unit(self.offset_y) if self.offset_y is not None else None,
        )

    def set_offset_props(self, off_x=0.0, off_y=0.0):
        """OffsetProperties in point units for a Shape."""
        margin_left = (
            self.unit(self.margin_left) if self.margin_left is not None else self.margin
        )
        margin_top = (
            self.unit(self.margin_top) if self.margin_top is not None else self.margin
        )
        off_x = self.unit(off_x) if off_x is not None else None
        off_y = self.unit(off_y) if off_y is not None else None
        return OffsetProperties(
            off_x=off_x,
            off_y=off_y,
            delta_x=off_x + margin_left,
            delta_y=off_y + margin_top,
        )

    def draw_polyline_props(self, cnv: muShape, vertexes: list, **kwargs) -> bool:
        """Draw polyline IF either fill or stroke is set.

        Args:
            vertexes (list): Point tuples

        Notes:
            Ensure that **kwargs default to `self` values!
        """
        # print(f'### dpp {kwargs.get("fill")=} {kwargs.get("stroke")=} {vertexes=}')
        if kwargs.get("stroke") or kwargs.get("fill"):
            cnv.draw_polyline(vertexes)
            return True
        return False

    def set_canvas_props(
        self,
        cnv=None,
        index=None,  # extract from list of potential values (usually Card options)
        **kwargs,
    ):
        """Wrapper is here to pass self attributes into set_canvas_props."""
        defaults = {}
        defaults["fill"] = self.fill
        defaults["stroke"] = self.stroke
        defaults["stroke_ends"] = self.stroke_ends
        defaults["stroke_width"] = self.stroke_width
        defaults["transparency"] = self.transparency
        defaults["dotted"] = self.dotted
        defaults["dashed"] = self.dashed
        if kwargs.get("rounded"):
            kwargs["lineJoin"] = 1
        # print(f'### SetCnvProps: {kwargs.keys()} \n {kwargs.get("closed", "?")=}')
        return tools.set_canvas_props(cnv, index, defaults, **kwargs)

    def set_abs_and_offset(self, cnv=None, off_x=0, off_y=0, ID=None, **kwargs):
        self._o = self.set_offset_props(off_x, off_y)
        # self._abs... variable are absolute locations in native units;
        #  They are for internal use only and are not expected
        #  to be called by the user.
        #  If set, they should be used to ignore/bypass any other values
        #  for calculating the starting point (or centre) for drawing a shape.
        self._abs_x = kwargs.get("_abs_x", None)
        self._abs_y = kwargs.get("_abs_y", None)
        self._abs_x1 = kwargs.get("_abs_x1", None)
        self._abs_y1 = kwargs.get("_abs_y1", None)
        self._abs_cx = kwargs.get("_abs_cx", None)
        self._abs_cy = kwargs.get("_abs_cy", None)
        self.use_abs = (
            True if self._abs_x is not None and self._abs_y is not None else False
        )
        self.use_abs_1 = (
            True if self._abs_x1 is not None and self._abs_y1 is not None else False
        )
        self.use_abs_c = (
            True if self._abs_cx is not None and self._abs_cy is not None else False
        )

    def draw(self, cnv=None, off_x=0, off_y=0, ID=None, **kwargs):
        """Draw an element on a given canvas."""
        self.set_abs_and_offset(cnv=cnv, off_x=off_x, off_y=off_y, ID=ID, **kwargs)
        # f"### BaseShape draw: {self.__class__.__name__} {self._abs_cx=} {self._abs_cy=} {self.use_abs_c=}"
        # feedback(f'### BaseShape draw: {self.__class__.__name__} {self._abs_x=} {self._abs_y=}')

    def check_settings(self) -> tuple:
        """Validate that the user-supplied parameters for choices are correct"""
        correct = True
        issue = []
        if self.align:
            if _lower(self.align) not in [
                "left",
                "right",
                "justify",
                "centre",
                "center",
                "l",
                "r",
                "j",
                "c",
            ]:
                issue.append(f'"{self.align}" is an invalid align!')
                correct = False
        # ---- image align
        if self.align_horizontal:
            if _lower(self.align_horizontal) not in [
                "left",
                "right",
                "centre",
                "center",
                "l",
                "r",
                "c",
            ]:
                issue.append(
                    f'"{self.align_horizontal}" is an invalid align_horizontal!'
                )
                correct = False
        if self.align_vertical:
            if _lower(self.align_vertical) not in [
                "top",
                "middle",
                "mid",
                "bottom",
                "t",
                "m",
                "b",
            ]:
                issue.append(f'"{self.align_vertical}" is an invalid align_vertical!')
                correct = False
        if self.edges:
            if not isinstance(self.edges, list):
                _edges = (
                    self.edges.split(",") if "," in self.edges else self.edges.split()
                )
            else:
                _edges = self.edges
            for edge in _edges:
                if _lower(edge) not in [
                    "north",
                    "south",
                    "east",
                    "west",
                    "n",
                    "e",
                    "w",
                    "s",
                ]:
                    issue.append(
                        f'"{edge}" is an invalid choice in edges {self.edges}!'
                    )
                    correct = False
        if self.flip:
            if _lower(self.flip) not in ["north", "south", "n", "s"]:
                issue.append(f'"{self.flip}" is an invalid flip!')
                correct = False
        if self.hand:
            if _lower(self.hand) not in [
                "west",
                "east",
                "w",
                "e",
            ]:
                issue.append(f'"{self.hand}" is an invalid hand!')
                correct = False
        if self.lines:
            if _lower(self.lines) not in [
                "all",
                "vertical",
                "horizontal",
                "vert",
                "horiz",
                "a",
                "v",
                "h",
            ]:
                issue.append(f'"{self.lines}" is an invalid lines setting!')
                correct = False
        if self.elevation:
            if _lower(self.elevation) not in [
                "vertical",
                "horizontal",
                "v",
                "h",
            ]:
                issue.append(f'"{self.elevation}" is an invalid elevation!')
                correct = False
        if self.orientation:
            if _lower(self.orientation) not in ["flat", "pointy", "f", "p"]:
                issue.append(f'"{self.orientation}" is an invalid orientation!')
                correct = False
        if self.perimeter:
            if _lower(self.perimeter) not in [
                "circle",
                "rectangle",
                "hexagon",
                "c",
                "r",
                "h",
            ]:
                issue.append(f'"{self.perimeter}" is an invalid perimeter!')
                correct = False
        if self.position:
            if _lower(self.position) not in [
                "top",
                "bottom",
                "center",
                "middle",
                "t",
                "b",
                "c",
                "m",
            ]:
                issue.append(f'"{self.position}" is an invalid position!')
                correct = False
        if self.petals_style:
            if _lower(self.petals_style) not in [
                "triangle",
                "sun",
                "rectangle",
                "petal",
                "windmill",
                "t",
                "s",
                "r",
                "p",
                "w",
            ]:
                issue.append(f'"{self.petals_style}" is an invalid petals style!')
                correct = False
        # ---- image operations
        if self.operation:
            if not isinstance(self.operation, (list, tuple)):
                issue.append(f'"{self.operation}" must be a list or set!')
                correct = False
            if len(self.operation) < 2:
                issue.append(
                    f'"{self.operation}" must contain at least type and value!'
                )
                correct = False
            if _lower(self.operation[0]) not in [
                "blur",
                "blurring",
                "b",
                "circle",
                "c",
                "ellipse",
                "e",
                "polygon",
                "p",
                "rounded",
                "rounding",
                "r",
            ]:
                issue.append(f'"{self.operation[0]}" is not a valid operation type!')
                correct = False
        # ---- line
        if self.rotation_point:
            if _lower(self.rotation_point) not in [
                "start",
                "centre",
                "center",
                "end",
                "s",
                "c",
                "e",
            ]:
                issue.append(f'"{self.rotation_point}" is an invalid rotation_point!')
                correct = False
        # ---- hexagons
        if self.coord_style:
            if _lower(self.coord_style) not in ["linear", "diagonal", "l", "d"]:
                issue.append(f'"{self.coord_style}" is an invalid coord_style!')
                correct = False
        # ---- grid_marks_style
        if self.grid_marks_style:
            if _lower(self.grid_marks_style) not in [
                "edge",
                "cross",
                "both",
                "e",
                "c",
                "b",
            ]:
                issue.append(
                    f'"{self.grid_marks_style}" is an invalid grid_marks_style!'
                )
                correct = False
        # ---- arrowhead style
        if self.arrow_style:
            if _lower(self.arrow_style) not in [
                "angle",
                "angled",
                "a",
                "notch",
                "notched",
                "n",
                "spear",
                "s",
                "triangle",  # default
                "t",
                "circle",
                "c",
            ]:
                issue.append(f'"{self.arrow_style}" is an invalid arrow_style!')
                correct = False
        # ---- line links style
        if self.links_style:
            if _lower(self.links_style) not in [
                "spoke",
                "s",
            ]:
                issue.append(f'"{self.links_style}" is an invalid links_style!')
                correct = False
        # ---- line arrows
        # if self.arrow_tail_style:
        #     if _lower(self.arrow_tail_style) not in [
        #         "line",
        #         "l",
        #         "line2",
        #         "l2",
        #         "line3",
        #         "l3",
        #         "feather",
        #         "f",
        #         "circle",
        #         "c",
        #     ]:
        #         issue.append(
        #             f'"{self.arrow_tail_style}" is an invalid arrow tail style!'
        #         )
        #         correct = False
        # ---- starfield
        if self.star_pattern:
            if _lower(self.star_pattern) not in ["random", "cluster", "r", "c"]:
                issue.append(f'"{self.star_pattern}" is an invalid starfield pattern!')
                correct = False
        # ---- dice pip shape
        if self.pip_shape:
            if isinstance(self.pip_shape, str):
                if _lower(self.pip_shape) not in ["circle", "diamond", "d", "c"]:
                    issue.append(
                        f'"{self.pip_shape}" is an invalid pre-defined pip_shape!'
                    )
                    correct = False
        # ---- rectangle - corners
        if self.corners_style:
            if _lower(self.corners_style) not in [
                "line",
                "l",
                "curve",
                "c",
                "photo",
                "p",
                "triangle",
                "t",
            ]:
                issue.append(f'"{self.corners_style}" is an invalid corners_style!')
                correct = False
        # ---- rectangle - notches
        if self.notch_style:
            if _lower(self.notch_style) not in [
                "snip",
                "s",
                "fold",
                "o",
                "bite",
                "b",
                "flap",
                "l",
                "step",
                "t",
                "arch",
                "arc",
                "a",
            ]:
                issue.append(f'"{self.notch_style}" is an invalid notch_style!')
                correct = False
        # ---- rectangle - peaks
        if self.peaks:
            if not isinstance(self.peaks, list):
                feedback(f"The peaks '{self.peaks}' is not a valid list!", True)
            for point in self.peaks:
                try:
                    _dir = point[0]
                    value = tools.as_float(point[1], " peaks value")
                    if _lower(_dir) not in ["n", "e", "w", "s", "*"]:
                        feedback(
                            f'The peaks direction must be one of n, e, s, w (not "{_dir}")!',
                            True,
                        )
                    if _dir == "*":
                        self.peaks_dict["n"] = value
                        self.peaks_dict["e"] = value
                        self.peaks_dict["w"] = value
                        self.peaks_dict["s"] = value
                    else:
                        if not self.peaks_dict.get(_dir):
                            self.peaks_dict[_dir] = value
                except Exception:
                    feedback(f'The peaks setting "{point}" is not valid!', True)
        # ---- rectangle - prows
        if self.prows:
            if not isinstance(self.prows, list):
                feedback(f"The prows '{self.prows}' is not a valid list!", True)
            for item in self.prows:
                if not isinstance(item, tuple):
                    feedback(
                        f'Each item in prows must be a set (not "{item}")!',
                        True,
                    )
                try:
                    _dir = item[0]
                    if _lower(_dir) not in ["n", "e", "w", "s", "*"]:
                        feedback(
                            f'The prows direction must be one of n, e, s, w (not "{_dir}")!',
                            True,
                        )
                    if _dir == "*":
                        self.prows_dict["n"] = item[1:] if len(item) > 1 else []
                        self.prows_dict["e"] = item[1:] if len(item) > 1 else []
                        self.prows_dict["w"] = item[1:] if len(item) > 1 else []
                        self.prows_dict["s"] = item[1:] if len(item) > 1 else []
                    else:
                        if not self.prows_dict.get(_dir):
                            self.prows_dict[_dir] = item[1:] if len(item) > 1 else []
                except Exception:
                    feedback(f'The prows setting "{point}" is not valid!', True)

        return correct, issue

    def to_alignment(self) -> Enum:
        """Convert local, English-friendly alignments to a PyMuPDF Enum."""
        match self.align:
            case "centre" | "center":
                self._alignment = TEXT_ALIGN_CENTER
            case "right":
                self._alignment = TEXT_ALIGN_RIGHT
            case "justify":
                # TEXT_ALIGN_JUSTIFY only achievable with “simple” (singlebyte) fonts
                # this includes the PDF Base 14 Fonts.
                self._alignment = TEXT_ALIGN_JUSTIFY
            case _:
                self._alignment = TEXT_ALIGN_LEFT
        return self._alignment

    def load_image(
        self,
        image_location: str | None = None,
        cache_directory: str | None = None,
    ) -> Image:
        """Load an image from file or website.

        Attempt to use local cache directory to retrieve an image
        for web-based assets, if possible.

        If image_location not found; try path in which script located...

        Args:
            image_location (str):
                full path or URL for image
            cache_directory (str):
                where to store a local for copy for URL-sourced images

        Returns:
            tuple:
                image (Image):
                    PIL Image object, if loaded, else None
                filename (str):
                   actual image location
        """

        def save_image_from_url(url: str):
            """Download image from network and save locally if not present."""
            # feedback(f"### image save: {url=} ")
            loc = urlparse(url)
            filename = loc.path.split("/")[-1]
            image_local = os.path.join(cache_directory, filename)
            if not os.path.exists(image_local):
                image = requests.get(url)
                with open(image_local, "wb") as f:
                    f.write(image.content)
            return image_local

        def get_image_from_svg(image_location: str | None = None):
            """Load SVG image and convert to PNG."""
            with open(image_location) as f:
                svg_code = f.read()  # could alter the SVG string here...
            png_bytes = cairosvg.svg2png(bytestring=svg_code.encode("utf-8"), dpi=300)
            image = Image.open(io.BytesIO(png_bytes))
            return image  # NO embedded filename!

        if not image_location:  # not the droids you're looking for... move along
            return None

        img = None
        image_local = image_location
        image_local = str(image_local)  # convert PosixPath, if needed

        if cache_directory:
            if tools.is_url_valid(image_location):
                image_local = save_image_from_url(image_location)

        # ---- check local files
        if not tools.is_url_valid(image_location):
            # not a filename
            if os.path.isdir(image_local):
                feedback(
                    f'The image "{image_location}" is a directory/folder, not a file',
                    True,
                )
                return None, None
            # relative paths
            if not os.path.isabs(image_location):
                filepath = tools.script_path()
                image_local = os.path.join(filepath, image_location)
            # check image exists
            if platform == "linux" or platform == "linux2":
                image_local = os.path.normpath(image_local.replace("\\", "/")).replace(
                    os.sep, "/"
                )
            if not os.path.exists(image_local):
                if os.path.exists(image_local + ".png"):
                    image_local = image_local + ".png"
                else:
                    feedback(
                        f'Unable to find or open image "{image_location}" (also tried in "{image_local}"',
                        False,
                        True,
                    )
                    return None, None

        try:
            img = Image.open(image_local)
        except UnidentifiedImageError:
            try:
                img = get_image_from_svg(image_local)
            except Exception:
                feedback(
                    f'Unable to open and process the image "{image_location}" as SVG',
                    True,
                    True,
                )
                return None, None
        except IsADirectoryError:
            feedback(f'The image "{image_location}" is a directory', False, True)
            return None, None

        return img, image_local

    def insert_image(
        self,
        pdf_page: muPage,
        image: Image,
        filename: str | None = None,
        origin: tuple = None,
        sliced: str | None = None,
        width_height: tuple = None,
        rotation: float = 0,
    ) -> Image:
        """Insert a PIL Image already loaded from a file or website.

        Args:
            image (Image):
                binary PIL Image
            filename (str):
                known path of Image
            origin (tuple):
                x, y location of image on Page
            sliced (str):
                what fraction of the image to return; one of
                't', 'm', 'b', 'l', 'c', or 'r'
            width_height (tuple):
                the (width, height) of the output frame for the image;
                will be used along with x,y to set size and position;
                will be recalculated if image has a rotation
            rotation (float):
                angle of image rotation (in degrees)

        Returns:
            Image

        Notes:

        """

        def slice_image(
            img: Image, slice_portion: str | None = None, width_height: tuple = (1, 1)
        ) -> tuple:
            """Slice off a portion of an Image while maintaining its aspect ratio

            Args:
                img (Image):
                    the binary PIL Image
                slice_portion (str):
                    what portion of the image to return
                width_height (tuple):
                    the (width, height) of the output frame for the image

            Returns:
                tuple (Image, str):
                    return the new binary PIL image and the filename

            Note:
                * Uses the CACHE_DIRECTORY to store these (temporary) images
                * An Image object has a filename attribute only if it was opened
                  using Image.open(). An image created from scratch will NOT have
                  this attribute; keep track of the file path using a variable
            """
            # feedback(f"### slice! {img=} {slice_portion=} {width_height=}")
            if not slice_portion:
                return (None, None)
            try:
                _slice = _lower(slice_portion)
                iwidth = img.size[0]
                iheight = img.size[1]
                icentre = (int(iwidth / 2), int(iheight / 2))
                slice_width, slice_height = 0.0, 0.0
                # calculate height of horizontal slice
                if _slice[0] in ["t", "m", "b"]:
                    slice_height = int(
                        min(iwidth * (width_height[1] / width_height[0]), iheight)
                    )
                    slice_height = slice_height // 3
                # calculate width of vertical slice
                elif _slice[0] in ["l", "c", "r"]:
                    slice_width = int(
                        min(iheight * (width_height[0] / width_height[1]), iwidth)
                    )
                    slice_width = slice_width // 3
                else:
                    feedback(f'The sliced value "{slice_portion}" is not valid!', True)
                # crop - needs a "box" which accepts a tuple with four values for
                #        the rectangle: left, upper, right, and lower
                img2 = None
                # print(f"{slice_width=} {slice_height=}  {iwidth=} {iheight=}")
                match _slice[0]:
                    case "t":  # top (horizontal slice)
                        img2 = img.crop((0, 0, iwidth, slice_height))
                    case "m":  # middle (horizontal slice)
                        upper = icentre[1] - int(slice_height / 2)
                        img2 = img.crop((0, upper, iwidth, upper + slice_height))
                    case "b":  # bottom (horizontal slice)
                        img2 = img.crop((0, iheight - slice_height, iwidth, iheight))
                    case "l":  # left (vertical slice)
                        img2 = img.crop((0, 0, slice_width, iheight))
                    case "c":  # centre (vertical slice)
                        middle = icentre[0] - int(slice_width / 2)
                        img2 = img.crop((middle, 0, middle + slice_width, iheight))
                    case "r":  # right (vertical slice)
                        img2 = img.crop((iwidth - slice_width, 0, iwidth, iheight))
                    case _:
                        raise NotImplementedError(f"Cannot process {slice_portion}")

                # create new file with sliced image
                try:
                    cache_directory = get_cache()
                    f_p = Path(img.filename)
                    img2_filename = f_p.stem + "_" + _slice[0] + f_p.suffix
                    sliced_filename = os.path.join(cache_directory, img2_filename)
                    img2.save(sliced_filename)
                    # see Notes above as to why to return the filename
                    return (img2, sliced_filename)
                except Exception as err:
                    feedback(
                        f'Unable to save image slice "{slice_portion}" - {err}', True
                    )
                    return (None, None)
            except Exception as err:
                feedback(
                    f'The sliced value "{slice_portion}" is not valid! ({err})', True
                )
            return (None, None)

        def image_bbox_resize(bbox: muRect, img: Image, rotation: float) -> muRect:
            """Recompute bounding Rect for Image with rotation to maintain image size.

            Args
                bbox: pymupdf Rect; original bounding box for the image
                image_path: str; full path to image file
                rotation: angle; degrees of image rotation
            Returns
                adjusted Rect (new bounding box)
            """
            if not rotation or rotation == 0:
                return bbox
            # Compute Rect center point
            center = (bbox.tl + bbox.br) / 2
            # Define the desired rotation Matrix
            matrx = Matrix(rotation)
            # Compute the tetragon (Quad) for the Rect rotation (around its center)
            quad = bbox.morph(center, matrx)
            # Compute the rectangle hull of the Quad for new boundary box
            new_bbox = quad.rect
            # Check image dimensions and ratios
            iwidth = img.size[0]
            iheight = img.size[1]
            iratio = iwidth / iheight
            bratio = new_bbox.width / new_bbox.height
            # Calculate new BBOX size based on image
            if iratio != bratio:
                if rotation > 270.0:
                    _rotation = rotation - 270.0
                elif rotation > 180.0:
                    _rotation = rotation - 180.0
                elif rotation > 90.0:
                    _rotation = rotation - 90.0
                else:
                    _rotation = rotation
                rotation_rad = math.radians(_rotation)
                img_height = bbox.width * iheight / iwidth
                new_bbox_height = bbox.width * math.sin(
                    rotation_rad
                ) + img_height * math.cos(rotation_rad)
                new_bbox_width = bbox.width * math.cos(
                    rotation_rad
                ) + img_height * math.sin(rotation_rad)
                new_bbox = muRect(
                    (center.x - new_bbox_width / 2.0, center.y - new_bbox_height / 2.0),
                    (center.x + new_bbox_width / 2.0, center.y + new_bbox_height / 2.0),
                )
            return new_bbox

        def image_render(img: Image, image_filename: str | None = None) -> object:
            """Draw a PIL Image."""
            try:
                image_local = img.filename  # only exist for open() image from file
            except AttributeError:
                image_local = (
                    image_filename  # need for this for new save() or stream image
                )
            if not image_local:
                image_local = image_filename
            if not image_local:
                feedback(
                    "The Image's filename was not supplied or could not be determined.",
                    False,
                    True,
                )
                return  # do NOT fail here as it breaks use of Images in cards/counters
            image_doc = None
            # ---- alter image
            if self.operation:
                if not isinstance(self.operation, list):
                    feedback(
                        "The Image operation must be a list, "
                        f"not a {type(self.operation).__name__}",
                        True,
                    )
                if len(self.operation) < 2:
                    quit()

                param1, param2, param3 = None, None, None
                if len(self.operation) == 3:
                    param1 = self.operation[2]
                if len(self.operation) == 4:
                    param1 = self.operation[3]
                if len(self.operation) == 5:
                    param1 = self.operation[4]
                match _lower(self.operation[0]):
                    case "circle" | "c":
                        image_doc = imaging.circle(
                            image_local, self.operation[1], param1, param2
                        )
                    case "ellipse" | "e":
                        image_doc = imaging.ellipse(
                            image_local, self.operation[1], param1, param2
                        )
                    case "polygon" | "p":
                        image_doc = imaging.polygon(
                            image_local, self.operation[1], param1, param2, param3
                        )
                    case "rounding" | "rounded" | "r":
                        image_doc = imaging.rounding(image_local, self.operation[1])
                    case "blurring" | "blur" | "b":
                        image_doc = imaging.blur(image_local, self.operation[1])
                    case _:
                        feedback(
                            f'The Image operation "{self.operation[0]}" is not a valid one',
                            True,
                        )
            else:
                image_doc = pymupdf.open(image_local)  # open file image as document

            # ---- draw image
            pdfbytes = image_doc.convert_to_pdf()  # make a 1-page PDF of it
            imgpdf = pymupdf.open("pdf", pdfbytes)
            rct = muRect(scaffold)
            pdf_page.show_pdf_page(
                rct,  # where to place the image (rect-like)
                imgpdf,  # source PDF
                pno=0,  # page number in *source* PDF (NOT current PDF)
                clip=None,  # only display this area (rect-like)
                rotate=self.rotation,  # rotate (float, any value)
                oc=0,  # control visibility via OCG / OCMD
                keep_proportion=True,  # keep aspect ratio
                overlay=True,  # put in foreground
            )
            if self.run_debug:
                DEBUG_COLOR = (
                    CMYK_DEBUG_COLOR
                    if globals.color_model == "CMYK"
                    else RGB_DEBUG_COLOR
                )
                debug_color = self.defaults.get("debug_color", DEBUG_COLOR)
                pdf_page.draw_rect(rct, color=colrs.get_color(debug_color))
            return image_local

        # ---- calculate BBOX for image
        width, height = width_height[0], width_height[1]
        scaffold = (origin[0], origin[1], origin[0] + width, origin[1] + height)
        if rotation is not None:
            # need a larger rect!
            new_origin = image_bbox_resize(muRect(scaffold), image, rotation)
            scaffold = (
                new_origin[0],
                new_origin[1],
                new_origin[2],
                new_origin[3],
            )
        # ---- render image
        try:
            if sliced:
                the_sliced_image, slice_filename = slice_image(
                    image, sliced, width_height
                )
                img = image_render(the_sliced_image, image_filename=slice_filename)
            else:
                img = image_render(image, filename)
            return img
        except IOError as err:
            feedback(
                f'Unable to find or open the image at "{filename}"' f" ({err}).",
                False,
                True,
            )
        return image

    def process_template(self, _dict):
        """Set values for properties based on those defined in a dictionary."""
        if not _dict:
            return
        if _dict.get("x"):
            self.x = _dict.get("x", 1)
        if _dict.get("y"):
            self.y = _dict.get("y", 1)
        if _dict.get("height"):
            self.height = _dict.get("height", 1)
        if _dict.get("width"):
            self.width = _dict.get("width", 1)
        if _dict.get("diameter"):
            self.diameter = _dict.get("diameter", 1)
        if _dict.get("radius"):
            self.radius = _dict.get("radius", self.diameter / 2.0 or 1)
        if _dict.get("rounding"):
            self.rounding = _dict.get("rounding", None)
        # if _dict.get('x'):
        #    self.x = _dict.get('x', 1)

    def can_draw_centred_shape(
        self, centre_shape, fail_on_invalid: bool = True
    ) -> bool:
        """Test if a given Shape can be drawn at centre of another."""
        if fail_on_invalid and not isinstance(centre_shape, BaseShape):
            _type = type(centre_shape)
            feedback(f"A shape is required - not a {_type} ({centre_shape})!", True)
        cshape_name = centre_shape.__class__.__name__
        if cshape_name in GRID_SHAPES_WITH_CENTRE:
            return True
        _name = cshape_name.replace("Shape", "")
        feedback(f"Cannot draw a centered {_name}!", True)
        return False

    def get_center(self) -> Point:
        """Attempt to get centre for a shape."""
        if self.cx is not None and self.cy is not None:
            return Point(self.cx, self.cy)
        if self.x is not None and self.y is not None and self.width and self.height:
            return Point(self.x + self.width / 2.0, self.y + self.height / 2.0)
        return None

    @functools.cache
    def get_circle_vertexes(self, directions, centre, radius) -> list:
        """Get a list of vertexes where radii intersect the circumference"""
        angles = tools.sequence_split(
            directions,
            unique=False,
            to_int=False,
            to_float=True,
            sep=" ",
            msg="",
        )
        vertexes = []
        for angle in angles:
            vtx = geoms.point_on_circle(centre, radius, angle)
            vertexes.append(vtx)
        return vertexes

    def get_bounds(self) -> Bounds:
        """Attempt to get bounds of Rectangle (or any Shape with height and width)."""
        if self.x and self.y and self.width and self.height:
            bounds = Bounds(self.x, self.x + self.width, self.y, self.y + self.height)
            return bounds
        return None

    def get_shape_in_grid(self, the_shape):
        """Returns shape contained in GridShape class."""
        # if inspect.isclass(the_shape) and the_shape.__class__.__name__ == 'GridShape':
        if isinstance(the_shape, GridShape):
            return the_shape.shape
        return the_shape

    def get_font_height(self) -> float:
        """Get height of a font in points."""
        # see Span Dictionary for ascender and descender of the font (float).
        # face = pdfmetrics.getFont(self.font_name).face
        # height = (face.ascent - face.descent) / 1000 * self.font_size
        # return height
        return float(self.font_size)

    def textify(
        self, index: int | None = None, text: str = "", default: bool = True
    ) -> str:
        """Extract text from a list, or create string, based on index & type."""
        _text = text
        if not _text and default:
            _text = self.text
        log.debug("text %s %s %s %s", index, text, _text, type(_text))
        if _text is None:
            return
        if hasattr(_text, "lower"):
            return _text
        try:
            return _text[index]
        except TypeError:
            return _text

    def points_to_value(
        self, value: float, units_name: str | None = None, decimals: int | None = None
    ) -> float:
        """Convert a point value to a units-based value."""
        try:
            match units_name:
                case "cm" | "centimetres":
                    val = float(value) / unit.cm
                case "mm" | "millimetres":
                    val = float(value) / unit.mm
                case "inch" | "in" | "inches":
                    val = float(value) / unit.inch
                case "points" | "pts":
                    val = float(value) / unit.pt
                case _:
                    val = float(value) / self.units
            if decimals:
                return round(val, decimals)
            return val
        except Exception as err:
            log.exception(err)
            feedback(
                f'Unable to do units conversion from "{value}" using {self.units}!',
                True,
            )

    @functools.lru_cache(maxsize=999)
    def as_point(
        self,
        xy: Point,
        units: float,
        center: Point | None = None,
        rotation: float | None = None,
    ) -> Point:
        """Create a Point in user units already offset from page margins."""
        if not xy:
            return None
        if not isinstance(xy, (Point, muPoint)):
            raise TypeError(f"The value {xy} is a not a Point and cannot be converted.")
        margin_left = globals.margins.left
        margin_top = globals.margins.top
        # print(f'as_point() {margin_left=} {margin_top=} {x=} {y=}')
        if rotation:
            xy = geoms.rotate_point_around_point(xy, center, rotation)
        xpt = round(xy.x / units - margin_left, 10)
        ypt = round(xy.y / units - margin_top, 10)
        return Point(xpt, ypt)

    def _commons(self, prop: str) -> object:
        """re"""
        if self.common:
            return vars(self.common).get(prop)

    def _v2p(self, value: Point, margin_offset: bool = True) -> Point:
        """Convert Point value using user units to a Point using points units."""
        margin_left, margin_top = 0.0, 0.0
        if margin_offset:
            margin_left = globals.margins.left
            margin_top = globals.margins.top
        try:
            return Point(
                float(value.x) * self.units + margin_left,
                float(value.y) * self.units + margin_top,
            )
        except Exception as err:
            log.exception(err)
            feedback(f'Unable to convert value "{value}" to points!', True)

    def _p2v(self, value: float, decimals: int = 4) -> float:
        """Convert value in points to a rounded, units-based value using user units."""
        try:
            return round(float(value) / self.units, decimals)
        except Exception as err:
            log.exception(err)
            feedback(
                f'Unable to do units conversion from "{value}" using {self.units}!',
                True,
            )

    def _l2v(
        self, values: list, decimals: int = 4, margin_offset: bool = False
    ) -> list:
        """Convert Points list to rounded, units-based values list using user units.

        Args:
            values: list of Points to be converted
            decimals: number of decimals to be rounded
            margin_offset: if True, values should be offset from page margins
        """
        margin_left, margin_top = 0.0, 0.0
        if margin_offset:
            margin_left = globals.margins.left
            margin_top = globals.margins.top
        try:
            _values = [
                Point(
                    round(float(value.x) / self.units - margin_left, decimals),
                    round(float(value.y) / self.units - margin_top, decimals),
                )
                for value in values
            ]
            return _values
        except Exception as err:
            log.exception(err)
            feedback(
                f'Unable to do units conversion from "{values}" using {self.units}!',
                True,
            )

    def values_to_points(self, items: list, units_name=None) -> list:
        """Convert a list of values to point units."""
        try:
            match units_name:
                case "cm" | "centimetres":
                    return [float(item) * unit.cm for item in items]
                case "mm" | "millimetres":
                    return [float(item) * unit.mm for item in items]
                case "inch" | "in" | "inches":
                    return [float(item) * unit.inch for item in items]
                case "points" | "pts":
                    return [float(item) * unit.pt for item in items]
                case None:
                    return [float(item) * self.units for item in items]
                case _:
                    feedback(f'Unable to convert units "{units_name}" to points!', True)
        except Exception as err:
            log.exception(err)
            feedback(f'Unable to convert value(s) "{items}" to points!', True)

    def text_properties(self, string=None, **kwargs) -> dict:
        """Set properties used by PyMuPDF to draw text."""
        keys = {}
        keys["fontsize"] = kwargs.get("font_size", self.font_size)
        keys["fontname"] = kwargs.get("font_name", self.font_name)
        if isinstance(keys["fontname"], list):
            keys["fontname"] = tuple(keys["fontname"])
        font, keys["fontfile"], keys["fontname"], keys["mu_font"] = (
            tools.get_font_by_name(keys["fontname"])
        )
        _outlined = kwargs.get("outlined", self.outlined)
        if _outlined:
            keys["render_mode"] = 2  # default render_mode=0

        _color = kwargs.get("stroke", self.stroke)
        keys["color"] = colrs.get_color(_color)

        if kwargs.get("fill") and _outlined:
            _fill = kwargs.get("fill", self.fill)
            keys["fill"] = colrs.get_color(_fill)
        else:
            keys["fill"] = keys["color"]

        keys["align"] = self.to_alignment()

        _lineheight = kwargs.get("line_height", None)
        keys["lineheight"] = self.kw_float(_lineheight, "line_height")

        _border_width = kwargs.get("text_stroke_width", self.text_stroke_width)
        if _border_width is not None:
            keys["border_width"] = tools.as_float(_border_width, "border_width")

        _invisible = kwargs.get("invisible", self.invisible)
        if _invisible:
            keys["render_mode"] = 3

        _stroke_transparency = kwargs.get(
            "stroke_transparency", self.stroke_transparency
        )
        if _stroke_transparency is not None:
            _stroke_opacity = tools.as_float(
                _stroke_transparency, "stroke_transparency"
            )
            keys["stroke_opacity"] = colrs.get_opacity(_stroke_opacity)

        _fill_transparency = kwargs.get("fill_transparency", self.fill_transparency)
        if _fill_transparency is not None:
            _fill_opacity = tools.as_float(_fill_transparency, "fill_transparency")
            keys["fill_opacity"] = colrs.get_opacity(_fill_opacity)

        # potential other properties
        # keys['idx'] = 0
        # keys['miter_limit'] = 1
        # keys['encoding'] = pymupdf.TEXT_ENCODING_LATIN
        # keys['oc'] = 0
        # keys['overlay'] = True
        # keys['expandtabs'] = 8
        # keys['charwidths'] = None

        return keys

    def handle_custom_values(self, the_element, ID):
        """Process custom values for a Shape's properties.

        Custom values should be stored in self.deck_data as a list of dicts:
        e.g. [{'SUIT': 'hearts', 'VALUE': 10}, {'SUIT': 'clubs', 'VALUE': 10}]
        which are used for a set of Cards, or similar placeholder items.

        Values can be accessed via a Jinja template using e.g. T("{{ SUIT }}")
        """
        from .shapes import VirtualShape

        def processed_value(value):

            if isinstance(value, (BaseShape, muShape, muPage, VirtualShape)):
                return None

            elif isinstance(value, Template):
                if not self.deck_data:
                    feedback(
                        "Cannot use T() or S() command without Data already defined!",
                        False,
                    )
                    feedback(
                        "Check that Data command is used and has valid data before Deck command is called.",
                        True,
                    )
                record = self.deck_data[ID]
                try:
                    custom_value = value.render(record)
                    # print('### Template', f'{ID=} {key=} {custom_value=}')
                    return custom_value
                except jinja2.exceptions.UndefinedError as err:
                    feedback(f"Unable to process data with this template ({err})", True)
                except Exception as err:
                    feedback(f"Unable to process data with this template ({err})", True)

            elif isinstance(value, TemplatingType):
                if not self.deck_data:
                    feedback(
                        "Cannot use T() or S() command without Data already defined!",
                        False,
                    )
                    feedback(
                        "Check that Data command is used and has valid data before Deck command is called.",
                        True,
                    )
                record = self.deck_data[ID]
                try:
                    custom_value = value.template.render(record)
                    # print('### TT', f'{ID=} {key=} {custom_value=} {value.function=}')
                    if value.function:
                        try:
                            custom_value = value.function(custom_value)
                        except Exception as err:
                            feedback(
                                f"Unable to process data with function '{ value.function}' ({err})",
                                True,
                            )

                    return custom_value
                except jinja2.exceptions.UndefinedError as err:
                    feedback(f"Unable to process data with this template ({err})", True)
                except Exception as err:
                    feedback(f"Unable to process data with this template ({err})", True)

            elif isinstance(value, LookupType):
                record = self.deck_data[ID]
                lookup_value = record[value.column]
                custom_value = value.lookups.get(lookup_value, None)
                return custom_value
                # print('### LookupType', f'{ID=} {key=} {custom_value=}', '=>', getattr(new_element, key))
            elif isinstance(value, PosixPath):
                # print(f'### HCV {ID=} {key=} {value=}')
                return None
            else:
                raise NotImplementedError(f"Cannot handle value of type: {type(value)}")

            return None

        new_element = None
        # print('### handle_custom_values ShapeType ::', type(the_element))
        if isinstance(the_element, BaseShape):
            new_element = copy.copy(the_element)
            keys = vars(the_element).keys()
            for key in keys:
                value = getattr(the_element, key)
                # Note - Hexagon orientation is an example of an Enum
                if value is None or isinstance(
                    value, (str, int, float, list, tuple, range, Enum)
                ):
                    continue
                if isinstance(value, dict):
                    updated = False
                    for dkey, val in value.items():
                        if val is None or isinstance(
                            val, (str, int, float, list, tuple, range)
                        ):
                            continue
                        custom_value = processed_value(val)
                        if custom_value is not None:
                            value[dkey] = custom_value
                            updated = True
                    if updated:
                        setattr(new_element, key, value)
                else:
                    custom_value = processed_value(value)
                    if custom_value is not None:
                        setattr(new_element, key, custom_value)
            return new_element
        return the_element  # no changes needed or made

    def draw_multi_string(
        self, canvas, xm, ym, string, align=None, rotation=0, valign=None, **kwargs
    ):
        """Low-level text drawing, split string (\n) if needed, with align and rotation.

        Args:
            * canvas (pymupdf Shape): set by calling function; which
              should access globals.canvas or BaseShape.canvas
            * xm (float) and ym (float): must be in native units (i.e. points)!
            * string (str): the text to draw/write
            * align (str): one of [centre|right|left|None] horiz alignment of text
            * rotation (float): an angle in degrees; anti-clockwise from East
            * valign (str): one of [top|centre|bottom|None] vert alignment of text

        Kwargs:
            * locale (dict): created from Locale namedtuple
            * font_size (float): height of characters
            * font_name (str): name pf font
            * stroke (str): color of text outline
            * fill (str): color of text fill
            * fill_transparency (float): percent transparent (100 is non-transparent)
            * stroke_transparency (float): percent transparent (100 is non-transparent)
            * outlined (bool): draw outline without fill
            * invisible (bool): do not draw text at all
            * stroke_width (float): thickness of text outline
            * absolute (bool): the xm and ym value represent absolute centre

        Notes:
            Drawing using HTML CSS-styling is handled in the Text shape
        """

        def move_string_start(
            text, point, font, fontsize, rotation, align, valign, absolute
        ):
            # ---- compute text length bt font and fontsize
            tl = font.text_length(text, fontsize=fontsize)
            py = point.y
            px = point.x
            if absolute:
                # calc rotation point
                if rotation < 0:
                    ante_rotation = 90 - rotation
                else:
                    ante_rotation = 90 - rotation
                rp = geoms.point_from_angle(point, fontsize / 3.0, ante_rotation)
                # get origin (lower-left for text string)
                py = rp.y
                px = rp.x - tl / 2.0
                # flip
                if abs(round(rotation, 6)) == 180.0:
                    py = point.y - fontsize / 3.0
                    px = point.x - tl / 2.0
                origin = muPoint(px, py)
                # feedback(f"### move absolute {point=} {origin=} {tl=} ")
            else:
                if valign in ["centre", "center", "c"]:
                    py = point.y + fontsize / 2.0
                if align in ["centre", "center", "c"]:
                    origin = muPoint(px - tl / 2.0, py)
                elif align in ["right", "r"]:
                    origin = muPoint(px - tl, py)
                else:
                    origin = muPoint(px, py)  # left
                # feedback(f"### move relative {point=} {origin=} {align=} {valign=}")
            return origin  # lower-left for text string

        if not string:
            return None
        # ---- deprecated
        if kwargs.get("text_sequence", None):
            raise NotImplementedError("No text_sequence please!")
        # ---- process locale data (dict via Locale namedtuple) using jinja2
        #      this should include the item's sequence number and current page
        _locale = kwargs.get("locale", None)
        if _locale:
            # feedback(f"\n### multistring {string=} {_locale=}")
            string = tools.eval_template(string, _locale)
        # ---- align and font
        align = align or self.align
        valign = valign or self.valign
        # ---- text properties
        keys = self.text_properties(**kwargs)
        # feedback(f"\n### {string=} {kwargs=} {rotation=} {kwargs.get('absolute')=}")
        keys.pop("align")
        font, _, _, _ = tools.get_font_by_name(keys["fontname"])
        keys["fontname"] = keys["mu_font"]
        keys.pop("mu_font")
        # ---- calculate start
        if kwargs.get("absolute"):
            point = move_string_start(
                string,
                muPoint(xm, ym),
                font,
                keys["fontsize"],
                rotation,
                None,
                None,
                True,
            )
        elif align or valign:
            point = move_string_start(
                string,
                muPoint(xm, ym),
                font,
                keys["fontsize"],
                rotation,
                align,
                valign,
                False,
            )
        else:
            point = muPoint(xm, ym)
        # ---- rotation transform
        if rotation:
            dx = font.text_length(string, fontsize=keys["fontsize"]) / 2
            midpt = muPoint(point.x + dx, point.y)
            # feedback(f"### multistring {rotation} {string=} {midpt=} ")
            # self.dot = 0.05; self.draw_dot(canvas, midpt.x, midpt.y)
            morph = (midpt, Matrix(rotation))
        else:
            morph = None

        # ---- draw text
        try:
            # insert_text(  # pymupdf function
            #     point, text, *, fontsize=11, fontname='helv', fontfile=None,
            #     set_simple=False, encoding=TEXT_ENCODING_LATIN, color=None,
            #     lineheight=None, fill=None, render_mode=0, miter_limit=1,
            #     border_width=1, rotate=0, morph=None, stroke_opacity=1,
            #     fill_opacity=1, oc=0)
            # print(f'### L3245 insert_text:: {point=} {string=} {morph=} \n{keys=}')
            # print(f'### L3245 canvas.insert_text:: {point=}')
            canvas.insert_text(point, string, morph=morph, **keys)
        except Exception as err:
            if "need font file" in str(err):
                feedback(
                    f'The font "{self.font_name}" cannot be found -'
                    " please check spelling and/or location",
                    True,
                )
            else:
                feedback(f'Cannot write "{string}" (Error: {err})', True)

    def draw_string(self, canvas, xs, ys, string, align=None, rotation=0, **kwargs):
        """Draw a multi-string on the canvas."""
        self.draw_multi_string(
            canvas=canvas,
            x=xs,
            y=ys,
            string=string,
            align=align,
            rotation=rotation,
            **kwargs,
        )

    def draw_heading(
        self, canvas, ID, xh, yh, y_offset=0, align=None, rotation=0, **kwargs
    ):
        """Draw the heading for a shape (normally above the shape).

        Requires native units (i.e. points)!
        """
        ttext = self.textify(index=ID, text=self.heading, default=False)
        _rotation = rotation or self.heading_rotation
        if ttext is not None or ttext != "":
            _ttext = str(ttext)
            y_off = y_offset or self.title_size / 2.0
            y = yh + self.unit(self.heading_my)
            x = xh + self.unit(self.heading_mx)
            kwargs["font_name"] = self.heading_font or self.font_name
            kwargs["font_size"] = self.heading_size
            kwargs["stroke"] = kwargs.get("heading_stroke", self.heading_stroke)
            kwargs["stroke_transparency"] = self.heading_transparency
            center_point = kwargs.get("rotation_point", None)
            if center_point and _rotation:
                point_to_rotate = muPoint(x, y - y_off)
                rpt = geoms.rotate_point_around_point(
                    point_to_rotate, center_point, _rotation
                )
                # self.dot = 0.05; self.draw_dot(canvas, rpt.x, rpt.y)
                self.draw_multi_string(
                    canvas,
                    rpt.x,
                    rpt.y,
                    _ttext,
                    align=align,
                    rotation=_rotation,
                    **kwargs,
                )
            else:
                # self.dot = 0.05; self.draw_dot(canvas, x, y - y_off)
                self.draw_multi_string(
                    canvas,
                    x,
                    y - y_off,
                    _ttext,
                    align=align,
                    rotation=_rotation,
                    **kwargs,
                )
            if isinstance(canvas, muShape):
                canvas.commit()

    def draw_label(
        self, canvas, ID, xl, yl, align=None, rotation=0, centred=True, **kwargs
    ):
        """Draw the label for a shape (usually at the centre).

        Requires native units (i.e. points)!
        """
        # feedback(f' @@@ base.draw_label {ID=} {kwargs.keys()=}')
        if kwargs.get("label_sequence", False):
            self.label = f"{ID}"
        ttext = self.textify(index=ID, text=self.label, default=False)
        _rotation = rotation or self.label_rotation
        if ttext is not None or ttext != "":
            _ttext = str(ttext)
            yl = yl + (self.label_size / 3.0) if centred else yl
            y = yl + self.unit(self.label_my)
            x = xl + self.unit(self.label_mx)
            kwargs["font_name"] = self.label_font or self.font_name
            kwargs["font_size"] = self.label_size
            kwargs["stroke"] = kwargs.get("label_stroke", self.label_stroke)
            kwargs["stroke_transparency"] = self.label_transparency
            align = kwargs.get("label_align", "centre")
            # if ttext: feedback(f' @@@ base.draw_label {ID=} {ttext=} {align=} {x=} {y=}')
            center_point = kwargs.get("rotation_point", None)
            if center_point and _rotation:
                point_to_rotate = muPoint(x, y)
                rpt = geoms.rotate_point_around_point(
                    point_to_rotate, center_point, _rotation
                )
                # self.dot = 0.05; self.draw_dot(canvas, rpt.x, rpt.y)
                self.draw_multi_string(
                    canvas,
                    rpt.x,
                    rpt.y,
                    _ttext,
                    align=align,
                    rotation=_rotation,
                    **kwargs,
                )
            else:
                # self.dot = 0.05; self.draw_dot(canvas, x, y)
                self.draw_multi_string(
                    canvas,
                    x,
                    y,
                    _ttext,
                    align=align,
                    rotation=_rotation,
                    **kwargs,
                )
            if isinstance(canvas, muShape):
                canvas.commit()

    def draw_title(
        self, canvas, ID, xt, yt, y_offset=0, align=None, rotation=0, **kwargs
    ):
        """Draw the title for a shape (normally below the shape).

        Requires native units (i.e. points)!
        """
        ttext = self.textify(index=ID, text=self.title, default=False)
        _rotation = rotation or self.title_rotation
        if ttext is not None or ttext != "":
            _ttext = str(ttext)
            y_off = y_offset or self.title_size
            y = yt + self.unit(self.title_my)
            x = xt + self.unit(self.title_mx)
            kwargs["font_name"] = self.title_font or self.font_name
            kwargs["font_size"] = self.title_size
            kwargs["stroke"] = kwargs.get("title_stroke", self.title_stroke)
            kwargs["stroke_transparency"] = self.title_transparency
            center_point = kwargs.get("rotation_point", None)
            if center_point and _rotation:
                point_to_rotate = muPoint(x, y + y_off)
                rpt = geoms.rotate_point_around_point(
                    point_to_rotate, center_point, _rotation
                )
                # self.dot = 0.05; self.draw_dot(canvas, rpt.x, rpt.y)
                self.draw_multi_string(
                    canvas,
                    rpt.x,
                    rpt.y,
                    _ttext,
                    align=align,
                    rotation=_rotation,
                    **kwargs,
                )
            else:
                # self.dot = 0.05; self.draw_dot(canvas, x, y + y_off)
                self.draw_multi_string(
                    canvas,
                    x,
                    y + y_off,
                    _ttext,
                    align=align,
                    rotation=_rotation,
                    **kwargs,
                )
            if isinstance(canvas, muShape):
                canvas.commit()

    def draw_radii_label(
        self, canvas, ID, xl, yl, align=None, rotation=0, centred=True, **kwargs
    ):
        """Draw the label for a radius (usually at the centre).

        Requires native units (i.e. points)!
        """
        if not self.radii_label:
            return
        ttext = self.textify(index=ID, text=self.radii_label, default=False)
        _rotation = rotation or self.radii_labels_rotation
        if ttext is not None or ttext != "":
            _ttext = str(ttext)
            yl = yl - (self.radii_labels_size / 3.0) if centred else yl
            y = yl + self.unit(self.radii_labels_my)
            x = xl + self.unit(self.radii_labels_mx)
            kwargs["font_name"] = self.radii_labels_font
            kwargs["stroke"] = self.radii_labels_stroke
            kwargs["font_size"] = self.radii_labels_size
            # print(f'*** draw_radii_label {rotation=}')
            self.draw_multi_string(
                canvas, x, y, _ttext, align=align, rotation=_rotation, **kwargs
            )
            if isinstance(canvas, muShape):
                canvas.commit()

    def draw_dot(self, canvas, x, y, **kwargs):
        """Draw a small dot on a shape (normally the centre)."""
        if self.dot:
            # print(f'*** draw_dot {x=} {y=} {kwargs=}' )
            dot_size = self.unit(self.dot)
            kwargs["fill"] = kwargs.get("fill_dot", self.dot_stroke)
            kwargs["stroke"] = kwargs.get("stroke_dot", self.dot_stroke)
            canvas.draw_circle((x, y), dot_size)
            self.set_canvas_props(cnv=canvas, index=None, **kwargs)

    def draw_cross(self, canvas, xd, yd, **kwargs):
        """Draw a cross on a shape (normally the centre)."""
        if self.cross:
            # ---- properties
            cross_size = self.unit(self.cross)
            rotation = kwargs.get("rotation", self.rotation)
            if rotation:
                kwargs["rotation"] = rotation
                kwargs["rotation_point"] = muPoint(xd, yd)
            kwargs["fill"] = self.cross_stroke
            kwargs["stroke"] = self.cross_stroke
            kwargs["stroke_width"] = self.cross_stroke_width
            kwargs["stroke_ends"] = self.cross_ends
            # ---- horizontal line
            pt1 = geoms.Point(xd - cross_size / 2.0, yd)
            pt2 = geoms.Point(xd + cross_size / 2.0, yd)
            canvas.draw_line(pt1, pt2)
            # ---- vertical line
            pt1 = geoms.Point(xd, yd - cross_size / 2.0)
            pt2 = geoms.Point(xd, yd + cross_size / 2.0)
            canvas.draw_line(pt1, pt2)
            self.set_canvas_props(cnv=canvas, index=None, **kwargs)

    def draw_arrowhead(
        self, cnv, point_start: geoms.Point, point_end: geoms.Point, **kwargs
    ):
        """Draw arrowhead at the end of a line segment

        Args:
            point_start: start point of line
            point_end: end point of line

        Notes:
            * for curved lines, the kwargs should include circle_centre and
              circle_radius - these are used to recalculate the point_start
              based on a chord for the circle
        """
        self.arrow_style = self.arrow_style or "triangle"  # default
        if self.arrow_position:
            tips = []
            steps = tools.sequence_split(
                self.arrow_position,
                unique=False,
                to_int=False,
                to_float=True,
                msg=" for arrow_position",
            )
            for step in steps:
                if step > 1:
                    feedback("The arrow_position value must be less than 1", True)
                the_tip = geoms.fraction_along_line(point_start, point_end, step)
                tips.append(the_tip)
        else:
            tips = [point_end]
        for the_tip in tips:
            head_width = (
                self.unit(self.arrow_width)
                if self.arrow_width
                else (self.stroke_width * 4 + self.stroke_width)
            )
            _head_height = math.sqrt(head_width**2 - (0.5 * head_width) ** 2)
            head_height = (
                self.unit(self.arrow_height) if self.arrow_height else _head_height
            )
            pt1 = geoms.Point(the_tip.x - head_width / 2.0, the_tip.y + head_height)
            pt2 = the_tip
            pt3 = geoms.Point(the_tip.x + head_width / 2.0, the_tip.y + head_height)
            vertexes = [pt1, pt2, pt3]
            kwargs["vertices"] = vertexes
            kwargs["stroke_width"] = 0.01
            # print(f'{self.arrow_stroke=} {self.arrow_fill=} {self.stroke=}')
            kwargs["fill"] = self.arrow_fill or self.stroke
            kwargs["stroke"] = self.arrow_stroke or self.stroke
            kwargs["fill"] = self.arrow_fill or self.stroke
            kwargs["closed"] = True
            # curved line?
            ccentre = kwargs.get("circle_centre", None)
            cradius = kwargs.get("circle_radius", None)
            curve = kwargs.get("curve", 0)
            if ccentre and cradius:
                # recalc point_start using chord on the circle
                end_pts = geoms.circle_chord_endpoints(
                    ccentre, cradius, point_end, head_height
                )
                if curve >= 0:
                    point_start = end_pts[1]
                else:
                    point_start = end_pts[0]  # reverse direction
            deg, _ = geoms.angles_from_points(point_start, point_end)
            if point_start.x != point_end.x:
                kwargs["rotation"] = 180 + deg
                kwargs["rotation_point"] = the_tip
            else:
                if point_end.y > point_start.y:
                    kwargs["rotation"] = 180
                    kwargs["rotation_point"] = the_tip
                else:
                    kwargs["rotation"] = 0
                    kwargs["rotation_point"] = None

            match _lower(self.arrow_style):
                case "triangle" | "t":
                    pass
                case "spear" | "s":
                    pt4 = geoms.Point(the_tip.x, the_tip.y + 2.0 * head_height)
                    vertexes.append(pt4)
                case "angle" | "angled" | "a":
                    kwargs["stroke_width"] = self.stroke_width
                    kwargs["closed"] = False
                    kwargs["fill"] = None
                case "notch" | "notched" | "n":
                    pt4 = geoms.Point(the_tip.x, the_tip.y + 0.5 * head_height)
                    vertexes.append(pt4)
                case "circle" | "c":
                    pt4 = geoms.point_on_line(point_end, point_start, head_height / 2.0)
            # ---- draw and set props
            # print(f'*** {vertexes=} {kwargs=}')
            self._debug(cnv, vertices=vertexes)  # needs: self.debug=True
            match _lower(self.arrow_style):
                case "circle" | "c":
                    cnv.draw_circle(center=(pt4.x, pt4.y), radius=head_width / 2.0)
                    kwargs["rotation"] = None
                    kwargs["rotation_point"] = None
                case _:
                    cnv.draw_polyline(vertexes)
            self.set_canvas_props(cnv=cnv, index=None, **kwargs)

    def draw_lines_between_sides(
        self,
        cnv,
        side: float,
        line_count: int,
        vertices: list,
        left_nodes: tuple,
        right_nodes: tuple,
        skip_ends: bool = True,
    ):
        """Draw lines between opposing sides of a shape

        Args:
            side: length of a side
            line_count: number of connecting lines
            vertices: list of the Points making up the shape
            left_nodes: IDs of the two vertices on either end of one of the sides
            right_nodes: IDs of the two vertices on either end of the opposite side
            skip_ends: if True, do not draw the first or last connecting line

        Note:
            * Vertices normally go clockwise from bottom/lower left
            * Directions of vertex indices in left- and right-sides must be the same
        """
        # delta = side / (line_count + 1)
        # lines and line intervals
        left_length = geoms.length_of_line(
            vertices[left_nodes[0]], vertices[left_nodes[1]]
        )
        delta_left = left_length / (line_count + 1)
        right_length = geoms.length_of_line(
            vertices[right_nodes[0]], vertices[right_nodes[1]]
        )
        delta_right = right_length / (line_count + 1)
        # feedback(f'### draw_lines_between {line_count=} {delta_left=} {delta_right=}')
        for number in range(0, line_count + 2):
            if skip_ends:
                if number == line_count + 1 or number == 0:
                    continue
            left_pt = geoms.point_on_line(
                vertices[left_nodes[0]], vertices[left_nodes[1]], delta_left * number
            )
            right_pt = geoms.point_on_line(
                vertices[right_nodes[0]], vertices[right_nodes[1]], delta_right * number
            )
            cnv.draw_line(left_pt, right_pt)

    def draw_border(self, cnv, border: tuple, ID: int | None = None, **kwargs):
        """Draw a border line for an area based on its settings."""
        # feedback(f'### border {self.__class__.__name__} {border=} {ID=}')
        if not isinstance(border, tuple):
            feedback(
                'The "borders" property must contain a list of one or more sets'
                f' - not "{border}"',
                True,
            )
        border_vertexes = kwargs.get("vertexes", self.vertexes)
        # ---- assign tuple values
        bdirections, bwidth, bcolor, bstyle, dotted, dashed = (
            None,
            None,
            globals.black,
            None,
            False,
            None,
        )
        if len(border) >= 4:
            bstyle = border[3]
        if len(border) >= 3:
            bcolor = border[2]
        if len(border) >= 2:
            bdirections = border[0]
            bwidth = border[1]
        if len(border) <= 1:
            feedback(
                'A "borders" set must contain: direction, width, color'
                f' and an optional style - not "{border}"',
                True,
            )
        # ---- line styles
        bwidth = tools.as_float(bwidth, "")
        if bstyle is True:
            dotted = True
        else:
            dashed = bstyle
        # ---- multi-directions
        shape_name = self.__class__.__name__.replace("Shape", "")
        match self.__class__.__name__:
            case "RectangleShape" | "SquareShape" | "TrapezoidShape" | "TableShape":
                _bdirections = tools.validated_directions(
                    bdirections, DirectionGroup.CARDINAL, f"{shape_name.lower()} border"
                )
            case "RhombusShape":
                _bdirections = tools.validated_directions(
                    bdirections, DirectionGroup.ORDINAL, f"{shape_name.lower()} border"
                )
            case "HexShape":
                if self.orientation == "pointy":
                    _bdirections = tools.validated_directions(
                        bdirections,
                        DirectionGroup.HEX_POINTY_EDGE,
                        f"{shape_name.lower()} border",
                    )
                elif self.orientation == "flat":
                    _bdirections = tools.validated_directions(
                        bdirections,
                        DirectionGroup.HEX_FLAT_EDGE,
                        f"{shape_name.lower()} border",
                    )
                else:
                    raise ValueError(
                        f'Invalid orientation "{self.orientation}" for {shape_name}'
                    )
            case _:
                feedback(f"Cannot draw borders for a {shape_name}", True)

        for bdirection in _bdirections:
            if not bdirection:
                continue
            if not border_vertexes:
                feedback(
                    f"Cannot draw borders for a {shape_name} with no vertices!", True
                )
            # ---- get line start & end
            match self.__class__.__name__:
                # ---- * Rect, Sq, Trap
                case "RectangleShape" | "SquareShape" | "TrapezoidShape" | "TableShape":
                    match bdirection:  # vertices anti-clockwise from top-left
                        case "w":
                            x, y = border_vertexes[0][0], border_vertexes[0][1]
                            x_1, y_1 = border_vertexes[1][0], border_vertexes[1][1]
                        case "s":
                            x, y = border_vertexes[1][0], border_vertexes[1][1]
                            x_1, y_1 = border_vertexes[2][0], border_vertexes[2][1]
                        case "e":
                            x, y = border_vertexes[2][0], border_vertexes[2][1]
                            x_1, y_1 = border_vertexes[3][0], border_vertexes[3][1]
                        case "n":
                            x, y = border_vertexes[3][0], border_vertexes[3][1]
                            x_1, y_1 = border_vertexes[0][0], border_vertexes[0][1]
                        case _:
                            feedback(
                                f"Invalid direction ({bdirection}) for {shape_name} border",
                                True,
                            )
                # ---- * Rhombus
                case "RhombusShape":
                    match bdirection:
                        case "se":
                            x, y = border_vertexes[1][0], border_vertexes[1][1]
                            x_1, y_1 = border_vertexes[2][0], border_vertexes[2][1]
                        case "ne":
                            x, y = border_vertexes[2][0], border_vertexes[2][1]
                            x_1, y_1 = border_vertexes[3][0], border_vertexes[3][1]
                        case "nw":
                            x, y = border_vertexes[3][0], border_vertexes[3][1]
                            x_1, y_1 = border_vertexes[0][0], border_vertexes[0][1]
                        case "sw":
                            x, y = border_vertexes[0][0], border_vertexes[0][1]
                            x_1, y_1 = border_vertexes[1][0], border_vertexes[1][1]
                        case _:
                            feedback(
                                f"Invalid direction ({bdirection}) for {shape_name} border",
                                True,
                            )
                # ---- * Hex
                case "HexShape":
                    if self.orientation == "pointy":
                        match bdirection:
                            case "se":
                                x, y = border_vertexes[2][0], border_vertexes[2][1]
                                x_1, y_1 = border_vertexes[3][0], border_vertexes[3][1]
                            case "e":
                                x, y = border_vertexes[3][0], border_vertexes[3][1]
                                x_1, y_1 = border_vertexes[4][0], border_vertexes[4][1]
                            case "ne":
                                x, y = border_vertexes[4][0], border_vertexes[4][1]
                                x_1, y_1 = border_vertexes[5][0], border_vertexes[5][1]
                            case "nw":
                                x, y = border_vertexes[5][0], border_vertexes[5][1]
                                x_1, y_1 = border_vertexes[0][0], border_vertexes[0][1]
                            case "w":
                                x, y = border_vertexes[0][0], border_vertexes[0][1]
                                x_1, y_1 = border_vertexes[1][0], border_vertexes[1][1]
                            case "sw":
                                x, y = border_vertexes[1][0], border_vertexes[1][1]
                                x_1, y_1 = border_vertexes[2][0], border_vertexes[2][1]
                            case _:
                                feedback(
                                    f"Invalid direction ({bdirection}) for pointy {shape_name} border",
                                    True,
                                )
                    elif self.orientation == "flat":
                        match bdirection:
                            case "s":
                                x, y = border_vertexes[1][0], border_vertexes[1][1]
                                x_1, y_1 = border_vertexes[2][0], border_vertexes[2][1]
                            case "se":
                                x, y = border_vertexes[2][0], border_vertexes[2][1]
                                x_1, y_1 = border_vertexes[3][0], border_vertexes[3][1]
                            case "ne":
                                x, y = border_vertexes[3][0], border_vertexes[3][1]
                                x_1, y_1 = border_vertexes[4][0], border_vertexes[4][1]
                            case "n":
                                x, y = border_vertexes[4][0], border_vertexes[4][1]
                                x_1, y_1 = border_vertexes[5][0], border_vertexes[5][1]
                            case "nw":
                                x, y = border_vertexes[5][0], border_vertexes[5][1]
                                x_1, y_1 = border_vertexes[0][0], border_vertexes[0][1]
                            case "sw":
                                x, y = border_vertexes[0][0], border_vertexes[0][1]
                                x_1, y_1 = border_vertexes[1][0], border_vertexes[1][1]
                            case _:
                                feedback(
                                    f"Invalid direction ({bdirection}) for flat {shape_name} border",
                                    True,
                                )
                    else:
                        raise ValueError(
                            f'Invalid orientation "{self.orientation}" for {shape_name}'
                        )

                case _:
                    match bdirection:
                        case _:
                            feedback(f"Cannot draw borders for a {shape_name}")

            # ---- draw line
            # if rotation:
            #     p1 = Point(x, y)
            #     p2 = Point(x_1, y_1)
            #     p_1 = geoms.rotate_point_around_point(p1, centre, rotation)
            #     p_2 = geoms.rotate_point_around_point(p2, centre, rotation)
            #     x, y = p_1.x, p_2.y
            #     x_1, y_1 = p_2.x, p_2.y
            cnv.draw_line((x, y), (x_1, y_1))
            self.set_canvas_props(
                index=ID,
                stroke=bcolor,
                stroke_width=bwidth,
                # stroke_ends=bends, # TODO - allow this setting
                dotted=dotted,
                dashed=dashed,
                rotation=kwargs.get("rotation", 0.0),
                rotation_point=kwargs.get("rotation_point", None),
            )

    def draw_centred_shapes(
        self, centre_shapes: list, cx: float, cy: float, rotation: float = 0
    ):
        """Draw one or more shapes with their centre at a Point.

        Args:
            centre_shapes (list):
                one or more Shape objects
            cx (float):
                x-position for drawing the Shapes
            cy (float):
                y-position for drawing the Shapes
            rotation (float):
                degrees by which to rotate the Shapes

        """
        for item in centre_shapes:
            _shape_mx, _shape_my = 0, 0
            if isinstance(item, tuple):
                _shape = item[0]
                if len(item) >= 2:
                    _shape_mx = item[1]
                if len(item) == 3:
                    _shape_my = item[2]
            else:
                _shape = item
            if self.can_draw_centred_shape(_shape):
                _rotation = rotation if self.centre_shapes_rotated is True else 0.0
                _shape.draw(
                    _abs_cx=cx + self.unit(_shape_mx),
                    _abs_cy=cy + self.unit(_shape_my),
                    rotation=_rotation,
                )

    def draw_vertex_shapes(
        self, vertex_shapes: list, vertices: list, centre: Point, rotated: bool = False
    ):
        """Draw shape(s) at vertex(ices) of a Shape.

        Args:
            vertex_shapes (list):
                one or more Shape objects
            vertices (list):
                list of the Points at which to draw the Shapes
            centre (tuple):
                x- and y-position of the parent Shape's centre
            rotated (bool):
                whether or not to rotate the Shapes"""
        for idx, vshape in enumerate(vertex_shapes):
            if vshape is None or vshape == "":
                continue
            if idx > len(vertices) - 1:
                continue
            if self.can_draw_centred_shape(vshape):
                cx, cy = vertices[idx][0], vertices[idx][1]
                if rotated:
                    compass, rotation = geoms.angles_from_points(centre, vertices[idx])
                    # print(f"*** {idx=} {compass=} {rotation=}")
                else:
                    compass = 180.0
                vshape.draw(
                    _abs_cx=cx,  # + self.unit(vshape.mx),  # NO default move
                    _abs_cy=cy,  # + self.unit(vshape.my),  # NO default move
                    rotation=compass - 180.0,
                )

    def draw_radii_shapes(
        self,
        cnv,
        radii_shapes: list,
        vertexes: list,
        centre: Point,
        radius: float | None = None,
        direction_group: DirectionGroup = None,
        rotation: float = 0.0,
        rotated: bool = False,
    ):
        """Draw shape(s) along the radii lines of a Shape.

        Args:
            radii_shapes (list):
                list of tuples of (dir, shape, offset) where:

                  * dir is a direction name
                  * shape is an instance of a Shape
                  * offset is optional float - the fractional distance along the
                    line from the centre to the edge at which the shape is drawn;
                    default is 1 i.e. at the edge
            vertexes (list):
                list of points for the vertices
            centre (Point):
                the centre of the Shape
            direction_group (DirectionGroup):
                used to define list of permissible directions for the Shape
            rotation (float):
                degrees counter-clockwise of primary shape rotation
            rotated (bool):
                if True, rotate radii_shapes relative to centre
        """

        err = "The radii_shapes must contain direction(s) and shape(s)"
        _shape_fraction = 1.0
        if direction_group != DirectionGroup.CIRCULAR:  # see below for calc.
            radii_dict = self.calculate_radii(cnv, centre)
        for item in radii_shapes:
            _shape, _dirs = None, []
            if isinstance(item, tuple):
                # ---- determine dirs for shape
                _shape_fraction = 1.0
                if len(item) < 2:
                    if isinstance(item, BaseShape):
                        _item = self.simple_name(item)
                    else:
                        _item = item
                    feedback(f"{err} - not {item}", True)
                if direction_group == DirectionGroup.CIRCULAR:
                    vertexes = self.get_circle_vertexes(item[0], centre, radius)
                    radii_dict = self.calculate_radii(cnv, centre, vertexes)
                    _dirs = radii_dict.keys()
                elif direction_group == DirectionGroup.POLYGONAL:
                    _dirs = tools.validated_directions(
                        item[0], direction_group, "direction"
                    )
                else:
                    _dirs = tools.validated_directions(
                        item[0], direction_group, "direction"
                    )
                _shape = item[1]
                if len(item) >= 3:
                    _shape_fraction = tools.as_float(item[2], "fraction")
            else:
                if isinstance(item, BaseShape):
                    _item = self.simple_name(item)
                else:
                    _item = item
                feedback(f"{err} - not {_item}.", True)
            # print(f"*** radii_shapes {item=} {type(item)=}")
            self.can_draw_centred_shape(_shape, True)  # could stop here
            # print(f"*** radii_shapes :::\n {radii_dict=} {_dirs=}")
            for _dir in _dirs:
                # ---- calculate shape centre
                _radii = radii_dict.get(_dir)
                if not _radii:
                    feedback(
                        f'There is no radius corresponding to direction "{_dir}"', True
                    )
                if _shape_fraction <= 1.0:
                    shape_centre = geoms.fraction_along_line(
                        centre, _radii.point, _shape_fraction
                    )  # inside Shape boundaries
                else:
                    shape_centre = geoms.point_in_direction(
                        centre, _radii.point, _shape_fraction - 1.0
                    )  # outside Shape boundaries
                # print(f"*** {direction_group} {_radii=} {shape_centre=}")
                # ---- shift radii shape centre
                if rotation:
                    shape_centre = geoms.rotate_point_around_point(
                        shape_centre, centre, rotation
                    )
                # ---- calculate shape rotation
                if rotated:
                    # compass, rotation = geoms.angles_from_points(centre, shape_centre)
                    compass, _rotation = _radii.compass, _radii.angle
                    # print(f"*** {self.__class__.__name__} {rotated=} {_dir} {compass=} {_rotation=}")
                    _rotation = compass - 180.0 + rotation
                else:
                    _rotation = rotation
                # ---- draw radii shape
                # print(f"*** draw shape {shape_centre.x=} {shape_centre.y=} {_rotation=}")
                _shape.draw(
                    _abs_cx=shape_centre.x,
                    _abs_cy=shape_centre.y,
                    rotation=_rotation,
                )

    def draw_perbii_shapes(
        self,
        cnv,
        perbii_shapes: list,
        vertexes: list,
        centre: Point,
        radius: float | None = None,
        direction_group: DirectionGroup = None,
        rotation: float = 0.0,
        rotated: bool = False,
    ):
        """Draw shape(s) along the perbii lines of a Shape.

        Args:
            perbii_shapes (list):
                list of tuples of (dir, shape, offset) where:

                  * dir is a direction name
                  * shape is an instance of a Shape
                  * offset is optional float - the fractional distance along the
                    line from the centre to the edge at which the shape is drawn;
                    default is 1 i.e. at the edge
            vertexes (list):
                list of points for the vertices
            centre (Point):
                the centre of the Shape
            direction_group (DirectionGroup):
                used to define list of permissible directions for the Shape
            rotation (float):
                degrees counter-clockwise of primary shape rotation
            rotated (bool):
                if True, rotate perbii_shapes relative to centre
        """

        err = "The perbii_shapes must contain direction(s) and shape"
        _dirs, _shape, _shape_fraction = [], None, 1.0
        if direction_group != DirectionGroup.CIRCULAR:  # see below for calc.
            perbii_dict = self.calculate_perbii(centre)
        for item in perbii_shapes:
            if isinstance(item, tuple):
                # ---- determine dirs for shape
                _shape_fraction = 1.0
                if len(item) < 2:
                    feedback(f"{err} - not {item}")
                if direction_group == DirectionGroup.CIRCULAR:
                    # vertexes = self.get_circle_vertexes(item[0], centre, radius)
                    perbii_dict = self.calculate_perbii(centre)
                    _dirs = perbii_dict.keys()
                elif direction_group == DirectionGroup.POLYGONAL:
                    _dirs = tools.validated_directions(
                        item[0], direction_group, "direction"
                    )
                else:
                    _dirs = tools.validated_directions(
                        item[0], direction_group, "direction"
                    )
                _shape = item[1]
                if len(item) >= 3:
                    _shape_fraction = tools.as_float(item[2], "fraction")
            else:
                feedback(f"{err} - not {item}", True)
            self.can_draw_centred_shape(_shape, True)  # could stop here
            for _dir in _dirs:
                # ---- calculate base shape centre
                _perbii = perbii_dict[_dir]
                if _shape_fraction <= 1.0:
                    shape_centre = geoms.fraction_along_line(
                        centre, _perbii.point, _shape_fraction
                    )  # inside Shape boundaries
                else:
                    shape_centre = geoms.point_in_direction(
                        centre, _perbii.point, _shape_fraction - 1.0
                    )  # outside Shape boundaries
                # print(f"*** {direction_group} {_perbii=} {shape_centre=}")
                # ---- shift perbii shape centre
                if rotation:
                    shape_centre = geoms.rotate_point_around_point(
                        shape_centre, centre, rotation
                    )
                # ---- calculate shape rotation
                if rotated:
                    # compass, rotation = geoms.angles_from_points(centre, shape_centre)
                    compass, _rotation = _perbii.compass, _perbii.angle
                    _rotation = compass - 180.0 + rotation
                    # print(f"*** {self.__class__.__name__} {_dir} {compass=} {_rotation=}")
                else:
                    _rotation = rotation
                # ---- draw perbii shape
                _shape.draw(
                    _abs_cx=shape_centre.x,
                    _abs_cy=shape_centre.y,
                    rotation=_rotation,
                )

    def _debug(self, canvas, **kwargs):
        """Execute any debug statements."""
        if self.run_debug:
            # display vertex index number next to vertex
            if kwargs.get("vertices", []):
                kwargs["stroke"] = self.debug_color
                kwargs["fill"] = self.debug_color
                kwargs["font_name"] = self.font_name
                kwargs["font_size"] = 4
                for key, vert in enumerate(kwargs.get("vertices")):
                    # x = self.points_to_value(vert.x)
                    # y = self.points_to_value(vert.y)
                    self.draw_multi_string(
                        # canvas, vert.x, vert.y, f"{key}:{x:.2f},{y:.2f}", **kwargs
                        canvas,
                        vert.x,
                        vert.y,
                        f"{key}/{vert.x:.1f}/{vert.y:.1f}",
                        **kwargs,
                    )
                    canvas.draw_circle((vert.x, vert.y), 1)
            # display labelled point (geoms.Point)
            if kwargs.get("point", []):
                point = kwargs.get("point")
                label = kwargs.get("label", "")
                kwargs["fill"] = kwargs.get("color", self.debug_color)
                kwargs["stroke"] = kwargs.get("color", self.debug_color)
                kwargs["stroke_width"] = 0.1
                kwargs["font_size"] = 4
                # x = self.points_to_value(point.x)
                # y = self.points_to_value(point.y)
                self.draw_multi_string(
                    canvas, point.x, point.y, f"{label}/{point.x:.1f}/{point.y:.1f}"
                )
                canvas.draw_circle((point.x, point.y), 1)
            self.set_canvas_props(cnv=canvas, index=None, **kwargs)


class GroupBase(list):
    """Class for group base."""

    def __init__(self, *args, **kwargs):
        list.__init__(self, *args)
        self.kwargs = kwargs
