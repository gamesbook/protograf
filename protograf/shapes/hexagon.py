# -*- coding: utf-8 -*-
"""
Create Hexagon shape for protograf

Notes:
    * When drawing curved paths (arcs) between edges, the function also sets
      an object attribute of the key "sector" points used to draw that arc
      as an `ArcSector` tuple of Points (centre, start, end). The attribute
      name is {PATH_START_END} where {START} and {END} are the directions
      associated with the edges; for example `path_n_ne` is the line connecting
      the top and top-right edges of a flat hexagon.
"""

# lib
from functools import cached_property
import logging
import math

# third party
from pymupdf import Point as muPoint

# local
from protograf import globals
from protograf.shapes.utils import draw_line
from protograf.utils import colrs, geoms, tools
from protograf.utils.tools import _lower
from protograf.utils.messaging import feedback
from protograf.utils.structures import (
    ArcSector,
    BBox,
    DirectionGroup,
    HexGeometry,
    HexOrientation,
    HexPathCurve,
    Link,
    Perbis,
    Point,
    Radius,
    ShapeGeometry,
    Vertex,
)  # named tuples
from protograf.base import (
    BaseShape,
    GridShape,
)

log = logging.getLogger(__name__)
DEBUG = False
ROOT2 = math.sqrt(2.0)


class HexShape(BaseShape):
    """
    Hexagon on a given canvas.

    See: http://powerfield-software.com/?p=851
    """

    def __init__(self, _object=None, canvas=None, **kwargs):
        super().__init__(_object=_object, canvas=canvas, **kwargs)
        # ---- class vars
        self.x_d = None
        self.y_d = None
        self.centre = None  # calculated by vertices
        self.calculated_left = None
        self.calculated_top = None
        self.coord_text = None
        self.grid = None
        self.is_cards = False
        self.bleed_radius = kwargs.get("bleed_radius", 0.0)
        self.path_curve = None  # instance of HexPathCurve if Path set
        # ---- check construction type
        self.use_diameter = self.is_kwarg("diameter")
        self.use_height = self.is_kwarg("height")
        self.use_radius = self.is_kwarg("radius")
        self.use_side = False
        if "rotation" in self.kwargs:
            feedback("Rotation does not apply to Hexagons!", alert=True)
        if "side" in self.kwargs:
            self.use_side = True
            if (
                "radius" in self.kwargs
                or "height" in self.kwargs
                or "diameter" in self.kwargs
            ):
                self.use_side = False
        # ---- fallback / default
        if not self.use_diameter and not self.use_radius and not self.use_side:
            self.use_height = True
            base = None
            if not self.height:
                if self.radius:
                    base = self.radius
                elif self.diameter:
                    base = self.diameter / 2.0
                elif self.side:
                    base = self.side
                else:
                    feedback(
                        "No dimensions (greater than zero) set to draw the Hexagon",
                        True,
                    )
                self.height = base * math.sqrt(3)
                self.set_unit_properties()  # need to recalculate!
        self.ORIENTATION = self.get_orientation()

    @property
    def geo(self) -> ShapeGeometry:
        """Geometry of Hexagon in user units."""
        _type = type(self)
        vtcs = self._shape_vertexes  # also calculates self.x_d, self.y_d!
        cntr = Point(self.x_d, self.y_d)
        cntr_u = self.as_point(cntr, self.units, None, None)
        # ---- common geometry
        hex_geom = self.get_geometry()
        radius = self._p2v(hex_geom.radius)
        diameter = self._p2v(hex_geom.diameter)
        height = self._p2v(hex_geom.height_flat)
        side = self._p2v(hex_geom.radius)
        area = math.sqrt(3) * 3 / 2 * side**2
        perim = 6 * side
        # vertices and perbii vary by ORIENTATION!
        n, ne, nw, e, se, s, sw, w = None, None, None, None, None, None, None, None
        nnw, nne, sse, ssw = None, None, None, None  # pointy
        wnw, ene, ese, wsw = None, None, None, None  # flat
        # ---- pointy points
        if self.ORIENTATION == HexOrientation.POINTY:
            # vertices
            nw = self.as_point(vtcs[0], self.units, None, None)
            sw = self.as_point(vtcs[1], self.units, None, None)
            s = self.as_point(vtcs[2], self.units, None, None)
            se = self.as_point(vtcs[3], self.units, None, None)
            ne = self.as_point(vtcs[4], self.units, None, None)
            n = self.as_point(vtcs[5], self.units, None, None)
            # perbii
            e = geoms.fraction_along_line(ne, se, 0.5)
            w = geoms.fraction_along_line(nw, sw, 0.5)
            nnw = geoms.fraction_along_line(n, nw, 0.5)
            nne = geoms.fraction_along_line(n, ne, 0.5)
            sse = geoms.fraction_along_line(s, se, 0.5)
            ssw = geoms.fraction_along_line(s, sw, 0.5)
            # bbox
            bbox = BBox(
                tl=Point(e.x, e.y - height / 2.0), br=Point(w.x, w.y + height / 2.0)
            )
        # ---- flat points
        elif self.ORIENTATION == HexOrientation.FLAT:
            # vertices
            w = self.as_point(vtcs[0], self.units, None, None)
            sw = self.as_point(vtcs[1], self.units, None, None)
            se = self.as_point(vtcs[2], self.units, None, None)
            e = self.as_point(vtcs[3], self.units, None, None)
            ne = self.as_point(vtcs[4], self.units, None, None)
            nw = self.as_point(vtcs[5], self.units, None, None)
            # perbii
            n = geoms.fraction_along_line(nw, ne, 0.5)
            s = geoms.fraction_along_line(sw, se, 0.5)
            wnw = geoms.fraction_along_line(w, nw, 0.5)
            ene = geoms.fraction_along_line(e, ne, 0.5)
            ese = geoms.fraction_along_line(e, se, 0.5)
            wsw = geoms.fraction_along_line(w, sw, 0.5)
            # bbox
            bbox = BBox(
                tl=Point(n.x - height / 2.0, n.y), br=Point(s.x + height / 2.0, s.y)
            )
        else:
            feedback(
                'Invalid orientation "{self.ORIENTATION}" supplied for hexagon.', True
            )
        return ShapeGeometry(
            # centre
            centre=cntr_u,
            center=cntr_u,
            c=cntr_u,
            # vertices and perbii
            n=n,
            ne=ne,
            e=e,
            se=se,
            s=s,
            sw=sw,
            w=w,
            nw=nw,
            nnw=nnw,
            nne=nne,
            sse=sse,
            ssw=ssw,
            wnw=wnw,
            ene=ene,
            ese=ese,
            wsw=wsw,
            # length
            perimeter=perim,
            radius=radius,
            r=radius,
            diameter=diameter,
            height=height,
            ht=height,
            side=side,
            # other
            bbox=bbox,
            area=area,
            # meta
            t=_type,
            type=_type,
            shapetype=_type,
            name=self.simple_name(self),
        )

    @property
    def geometry(self) -> ShapeGeometry:
        """Geometry of Hexagon - alias for geo."""
        return self.geo

    @property  # must be able to change e.g. for layout
    def _shape_vertexes(self) -> list:
        """Vertices of Hexagon in points."""
        geo = self.get_geometry()
        # calculate shift in "pointy" direction
        bleed_shift = (
            self.bleed_radius / math.sin(math.radians(60)) if self.bleed_radius else 0.0
        )
        # ---- POINTY^
        self.ORIENTATION = self.get_orientation()
        if self.ORIENTATION == HexOrientation.POINTY:
            #          .
            #         / \`
            # x,y .. |  |
            #        \ /
            #         .
            # x and y are at the bottom-left corner of the box around the hex
            x, y = None, None
            if self._u.x is not None:
                x = self._u.x + self._o.delta_x
            if self._u.y is not None:
                y = self._u.y + self._o.delta_y
            # ---- ^ draw pointy by row/col
            if self.row is not None and self.col is not None and self.is_cards:
                x = (
                    2.0
                    * float(self.col)
                    * (geo.half_flat + self._u.spacing_x - self.bleed_radius)
                    + self._o.delta_x
                    + self._u.offset_x
                ) - self.bleed_radius
                if self.row & 1:
                    x = x + geo.half_flat + self._u.spacing_x - self.bleed_radius
                y = (
                    2.0
                    * float(self.row)
                    * (geo.diameter + self._u.spacing_y - bleed_shift)
                    + self._o.delta_y
                    + self._u.offset_y
                ) - bleed_shift  # do NOT add half_flat
            elif self.row is not None and self.col is not None:
                if self.hex_offset in ["o", "O", "odd"]:
                    # TODO => calculate!
                    # downshift applies from first odd row - NOT the very first one!
                    downshift = geo.diameter - geo.z_fraction if self.row >= 1 else 0
                    downshift = downshift * self.row if self.row >= 2 else downshift
                    y = (
                        self.row * (geo.diameter + geo.side)
                        - downshift
                        + self._u.y
                        + self._o.delta_y
                    )
                    if (self.row + 1) & 1:  # is odd row; row are 0-base numbered!
                        x = (
                            self.col * geo.height_flat
                            # + geo.half
                            + geo.half_flat
                            + self._u.x
                            + self._o.delta_x
                        )
                    else:  # even row
                        x = self.col * geo.height_flat + self._u.x + self._o.delta_x
                elif self.hex_offset in ["e", "E", "even"]:  #
                    # downshift applies from first even row - NOT the very first one!
                    downshift = geo.diameter - geo.z_fraction if self.row >= 1 else 0
                    downshift = downshift * self.row if self.row >= 2 else downshift
                    y = (
                        self.row * (geo.diameter + geo.side)
                        - downshift
                        + self._u.y
                        + self._o.delta_y
                    )
                    if (self.row + 1) & 1:  # is odd row; row are 0-base numbered!
                        x = self.col * geo.height_flat + self._u.x + self._o.delta_x
                    else:  # even row
                        x = (
                            self.col * geo.height_flat
                            + geo.half_flat
                            + self._u.x
                            + self._o.delta_x
                        )
                else:
                    feedback(f"Unknown hex_offset value {self.hex_offset}", True)
            # ----  ^ set hex centre relative to x,y
            self.x_d, self.y_d = None, None
            if x is not None and y is not None:
                self.x_d = x + geo.half_flat
                self.y_d = y + geo.side
            else:
                if self._u.cx and self._u.cy:
                    self.x_d = self._u.cx
                    self.y_d = self._u.cy
            # ---- ^ recalculate hex centre
            if self.use_abs_c:
                # create x_d, y_d as the unit-formatted hex centre
                self.x_d = self._abs_cx
                self.y_d = self._abs_cy
                # recalculate start x,y
                x = self.x_d - geo.half_flat
                y = self.y_d - geo.half_side - geo.side / 2.0
            elif self.cx is not None and self.cy is not None:
                # cx,cy are centre; create x_d, y_d as the unit-formatted hex centre
                self.x_d = self._u.cx + self._o.delta_x
                self.y_d = self._u.cy + self._o.delta_y
                # feedback(f"*** draw P^Hex {self.cx=} {self.cy=} {self.x_d=} {self._y_d=}")
                # recalculate start x,y
                x = self.x_d - geo.half_flat
                y = self.y_d - geo.half_side - geo.side / 2.0
            else:
                pass
                # feedback(f"*** draw P^Hex: {x=} {y=}{self.x_d=} {self.y_d=} {geo=}")

        # ---- FLAT~
        elif self.ORIENTATION == HexOrientation.FLAT:
            #         __
            # x,y .. /  \
            #        \__/
            #
            # x and y are at the bottom-left corner of the box around the hex
            x, y = None, None
            if self._u.x is not None:
                x = self._u.x + self._o.delta_x
            if self._u.y is not None:
                y = self._u.y + self._o.delta_y
            # feedback(f"*** P~: {geo=} {self._u.spacing_x=}")
            # ---- ~ draw flat by row/col
            if self.row is not None and self.col is not None and self.is_cards:
                x = (
                    float(self.col) * 2.0 * (geo.side + self._u.spacing_x - bleed_shift)
                    + self._o.delta_x
                    + self._u.offset_x
                ) - bleed_shift
                if self.row & 1:
                    x = x + geo.side + self._u.spacing_x - bleed_shift
                y = (
                    float(self.row)
                    * 2.0
                    * (geo.half_flat + self._u.spacing_y - self.bleed_radius)
                    + self._o.delta_y
                    + self._u.offset_y
                ) - self.bleed_radius  # do NOT add half_flat
                # feedback(f"*** ~C {self.row=} {self.col=} {self.bleed_radius=} {bleed_shift=}")
            elif self.row is not None and self.col is not None:
                if self.hex_offset in ["o", "O", "odd"]:
                    x = (
                        self.col * (geo.half_side + geo.side)
                        + self._u.x
                        + self._o.delta_x
                    )
                    y = self.row * geo.half_flat * 2.0 + self._u.y + self._o.delta_y
                    if (self.col + 1) & 1:  # is odd
                        y = y + geo.half_flat
                elif self.hex_offset in ["e", "E", "even"]:
                    x = (
                        self.col * (geo.half_side + geo.side)
                        + self._u.x
                        + self._o.delta_x
                    )
                    y = self.row * geo.half_flat * 2.0 + self._u.y + self._o.delta_y
                    if (self.col + 1) & 1:  # is odd
                        pass
                    else:
                        y = y + geo.half_flat
                else:
                    feedback(f"Unknown hex_offset value {self.hex_offset}", True)

            # ----  ~ set hex centre relative to x,y
            self.x_d, self.y_d = None, None
            if x is not None and y is not None:
                self.x_d = x + geo.side
                self.y_d = y + geo.half_flat
            else:
                if self._u.cx and self._u.cy:
                    self.x_d = self._u.cx
                    self.y_d = self._u.cy
            # ----  ~ recalculate centre if preset
            if self.use_abs_c:
                # create x_d, y_d as the unit-formatted hex centre
                self.x_d = self._abs_cx
                self.y_d = self._abs_cy
                # recalculate start x,y
                x = self.x_d - geo.half_side - geo.side / 2.0
                y = self.y_d - geo.half_flat
            elif self.cx is not None and self.cy is not None:
                # cx,cy are centre; create x_d, y_d as the unit-formatted hex centre
                self.x_d = self._u.cx + self._o.delta_x
                self.y_d = self._u.cy + self._o.delta_y
                # feedback(f"*** draw F~Hex {self.cx=} {self.cy=} {self.x_d=} {self.y_d=}")
                # recalculate start x,y
                x = self.x_d - geo.half_side - geo.side / 2.0
                y = self.y_d - geo.half_flat
            else:
                pass
                # feedback(f"*** draw F~Hex: {x=} {y=} {self.x_d=} {self.y_d=} {geo=}")

        else:
            feedback(
                'Invalid orientation "{self.ORIENTATION}" supplied for hexagon.', True
            )

        # ---- VERTICES:
        # ---- ^ pointy hexagon vertices (clockwise)
        if self.ORIENTATION == HexOrientation.POINTY:
            #     4
            #  5 / \3
            #  0|  |2
            #   \ /
            #    1
            self.vertexes = [  # clockwise from bottom-left; relative to centre
                muPoint(x, y + geo.z_fraction),
                muPoint(x, y + geo.z_fraction + geo.side),
                muPoint(x + geo.half_flat, y + geo.diameter),
                muPoint(x + geo.height_flat, y + geo.z_fraction + geo.side),
                muPoint(x + geo.height_flat, y + geo.z_fraction),
                muPoint(x + geo.half_flat, y),
            ]
        # ---- ~ flat hexagon vertices (clockwise)
        elif self.ORIENTATION == HexOrientation.FLAT:
            #   5__4
            # 0 /  \3
            #   \__/
            #  1    2
            self.vertexes = [  # clockwise from left; relative to centre
                muPoint(x, y + geo.half_flat),
                muPoint(x + geo.z_fraction, y + geo.height_flat),
                muPoint(x + geo.z_fraction + geo.side, y + geo.height_flat),
                muPoint(x + geo.diameter, y + geo.half_flat),
                muPoint(x + geo.z_fraction + geo.side, y),
                muPoint(x + geo.z_fraction, y),
            ]
        else:
            feedback(
                'Invalid orientation "{self.ORIENTATION}" supplied for hexagon.', True
            )
        self.centre = Point(self.x_d, self.y_d)
        return self.vertexes

    @cached_property
    def _shape_vertexes_named(self):
        """Named vertices for Hexagon."""
        vertices = self._shape_vertexes
        # anti-clockwise from top-left; relative to centre
        if self.ORIENTATION == HexOrientation.POINTY:
            directions = ["sw", "s", "se", "ne", "n", "nw"]
        elif self.ORIENTATION == HexOrientation.FLAT:
            directions = ["w", "sw", "se", "e", "ne", "nw"]
        else:
            directions = []
            feedback(
                'Invalid orientation "{self.ORIENTATION}" supplied for hexagon.', True
            )
        vertex_dict = {}
        if directions:
            for key, vertex in enumerate(vertices):
                _vertex = Vertex(
                    point=vertex,
                    direction=directions[key],
                )
                vertex_dict[directions[key]] = _vertex
        return vertex_dict

    def get_orientation(self) -> HexOrientation:
        """Return HexOrientation for the Hexagon."""
        orientation = None
        if _lower(self.orientation) in ["p", "pointy"]:
            orientation = HexOrientation.POINTY
        elif _lower(self.orientation) in ["f", "flat"]:
            orientation = HexOrientation.FLAT
        else:
            feedback(
                f'Invalid orientation "{self.orientation}" supplied for hexagon.', True
            )
        return orientation

    def get_direction(self, lines: str = "radii") -> DirectionGroup:
        """Return DirectionGroup for the Hexagon.

        Args:
            lines (str): either radii (default) or perbii
        """
        direction = None
        if lines == "radii":
            if _lower(self.orientation) in ["p", "pointy"]:
                direction = DirectionGroup.HEX_POINTY
            elif _lower(self.orientation) in ["f", "flat"]:
                direction = DirectionGroup.HEX_FLAT
            else:
                feedback(
                    f'Invalid orientation "{self.orientation}" supplied for hexagon radii.',
                    True,
                )
        elif lines == "perbii":
            if _lower(self.orientation) in ["p", "pointy"]:
                direction = DirectionGroup.HEX_POINTY_EDGE
            elif _lower(self.orientation) in ["f", "flat"]:
                direction = DirectionGroup.HEX_FLAT_EDGE
            else:
                feedback(
                    f'Invalid orientation "{self.orientation}" supplied for hexagon perbii.',
                    True,
                )
        else:
            # LINES = ["radii", "perbii"]
            raise ValueError("get_direction `lines` must be one of: {LINES}")
        return direction

    def get_geometry(self):
        """Calculate geometric settings of a Hexagon in points units."""
        # feedback(f"*** hex geom {self.radius=} {self.height=} {self.diameter=} {self.side=}")
        # feedback(f"*** hex geom {self.use_radius=} {self.use_height=}")
        # feedback(f"*** hex geom {self.use_diameter=} {self.use_side=} ")
        # ---- calculate half_flat & half_side
        half_flat, side = None, None
        if self.height and self.use_height:
            side = self._u.height / math.sqrt(3)
            half_flat = self._u.height / 2.0
        elif self.diameter and self.use_diameter:
            side = self._u.diameter / 2.0
            half_flat = side * math.sqrt(3) / 2.0
        elif self.radius and self.use_radius:
            side = self._u.radius
            half_flat = side * math.sqrt(3) / 2.0
        else:
            pass
        if self.side and self.use_side:
            side = self._u.side
            half_flat = side * math.sqrt(3) / 2.0
        if not self.radius and not self.height and not self.diameter and not self.side:
            feedback(
                "No value for side or height or diameter or radius"
                " supplied for hexagon.",
                True,
            )
        half_side = side / 2.0
        height_flat = 2 * half_flat
        diameter = 2.0 * side
        radius = side
        z_fraction = (diameter - side) / 2.0
        self.ORIENTATION = self.get_orientation()
        hex_geometry = HexGeometry(
            radius, diameter, side, half_side, half_flat, height_flat, z_fraction
        )
        # feedback(f"*** hex geo {hex_geometry=}")
        return hex_geometry

    def get_hex_height_width(self) -> tuple:
        """Calculate vertical and horizontal point dimensions of a hexagon

        Returns:
            tuple: radius, diameter, side, half_flat

        Notes:
            * Useful for a row/col layout
            * Units are in points!
        """
        # ---- half_flat, side & half_side
        half_flat, side = None, None
        if self.height and self.use_height:
            side = self._u.height / math.sqrt(3)
            half_flat = self._u.height / 2.0
        elif self.diameter and self.use_diameter:
            side = self._u.diameter / 2.0
            half_flat = side * math.sqrt(3) / 2.0
        elif self.radius and self.use_radius:
            side = self._u.radius
            half_flat = side * math.sqrt(3) / 2.0
        else:
            pass
        if self.side and self.use_side:
            side = self._u.side
            half_flat = side * math.sqrt(3) / 2.0
        if not self.radius and not self.height and not self.diameter and not self.side:
            feedback(
                "No value for side or height or diameter or radius"
                " supplied for hexagon.",
                True,
            )
        # ---- diameter and radius
        diameter = 2.0 * side
        radius = side
        self.ORIENTATION = self.get_orientation()
        if self.ORIENTATION == HexOrientation.POINTY:
            self.width = 2 * half_flat / self.units
            self.height = 2 * radius / self.units
        elif self.ORIENTATION == HexOrientation.FLAT:
            self.height = 2 * half_flat / self.units
            self.width = 2 * radius / self.units
        else:
            feedback(
                'Invalid orientation "{self.ORIENTATION}" supplied for hexagon.', True
            )
        return radius, diameter, side, half_flat

    def calculate_caltrop_lines(
        self,
        p0: Point,
        p1: Point,
        side: float,
        size: float | None = None,
        invert: bool = False,
    ) -> Point:
        """Calculate points for caltrops lines (extend from the hex "corner").

        Note: `side` must be in unconverted (user) form e.g. cm or inches

        Returns:
            tuple:
                if not invert; two sets of Point tuples (start/end for the two caltrops)
                if invert; one set of Point tuples (start/end for the mid-caltrops)
        """
        # feedback(f'*** HEX-CC {p0=} {p1=} {size=} {invert=}')
        if invert:
            size = (side - size) / 2
        fraction = size / side
        if fraction > 0.5:
            feedback(f'Cannot use "{fraction}" for a caltrops fraction', True)
        else:
            # first caltrop end pt
            p0a = geoms.fraction_along_line(p0, p1, fraction)
            # second caltrop end pt
            p1a = geoms.fraction_along_line(p1, p0, fraction)
            if not invert:
                return ((p0, p0a), (p1, p1a))
            return (p0a, p1a)
        return None

    def set_coord(self, cnv, x_d, y_d, half_flat):
        """Set and draw the coords of the hexagon."""
        the_row = self.row or 0
        the_col = self.col or 0
        _row = the_row + 1 if not self.coord_start_y else the_row + self.coord_start_y
        _col = the_col + 1 if not self.coord_start_x else the_col + self.coord_start_x
        # ---- set coord label value
        if self.coord_style:
            if _lower(self.coord_style) in ["d", "diagonal"]:
                col_group = (_col - 1) // 2
                _row += col_group
        # ---- set coord x,y values
        if self.coord_type_x in ["l", "lower"]:
            _x = tools.sheet_column(_col, True)
        elif self.coord_type_x in ["l-m", "lower-multiple"]:
            _x = tools.alpha_column(_col, True)
        elif self.coord_type_x in ["u", "upper"]:
            _x = tools.sheet_column(_col)
        elif self.coord_type_x in ["u-m", "upper-multiple"]:
            _x = tools.alpha_column(_col)
        else:
            _x = str(_col).zfill(self.coord_padding)  # numeric
        if self.coord_type_y in ["l", "lower"]:
            _y = tools.sheet_column(_row, True)
        elif self.coord_type_y in ["l-m", "lower-multiple"]:
            _y = tools.alpha_column(_row, True)
        elif self.coord_type_y in ["u", "upper"]:
            _y = tools.sheet_column(_row)
        elif self.coord_type_y in ["u-m", "upper-multiple"]:
            _y = tools.alpha_column(_row)
        else:
            _y = str(_row).zfill(self.coord_padding)  # numeric
        # ---- set coord label
        self.coord_text = (
            str(self.coord_prefix)
            + _x
            + str(self.coord_separator)
            + _y
            + str(self.coord_suffix)
        )
        # ---- draw coord (optional)
        if self.coord_elevation:
            # ---- * set coord props
            keys = {}
            keys["font_name"] = self.coord_font_name
            keys["font_size"] = self.coord_font_size
            keys["stroke"] = self.coord_stroke
            keys["stroke_transparency"] = self.coord_transparency
            coord_offset = self.unit(self.coord_offset)
            if self.coord_elevation in ["t", "top"]:
                self.draw_multi_string(
                    cnv,
                    x_d,
                    y_d - half_flat * 0.7 + coord_offset,
                    self.coord_text,
                    **keys,
                )
            elif self.coord_elevation in ["m", "middle", "mid"]:
                self.draw_multi_string(
                    cnv,
                    x_d,
                    y_d + coord_offset + self.coord_font_size / 2.0,
                    self.coord_text,
                    **keys,
                )
            elif self.coord_elevation in ["b", "bottom", "bot"]:
                self.draw_multi_string(
                    cnv,
                    x_d,
                    y_d + half_flat * 0.9 + coord_offset,
                    self.coord_text,
                    **keys,
                )
            else:
                feedback(f'Cannot handle a coord_elevation of "{self.coord_elevation}"')

    def calculate_area(self):
        """Calculate Hexagon area."""
        side = None
        if self.side:
            side = self._u.side
        elif self.height:
            side = self._u.height / math.sqrt(3)
        else:
            raise ValueError("No side or height avaiable to calculate hexagon area!")
        return (3.0 * math.sqrt(3.0) * side * side) / 2.0

    def draw_hatches(
        self, cnv, ID, side: float, vertices: list, num: int, rotation: float = 0.0
    ):
        """Draw lines connecting two opposite sides and parallel to adjacent Hex side.

        Args:
            ID: unique ID
            side: length of a Hex side
            vertices: list of Hex'es nodes as Points
            num: number of lines
            rotation: degrees anti-clockwise from horizontal "east"
        """

        def draw_lines(hatch_count, _dirs):
            lines = int((hatch_count - 1) / 2 + 1)
            # feedback(f'*** HEX hatch {dir_group.name=} {hatch_count=} {lines=} {_dirs=}')
            if hatch_count >= 1:
                if self.orientation in ["p", "pointy"]:
                    #     5
                    #  0 / \4
                    #  1|  |3
                    #   \ /
                    #    2
                    if "ne" in _dirs or "sw" in _dirs:  # slope UP to the right
                        cnv.draw_line(vertices[1], vertices[4])
                    if "se" in _dirs or "nw" in _dirs:  # slope down to the right
                        cnv.draw_line(vertices[0], vertices[3])
                    if "n" in _dirs or "s" in _dirs:  # vertical
                        cnv.draw_line(vertices[2], vertices[5])
                elif self.orientation in ["f", "flat"]:
                    #   5__4
                    # 0 /  \3
                    #   \__/
                    #  1    2
                    if "ne" in _dirs or "sw" in _dirs:  # slope UP to the right
                        cnv.draw_line(vertices[1], vertices[4])
                    if "se" in _dirs or "nw" in _dirs:  # slope down to the right
                        cnv.draw_line(vertices[2], vertices[5])
                    if "e" in _dirs or "w" in _dirs:  # horizontal
                        cnv.draw_line(vertices[0], vertices[3])
                else:
                    feedback(
                        'Invalid orientation "{self.orientation}" supplied for hexagon.',
                        True,
                    )
            if hatch_count >= 3:
                _lines = lines - 1
                self.ORIENTATION = self.get_orientation()
                if self.ORIENTATION == HexOrientation.POINTY:
                    if "ne" in _dirs or "sw" in _dirs:  # slope UP to the right
                        self.draw_lines_between_sides(
                            cnv, side, _lines, vertices, (4, 5), (1, 0)
                        )
                        self.draw_lines_between_sides(
                            cnv, side, _lines, vertices, (4, 3), (1, 2)
                        )
                    if "se" in _dirs or "nw" in _dirs:  # slope down to the right
                        self.draw_lines_between_sides(
                            cnv, side, _lines, vertices, (0, 5), (3, 4)
                        )
                        self.draw_lines_between_sides(
                            cnv, side, _lines, vertices, (3, 2), (0, 1)
                        )
                    if "n" in _dirs or "s" in _dirs:  # vertical
                        self.draw_lines_between_sides(
                            cnv, side, _lines, vertices, (1, 2), (0, 5)
                        )
                        self.draw_lines_between_sides(
                            cnv, side, _lines, vertices, (2, 3), (5, 4)
                        )
                elif self.ORIENTATION == HexOrientation.FLAT:
                    if "ne" in _dirs or "sw" in _dirs:  # slope UP to the right
                        self.draw_lines_between_sides(
                            cnv, side, _lines, vertices, (0, 1), (5, 4)
                        )
                        self.draw_lines_between_sides(
                            cnv, side, _lines, vertices, (3, 4), (2, 1)
                        )
                    if "se" in _dirs or "nw" in _dirs:  # slope down to the right
                        self.draw_lines_between_sides(
                            cnv, side, _lines, vertices, (4, 5), (3, 2)
                        )
                        self.draw_lines_between_sides(
                            cnv, side, _lines, vertices, (2, 1), (5, 0)
                        )
                    if "e" in _dirs or "w" in _dirs:  # horizontal
                        self.draw_lines_between_sides(
                            cnv, side, _lines, vertices, (0, 1), (3, 2)
                        )
                        self.draw_lines_between_sides(
                            cnv, side, _lines, vertices, (0, 5), (3, 4)
                        )
                else:
                    feedback(
                        'Invalid orientation "{self.ORIENTATION}" supplied for hexagon.',
                        True,
                    )

        dir_group = (
            DirectionGroup.HEX_POINTY
            if self.orientation == "pointy"
            else DirectionGroup.HEX_FLAT
        )

        # ---- variable hatches
        if isinstance(self.hatches, list):
            for item in self.hatches:
                if not isinstance(item, tuple) and len(item) < 2:
                    feedback(
                        "Hexagon hatches list must consist of (direction, count) values",
                        True,
                    )
                _dirs = tools.validated_directions(
                    item[0], dir_group, "hexagon hatches"
                )
                hatches_count = tools.as_int(item[1], label="hatch count", minimum=1)
                if not hatches_count & 1:
                    feedback("Hatches count must be an odd number for a Hexagon", True)
                draw_lines(hatches_count, _dirs)
        # ---- common hatches
        else:
            _dirs = tools.validated_directions(
                self.hatches, dir_group, "hexagon hatches"
            )
            hatches_count = tools.as_int(num, "hatches_count", minimum=1)
            if not hatches_count & 1:
                feedback("Hatches count must be an odd number for a Hexagon", True)
            draw_lines(hatches_count, _dirs)

        # ---- set canvas
        self.set_canvas_props(
            index=ID,
            stroke=self.hatches_stroke,
            stroke_width=self.hatches_stroke_width,
            stroke_transparency=self.hatches_transparency,
            stroke_ends=self.hatches_ends,
            dashed=self.hatches_dashed,
            dotted=self.hatches_dotted,
        )

    def draw_links(self, cnv, ID, side: float, vertices: list, links: list):
        """Draw arcs or lines to link two sides of a hexagon.

        Args:
            ID: unique ID
            side: length of Hex side
            vertices: list of Hex'es nodes as Points
        """
        self.set_canvas_props(
            index=ID,
            stroke=self.link_stroke,
            stroke_width=self.link_stroke_width,
            stroke_transparency=self.link_transparency,
        )
        _links = links.split(",")
        for _link in _links:
            parts = _link.split()
            try:
                the_link = Link(
                    a=int(parts[0]),
                    b=int(parts[1]),
                    style=parts[2] if len(parts) > 2 else None,
                )
                # feedback(f'*** HEX LINK {the_link=}')
            except TypeError:
                feedback(
                    f"Cannot use {parts[0]} and/or {parts[1]} as hex side numbers.",
                    True,
                )

            va_start = the_link.a - 1
            va_end = the_link.a % 6
            vb_start = the_link.b - 1
            vb_end = the_link.b % 6
            # feedback(f"*** a:{va_start}-{va_end} b:{vb_start}-{vb_end}")

            separation = geoms.separation_between_hexsides(the_link.a, the_link.b)
            match separation:
                case 0:
                    pass  # no line
                case 1:  # adjacent; small arc
                    if va_start in [5, 0] and vb_start in [4, 5]:
                        lower_corner = Point(
                            vertices[vb_end].x - side / 2.0,
                            vertices[vb_end].y - side / 2.0,
                        )
                        top_corner = Point(
                            vertices[vb_end].x + side / 2.0,
                            vertices[vb_end].y + side / 2.0,
                        )
                        cnv.arc(
                            lower_corner.x,
                            lower_corner.y,
                            top_corner.x,
                            top_corner.y,
                            startAng=0,
                            extent=120,
                        )  # anti-clockwise from "east"

                    if va_start in [0, 5] and vb_start in [0, 1]:
                        lower_corner = Point(
                            vertices[vb_end].x - side / 2.0,
                            vertices[vb_end].y - side / 2.0,
                        )
                        top_corner = Point(
                            vertices[vb_end].x + side / 2.0,
                            vertices[vb_end].y + side / 2.0,
                        )
                        cnv.arc(
                            lower_corner.x,
                            lower_corner.y,
                            top_corner.x,
                            top_corner.y,
                            startAng=-60,
                            extent=120,
                        )  # anti-clockwise from "east"

                    # feedback(
                    #     f'arc *** x_1={lower_corner.x}, y_1={lower_corner.y}'
                    #     f' x_2={top_corner.x}, y_2={top_corner.y}')

                case 2:  # non-adjacent; large arc
                    pass
                case 3:  # opposite sides; straight line
                    a_mid = geoms.point_on_line(
                        vertices[va_start], vertices[va_end], side / 2.0
                    )
                    b_mid = geoms.point_on_line(
                        vertices[vb_start], vertices[vb_end], side / 2.0
                    )
                    pth = cnv.beginPath()
                    pth.moveTo(*a_mid)
                    pth.lineTo(*b_mid)
                    cnv.drawPath(pth, stroke=1, fill=1 if self.fill else 0)
                case _:
                    raise NotImplementedError(f'Unable to handle hex "{separation=}"')

    def draw_paths(self, cnv, ID, centre: Point, vertices: list):
        """Draw arc(s) connecting Hexagon edge-to-edge.

        Args:
            ID: unique ID
            vertices: list of Hex'es nodes as Points
            centre: the centre Point of the Hex
        """

        def arc(centre: Point, start: Point, angle: float) -> Point:
            end_point = cnv.draw_sector(centre, start, angle, fullSector=False)
            return Point(end_point[0], end_point[1])

        def record_arc(
            directions: list,
            centre: Point,
            start: Point,
            end: Point,
            clockwise: bool = True,
        ):
            """Store key points of a Sector / Arc."""
            attr_name = f"path_{directions[0]}_{directions[1]}"
            sectr = ArcSector(centre=centre, start=start, end=end, clockwise=clockwise)
            setattr(self, attr_name, sectr)

        # validation
        dir_group = (
            DirectionGroup.HEX_POINTY_EDGE
            if self.orientation == "pointy"
            else DirectionGroup.HEX_FLAT_EDGE
        )
        if self.paths is not None and not isinstance(self.paths, list):
            feedback("A Hexagon's paths must be in the form of a list!", True)
        if self.paths == []:
            feedback("A Hexagon's path list cannot be empty!", False, True)

        # --- calculate offset centres
        hex_geom = self.get_geometry()
        side_plus = hex_geom.side * 1.5
        h_flat = hex_geom.half_flat
        pt_a, pt_b, pt_c, pt_d, pt_e, pt_f = None, None, None, None, None, None
        self.ORIENTATION = self.get_orientation()
        if self.ORIENTATION == HexOrientation.POINTY:
            #          .
            #    F/ \`A
            #   E|  |B
            #   D\ /C
            #
            pt_a = Point(centre.x + h_flat, centre.y - side_plus)
            pt_b = Point(centre.x + 2 * h_flat, centre.y)
            pt_c = Point(centre.x + h_flat, centre.y + side_plus)
            pt_d = Point(centre.x - h_flat, centre.y + side_plus)
            pt_e = Point(centre.x - 2 * h_flat, centre.y)
            pt_f = Point(centre.x - h_flat, centre.y - side_plus)
        elif self.ORIENTATION == HexOrientation.FLAT:
            #     _A_
            #  .F/  \B
            #   E\__/C
            #     D
            pt_a = Point(centre.x, centre.y - hex_geom.height_flat)
            pt_b = Point(centre.x + side_plus, centre.y - h_flat)
            pt_c = Point(centre.x + side_plus, centre.y + h_flat)
            pt_d = Point(centre.x, centre.y + hex_geom.height_flat)
            pt_e = Point(centre.x - side_plus, centre.y + h_flat)
            pt_f = Point(centre.x - side_plus, centre.y - h_flat)
        else:
            feedback(
                'Invalid orientation "{self.ORIENTATION}" supplied for hexagon.', True
            )

        # ---- calculate centres of sides
        perbii_dict = self.calculate_perbii(centre=centre)

        for item in self.paths:
            dir_pair = tools.validated_directions(item, dir_group, "hexagon paths")
            if len(dir_pair) != 2:
                feedback(
                    "A Hexagon's paths must be in the form of a list of direction pairs!",
                    True,
                )
            # ---- set line styles
            lkwargs = {}
            lkwargs["wave_style"] = self.kwargs.get("paths_wave_style", None)
            lkwargs["wave_height"] = self.kwargs.get("paths_wave_height", 0)
            # ---- draw FLAT line/arc
            if self.ORIENTATION == HexOrientation.FLAT:
                match dir_pair:
                    # ---- * 120 degrees / short arc
                    case ["n", "ne"] | ["ne", "n"]:
                        startpt = perbii_dict["n"].point
                        endpt = arc(vertices[4], startpt, 120.0)  # p5
                        start, end, clock = (
                            (startpt, endpt, False)
                            if dir_pair == ["n", "ne"]
                            else (endpt, startpt, True)
                        )
                        record_arc(dir_pair, vertices[4], start, end, clock)
                        self.path_curve = HexPathCurve.TIGHT
                    case ["se", "ne"] | ["ne", "se"]:
                        startpt = perbii_dict["ne"].point
                        endpt = arc(vertices[3], startpt, 120.0)  # p4
                        start, end, clock = (
                            (startpt, endpt, False)
                            if dir_pair == ["ne", "se"]
                            else (endpt, startpt, True)
                        )
                        record_arc(dir_pair, vertices[3], start, end, clock)
                        self.path_curve = HexPathCurve.TIGHT
                    case ["se", "s"] | ["s", "se"]:
                        startpt = perbii_dict["se"].point
                        endpt = arc(vertices[2], startpt, 120.0)  # p3
                        start, end, clock = (
                            (startpt, endpt, False)
                            if dir_pair == ["se", "s"]
                            else (endpt, startpt, True)
                        )
                        record_arc(dir_pair, vertices[2], start, end, clock)
                        self.path_curve = HexPathCurve.TIGHT
                    case ["sw", "s"] | ["s", "sw"]:
                        startpt = perbii_dict["s"].point
                        endpt = arc(vertices[1], startpt, 120.0)  # p2
                        start, end, clock = (
                            (startpt, endpt, False)
                            if dir_pair == ["s", "sw"]
                            else (endpt, startpt, True)
                        )
                        record_arc(dir_pair, vertices[1], start, end, clock)
                        self.path_curve = HexPathCurve.TIGHT
                    case ["sw", "nw"] | ["nw", "sw"]:
                        startpt = perbii_dict["sw"].point
                        endpt = arc(vertices[0], startpt, 120.0)  # p1
                        start, end, clock = (
                            (startpt, endpt, False)
                            if dir_pair == ["sw", "nw"]
                            else (endpt, startpt, True)
                        )
                        record_arc(dir_pair, vertices[0], start, end, clock)
                        self.path_curve = HexPathCurve.TIGHT
                    case ["n", "nw"] | ["nw", "n"]:
                        startpt = perbii_dict["nw"].point
                        endpt = arc(vertices[5], startpt, 120.0)  # p0
                        start, end, clock = (
                            (startpt, endpt, False)
                            if dir_pair == ["nw", "n"]
                            else (endpt, startpt, True)
                        )
                        record_arc(dir_pair, vertices[5], start, end, clock)
                        self.path_curve = HexPathCurve.TIGHT
                    # ---- * 60 degrees / long arc
                    case ["n", "se"] | ["se", "n"]:
                        startpt = perbii_dict["n"].point
                        endpt = arc(pt_b, startpt, 60.0)  # p5
                        start, end, clock = (
                            (startpt, endpt, False)
                            if dir_pair == ["n", "se"]
                            else (endpt, startpt, True)
                        )
                        record_arc(dir_pair, pt_b, start, end, clock)
                        self.path_curve = HexPathCurve.GENTLE
                    case ["ne", "s"] | ["s", "ne"]:
                        startpt = perbii_dict["ne"].point
                        endpt = arc(pt_c, startpt, 60.0)  # p4
                        start, end, clock = (
                            (startpt, endpt, False)
                            if dir_pair == ["ne", "s"]
                            else (endpt, startpt, True)
                        )
                        record_arc(dir_pair, pt_c, start, end, clock)
                        self.path_curve = HexPathCurve.GENTLE
                    case ["se", "sw"] | ["sw", "se"]:
                        startpt = perbii_dict["se"].point
                        endpt = arc(pt_d, startpt, 60.0)  # p3
                        start, end, clock = (
                            (startpt, endpt, False)
                            if dir_pair == ["se", "sw"]
                            else (endpt, startpt, True)
                        )
                        record_arc(dir_pair, pt_d, start, end, clock)
                        self.path_curve = HexPathCurve.GENTLE
                    case ["s", "nw"] | ["nw", "s"]:
                        startpt = perbii_dict["s"].point
                        endpt = arc(pt_e, startpt, 60.0)  # p2
                        start, end, clock = (
                            (startpt, endpt, False)
                            if dir_pair == ["s", "nw"]
                            else (endpt, startpt, True)
                        )
                        record_arc(dir_pair, pt_e, start, end, clock)
                        self.path_curve = HexPathCurve.GENTLE
                    case ["sw", "n"] | ["n", "sw"]:
                        startpt = perbii_dict["sw"].point
                        endpt = arc(pt_f, startpt, 60.0)  # p1
                        start, end, clock = (
                            (startpt, endpt, False)
                            if dir_pair == ["sw", "n"]
                            else (endpt, startpt, True)
                        )
                        record_arc(dir_pair, pt_f, start, end, clock)
                        self.path_curve = HexPathCurve.GENTLE
                    case ["nw", "ne"] | ["ne", "nw"]:
                        startpt = perbii_dict["nw"].point
                        endpt = arc(pt_a, startpt, 60.0)  # p0
                        start, end, clock = (
                            (startpt, endpt, False)
                            if dir_pair == ["nw", "ne"]
                            else (endpt, startpt, True)
                        )
                        record_arc(dir_pair, pt_a, start, end, clock)
                        self.path_curve = HexPathCurve.GENTLE
                    # ---- * 90 degrees
                    case ["nw", "se"] | ["se", "nw"]:
                        start, end = perbii_dict["nw"].point, perbii_dict["se"].point
                        if dir_pair == ["se", "nw"]:
                            start, end = end, start
                        klargs = draw_line(cnv, start, end, shape=self, **lkwargs)
                        record_arc(dir_pair, None, start, end)
                        self.path_curve = HexPathCurve.FLAT
                    case ["ne", "sw"] | ["sw", "ne"]:
                        start, end = perbii_dict["ne"].point, perbii_dict["sw"].point
                        if dir_pair == ["sw", "ne"]:
                            start, end = end, start
                        klargs = draw_line(cnv, start, end, shape=self, **lkwargs)
                        record_arc(dir_pair, None, start, end)
                        self.path_curve = HexPathCurve.FLAT
                    case ["n", "s"] | ["s", "n"]:
                        start, end = perbii_dict["n"].point, perbii_dict["s"].point
                        if dir_pair == ["s", "n"]:
                            start, end = end, start
                        klargs = draw_line(cnv, start, end, shape=self, **lkwargs)
                        record_arc(dir_pair, None, start, end)
                        self.path_curve = HexPathCurve.FLAT
            # ---- draw POINTY line/arc
            elif self.ORIENTATION == HexOrientation.POINTY:
                match dir_pair:
                    # ---- * 120 degrees / short arc
                    case ["e", "ne"] | ["ne", "e"]:
                        startpt = perbii_dict["ne"].point
                        endpt = arc(vertices[4], startpt, 120.0)  # p5
                        start, end, clock = (
                            (startpt, endpt, False)
                            if dir_pair == ["ne", "e"]
                            else (endpt, startpt, True)
                        )
                        record_arc(dir_pair, vertices[4], start, end, clock)
                        self.path_curve = HexPathCurve.TIGHT
                    case ["e", "se"] | ["se", "e"]:
                        startpt = perbii_dict["e"].point
                        endpt = arc(vertices[3], startpt, 120.0)  # p4
                        start, end, clock = (
                            (startpt, endpt, False)
                            if dir_pair == ["e", "se"]
                            else (endpt, startpt, True)
                        )
                        record_arc(dir_pair, vertices[3], start, end, clock)
                        self.path_curve = HexPathCurve.TIGHT
                    case ["sw", "se"] | ["se", "sw"]:
                        startpt = perbii_dict["se"].point
                        endpt = arc(vertices[2], startpt, 120.0)  # p3
                        start, end, clock = (
                            (startpt, endpt, False)
                            if dir_pair == ["se", "sw"]
                            else (endpt, startpt, True)
                        )
                        record_arc(dir_pair, vertices[2], start, end, clock)
                        self.path_curve = HexPathCurve.TIGHT
                    case ["w", "sw"] | ["sw", "w"]:
                        startpt = perbii_dict["sw"].point
                        endpt = arc(vertices[1], startpt, 120.0)  # p2
                        start, end, clock = (
                            (startpt, endpt, False)
                            if dir_pair == ["sw", "w"]
                            else (endpt, startpt, True)
                        )
                        record_arc(dir_pair, vertices[1], start, end, clock)
                        self.path_curve = HexPathCurve.TIGHT
                    case ["w", "nw"] | ["nw", "w"]:
                        startpt = perbii_dict["w"].point
                        endpt = arc(vertices[0], startpt, 120.0)  # p1
                        start, end, clock = (
                            (startpt, endpt, False)
                            if dir_pair == ["w", "nw"]
                            else (endpt, startpt, True)
                        )
                        record_arc(dir_pair, vertices[0], start, end, clock)
                        self.path_curve = HexPathCurve.TIGHT
                    case ["nw", "ne"] | ["ne", "nw"]:
                        startpt = perbii_dict["nw"].point
                        endpt = arc(vertices[5], startpt, 120.0)  # p0
                        start, end, clock = (
                            (startpt, endpt, False)
                            if dir_pair == ["nw", "ne"]
                            else (endpt, startpt, True)
                        )
                        record_arc(dir_pair, vertices[5], start, end, clock)
                        self.path_curve = HexPathCurve.TIGHT
                    # ---- * 60 degrees / long arc
                    case ["ne", "se"] | ["se", "ne"]:
                        startpt = perbii_dict["ne"].point
                        endpt = arc(pt_b, startpt, 60.0)  # p5
                        start, end, clock = (
                            (startpt, endpt, False)
                            if dir_pair == ["ne", "se"]
                            else (endpt, startpt, True)
                        )
                        record_arc(dir_pair, pt_e, start, end, clock)
                        self.path_curve = HexPathCurve.GENTLE
                    case ["e", "sw"] | ["sw", "e"]:
                        startpt = perbii_dict["e"].point
                        endpt = arc(pt_c, startpt, 60.0)  # p4
                        start, end, clock = (
                            (startpt, endpt, False)
                            if dir_pair == ["e", "sw"]
                            else (endpt, startpt, True)
                        )
                        record_arc(dir_pair, pt_c, start, end, clock)
                        self.path_curve = HexPathCurve.GENTLE
                    case ["w", "se"] | ["se", "w"]:
                        startpt = perbii_dict["se"].point
                        endpt = arc(pt_d, startpt, 60.0)  # p3
                        start, end, clock = (
                            (startpt, endpt, False)
                            if dir_pair == ["se", "w"]
                            else (endpt, startpt, True)
                        )
                        record_arc(dir_pair, pt_d, start, end, clock)
                        self.path_curve = HexPathCurve.GENTLE
                    case ["nw", "sw"] | ["sw", "nw"]:
                        startpt = perbii_dict["sw"].point
                        endpt = arc(pt_e, startpt, 60.0)  # p2
                        start, end, clock = (
                            (startpt, endpt, False)
                            if dir_pair == ["sw", "nw"]
                            else (endpt, startpt, True)
                        )
                        record_arc(dir_pair, pt_e, start, end, clock)
                        self.path_curve = HexPathCurve.GENTLE
                    case ["ne", "w"] | ["w", "ne"]:
                        startpt = perbii_dict["w"].point
                        endpt = arc(pt_f, startpt, 60.0)  # p1
                        start, end, clock = (
                            (startpt, endpt, False)
                            if dir_pair == ["w", "ne"]
                            else (endpt, startpt, True)
                        )
                        record_arc(dir_pair, pt_f, start, end, clock)
                        self.path_curve = HexPathCurve.GENTLE
                    case ["e", "nw"] | ["nw", "e"]:
                        startpt = perbii_dict["nw"].point
                        endpt = arc(pt_a, startpt, 60.0)  # p0
                        start, end, clock = (
                            (startpt, endpt, False)
                            if dir_pair == ["nw", "e"]
                            else (endpt, startpt, True)
                        )
                        record_arc(dir_pair, pt_a, start, end, clock)
                        self.path_curve = HexPathCurve.GENTLE
                    # ---- * 90 degrees
                    case ["ne", "sw"] | ["sw", "ne"]:
                        start, end = perbii_dict["ne"].point, perbii_dict["sw"].point
                        if dir_pair == ["sw", "ne"]:
                            start, end = end, start
                        klargs = draw_line(cnv, start, end, shape=self, **lkwargs)
                        record_arc(dir_pair, None, start, end)
                        self.path_curve = HexPathCurve.FLAT
                    case ["e", "w"] | ["w", "e"]:
                        start, end = perbii_dict["e"].point, perbii_dict["w"].point
                        if dir_pair == ["w", "e"]:
                            start, end = end, start
                        klargs = draw_line(cnv, start, end, shape=self, **lkwargs)
                        record_arc(dir_pair, None, start, end)
                        self.path_curve = HexPathCurve.FLAT
                    case ["nw", "se"] | ["se", "nw"]:
                        start, end = perbii_dict["nw"].point, perbii_dict["se"].point
                        if dir_pair == ["se", "nw"]:
                            start, end = end, start
                        klargs = draw_line(cnv, start, end, shape=self, **lkwargs)
                        record_arc(dir_pair, None, start, end)
                        self.path_curve = HexPathCurve.FLAT
            else:
                feedback(
                    'Invalid orientation "{self.ORIENTATION}" supplied for hexagon.',
                    True,
                )
        # ---- set color, thickness etc.
        self.set_canvas_props(
            index=ID,
            fill=None,
            stroke=self.paths_stroke or self.stroke,
            stroke_width=self.paths_stroke_width or self.stroke_width,
            stroke_transparency=self.paths_transparency,
            stroke_ends=self.paths_ends,
            dashed=self.paths_dashed,
            dotted=self.paths_dotted,
        )

    def calculate_perbii(
        self, centre: Point, rotation: float | None = None, **kwargs
    ) -> dict:
        """Calculate centre points for each Hex edge and angles from centre.

        Args:
            centre (Point):
                the centre Point of the Hex
            rotation (float):
                degrees of rotation anti-clockwise around the centre

        Returns:
            dict of Perbis objects keyed on direction

        NOTE:
            * rotation is NOT used for a Hex; set for consistency of method call
        """
        vertices = self._shape_vertexes
        directions = []
        if self.ORIENTATION == HexOrientation.POINTY:
            directions = ["nw", "w", "sw", "se", "e", "ne"]
        elif self.ORIENTATION == HexOrientation.FLAT:
            directions = ["nw", "sw", "s", "se", "ne", "n"]
        else:
            feedback(
                'Invalid orientation "{self.ORIENTATION}" supplied for hexagon.', True
            )
        perbii_dict = {}
        vcount = len(vertices) - 1
        _perbii_pts = []
        # print(f"*** HEX perbii {centre=} {vertices=}")
        for key, vertex in enumerate(vertices):
            if key == 0:
                p1 = Point(vertex.x, vertex.y)
                p2 = Point(vertices[vcount].x, vertices[vcount].y)
            else:
                p1 = Point(vertex.x, vertex.y)
                p2 = Point(vertices[key - 1].x, vertices[key - 1].y)
            pc = geoms.fraction_along_line(p1, p2, 0.5)  # centre pt of edge
            _perbii_pts.append(pc)  # debug use
            compass, angle = geoms.angles_from_points(centre, pc)
            # print(f"*** HEX *** perbii {directions[key]=} {pc=} {compass=} {angle=}")
            # ---- save key points as named  Arc
            sectr = ArcSector(centre=None, start=pc, end=self.centre, clockwise=True)
            setattr(self, f"path_{directions[key]}_c", sectr)
            # ---- set Perbii data structure
            _perbii = Perbis(
                point=pc,
                direction=directions[key],
                v1=p1,
                v2=p2,
                compass=compass,
                angle=angle,
            )
            perbii_dict[directions[key]] = _perbii
        if kwargs.get("debug"):
            pass
            # self.run_debug = True
            # self._debug(cnv, vertices=_perbii_pts)
        return perbii_dict

    def calculate_radii(self, cnv, centre: Point, debug: bool = False) -> dict:
        """Calculate radii for each Hex vertex and angles from centre.

        Args:
            centre: the centre Point of the Hex

        Returns:
            dict of Radius objects keyed on direction
        """
        vertices = self._shape_vertexes
        directions = []
        if self.ORIENTATION == HexOrientation.POINTY:
            directions = ["nw", "sw", "s", "se", "ne", "n"]
        elif self.ORIENTATION == HexOrientation.FLAT:
            directions = ["w", "sw", "se", "e", "ne", "nw"]
        else:
            feedback(
                'Invalid orientation "{self.ORIENTATION}" supplied for hexagon.', True
            )
        radii_dict = {}
        # print(f"*** HEX radii {self.ORIENTATION=} {centre=} {vertices=}")
        for key, vertex in enumerate(vertices):
            compass, angle = geoms.angles_from_points(centre, vertex)
            # print(f"*** HEX *** radii {key=} {directions[key]=} {compass=} {angle=}")
            _radii = Radius(
                point=vertex,
                direction=directions[key],
                compass=compass,
                angle=360 - angle,  # inverse flip (y is reveresed)
            )
            # print(f"*** HEX radii {self.ORIENTATION=} {_radii}")
            radii_dict[directions[key]] = _radii
        return radii_dict

    def draw_perbii(
        self, cnv, ID, centre: Point, vertices: list, rotation: float | None = None
    ):
        """Draw lines connecting the Hexagon centre to the centre of each edge.

        Args:
            ID: unique ID
            vertices: list of Hex'es nodes as Points
            centre: the centre Point of the Hex
            rotation: degrees anti-clockwise from horizontal "east"

        Notes:
            A perpendicular bisector ("perbis") of a chord is:
                A line passing through the center of circle such that it divides
                the chord into two equal parts and meets the chord at a right angle;
                for a polygon, each edge is effectively a chord.
        """
        perbii_dict = self.calculate_perbii(centre=centre)
        pb_offset = self.unit(self.perbii_offset, label="perbii offset") or 0
        perbii_dirs = []
        pb_length = (
            self.unit(self.perbii_length, label="perbii length")
            if self.perbii_length
            else self.radius
        )
        if self.perbii:
            dir_group = (
                DirectionGroup.HEX_POINTY_EDGE
                if self.orientation == "pointy"
                else DirectionGroup.HEX_FLAT_EDGE
            )
            perbii_dirs = tools.validated_directions(
                self.perbii, dir_group, "hex perbii"
            )

        # ---- set perbii styles
        lkwargs = {}
        lkwargs["wave_style"] = self.kwargs.get("perbii_wave_style", None)
        lkwargs["wave_height"] = self.kwargs.get("perbii_wave_height", 0)
        for key, a_perbii in perbii_dict.items():
            if self.perbii and key not in perbii_dirs:
                continue
            # points based on length of line, offset and the angle in degrees
            edge_pt = a_perbii.point
            if pb_offset is not None and pb_offset != 0:
                offset_pt = geoms.point_on_circle(centre, pb_offset, a_perbii.angle)
                end_pt = geoms.point_on_line(offset_pt, edge_pt, pb_length)
                # print(f'{pb_angle=} {offset_pt=} {x_c=}, {y_c=}')
                start_point = offset_pt.x, offset_pt.y
                end_point = end_pt.x, end_pt.y
            else:
                start_point = centre.x, centre.y
                end_point = edge_pt.x, edge_pt.y
            # ---- draw a perbii line
            draw_line(
                cnv,
                start_point,
                end_point,
                shape=self,
                **lkwargs,
            )

        self.set_canvas_props(
            index=ID,
            stroke=self.perbii_stroke,
            stroke_width=self.perbii_stroke_width,
            stroke_transparency=self.perbii_transparency,
            stroke_ends=self.perbii_ends,
            dashed=self.perbii_dashed,
            dotted=self.perbii_dotted,
        )

    def draw_radii(self, cnv, ID, centre: Point, vertices: list):
        """Draw line(s) connecting the Hexagon centre to a vertex.

        Args:
            ID: unique ID
            vertices: list of Hex'es nodes as Points
            centre: the centre Point of the Hex
        """
        # _dirs = _lower(self.radii).split()
        dir_group = (
            DirectionGroup.HEX_POINTY
            if self.orientation == "pointy"
            else DirectionGroup.HEX_FLAT
        )
        _dirs = tools.validated_directions(self.radii, dir_group, "hex radii")
        # ---- set radii styles
        lkwargs = {}
        lkwargs["wave_style"] = self.kwargs.get("radii_wave_style", None)
        lkwargs["wave_height"] = self.kwargs.get("radii_wave_height", 0)
        if "ne" in _dirs:  # slope UP to the right
            draw_line(cnv, centre, vertices[4], shape=self, **lkwargs)
        if "sw" in _dirs:  # slope DOWN to the left
            draw_line(cnv, centre, vertices[1], shape=self, **lkwargs)
        if "se" in _dirs:  # slope DOWN to the right
            if self.orientation in ["p", "pointy"]:
                draw_line(cnv, centre, vertices[3], shape=self, **lkwargs)
            else:
                draw_line(cnv, centre, vertices[2], shape=self, **lkwargs)
        if "nw" in _dirs:  # slope UP to the left
            if self.orientation in ["p", "pointy"]:
                draw_line(cnv, centre, vertices[0], shape=self, **lkwargs)
            else:
                draw_line(cnv, centre, vertices[5], shape=self, **lkwargs)
        if "n" in _dirs and self.orientation in ["p", "pointy"]:  # vertical UP
            draw_line(cnv, centre, vertices[5], shape=self, **lkwargs)
        if "s" in _dirs and self.orientation in ["p", "pointy"]:  # vertical DOWN
            draw_line(cnv, centre, vertices[2], shape=self, **lkwargs)
        if "e" in _dirs and self.orientation in ["f", "flat"]:  # horizontal RIGHT
            draw_line(cnv, centre, vertices[3], shape=self, **lkwargs)
        if "w" in _dirs and self.orientation in ["f", "flat"]:  # horizontal LEFT
            draw_line(cnv, centre, vertices[0], shape=self, **lkwargs)
        # color, thickness etc.
        self.set_canvas_props(
            index=ID,
            stroke=self.radii_stroke or self.stroke,
            stroke_width=self.radii_stroke_width or self.stroke_width,
            stroke_transparency=self.radii_transparency,
            stroke_ends=self.radii_ends,
            dashed=self.radii_dashed,
            dotted=self.radii_dotted,
        )

    def draw_slices(self, cnv, ID, centre: Point, vertexes: list, rotation=0):
        """Draw triangles inside the Hexagon

        Args:
            ID: unique ID
            vertexes: list of Hex'es nodes as Points
            centre: the centre Point of the Hex
            rotation: degrees anti-clockwise from horizontal "east"
        """
        # ---- get slices color list from string
        if isinstance(self.slices, str):
            _slices = tools.split(self.slices.strip())
        else:
            _slices = self.slices
        # ---- validate slices color settings
        slices_colors = [
            colrs.get_color(slcolor)
            for slcolor in _slices
            if not isinstance(slcolor, bool)
        ]
        # ---- draw triangle per slice; repeat as needed!
        sid = 0
        nodes = [4, 3, 2, 1, 0, 5]
        if _lower(self.orientation) in ["p", "pointy"]:
            nodes = [5, 4, 3, 2, 1, 0]
        for vid in nodes:
            if sid > len(slices_colors) - 1:
                sid = 0
            vnext = vid - 1 if vid > 0 else 5
            vertexes_slice = [vertexes[vid], centre, vertexes[vnext]]
            cnv.draw_polyline(vertexes_slice)
            self.set_canvas_props(
                index=ID,
                stroke=self.slices_stroke or slices_colors[sid],
                stroke_ends=self.slices_ends,
                stroke_transparency=self.slices_stroke_transparency,
                dashed=self.slices_dashed,
                dotted=self.slices_dotted,
                fill=slices_colors[sid],
                transparency=self.slices_transparency,
                closed=True,
                rotation=rotation,
                rotation_point=muPoint(centre[0], centre[1]),
            )
            sid += 1
            vid += 1

    def draw_shades(self, cnv, ID, centre: Point, vertexes: list, rotation=0):
        """Draw rhombuses inside the Hexagon

        Args:

            ID: unique ID
            vertexes: list of Hex'es nodes as Points
            centre: the centre Point of the Hex
            rotation: degrees anti-clockwise from horizontal "east"
        """
        # ---- get shades color list from string
        if isinstance(self.shades, str):
            _shades = tools.split(self.shades.strip())
        else:
            _shades = self.shades
        # ---- validate shades color settings
        shades_colors = [
            colrs.get_color(slcolor)
            for slcolor in _shades
            if not isinstance(slcolor, bool)
        ]
        # ---- add shades (if not provided)
        if len(shades_colors) == 1:
            shades_colors = [
                colrs.lighten_pymu(shades_colors[0], factor=0.2),
                colrs.darken_pymu(shades_colors[0], factor=0.2),
                shades_colors[0],
            ]
        elif len(shades_colors) != 3:
            feedback(
                "There must be exactly 1 or 3 shades provided.",
                True,
            )
        # ---- draw a rhombus per shade
        vertexes.append(centre)  # becomes vertex no. 6
        nodes = ([5, 4, 6, 0], [4, 3, 2, 6], [2, 1, 0, 6])
        for sid, rhombus in enumerate(nodes):
            pl_points = [vertexes[vid] for vid in rhombus]
            cnv.draw_polyline(pl_points)
            self.set_canvas_props(
                index=ID,
                stroke=self.shades_stroke or shades_colors[sid],
                fill=shades_colors[sid],
                closed=True,
                rotation=rotation,
                rotation_point=muPoint(centre[0], centre[1]),
            )

    # def draw_bubbles(
    #     self, cnv, ID, centre: Point, vertices: list, rotation: float | None = None
    # ):
    #     pass

    def draw_bubbles(
        self, cnv, ID, centre: Point, vertices: list, rotation: float | None = None
    ):
        """Draw full or partial circles, extending from the centre of each edge.

        Args:

            ID: unique ID
            vertices: list of Hex'es nodes as Points
            centre: the centre Point of the Hex
            rotation: degrees anti-clockwise from horizontal "east"
        """
        from protograf.protos import Dot

        def ddot(pt, lbl=None):
            ptx = self.points_to_value(pt[0]) - self.margin_left
            pty = self.points_to_value(pt[1]) - self.margin_top
            Dot(x=ptx, y=pty, fill_stroke="purple", label=lbl, label_size=7)

        if not self.bubbles:
            return
        dir_group = (
            DirectionGroup.HEX_POINTY_EDGE
            if self.orientation == "pointy"
            else DirectionGroup.HEX_FLAT_EDGE
        )
        bubbles_dirs = tools.validated_directions(self.bubbles, dir_group, "hex perbii")
        if not bubbles_dirs:
            return

        bubbles_fill = colrs.get_color(self.bubbles_fill)
        geo = self.get_geometry()
        perbii_dict = self.calculate_perbii(centre=centre)
        # feedback(f"*** HEX {self.bubbles=} {self.orientation=} {bubbles_dirs=}")

        bbb_offset = (
            self.unit(self.bubbles_offset, label="bubbles offset")
            if self.bubbles_offset
            else 0.0
        )
        bbb_diam = (
            self.unit(self.bubbles_diameter, label="bubbles diameter")
            if self.bubbles_diameter
            else 0.5 * geo.side
        )
        if bbb_diam > geo.side:
            feedback(
                f'The bubbles diameter "{self.bubbles_diameter}" exceeds '
                "the hex edge length.",
                True,
                True,
            )
        # print(f'***HEX {perbii_dict=} {bbb_offset=} {bbb_diam=}')
        hex_cntr = geoms.fraction_along_line(
            perbii_dict["nw"].point, perbii_dict["se"].point, 0.5
        )
        key_intersects = {}
        for key, a_perbii in perbii_dict.items():
            actual_partial, intersects = False, []
            if self.bubbles and key not in bubbles_dirs:
                continue
            if bbb_offset == 0:
                bbb_cntr = a_perbii.point
            elif bbb_offset < 0:
                frac = abs(bbb_offset) / geo.half_flat
                bbb_cntr = geoms.fraction_along_line(a_perbii.point, hex_cntr, frac)
            else:
                bbb_cntr = geoms.point_beyond_line(hex_cntr, a_perbii.point, bbb_offset)
            if self.bubbles_partial:
                # ddot(a_perbii.v1, key+'v'+str(0))
                # ddot(a_perbii.v2, key+'v'+str(1))
                # does hex edge intersect circle?
                intersects = geoms.line_circle_intersections(
                    p1=a_perbii.v1,
                    p2=a_perbii.v2,
                    center=bbb_cntr,
                    radius=bbb_diam / 2.0,
                )
                key_intersects[key] = intersects
                # print(f'***HEX {key=} {bbb_diam=} {bbb_offset=} {bbb_cntr=} {intersects=}')
                if len(intersects) == 2:
                    actual_partial = True
                    angle_width = geoms.circle_angle_points(
                        bbb_cntr, bbb_diam / 2.0, intersects[1], intersects[0]
                    )
                    if bbb_offset < 0:
                        cpt = (intersects[0].x, intersects[0].y)
                        angl = angle_width + 360
                        # print(f'***HEX {key=} {bbb_offset=} {cpt=} {angl=}')
                    else:
                        cpt = (intersects[1].x, intersects[1].y)
                        angl = 360 - angle_width
                    # ---- draw partial circle
                    cnv.draw_sector(  # anti-clockwise from a pt; 90° default
                        (bbb_cntr.x, bbb_cntr.y), cpt, angl, fullSector=False
                    )
                    # ddot(intersects[0], key+str(0))
                    # ddot(intersects[1], key+str(1))

            if not actual_partial:
                # ---- draw full circle
                cnv.draw_circle(bbb_cntr, bbb_diam / 2.0)

        self.set_canvas_props(
            index=ID,
            stroke=self.bubbles_stroke,
            fill=bubbles_fill,
            transparency=self.bubbles_transparency,
            stroke_width=self.bubbles_stroke_width,
            stroke_transparency=self.bubbles_stroke_transparency,
            stroke_ends=self.bubbles_ends,
            dashed=self.bubbles_dashed,
            dotted=self.bubbles_dotted,
        )
        if actual_partial and intersects and self.bubbles_chord:
            # ---- draw chord lines
            for key, intersect in key_intersects.items():
                cnv.draw_line(intersect[0], intersect[1])
            # set chord props
            self.set_canvas_props(
                stroke=self.stroke,
                stroke_width=self.stroke_width,
                stroke_transparency=self.stroke_transparency,
                stroke_ends="square",  # else gap in thick lines
                dashed=self.dashed,
                dotted=self.dotted,
            )

    def draw_spikes(
        self, cnv, ID, centre: Point, vertices: list, rotation: float | None = None
    ):
        """Draw triangles extending from the centre of each edge.

        Args:

            ID: unique ID
            vertices: list of Hex'es nodes as Points
            centre: the centre Point of the Hex
            rotation: degrees anti-clockwise from horizontal "east"
        """
        if not self.spikes:
            return
        dir_group = (
            DirectionGroup.HEX_POINTY_EDGE
            if self.orientation == "pointy"
            else DirectionGroup.HEX_FLAT_EDGE
        )
        spikes_dirs = tools.validated_directions(self.spikes, dir_group, "hex perbii")
        if not spikes_dirs:
            return

        spikes_fill = colrs.get_color(self.spikes_fill)
        geo = self.get_geometry()
        perbii_dict = self.calculate_perbii(centre=centre)
        spk_length = (
            self.unit(self.spikes_height, label="spikes height")
            if self.spikes_height
            else geo.half_flat
        )
        spk_width = (
            self.unit(self.spikes_width, label="spikes width")
            if self.spikes_width
            else geo.side * 0.1
        )
        # feedback(f"*** HEX {self.spikes=} {self.orientation=} {spikes_dirs=}")

        for key, a_perbii in perbii_dict.items():
            if self.spikes and key not in spikes_dirs:
                continue
            # points based on spike height, width and inverted perbii angle (degrees)
            spk_angle = 360.0 - a_perbii.angle
            edge_pt = a_perbii.point

            if spk_length < 0:
                top_pt = geoms.point_on_circle(
                    centre, geo.half_flat - abs(spk_length), spk_angle
                )
            else:
                # print(f'***HEX{spk_length=} {geo.half_flat=} {spk_width=} {edge_pt=}')
                top_pt = geoms.point_on_circle(
                    centre, spk_length + geo.half_flat, spk_angle
                )
            left_pt = geoms.point_on_line(edge_pt, a_perbii.v1, spk_width / 2.0)
            right_pt = geoms.point_on_line(edge_pt, a_perbii.v2, spk_width / 2.0)
            # print(f"*** HEX {spk_angle=} {top_pt=} {left_pt=}, {right_pt=}")
            cnv.draw_polyline([left_pt, top_pt, right_pt])

        self.set_canvas_props(
            index=ID,
            closed=True,  # for triangle
            stroke=self.spikes_stroke,
            fill=spikes_fill,
            stroke_width=self.spikes_stroke_width,
            stroke_transparency=self.spikes_transparency,
            stroke_ends=self.spikes_ends,
            dashed=self.spikes_dashed,
            dotted=self.spikes_dotted,
        )

    def draw(self, cnv=None, off_x=0, off_y=0, ID=None, **kwargs):
        """Draw a hexagon on a given canvas."""
        kwargs = self.kwargs | kwargs
        # feedback(f'*** draw hex: {off_x=} {off_y=} {ID=}')
        # feedback(f'*** draw hex: {self.x=} {self.y=} {self.cx=} {self.cy=}')
        # feedback(f'*** draw hex: {self.row=} {self.col=}')
        # feedback(f'*** Hexg.draw {kwargs=}')
        # feedback(f'*** Hexg.draw  {ID=} {kwargs["dataset"]=}')
        cnv = cnv if cnv else globals.canvas  # a new Page/Shape may now exist
        super().draw(cnv, off_x, off_y, ID, **kwargs)  # unit-based props
        # ---- calculate vertexes
        self.is_cards = kwargs.get("is_cards", False)
        self.grid_marks = kwargs.get("grid_marks", self.grid_marks)
        self.bleed_radius = self.unit(
            kwargs.get("bleed_radius", 0.0), label="bleed_radius"
        )
        self.vertices = self._shape_vertexes  # also sets self.centre
        geo = self.get_geometry()
        # ---- calculate area
        self.area = self.calculate_area()
        # ---- remove rotation
        if kwargs and kwargs.get("rotation"):
            kwargs.pop("rotation")
        # ---- calculate offset
        if _lower(self.orientation) in ["p", "pointy"]:
            offset = geo.side  # == radius
        else:
            offset = geo.half_flat
        # feedback(f'***Hex {x=} {y=} {self.vertexes=} {self.kwargs=')

        # ---- determine ordering
        base_ordering = [
            "base",
            "borders",
            "shades",
            "slices",
            "bubbles",
            "spikes",
            "hatches",
            "links",
            "radii",
            "perbii",
            "paths",
            "radii_shapes",
            "perbii_shapes",
            "centre_shape",
            "centre_shapes",
            "vertex_shapes",
            "dot",
            "cross",
            "text",
            "numbering",
        ]
        ordering = base_ordering
        if self.order_all:
            ordering = tools.list_ordering(base_ordering, self.order_all, only=True)
        else:
            if self.order_first:
                ordering = tools.list_ordering(
                    base_ordering, self.order_first, start=True
                )
            if self.order_last:
                ordering = tools.list_ordering(base_ordering, self.order_last, end=True)
        # feedback(f'*** Hexagon: {ordering=}')

        # ---- draw in ORDER
        for item in ordering:
            if item == "base":
                # ---- * hexagon with caltrops
                if self.caltrops:
                    # draw fill
                    _stroke = kwargs.get("stroke", self.stroke)
                    if self.fill:
                        cnv.draw_polyline(self.vertexes)
                        kwargs["stroke"] = None
                        kwargs["closed"] = True
                        self.set_canvas_props(cnv=cnv, index=ID, **kwargs)
                    # draw lines
                    kwargs["stroke"] = _stroke
                    self.vertexes.append(self.vertexes[0])
                    for key, vertex0 in enumerate(self.vertexes):
                        if key + 1 != len(self.vertexes):
                            vertex1 = self.vertexes[key + 1]
                            caltrop_points = self.calculate_caltrop_lines(
                                vertex0,
                                vertex1,
                                self.side,
                                self.caltrops,
                                self.caltrops_invert,
                            )
                            if self.caltrops_invert:
                                cnv.draw_line(caltrop_points[0], caltrop_points[1])
                            else:
                                for caltrop_point in caltrop_points:
                                    cnv.draw_line(caltrop_point[0], caltrop_point[1])
                    self.set_canvas_props(cnv=cnv, index=ID, **kwargs)
                # ---- * normal hexagon
                else:
                    kwargs["fill"] = kwargs.get("fill", self.fill)
                    kwargs["stroke"] = kwargs.get("stroke", self.stroke)
                    kwargs["stroke_ends"] = kwargs.get("stroke_ends", self.stroke_ends)
                    if self.draw_polyline_props(cnv, self.vertexes, **kwargs):
                        kwargs["closed"] = True
                        self.set_canvas_props(cnv=cnv, index=ID, **kwargs)
            if item == "borders":
                # ---- * borders (override)
                if self.borders:
                    if isinstance(self.borders, tuple):
                        self.borders = [
                            self.borders,
                        ]
                    if not isinstance(self.borders, list):
                        feedback(
                            'The "borders" property must be a list of sets or a set'
                        )
                    for border in self.borders:
                        self.draw_border(cnv, border, ID)  # BaseShape
            if item == "shades":
                # ---- * draw shades
                if self.shades:
                    self.draw_shades(
                        cnv,
                        ID,
                        Point(self.x_d, self.y_d),
                        self.vertexes,
                        rotation=kwargs.get("rotation"),
                    )
            if item == "slices":
                # ---- * draw slices
                if self.slices:
                    self.draw_slices(
                        cnv,
                        ID,
                        Point(self.x_d, self.y_d),
                        self.vertexes,
                        rotation=kwargs.get("rotation"),
                    )
            if item == "bubbles":
                # ---- * draw bubbles
                if self.bubbles:
                    self.draw_bubbles(
                        cnv,
                        ID,
                        Point(self.x_d, self.y_d),
                        self.vertexes,
                        rotation=kwargs.get("rotation"),
                    )
            if item == "spikes":
                # ---- * draw spikes
                if self.spikes:
                    self.draw_spikes(
                        cnv,
                        ID,
                        Point(self.x_d, self.y_d),
                        self.vertexes,
                        rotation=kwargs.get("rotation"),
                    )
            if item == "hatches":
                # ---- * draw hatches
                if self.hatches_count or isinstance(self.hatches, list):
                    if self.hatches_count and not self.hatches_count & 1:
                        feedback(
                            "Hatches count must be an odd number for a Hexagon", True
                        )
                    self.draw_hatches(
                        cnv, ID, geo.side, self.vertexes, self.hatches_count
                    )
            if item == "links":
                # ---- * draw links
                if self.links:
                    self.draw_links(cnv, ID, geo.side, self.vertexes, self.links)
            if item == "radii":
                # ---- * draw radii
                if self.radii:
                    self.draw_radii(cnv, ID, Point(self.x_d, self.y_d), self.vertexes)
            if item == "perbii":
                # ---- * draw perbii
                if self.perbii:
                    self.draw_perbii(cnv, ID, Point(self.x_d, self.y_d), self.vertexes)
            if item == "paths":
                # ---- * draw paths
                if self.paths is not None and self.paths != []:
                    self.draw_paths(cnv, ID, Point(self.x_d, self.y_d), self.vertexes)
            if item == "radii_shapes":
                # ---- * draw radii_shapes
                if self.radii_shapes:
                    direction_group = self.get_direction(lines="radii")
                    self.draw_radii_shapes(
                        cnv,
                        self.radii_shapes,
                        self.vertices,
                        Point(self.x_d, self.y_d),
                        direction_group=direction_group,
                        rotation=0,  # "rotation" - but HexShape cannot be rotated
                        rotated=self.radii_shapes_rotated,
                    )
            if item == "perbii_shapes":
                # ---- * draw perbii_shapes
                if self.perbii_shapes:
                    direction_group = self.get_direction(lines="perbii")
                    self.draw_perbii_shapes(
                        cnv,
                        self.perbii_shapes,
                        self.vertices,
                        Point(self.x_d, self.y_d),
                        direction_group=direction_group,
                        rotation=0,  # "rotation" - but HexShape cannot be rotated
                        rotated=self.perbii_shapes_rotated,
                    )
            if item in ["centre_shape", "center_shape"]:
                # ---- * centred shape (with offset)
                if self.centre_shape:
                    if self.can_draw_centred_shape(self.centre_shape):
                        self.centre_shape.draw(
                            _abs_cx=self.x_d + self.unit(self.centre_shape_mx),
                            _abs_cy=self.y_d + self.unit(self.centre_shape_my),
                        )
            if item in ["centre_shapes", "center_shapes"]:
                # ---- * centred shapes (with offsets)
                if self.centre_shapes:
                    self.draw_centred_shapes(self.centre_shapes, self.x_d, self.y_d)
            if item == "vertex_shapes":
                # ---- * draw vertex shapes
                if self.vertex_shapes:
                    self.draw_vertex_shapes(
                        self.vertex_shapes,
                        self.vertices,
                        Point(self.x_d, self.y_d),
                        self.vertex_shapes_rotated,
                    )
            if item == "cross":
                # ---- * cross
                self.draw_cross(
                    cnv, self.x_d, self.y_d, rotation=kwargs.get("rotation")
                )
            if item == "dot":
                # ---- * dot
                self.draw_dot(cnv, self.x_d, self.y_d)
            if item == "text":
                # ---- * text
                self.draw_heading(cnv, ID, self.x_d, self.y_d - offset, **kwargs)
                # feedback(f' *** Hexg.label {kwargs=}')
                self.draw_label(cnv, ID, self.x_d, self.y_d, **kwargs)
                self.draw_title(cnv, ID, self.x_d, self.y_d + offset, **kwargs)
            if item == "numbering":
                # ---- * numbering
                self.set_coord(cnv, self.x_d, self.y_d, geo.half_flat)
                # ---- * set grid property
                self.grid = GridShape(
                    label=self.coord_text, x=self.x_d, y=self.y_d, shape=self
                )

        # ---- pin lines marks
        if self.pins:  # and not kwargs.get("card_back", False):
            pin_len = self.unit(self.pins_length)
            pg_tl = Point(0, 0)
            pg_tr = Point(globals.page.size[0], 0)
            pg_bl = Point(0, globals.page.size[1])
            pg_br = Point(globals.page.size[0], globals.page.size[1])
            v0, v1, v2, v3, v4, v5 = (  # anti-clockwise from west-point
                self.vertices[0],
                self.vertices[1],
                self.vertices[2],
                self.vertices[3],
                self.vertices[4],
                self.vertices[5],
            )
            # pin - w edge (pointy) / sw edge (flat)
            pn0b = geoms.point_beyond_line(v1, v0, pin_len)
            cnv.draw_line(v0, pn0b)
            pn1a = geoms.point_beyond_line(v0, v1, pin_len)
            cnv.draw_line(v1, pn1a)
            # pin - sw edge (pointy) / s edge (flat)
            pn1b = geoms.point_beyond_line(v2, v1, pin_len)
            cnv.draw_line(v1, pn1b)
            pn2a = geoms.point_beyond_line(v1, v2, pin_len)
            cnv.draw_line(v2, pn2a)
            # pin - se edge (pointy) / se edge (flat)
            pn2b = geoms.point_beyond_line(v3, v2, pin_len)
            cnv.draw_line(v2, pn2b)
            pn3a = geoms.point_beyond_line(v2, v3, pin_len)
            cnv.draw_line(v3, pn3a)
            # pin - e edge (pointy) / ne edge (flat)
            pn3b = geoms.point_beyond_line(v4, v3, pin_len)
            cnv.draw_line(v3, pn3b)
            pn4a = geoms.point_beyond_line(v3, v4, pin_len)
            cnv.draw_line(v4, pn4a)
            # pin - ne edge (pointy) / n edge (flat)
            pn4b = geoms.point_beyond_line(v5, v4, pin_len)
            cnv.draw_line(v4, pn4b)
            pn5a = geoms.point_beyond_line(v4, v5, pin_len)
            cnv.draw_line(v5, pn5a)
            # pin - w edge (pointy) / nw edge (flat)
            pn5b = geoms.point_beyond_line(v0, v5, pin_len)
            cnv.draw_line(v5, pn5b)
            pn0a = geoms.point_beyond_line(v5, v0, pin_len)
            cnv.draw_line(v0, pn0a)
            # done
            gargs = {}
            gargs["stroke"] = self.pins_stroke
            gargs["stroke_width"] = self.pins_stroke_width
            gargs["stroke_transparency"] = self.pins_transparency
            gargs["stroke_ends"] = self.pins_ends
            gargs["dotted"] = self.pins_dotted
            self.set_canvas_props(cnv=None, index=ID, **gargs)

        # ---- grid marks
        if self.grid_marks:  # and not kwargs.get("card_back", False):
            delta_grid = self.unit(self.grid_marks_length)
            pg_tl = Point(0, 0)
            pg_tr = Point(globals.page.size[0], 0)
            pg_bl = Point(0, globals.page.size[1])
            pg_br = Point(globals.page.size[0], globals.page.size[1])
            v0, v1, v2, v3, v4, v5 = (  # anti-clockwise from west-point
                self.vertices[0],
                self.vertices[1],
                self.vertices[2],
                self.vertices[3],
                self.vertices[4],
                self.vertices[5],
            )
            # feedback(f'*** Hex {self._l2v(self.vertices)}')
            # feedback(f'*** Hexg.grid_marks {pg_tl=} {pg_tr=} {pg_bl=} {pg_br=}')
            if _lower(self.grid_marks_style) in ["edge", "both", "e", "b"]:
                if self.ORIENTATION == HexOrientation.FLAT:
                    # north edge of hex
                    pin = geoms.line_intersection_point(pg_tl, pg_bl, v4, v5)  # left
                    if pin:
                        pol = geoms.point_on_line(pin, v5, delta_grid)
                        cnv.draw_line(pol, pin)
                    pin = geoms.line_intersection_point(pg_tr, pg_br, v5, v4)  # right
                    if pin:
                        pol = geoms.point_on_line(pin, v4, delta_grid)
                        cnv.draw_line(pol, pin)
                    # north-east edge of hex: UP
                    pin = geoms.line_intersection_point(
                        pg_tl, pg_tr, v3, v4, True
                    )  # top
                    if not pin:
                        pin = geoms.line_intersection_point(
                            pg_tr, pg_br, v3, v4, True
                        )  # right
                    if pin:
                        pol = geoms.point_on_line(pin, v4, delta_grid)
                        cnv.draw_line(pol, pin)
                    # north-east edge of hex: DOWN
                    pin = geoms.line_intersection_point(
                        pg_bl, pg_br, v4, v3, True
                    )  # btm
                    if not pin:
                        pin = geoms.line_intersection_point(
                            pg_tr, pg_br, v4, v3, True
                        )  # right
                    if pin:
                        pol = geoms.point_on_line(pin, v3, delta_grid)
                        cnv.draw_line(pol, pin)
                    # north-west edge of hex: UP
                    pin = geoms.line_intersection_point(
                        pg_tl, pg_tr, v0, v5, True
                    )  # top
                    if not pin:
                        pin = geoms.line_intersection_point(
                            pg_tr, pg_br, v0, v5, True
                        )  # right
                    if pin:
                        pol = geoms.point_on_line(pin, v5, delta_grid)
                        cnv.draw_line(pol, pin)
                    # north-west edge of hex: DOWN
                    pin = geoms.line_intersection_point(
                        pg_bl, pg_br, v5, v0, True
                    )  # btm
                    if not pin:
                        pin = geoms.line_intersection_point(
                            pg_tl, pg_bl, v5, v0, True
                        )  # left
                    if pin:
                        pol = geoms.point_on_line(pin, v5, delta_grid)
                        cnv.draw_line(pol, pin)
                    # south edge of hex
                    pin = geoms.line_intersection_point(pg_tl, pg_bl, v2, v1)
                    if pin:
                        pol = geoms.point_on_line(pin, v1, delta_grid)
                        cnv.draw_line(pol, pin)
                    pin = geoms.line_intersection_point(pg_tr, pg_br, v1, v2)
                    if pin:
                        pol = geoms.point_on_line(pin, v2, delta_grid)
                        cnv.draw_line(pol, pin)
                    # south-east edge of hex: UP
                    pin = geoms.line_intersection_point(
                        pg_tl, pg_tr, v2, v3, True
                    )  # top
                    if not pin:
                        pin = geoms.line_intersection_point(
                            pg_tr, pg_br, v2, v3, True
                        )  # right
                    if pin:
                        pol = geoms.point_on_line(pin, v3, delta_grid)
                        cnv.draw_line(pol, pin)
                    # south-east edge of hex: DOWN
                    pin = geoms.line_intersection_point(
                        pg_bl, pg_br, v3, v2, True
                    )  # btm
                    if not pin:
                        pin = geoms.line_intersection_point(
                            pg_tl, pg_bl, v3, v2, True
                        )  # left
                    if pin:
                        pol = geoms.point_on_line(pin, v2, delta_grid)
                        cnv.draw_line(pol, pin)
                    # south-west edge of hex: UP
                    pin = geoms.line_intersection_point(
                        pg_tl, pg_tr, v1, v0, True
                    )  # top
                    if not pin:
                        pin = geoms.line_intersection_point(
                            pg_tl, pg_bl, v1, v0, True
                        )  # left
                    if pin:
                        pol = geoms.point_on_line(pin, v0, delta_grid)
                        cnv.draw_line(pol, pin)
                    # south-west edge of hex: DOWN
                    pin = geoms.line_intersection_point(
                        pg_bl, pg_br, v0, v1, True
                    )  # btm
                    if not pin:
                        pin = geoms.line_intersection_point(
                            pg_tr, pg_br, v0, v1, True
                        )  # right
                    if pin:
                        pol = geoms.point_on_line(pin, v1, delta_grid)
                        cnv.draw_line(pol, pin)

            elif _lower(self.grid_marks_style) in ["cross", "c"]:
                feedback(
                    f'"{self.grid_marks_style}" is an invalid grid_marks_style for Hexagons!',
                    True,
                )
            else:
                feedback(
                    f'"{self.grid_marks_style}" is an invalid grid_marks_style!', True
                )
            # done
            gargs = {}
            gargs["stroke"] = self.grid_marks_stroke
            gargs["stroke_width"] = self.grid_marks_stroke_width
            gargs["stroke_transparency"] = self.grid_marks_transparency
            gargs["stroke_ends"] = self.grid_marks_ends
            gargs["dotted"] = self.grid_marks_dotted
            self.set_canvas_props(cnv=None, index=ID, **gargs)

        # ---- debug
        # self._debug(cnv, Point(x, y), 'start')
        # self._debug(cnv, Point(self.x_d, self.y_d), 'centre')
        self._debug(cnv, vertices=self.vertexes)
        # ---- set calculated top-left in user units
        self.calculated_left = (self.x_d - offset) / self.units
        self.calculated_top = (self.y_d - offset) / self.units
