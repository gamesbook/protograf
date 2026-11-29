# -*- coding: utf-8 -*-
"""
Create custom shapes for protograf
"""

# lib
import codecs
import copy
from functools import cached_property
import logging
import math
import inspect
import os
from pathlib import Path

# from pprint import pprint
import sys

# third party
from PIL import Image, ImageEnhance, ImageOps
import pymupdf
from pymupdf import Point as muPoint, Rect as muRect
import segno  # QRCode

# project
from protograf import globals
from protograf.shapes.utils import set_cached_dir, draw_line, draw_line_curve
from protograf.base import (
    BaseShape,
    get_cache,
)
from protograf.base_extended import (
    BasePolyShape,
)
from protograf.utils import connections, colrs, geoms, loadr, support, tools, fonts
from protograf.utils.tools import _lower  # , _vprint
from protograf.utils.messaging import feedback
from protograf.utils.structures import (
    BBox,
    CrossParts,
    DirectionGroup,
    Perbis,
    Point,
    Radius,
    SectorBand,
    ShapeGeometry,
    TriangleType,
    Vertex,
)  # named tuples

# locale
from .circle import CircleShape

# from .hexagon import HexShape
# from .polygon import PolygonShape
from .rectangle import RectangleShape

log = logging.getLogger(__name__)
DEBUG = False


class ImageShape(BaseShape):
    """
    Image (bitmap or SVG) on a given canvas.
    """

    def __init__(self, _object=None, canvas=None, **kwargs):
        super().__init__(_object=_object, canvas=canvas, **kwargs)
        # ---- overrides / extra args
        self.img = None  # loaded image
        self.sliced = kwargs.get("sliced", None)
        self.cache_directory = get_cache(**kwargs)
        self.image_location = None
        self.height_set = True if kwargs.get("height") else False
        self.width_set = True if kwargs.get("width") else False
        # ---- validation
        if (self.kwargs.get("cx") or self.kwargs.get("cy")) and (
            self.kwargs.get("align_horizontal") or self.kwargs.get("align_vertical")
        ):
            feedback(
                "Image cannot have both align and cx or cy properties set at the same time.",
                True,
            )

    def load_image_from_source(self, ID=None):
        """Load an image from source."""
        # ---- check for Card usage
        cache_directory = str(self.cache_directory)
        # ---- process locale data (dict via Locale namedtuple) using jinja2
        #      this may include the item's sequence number and current page
        _locale = self.kwargs.get("locale", None)
        _source = (
            self.source if not _locale else tools.eval_template(self.source, _locale)
        )
        if ID is not None and isinstance(self.source, list):
            _source = (
                self.source[ID]
                if not _locale
                else tools.eval_template(self.source[ID], _locale)
            )
            cache_directory = set_cached_dir(_source) or cache_directory
        elif ID is not None and isinstance(self.source, str):
            _source = (
                self.source
                if not _locale
                else tools.eval_template(self.source, _locale)
            )
            cache_directory = set_cached_dir(_source) or cache_directory
        else:
            pass
        # feedback(f"*** IMAGE draw {_source=} {self.source=} {_locale=}")

        # ---- load image
        # feedback(f'*** IMAGE {ID=} {_source=} {x=} {y=} {self.rotation=}')
        self.img, self.filename = self.load_image(
            image_location=_source, cache_directory=cache_directory
        )
        if not self.img:
            feedback(
                f'Unable to load image "{_source}" - please check this is a valid filename',
                False,
                True,
            )

    def image_size(self) -> tuple:
        """Calculate auto-size of image once loaded.

        Returns:
            tuple (float, float): width, height
        """
        width = self._u.width
        height = self._u.height
        if self.kwargs.get("auto_frame") and self.auto_frame and self.img:
            # ---- set image sizes
            if self.width_set and not self.height_set:
                height = self.img.height * width / self.img.width
                self.height = self.img.height * self.width / self.img.width
            elif self.height_set and not self.width_set:
                width = self.img.width * height / self.img.height
                self.width = self.img.width * self.height / self.img.height
            else:
                feedback(
                    "Both width and height are set - auto_frame not used.",
                    False,
                    True,
                )
        return width, height

    @property
    def geo(self) -> ShapeGeometry:
        """Geometry of Image in user units."""
        _type = type(self)
        x, y, x_c, y_c = self.calculate_xy()
        width, height = self.image_size()
        cntr = Point(x_c, y_c)
        cntr_u = self.as_point(cntr, self.units, None, None)
        # TODO - add rotation as per Rectangle
        nw = Point(x, y)
        ne = Point(x + width, y)
        se = Point(x + width, y + height)
        sw = Point(x, y + height)
        n = Point(x + width / 2.0, y)
        e = Point(x + width, y + height / 2.0)
        s = Point(x + width / 2.0, y + height)
        w = Point(x, y + height / 2.0)
        bbox = BBox(
            tl=Point(cntr_u.x - height / 2.0, cntr_u.y - width / 2.0),
            br=Point(cntr_u.x + height / 2.0, cntr_u.y + width / 2.0),
        )
        return ShapeGeometry(
            # centre
            centre=cntr_u,
            center=cntr_u,
            c=cntr_u,
            # vertices
            nw=nw,
            ne=ne,
            sw=sw,
            se=se,
            vertices=[ne, se, sw, nw],
            # perbii
            n=n,
            s=s,
            e=e,
            w=w,
            perbii=[n, e, s, w],
            bbox=bbox,
            # length
            width=width,
            height=height,
            wd=width,
            ht=height,
            perimeter=2.0 * width + 2.0 * height,
            # other
            area=width * height,
            # meta
            t=_type,
            type=_type,
            shapetype=_type,
            name=self.simple_name(self),
        )

    @property
    def geometry(self) -> ShapeGeometry:
        """Geometry of Image - alias for geo."""
        return self.geo

    def calculate_xy(self):
        """Calculate start point of Image."""
        x, y, x_c, y_c = 0.0, 0.0, 0.0, 0.0
        height = self._u.height
        width = self._u.width
        if self.cx is not None and self.cy is not None:
            if width and height:
                x = self._u.cx - width / 2.0 + self._o.delta_x
                y = self._u.cy - height / 2.0 + self._o.delta_y
                x_c = x + width / 2.0
                y_c = y + height / 2.0
            else:
                feedback(
                    "Must supply width and height for use with cx and cy.", stop=True
                )
        else:
            # ---- calculate x,y from alignment
            x = self._u.x + self._o.delta_x
            y = self._u.y + self._o.delta_y
            match _lower(self.align_horizontal):
                case "l" | "left":
                    x_c = x + width / 2.0
                case "c" | "centre" | "center":
                    x = x - width / 2.0
                    x_c = x + width / 2.0
                case "r" | "right":
                    x = x - width
                    x_c = x + width / 2.0
                case _:
                    x_c = x + width / 2.0
            match _lower(self.align_vertical):
                case "t" | "top":
                    y_c = y + height / 2.0
                case "m" | "mid" | "middle":
                    y = y - height / 2.0
                    y_c = y + height / 2.0
                case "b" | "bottom":
                    y = y - height
                    y_c = y + height / 2.0
                case _:
                    y_c = y + height / 2.0

        if self.use_abs_c:
            x = self._abs_cx - width / 2.0
            y = self._abs_cy - height / 2.0
            x_c = self._abs_cx
            y_c = self._abs_cy

        return x, y, x_c, y_c

    def alter_transparency(self, img: Image, color: str, tolerance: int = 30) -> Image:
        """Make a color of an image transparent

        Args:
            color (str): the name or code of the color to be made transparent
            tolerance (int): Allow slight color variations near the background
        """
        target_color = colrs.get_color(color)  # convert target color to a tuple
        img = img.convert("RGBA")
        datas = img.getdata()
        new_data = []
        for item in datas:
            # check if pixel is close to target color (R,G,B)
            if (
                abs(item[0] - target_color[0]) < tolerance
                and abs(item[1] - target_color[1]) < tolerance
                and abs(item[2] - target_color[2]) < tolerance
            ):
                # change pixel to transparent (Alpha = 0)
                new_data.append((255, 255, 255, 0))
            else:
                new_data.append(item)

        img.putdata(new_data)
        return img

    def alter_invert(self, img: Image) -> Image:
        """Invert the colors of an image."""
        if img.mode == "RGBA":
            # separate RGB color bands from Alpha (transparency) band
            r, g, b, a = img.split()
            # merge RGB back together to invert safely
            rgb_image = Image.merge("RGB", (r, g, b))
            inverted_rgb = ImageOps.invert(rgb_image)
            # re-attach the original alpha channel
            r2, g2, b2 = inverted_rgb.split()
            invert_image = Image.merge("RGBA", (r2, g2, b2, a))
        else:
            # handle standard RGB or Grayscale images natively
            invert_image = ImageOps.invert(img)
        return invert_image

    def alter_brightness(self, img: Image, brightness: float = 1.0) -> Image:
        """Alter the brightness of an image"""
        _factor = tools.as_float(brightness, "brightness")
        enhancer = ImageEnhance.Brightness(img)
        img = enhancer.enhance(_factor)
        # img.save('/tmp/demo/bright.png')
        return img

    def alter_sharpness(self, img: Image, sharpness: float = 1.0) -> Image:
        """Alter the sharpness of an image"""
        _factor = tools.as_float(sharpness, "sharpness")
        enhancer = ImageEnhance.Sharpness(img)
        img = enhancer.enhance(_factor)
        # img.save('/tmp/demo/sharp.png')
        return img

    def alter_color_balance(self, img: Image, balance: float = 1.0) -> Image:
        """Alter the color balance of an image

        Notes:
          * If balance < 1.0, image will contain less color
          * If balance == 0.0, image will be black and white
        """
        _factor = tools.as_float(balance, "balance")
        enhancer = ImageEnhance.Color(img)
        img = enhancer.enhance(_factor)
        # img.save('/tmp/demo/balance.png')
        return img

    def alter_sepia(self, img: Image) -> Image:
        """Apply a sepia filter to an image."""
        # standard sepia matrix formula coefficients
        sepia_matrix = (
            0.393,
            0.769,
            0.189,
            0,  # Red channel weights
            0.349,
            0.686,
            0.168,
            0,  # Green channel weights
            0.272,
            0.534,
            0.131,
            0,  # Blue channel weights
        )
        # Convert to standard RGB mode
        img = img.convert("RGB")
        img = img.convert("RGB", matrix=sepia_matrix)
        # img.save('/tmp/demo/speia.png')
        return img

    def resize_image(
        self, img: Image, resample, fit: str = None, resize: list = None
    ) -> Image:
        """Resize aspect of an image."""
        if fit:
            iwidth = img.size[0]
            iheight = img.size[1]
            # breakpoint()
            match _lower(fit):
                case "height" | "h":
                    # keep existing height; calc new width
                    nwidth = iheight * self.width / self.height
                    resize = (int(nwidth), iheight)
                case "width" | "w":
                    # keep existing width; calc new height
                    nheight = iwidth * self.height / self.width
                    resize = (iwidth, int(nheight))
                case _:
                    resize = None
                    feedback(
                        f'Image "{fit}" is an invalid "fit" setting; use "height" or "width".',
                        True,
                        True,
                    )
        elif resize:
            if not isinstance(resize, (list, tuple)):
                feedback(f'Image "resize" must be a list - not "{resize}"!', True, True)
            if len(resize) != 2:
                feedback(
                    f'Image "resize" must be a list with two elements - not "{resize}"!',
                    True,
                    True,
                )
            for item in resize:
                if not isinstance(item, (float, int)):
                    feedback(
                        'Image "resize" must be a list of integers;'
                        f' it cannot contain "{item}"!',
                        True,
                        True,
                    )
                if item <= 0:
                    feedback(
                        'Image "resize" must be a list of positive integers;'
                        f' it cannot contain "{item}"!',
                        True,
                        True,
                    )
        if resize:  # supplied or calculated
            # resize to exact dimensions (width, height)
            resized_image = img.resize(
                (int(resize[0]), int(resize[1])), resample=resample
            )
            return resized_image

        return img

    def draw(self, cnv=None, off_x=0, off_y=0, ID=None, **kwargs):
        """Show an image on a given canvas."""
        kwargs = self.kwargs | kwargs
        cnv = cnv if cnv else globals.canvas  # a new Page/Shape may now exist
        super().draw(cnv, off_x, off_y, ID, **kwargs)  # unit-based props
        # ---- convert to using units
        height = self._u.height
        width = self._u.width
        x, y, x_c, y_c = self.calculate_xy()
        if self.use_abs_c:
            x_c = self._abs_cx
            y_c = self._abs_cy
        if self.use_abs:
            x = self._abs_x
            y = self._abs_y
        rotation = kwargs.get("rotation", self.rotation)
        # ---- load image from source
        self.load_image_from_source(ID)
        width, height = self.image_size()
        img_filename = self.filename
        image = self.img
        cache_name = ""  # created based on resize or alterations
        # ---- image resize (and resample)
        resample = Image.Resampling.LANCZOS
        if kwargs.get("resample"):
            res = _lower(kwargs.get("resample"))
            resample = Image.Resampling.BICUBIC
            match res:
                case "lanczos" | "l":
                    resample = Image.Resampling.LANCZOS
                case "nearest" | "n":
                    resample = Image.Resampling.NEAREST
                case "box" | "x":
                    resample = Image.Resampling.BOX
                case "bilinear" | "b":
                    resample = Image.Resampling.BILINEAR
                case "hamming" | "h":
                    resample = Image.Resampling.HAMMING
                case "bicubic" | "c":
                    resample = Image.Resampling.BICUBIC
                case _:
                    feedback(
                        f'Image "{res}" is an invalid "resample" setting',
                        True,
                        True,
                    )

        if kwargs.get("fit") and kwargs.get("resize"):
            feedback(
                'Use either "fit" or "resize" but not both for an Image.', True, True
            )
        if kwargs.get("fit"):
            image = self.resize_image(image, resample=resample, fit=kwargs.get("fit"))
            cache_name += "fit"
        if kwargs.get("resize"):
            image = self.resize_image(
                image, resample=resample, resize=kwargs.get("resize")
            )
            cache_name += "resize"

        # ---- image alterations
        if kwargs.get("transparent"):
            image = self.alter_transparency(image, kwargs.get("transparent"))
            cache_name += "T"
        if kwargs.get("sepia"):
            if tools.as_bool(kwargs.get("sepia"), False):
                image = self.alter_sepia(image)
                cache_name += "S"
        if kwargs.get("invert"):
            if tools.as_bool(kwargs.get("invert"), False):
                image = self.alter_invert(image)
                cache_name += "I"
        if kwargs.get("balance", None) is not None:
            image = self.alter_color_balance(image, kwargs.get("balance"))
            cache_name += f'L{kwargs.get("balance")}'
        if kwargs.get("brightness"):
            image = self.alter_brightness(image, kwargs.get("brightness"))
            cache_name += f'R{kwargs.get("brightness")}'
        if kwargs.get("sharpness"):
            image = self.alter_sharpness(image, kwargs.get("sharpness"))
            cache_name += f'P{kwargs.get("sharpness")}'
        if cache_name != "":
            # Uses the CACHE_DIRECTORY to store altered (temporary) image
            cache_directory = get_cache()
            f_p = Path(self.filename)
            img2_filename = f_p.stem + f"_{cache_name}" + f_p.suffix
            img_filename = os.path.join(cache_directory, img2_filename)
            image.save(img_filename)

        # ---- show image
        self.insert_image(  # via base.BaseShape
            globals.doc_page,
            image=image,
            filename=img_filename,
            origin=(x, y),
            sliced=self.sliced,
            width_height=(width, height),
            rotation=rotation,
        )
        # ---- centre
        # x_u, y_u = self._p2v(x_c), self._p2v(y_c)
        # print(f"*** IMAGE {ID=} {self.title=} {x_u=} {y_u=} {rotation=}")
        if rotation:
            kwargs["rotation_point"] = Point(x_c, y_c)
        # ---- cross
        self.draw_cross(cnv, x_c, y_c, **kwargs)
        # ---- dot
        self.draw_dot(cnv, x_c, y_c)
        # ---- text
        self.draw_heading(cnv, ID, x_c, y_c - height / 2.0, **kwargs)
        self.draw_label(cnv, ID, x_c, y_c, **kwargs)
        self.draw_title(cnv, ID, x_c, y_c + height / 2.0, **kwargs)


class ArcShape(BaseShape):
    """
    Arc on a given canvas.
    """

    def __init__(self, _object=None, canvas=None, **kwargs):
        super().__init__(_object=_object, canvas=canvas, **kwargs)
        # ---- perform overrides
        self.radius = self.radius or self.diameter / 2.0
        if self.cx is None and self.x is None:
            feedback("Either provide x or cx for Arc", True)
        if self.cy is None and self.y is None:
            feedback("Either provide y or cy for Arc", True)
        if self.cx is not None and self.cy is not None:
            self.x = self.cx - self.radius
            self.y = self.cy - self.radius
        # feedback(f'***Arc {self.cx=} {self.cy=} {self.x=} {self.y=}')
        # ---- calculate centre
        radius = self._u.radius
        if self.row is not None and self.col is not None:
            self.x_c = self.col * 2.0 * radius + radius
            self.y_c = self.row * 2.0 * radius + radius
            # log.debug(f"{self.col=}, {self.row=}, {self.x_c=}, {self.y_c=}")
        elif self.cx is not None and self.cy is not None:
            self.x_c = self._u.cx
            self.y_c = self._u.cy
        else:
            self.x_c = self._u.x + radius
            self.y_c = self._u.y + radius
        # feedback(f'***Arc {self.x_c=} {self.y_c=} {self.radius=}')

    @property
    def geo(self) -> ShapeGeometry:
        """Geometry of Arc in user units."""
        _type = type(self)
        cntr = Point(self.x_c, self.y_c)
        cntr_u = self.as_point(cntr, self.units, None, None)
        return ShapeGeometry(
            # centre
            centre=cntr_u,
            center=cntr_u,
            c=cntr_u,
            # vertices
            # perbii
            # length
            # other
            # meta
            t=_type,
            type=_type,
            shapetype=_type,
            name=self.simple_name(self),
        )

    @property
    def geometry(self) -> ShapeGeometry:
        """Geometry of Arc - alias for geo."""
        return self.geo

    def draw_nested(self, cnv, ID, centre: Point, **kwargs):
        """Draw concentric Arcs from the outer Arc inwards."""
        if self.nested:
            intervals = []
            if isinstance(self.nested, int):
                if self.nested <= 0:
                    feedback("The nested value must be greater than zero!", True)
                interval_size = 1.0 / (self.nested + 1.0)
                for item in range(1, self.nested + 1):
                    intervals.append(interval_size * item)
            elif isinstance(self.nested, list):
                intervals = [
                    tools.as_float(item, "a nested fraction") for item in self.nested
                ]
                for inter in intervals:
                    if inter < 0 or inter >= 1:
                        feedback("The nested list values must be fractions!", True)
            else:
                feedback(
                    "The nested value must either be a whole number "
                    "or a list of fractions.",
                    True,
                )
            if intervals:
                intervals.sort(reverse=True)
                # print(f'*** nested {intervals=}')
                for inter in intervals:
                    # ---- circumference/perimeter point in units
                    pt_p = geoms.point_on_circle(
                        centre, self._u.radius * inter, self.angle_start
                    )
                    # ---- draw sector
                    # feedback(
                    #     f'***Arc: {centre=} {self.angle_start=} {self.angle_width=}')
                    cnv.draw_sector(  # anti-clockwise from pt_p; 90° default
                        (centre.x, centre.y),
                        (pt_p.x, pt_p.y),
                        self.angle_width,
                        fullSector=False,
                    )
                    kwargs["closed"] = False
                    kwargs["fill"] = None
                    self.set_canvas_props(cnv=cnv, index=ID, **kwargs)

    def draw(self, cnv=None, off_x=0, off_y=0, ID=None, **kwargs):
        """Draw arc on a given canvas."""
        kwargs = self.kwargs | kwargs
        cnv = cnv if cnv else globals.canvas  # a new Page/Shape may now exist
        super().draw(cnv, off_x, off_y, ID, **kwargs)  # unit-based props
        if self.use_abs_c:
            self.x_c = self._abs_cx
            self.y_c = self._abs_cy
        # ---- centre point in units
        pt_c = Point(self.x_c + self._o.delta_x, self.y_c + self._o.delta_y)
        # ---- circumference/perimeter point in units
        pt_p = geoms.point_on_circle(pt_c, self._u.radius, self.angle_start)
        # ---- draw sector
        cnv.draw_sector(  # anti-clockwise from pt_p; 90° default
            (pt_c.x, pt_c.y), (pt_p.x, pt_p.y), self.angle_width, fullSector=False
        )
        kwargs["closed"] = False
        kwargs["fill"] = None
        self.set_canvas_props(cnv=cnv, index=ID, **kwargs)
        # ---- draw nested
        if self.nested:
            self.draw_nested(cnv, ID, pt_c, **kwargs)


class ArrowShape(BaseShape):
    """
    Arrow on a given canvas.
    """

    def __init__(self, _object=None, canvas=None, **kwargs):
        super().__init__(_object=_object, canvas=canvas, **kwargs)
        # ---- unit calcs
        self.points_offset_u = (
            self.unit(self.points_offset) if self.points_offset else 0
        )
        self.head_height_u = (
            self.unit(self.head_height) if self.head_height else self._u.height
        )
        self.head_width_u = (
            self.unit(self.head_width) if self.head_width else self._u.width * 2.0
        )
        # print(f"***1 {self._u.width=} {self.tail_width=}")
        self.tail_width_u = (
            self.unit(self.tail_width) if self.tail_width else self._u.width
        )
        self.tail_notch_u = self.unit(self.tail_notch) if self.tail_notch else 0

    @property
    def geo(self) -> ShapeGeometry:
        """Geometry of Arrow in user units."""
        _type = type(self)
        cntr = self._shape_centre
        cntr_u = self.as_point(cntr, self.units, cntr, self.rotation)
        vtcs = self._shape_vertexes
        n = self.as_point(vtcs[3], self.units, cntr, self.rotation)
        s1 = self.as_point(vtcs[0], self.units, cntr, self.rotation)
        s2 = self.as_point(vtcs[6], self.units, cntr, self.rotation)
        if self.tail_notch:
            _s = geoms.fraction_along_line(s1, s2, 0.5)
            s = Point(_s.x, _s.y - self.tail_notch)
        else:
            s = geoms.fraction_along_line(s1, s2, 0.5)
        e = self.as_point(vtcs[4], self.units, cntr, self.rotation)
        w = self.as_point(vtcs[2], self.units, cntr, self.rotation)
        return ShapeGeometry(
            # centre
            centre=cntr_u,
            center=cntr_u,
            c=cntr_u,
            # vertices
            n=n,  # tip
            s=s,  # mid-base
            e=e,  # left wing-tip
            w=w,  # right wing-tip
            # perbii
            # length
            # other
            # meta
            t=_type,
            type=_type,
            shapetype=_type,
            name=self.simple_name(self),
        )

    @property
    def geometry(self) -> ShapeGeometry:
        """Geometry of Arrow - alias for geo."""
        return self.geo

    @property  # do NOT cache because centre needs to be changed!
    def _shape_centre(self) -> Point:
        """Centre of Arrow in points."""
        if self.use_abs:
            x = self._abs_x
            y = self._abs_y
        elif self.use_abs_c:
            x = self._abs_cx
            y = self._abs_cy
        else:
            x = self._u.x + self._o.delta_x
            y = self._u.y + self._o.delta_y
        cx = x
        cy = y - self._u.height
        return Point(cx, cy)

    @property  # must be able to change e.g. for layout
    def _shape_vertexes(self) -> list:
        """Calculate vertices of Arrow.
                 3
                /\
               /  \
              /    \
           2 .-    -.4
              1|  |5
               |  |
              0 __6
        """
        centre = self._shape_centre
        x_c, y_c = centre.x, centre.y
        y = y_c + self._u.height
        x_s, y_s = x_c - self.tail_width_u / 2.0, y
        tail_height = self._u.height
        total_height = self._u.height + self.head_height_u
        if tail_height <= 0:
            feedback("The Arrow head height must be less than overall height", True)
        # print(f"***2 {self._u.width=} {self.tail_width_u=}  {self.head_width_u=}  ")
        vertices = []
        vertices.append(Point(x_s, y_s))  # lower-left corner
        vertices.append(Point(x_c - self._u.width / 2.0, y_s - tail_height))
        vertices.append(
            Point(
                x_c - self.head_width_u / 2.0, y_s - tail_height - self.points_offset_u
            )
        )
        vertices.append(Point(x_c, y_s - total_height))  # tip
        vertices.append(
            Point(
                x_c + self.head_width_u / 2.0, y_s - tail_height - self.points_offset_u
            )
        )
        vertices.append(Point(x_c + self._u.width / 2.0, y_s - tail_height))
        vertices.append(Point(x_c + self.tail_width_u / 2.0, y_s))  # bottom corner
        if self.tail_notch_u > 0:
            vertices.append(Point(x_c, y_s - self.tail_notch_u))  # centre notch
        # print(f'*** ARR {vertices=}')
        return vertices

    def draw(self, cnv=None, off_x=0, off_y=0, ID=None, **kwargs):
        """Draw an Arrow on a given canvas."""
        kwargs = self.kwargs | kwargs
        cnv = cnv if cnv else globals.canvas  # a new Page/Shape may now exist
        super().draw(cnv, off_x, off_y, ID, **kwargs)  # unit-based props
        if self.use_abs:
            cx, cy = self._abs_x, self._abs_y
        elif self.use_abs_c:
            cx, cy = self._abs_cx, self._abs_cy
        else:
            cx, cy = self._shape_centre.x, self._shape_centre.y
        # ---- set canvas
        self.set_canvas_props(index=ID)
        # ---- handle rotation
        rotation = kwargs.get("rotation", self.rotation)
        if rotation:
            self.centroid = muPoint(cx, cy)
            kwargs["rotation"] = rotation
            kwargs["rotation_point"] = self.centroid
        # ---- draw arrow
        self.vertexes = self._shape_vertexes
        # feedback(f'***Arrow {x=} {y=} {self.vertexes=}')
        cnv.draw_polyline(self.vertexes)
        kwargs["closed"] = True
        self.set_canvas_props(cnv=cnv, index=ID, **kwargs)
        # ---- dot
        self.draw_dot(cnv, cx, cy)
        # ---- cross
        self.draw_cross(cnv, cx, cy, rotation=kwargs.get("rotation"))
        # ---- text
        self.draw_label(cnv, ID, cx, cy, **kwargs)
        self.draw_heading(cnv, ID, cx, cy - self.head_height_u, **kwargs)
        self.draw_title(cnv, ID, cx, cy + self._u.height, **kwargs)


class BandShape(BaseShape):
    """
    Band on a given canvas.

    Note:
        * Band is formally referred to as a "annular sector".
        * User supplies a "width" angle i.e. degrees anti-clockwise from East;
          which determines the "width" of the band at the outer circumference;
          default is 90°
        * User also supplies a start angle; where 0 corresponds to East,
          which determines the second point on the circumference;
          default is 0°
        * User supplies a height; which is the distance between the inner and
          outer circumference lines; default is 1
        * User supplies a radius; which is the distance from the centre to the
          inner circumference line
    """

    def __init__(self, _object=None, canvas=None, **kwargs):
        self._clean_kwargs = self.clean_kwargs(**kwargs)  # used for RaceTrack
        super().__init__(_object=_object, canvas=canvas, **kwargs)
        # ---- class vars
        self.inverted = tools.as_bool(self.kwargs.get("inverted", False), "inverted")
        self._lanes = {}  # store SectorBand for lanes; 0 is "inner"
        # ---- perform overrides
        if self.radius < 0:
            self.radius = abs(self.radius)
        self.radius = self.radius or self.diameter / 2.0
        # validate
        if self.height > self.radius:
            feedback(
                f"A Band's height ({self.height}) cannot exceed its radius ({self.radius}) ",
                True,
                True,
            )
        if kwargs.get("rotation"):
            feedback(
                "A Band does not support rotation - use the angle_start property",
                True,
                True,
            )
        if kwargs.get("width"):
            feedback(
                "A Band does not have a width property - use the height property",
                True,
                True,
            )
        # calculate centre
        if self.cx is None and self.x is None:
            feedback("Either provide x or cx for a Band", True)
        if self.cy is None and self.y is None:
            feedback("Either provide y or cy for a Band", True)
        if self.cx is not None and self.cy is not None:
            self.x = self.cx - self.radius
            self.y = self.cy - self.radius
        # feedback(f'*** Band {self.cx=} {self.cy=} {self.x=} {self.y=}')
        # ---- calculate centre
        radius = self.unit(self.radius)  # changed aboveCross
        if self.row is not None and self.col is not None:
            self.x_c = self.col * 2.0 * radius + radius
            self.y_c = self.row * 2.0 * radius + radius
            # log.debug(f"{self.col=}, {self.row=}, {self.x_c=}, {self.y_c=}")
        elif self.cx is not None and self.cy is not None:
            self.x_c = self._u.cx
            self.y_c = self._u.cy
        else:
            self.x_c = self._u.x + radius
            self.y_c = self._u.y + radius
        # feedback(f'*** Band {self.x_c=} {self.y_c=} {self.radius=}')

    @cached_property
    def geo(self) -> ShapeGeometry:
        """Geometry of Band in user units."""
        _type = type(self)
        cntr = self._shape_centre
        cntr_u = self.as_point(cntr, self.units, cntr)
        _vertices = self._shape_vertices
        _area = (
            self.angle_width
            / 360.0
            * math.pi
            * (self.radius**2 - (self.radius - self.height) ** 2)
        )
        return ShapeGeometry(
            # centre
            centre=cntr_u,
            center=cntr_u,
            c=cntr_u,
            # vertices
            ne=self.as_point(_vertices[0], self.units, cntr, self.rotation),
            nw=self.as_point(_vertices[1], self.units, cntr, self.rotation),
            se=self.as_point(_vertices[2], self.units, cntr, self.rotation),
            sw=self.as_point(_vertices[3], self.units, cntr, self.rotation),
            # perbii
            # dimensions
            radius=self.radius,
            height=self.height,
            # other
            area=_area,
            sides=4,  # sort-of...
            # meta
            t=_type,
            type=_type,
            shapetype=_type,
            name=self.simple_name(self),
        )

    @cached_property
    def geometry(self) -> ShapeGeometry:
        """Geometry of Band - alias for geo."""
        return self.geo

    @cached_property
    def _shape_vertices(self) -> tuple:
        """End points of lines used to draw Band."""
        pt_c = Point(self.x_c + self._o.delta_x, self.y_c + self._o.delta_y)
        out_start, bez_out_2, bez_out_3, out_end = geoms.bezier_arc_points(
            self.angle_start,
            self.angle_width,
            self._u.radius,
            pt_c,
            pt_c.y,
        )
        inn_start, bez_inn_2, bez_inn_3, inn_end = geoms.bezier_arc_points(
            self.angle_start,
            self.angle_width,
            self._u.radius - self._u.height,
            pt_c,
            pt_c.y,
        )
        return out_start, out_end, inn_start, inn_end

    @property  # do NOT cache because centre needs to be changed!
    def _shape_centre(self) -> Point:
        """Centre of Band in points."""
        if self.use_abs_c:
            self.x_c = self._abs_cx
            self.y_c = self._abs_cy
        pt_c = Point(self.x_c + self._o.delta_x, self.y_c + self._o.delta_y)
        # ---- mid point in units
        pt_mid = geoms.point_on_circle(
            pt_c,
            self.unit(self.radius) - self.unit(self.height / 2.0),
            self.angle_start + self.angle_width / 2.0,
        )
        return pt_mid

    def draw_lanes(self, cnv, ID, lanes: list | int, rotation: float = 0.0):
        """Draw curved line(s) parallel to inner and outer curves of the Band.

        Args:
            ID: unique ID
            lanes: spacing of lanes as fractions
            rotation: degrees anti-clockwise from horizontal "east"

        Note:
            * Inner curve is at the Band radius;  outer curve is at the Band
              radius+height
            * Draw curved lines starting closest to the inner curve
            * Lane geometry is stored as a SectorBand in `_lanes` dict, keyed on
              the lane number (starting from lane 0, closest to inner curve)
        """
        spacing = tools.get_property_spacing(self.lanes, "Lanes")
        pt_c = Point(self.x_c + self._o.delta_x, self.y_c + self._o.delta_y)
        radius_inner = self._u.radius - self._u.height
        radius_inner_last = radius_inner
        for key, fraction in enumerate(spacing):
            lline_start, bez_lline_2, bez_lline_3, lline_end = geoms.bezier_arc_points(
                self.angle_start,
                self.angle_width,
                radius_inner + self._u.height * fraction,
                pt_c,
                pt_c.y,
            )
            # ---- store lane geometry
            self._lanes[key] = SectorBand(
                angle_start=self.angle_start,
                angle_width=self.angle_width,
                radius_inner=radius_inner_last,
                radius_outer=radius_inner + self._u.height * fraction,
                centre=pt_c,
            )
            radius_inner_last = radius_inner + self._u.height * fraction
            # ---- store final lane geometry
            if key + 1 == len(spacing):
                self._lanes[key + 1] = SectorBand(
                    angle_start=self.angle_start,
                    angle_width=self.angle_width,
                    radius_inner=radius_inner_last,
                    radius_outer=self._u.radius,
                    centre=pt_c,
                )
            # ---- draw band line
            cnv.draw_bezier(lline_start, bez_lline_2, bez_lline_3, lline_end)

        # print(f"***   BandLanes {spacing=} /n {self._lanes=}")
        # ---- set canvas
        self.set_canvas_props(
            index=ID,
            stroke=self.lanes_stroke,
            fill=None,
            stroke_width=self.lanes_stroke_width,
            stroke_ends=self.lanes_ends,
            stroke_transparency=self.lanes_transparency,
            dashed=self.lanes_dashed,
            dotted=self.lanes_dotted,
        )

    def draw_sections(self, cnv, ID, sects: list | int, rotation: float = 0.0):
        """Draw radial lines at intervals along all lanes of the Band.

        Args:
            ID: unique ID
            sects: spacing of sections per lane - "list of lists"
            rotation: degrees anti-clockwise from horizontal "east"

        Note:
            * Draw radial lines starting closest to the angle_start,
              from the "inner" curved side of the Band to the "outer"
        """
        sect_spacing = tools.get_property_spacing(sects, "Sections")
        # sects as lists: [[f1, f2, ... fn], [f1, f2, ... fn]]  # f = fraction
        for _lane in self._lanes.keys():
            if isinstance(sect_spacing[0], (list, tuple)):
                lane_sect_spacing = sect_spacing[_lane]  # lane-specific sections
            else:
                lane_sect_spacing = sect_spacing
            lane_band = self._lanes[_lane]
            # print(f"*** BandSeg {lane_band=}")
            for _sect in lane_sect_spacing:
                # print(f"***   BandSeg {_sect=}")
                angle = lane_band.angle_start + _sect * lane_band.angle_width
                point_outer = geoms.point_on_circle(
                    lane_band.centre, lane_band.radius_outer, angle
                )
                point_inner = geoms.point_on_circle(
                    lane_band.centre, lane_band.radius_inner, angle
                )
                # ---- draw segment line
                draw_line(cnv, point_inner, point_outer, shape=self)
        # ---- style segment lines
        self.set_canvas_props(
            index=ID,
            stroke=self.sections_stroke,
            stroke_width=self.sections_stroke_width,
            stroke_ends=self.sections_ends,
            stroke_transparency=self.sections_transparency,
            dashed=self.sections_dashed,
            dotted=self.sections_dotted,
        )

    def draw(self, cnv=None, off_x=0, off_y=0, ID=None, **kwargs):
        """Draw a Band on a given canvas."""
        cnv = cnv if cnv else globals.canvas  # a new Page/Shape may now exist
        super().draw(cnv, off_x, off_y, ID, **kwargs)  # unit-based props
        if self.use_abs_c:
            self.x_c = self._abs_cx
            self.y_c = self._abs_cy
        # feedback(f"*** Band: {self.angle_start=} {self.angle_width=}")
        # feedback(f"*** Band: {self._u.radius=} {self._u.height=}")
        # ---- * bezier control points
        pt_c = Point(self.x_c + self._o.delta_x, self.y_c + self._o.delta_y)
        out_start, bez_out_2, bez_out_3, out_end = geoms.bezier_arc_points(
            self.angle_start,
            self.angle_width,
            self._u.radius,
            pt_c,
            pt_c.y,
        )
        inn_start, bez_inn_2, bez_inn_3, inn_end = geoms.bezier_arc_points(
            self.angle_start,
            self.angle_width,
            self._u.radius - self._u.height,
            pt_c,
            pt_c.y,
        )
        # self.vertices = [out_start, out_end, inn_start, inn_end]
        self.vertices = [out_start, inn_start, inn_end, out_end]
        # ---- * mid-pt of Band
        pt_mid = geoms.point_on_circle(
            point_centre=pt_c,
            radius=self._u.radius - self._u.height / 2.0,
            angle=self.angle_start + self.angle_width / 2.0,
        )
        # ---- * debug
        # self._debug(cnv, vertices=[out_start, bez_out_2, bez_out_3, out_end])  # outer
        # ---- * lines - no ends
        if self.no_ends:
            # draw band using matching fill and stroke; with veerry thin border
            bwargs = copy.copy(kwargs)
            bwargs["stroke"] = self.fill
            bwargs["stroke_width"] = self.points_to_value(0.01)
            cnv.draw_bezier(out_start, bez_out_2, bez_out_3, out_end)
            draw_line(cnv, out_end, inn_end, shape=self)
            cnv.draw_bezier(inn_end, bez_inn_3, bez_inn_2, inn_start)  # reverse draw
            draw_line(cnv, inn_start, out_start, shape=self)
            kwargs["closed"] = True
            self.set_canvas_props(cnv=cnv, index=ID, **bwargs)
            # draw only curves (bezier lines) with user colors
            fwargs = copy.copy(kwargs)
            fwargs["closed"] = False
            fwargs["fill"] = None  # otherwise bezier fill 'joins' ends
            cnv.draw_bezier(
                out_start, bez_out_2, bez_out_3, out_end
            )  # , closePath=False)
            cnv.draw_bezier(
                inn_end, bez_inn_3, bez_inn_2, inn_start
            )  # , closePath=False)
            self.set_canvas_props(cnv=cnv, index=ID, **fwargs)
        # ---- * lines - normal
        else:
            cnv.draw_bezier(out_start, bez_out_2, bez_out_3, out_end)
            draw_line(cnv, out_end, inn_end, shape=self)
            cnv.draw_bezier(inn_end, bez_inn_3, bez_inn_2, inn_start)  # reverse draw
            draw_line(cnv, inn_start, out_start, shape=self)
            kwargs["closed"] = True
            self.set_canvas_props(cnv=cnv, index=ID, **kwargs)
        # ---- rotation
        band_rotation = self.angle_start + self.angle_width / 2.0
        if band_rotation < 180:
            kwargs["rotation"] = 180.0 - band_rotation
        else:
            kwargs["rotation"] = 270.0 - band_rotation
        # feedback(f"*** Band: {band_rotation=} {kwargs['rotation']=}")
        # ---- lanes
        if self.lanes is not None:
            self.draw_lanes(cnv, ID, lanes=self.lanes, rotation=kwargs["rotation"])
        if self.sections is not None:
            if self.lanes is not None:
                self.draw_sections(
                    cnv, ID, sects=self.sections, rotation=kwargs["rotation"]
                )
            else:
                feedback('Cannot set "sections" if "lanes" has not been set.', True)
        # ---- centred shapes (with offsets)
        if self.centre_shapes:
            self.draw_centred_shapes(
                self.centre_shapes, pt_mid.x, pt_mid.y, rotation=kwargs["rotation"]
            )
        # ---- draw vertex shapes
        if self.vertex_shapes:
            self.draw_vertex_shapes(
                self.vertex_shapes,
                self.vertices,
                pt_mid,
                self.vertex_shapes_rotated,
            )
        # ---- cross
        ckwargs = copy.copy(kwargs)
        ckwargs["rotation"] = band_rotation
        self.draw_cross(cnv, pt_mid.x, pt_mid.y, **ckwargs)
        # ---- dot
        self.draw_dot(cnv, pt_mid.x, pt_mid.y)
        # ---- draw text
        # NOTE draw text vertically on radius "up" line then rotate around circle centre
        txt_angle_start = 90.0 - self.angle_width / 2.0  # band drawn either side of 90
        txt_inn_start, txt_bez_inn_2, txt_bez_inn_3, txt_inn_end = (
            geoms.bezier_arc_points(
                txt_angle_start,
                self.angle_width,
                self._u.radius - self._u.height,
                pt_c,
                pt_c.y,
            )
        )
        txt_out_mid_pt = geoms.point_on_circle(
            pt_c,
            self._u.radius,
            txt_angle_start + self.angle_width / 2.0,
        )
        txt_pt_mid = geoms.point_on_circle(
            pt_c,
            self._u.radius - self._u.height / 2.0,
            txt_angle_start + self.angle_width / 2.0,
        )
        inn_mid_chord = geoms.fraction_along_line(txt_inn_start, txt_inn_end, 0.5)
        rotation = self.angle_start + self.angle_width / 2.0 - 90.0
        kwargs["rotation_point"] = pt_c
        kwargs["rotation"] = rotation
        # print(f"*** BAND {self.label=} {pt_c=} {self._u.height=} {rotation=}")
        self.draw_heading(cnv, ID, txt_out_mid_pt.x, txt_out_mid_pt.y, **kwargs)
        self.draw_label(cnv, ID, txt_pt_mid.x, txt_pt_mid.y, **kwargs)
        self.draw_title(cnv, ID, inn_mid_chord.x, inn_mid_chord.y, **kwargs)


class BezierShape(BaseShape):
    """
    Bezier curve on a given canvas.

    A Bezier curve is specified by four control points:
        (x1,y1), (x2,y2), (x3,y3), (x4,y4).
    The curve starts at (x1,y1) and ends at (x4,y4) with a line segment
    from (x1,y1) to (x2,y2) and a line segment from (x3,y3) to (x4,y4)
    """

    def __init__(self, _object=None, canvas=None, **kwargs):
        super().__init__(_object=_object, canvas=canvas, **kwargs)

    @property
    def geo(self) -> ShapeGeometry:
        """Geometry of Bezier in user units."""
        _type = type(self)
        return ShapeGeometry(
            # centre
            # vertices
            # perbii
            # length
            # other
            # meta
            t=_type,
            type=_type,
            shapetype=_type,
            name=self.simple_name(self),
        )

    @property
    def geometry(self) -> ShapeGeometry:
        """Geometry of Bezier - alias for geo."""
        return self.geo

    def draw(self, cnv=None, off_x=0, off_y=0, ID=None, **kwargs):
        """Draw a Bezier curve on a given canvas."""
        kwargs = self.kwargs | kwargs
        cnv = cnv if cnv else globals.canvas  # a new Page/Shape may now exist
        super().draw(cnv, off_x, off_y, ID, **kwargs)  # unit-based props
        # ---- convert to using units
        x_1 = self._u.x + self._o.delta_x
        y_1 = self._u.y + self._o.delta_y
        if not self.x_1:
            self.x_1 = self.x + self.default_length
        if not self.y_1:
            self.y_1 = self.y + self.default_length
        x_2 = self.unit(self.x_1) + self._o.delta_x
        y_2 = self.unit(self.y_1) + self._o.delta_y
        x_3 = self.unit(self.x_2) + self._o.delta_x
        y_3 = self.unit(self.y_2) + self._o.delta_y
        x_4 = self.unit(self.x_3) + self._o.delta_x
        y_4 = self.unit(self.y_3) + self._o.delta_y
        # ---- draw bezier
        cnv.draw_bezier((x_1, y_1), (x_2, y_2), (x_3, y_3), (x_4, y_4))
        kwargs["closed"] = False
        kwargs["fill"] = None
        self.set_canvas_props(cnv=cnv, index=ID, **kwargs)


class ChordShape(BaseShape):
    """
    Chord line on a Circle on a given canvas.
    """

    def __init__(self, _object=None, canvas=None, **kwargs):
        super().__init__(_object=_object, canvas=canvas, **kwargs)
        self._centre = None

    @cached_property
    def geo(self) -> ShapeGeometry:
        """Geometry of Chord in user units."""
        _type = type(self)
        cntr_u = None
        if self._centre:
            cntr_u = self.as_point(self._centre, self.units, None, None)
        return ShapeGeometry(
            # centre
            centre=cntr_u,
            center=cntr_u,
            c=cntr_u,
            # vertices
            # perbii
            # length
            # other
            # meta
            t=_type,
            type=_type,
            shapetype=_type,
            name=self.simple_name(self),
        )

    @cached_property
    def geometry(self) -> ShapeGeometry:
        """Geometry of Chord - alias for geo."""
        return self.geo

    def draw_arrow(self, cnv, point_a, point_b, **kwargs):
        """Draw a styled Arrow for Chord."""
        if (
            self.arrow
            or self.arrow_style
            or self.arrow_position
            or self.arrow_height
            or self.arrow_width
            or self.arrow_double
        ):
            self.draw_arrowhead(cnv, point_a, point_b, **kwargs)
            if self.arrow_double:
                self.draw_arrowhead(cnv, point_a, point_b, **kwargs)

    def draw(self, cnv=None, off_x=0, off_y=0, ID=None, **kwargs):
        """Draw a Chord on a given canvas."""
        kwargs = self.kwargs | kwargs
        cnv = cnv if cnv else globals.canvas  # a new Page/Shape may now exist
        super().draw(cnv, off_x, off_y, ID, **kwargs)  # unit-based props
        if not isinstance(self.shape, CircleShape):
            feedback("Shape used by a chord must be a circle!", True)
        circle = self.shape
        pt0 = geoms.point_on_circle(circle._shape_centre, circle._u.radius, self.angle)
        pt1 = geoms.point_on_circle(
            circle._shape_centre, circle._u.radius, self.angle_1
        )
        # feedback(f"*** {circle._u.radius=} {pt0=} {pt1=}")
        x = pt0.x  # + self._o.delta_x
        y = pt0.y  # + self._o.delta_y
        x_1 = pt1.x  # + self._o.delta_x
        y_1 = pt1.y  # + self._o.delta_y
        self._centre = geoms.fraction_along_line(pt0, pt1, 0.5)
        # ---- draw chord
        # feedback(f"*** Chord {x=} {y=}, {x_1=} {y_1=}")
        mid_point = geoms.fraction_along_line(Point(x, y), Point(x_1, y_1), 0.5)
        cnv.draw_line(Point(x, y), Point(x_1, y_1))
        kwargs["rotation"] = self.rotation
        kwargs["rotation_point"] = mid_point
        self.set_canvas_props(cnv=cnv, index=ID, **kwargs)  # shape.finish()
        # ---- calculate line rotation
        _, rotation = geoms.angles_from_points(Point(x, y), Point(x_1, y_1))
        # feedback(f"*** Chord {rotation=}")
        # ---- dot
        self.draw_dot(cnv, (x_1 + x) / 2.0, (y_1 + y) / 2.0)
        # ---- arrowhead
        self.draw_arrow(cnv, Point(x, y), Point(x_1, y_1), **kwargs)
        # ---- text
        kwargs["rotation"] = rotation
        kwargs["rotation_point"] = mid_point
        self.draw_label(
            cnv,
            ID,
            (x_1 + x) / 2.0,
            (y_1 + y) / 2.0,
            centred=False,
            **kwargs,
        )


class CrossShape(BaseShape):
    """
    Cross on a given canvas.
    """

    def __init__(self, _object=None, canvas=None, **kwargs):
        super().__init__(_object=_object, canvas=canvas, **kwargs)
        # ---- unit calcs
        if self.arm_fraction > 1 or self.arm_fraction < 0:
            feedback(
                "The arm_fraction must be greater than 0 and less than 1"
                f' (not "{self.arm_fraction}"',
                True,
            )
        if not self.thickness:
            self.u_thickness = self._u.width * 0.2
        else:
            self.u_thickness = self.unit(self.thickness)
        if self.u_thickness >= self._u.width:
            feedback("The cross thickness must be less than overall width", True)
        if self.u_thickness <= 0:
            feedback("The cross thickness must be more than zero", True)

    @property
    def geo(self) -> ShapeGeometry:
        """Geometry of Cross in user units."""
        _type = type(self)
        cntr = self._shape_centre
        cntr_u = self.as_point(cntr, self.units, cntr, self.rotation)
        vtcs = self._shape_vertexes  # see diagram for NSEW locations
        n1 = self.as_point(vtcs[0], self.units, cntr, self.rotation)
        n2 = self.as_point(vtcs[11], self.units, cntr, self.rotation)
        s1 = self.as_point(vtcs[5], self.units, cntr, self.rotation)
        s2 = self.as_point(vtcs[6], self.units, cntr, self.rotation)
        e1 = self.as_point(vtcs[9], self.units, cntr, self.rotation)
        e2 = self.as_point(vtcs[8], self.units, cntr, self.rotation)
        w1 = self.as_point(vtcs[2], self.units, cntr, self.rotation)
        w2 = self.as_point(vtcs[3], self.units, cntr, self.rotation)
        perim = None  # TODO- calculate
        area = None  # TODO- calculate
        return ShapeGeometry(
            # centre
            centre=cntr_u,
            center=cntr_u,
            c=cntr_u,
            # vertices
            n=geoms.fraction_along_line(n1, n2, 0.5),
            s=geoms.fraction_along_line(s1, s2, 0.5),
            e=geoms.fraction_along_line(e1, e2, 0.5),
            w=geoms.fraction_along_line(w1, w2, 0.5),
            # perbii
            # length
            perimeter=perim,
            # other
            area=area,
            # meta
            t=_type,
            type=_type,
            shapetype=_type,
            name=self.simple_name(self),
        )

    @property
    def geometry(self) -> ShapeGeometry:
        """Geometry of Cross - alias for geo."""
        return self.geo

    @property  # do NOT cache because centre needs to be changed!
    def _shape_centre(self) -> Point:
        """Centre of Cross in points."""
        if self.use_abs_c:
            self.x_c = self._abs_cx
            self.y_c = self._abs_cy
        else:
            if self.cx and self.cy:
                self.x_c = self._u.cx + self._o.delta_x
                self.y_c = self._u.cy + self._o.delta_y
            else:
                # calc centre based on top-left
                parts = self.get_cross_parts()
                self.x_c = self._u.x + self._o.delta_x + parts.half_thick + parts.arm
                self.y_c = self._u.y + self._o.delta_y + parts.half_thick + parts.head
        return Point(self.x_c, self.y_c)

    def get_cross_parts(self) -> CrossParts:
        """Calculate sizes of parts of Cross."""
        thick = self.u_thickness
        arm = self._u.width / 2.0 - 0.5 * thick
        body = self._u.height * self.arm_fraction - thick / 2.0
        half_thick = thick / 2.0
        parts = CrossParts(
            thickness=thick,
            half_thick=half_thick,
            arm=arm,
            body=body,
            head=self._u.height - body - thick,
        )
        return parts

    @property  # must be able to change e.g. for layout
    def _shape_vertexes(self):
        """Calculate vertices of Cross.

        Vertex point locations:

                 N
               0__11
               |  |
           2._1|  |10.9
         W  |___  ___|  E
           3  4|  |7  8
               |  |
               |__|
              5   6
                S
        """
        # ----- x,y

        # ---- component sizes
        parts = self.get_cross_parts()  # CrossParts tuple
        # feedback(f"*** CROSS {self._u.height=} {thick=}")
        # x,y are top-left
        y = self._shape_centre.y - parts.head - parts.half_thick
        x = self._shape_centre.x - parts.arm - parts.half_thick
        # ---- top-left and anti-clockwise
        vertices = []
        vertices.append(Point(x + parts.arm, y))  # 0
        vertices.append(Point(x + parts.arm, y + parts.head))  # 1
        vertices.append(Point(x, y + parts.head))  # 2
        vertices.append(Point(x, y + parts.head + parts.thickness))  # 3
        vertices.append(Point(x + parts.arm, y + parts.head + parts.thickness))  # 4
        vertices.append(Point(x + parts.arm, y + self._u.height))  # 5
        vertices.append(Point(x + parts.arm + parts.thickness, y + self._u.height))  # 6
        vertices.append(
            Point(
                x + parts.arm + parts.thickness,
                y + parts.head + parts.thickness,
            )
        )  # 7
        vertices.append(Point(x + self._u.width, y + parts.head + parts.thickness))  # 8
        vertices.append(Point(x + self._u.width, y + parts.head))  # 9
        vertices.append(Point(x + parts.arm + parts.thickness, y + parts.head))  # 10
        vertices.append(Point(x + parts.arm + parts.thickness, y))  # 11
        return vertices

    @property
    def _shape_vertexes_named(self):
        """Get named (by number) vertices for Cross."""
        vertices = self._shape_vertexes
        vertex_dict = {}
        for key, vertex in enumerate(vertices):
            _vertex = Vertex(
                point=vertex,
                direction=key + 1,
            )
            vertex_dict[key + 1] = _vertex
        return vertex_dict

    def draw(self, cnv=None, off_x=0, off_y=0, ID=None, **kwargs):
        """Draw a Cross on a given canvas."""
        kwargs = self.kwargs | kwargs
        cnv = cnv if cnv else globals.canvas  # a new Page/Shape may now exist
        super().draw(cnv, off_x, off_y, ID, **kwargs)  # unit-based props
        parts = self.get_cross_parts()  # CrossParts tuple
        centre = self._shape_centre  # shortcut!
        # feedback(f"*** CROSS {self._shape_centre=} {cross_parts=}")
        # ---- handle rotation
        rotation = kwargs.get("rotation", self.rotation)
        if rotation:
            self.centroid = muPoint(centre.x, centre.y)
            kwargs["rotation"] = rotation
            kwargs["rotation_point"] = self.centroid
        # ---- draw cross
        self.vertexes = self._shape_vertexes
        # feedback(f'*** CROSS {self.vertexes=}')
        cnv.draw_polyline(self.vertexes)
        kwargs["closed"] = True
        self.set_canvas_props(cnv=cnv, index=ID, **kwargs)
        # ---- dot
        self.draw_dot(cnv, centre.x, centre.y)
        # ---- cross
        self.draw_cross(cnv, centre.x, centre.y, rotation=kwargs.get("rotation"))
        # ---- text
        self.draw_label(cnv, ID, centre.x, centre.y, **kwargs)
        self.draw_heading(
            cnv,
            ID,
            centre.x,
            centre.y - parts.head - parts.half_thick,
            **kwargs,
        )
        self.draw_title(
            cnv,
            ID,
            centre.x,
            centre.y + parts.body + parts.half_thick,
            **kwargs,
        )


class DotShape(BaseShape):
    """
    Dot of fixed radius on a given canvas.
    """

    def __init__(self, _object=None, canvas=None, **kwargs):
        super().__init__(_object=_object, canvas=canvas, **kwargs)
        # ---- perform overrides
        self.point_size = self.dot_width / 2.0  # diameter is 3 points ~ 1mm or 1/32"
        self.radius = self.points_to_value(self.point_size, globals.units)
        if self.cx is not None and self.cy is not None:
            self.x = self.cx - self.radius
            self.y = self.cy - self.radius
        else:
            self.cx = self.x + self.radius
            self.cy = self.y + self.radius
        # ---- RESET UNIT PROPS (last!)
        self.set_unit_properties()

    @property
    def geo(self) -> ShapeGeometry:
        """Geometry of Dot in user units."""
        _type = type(self)
        cntr = self._shape_centre
        cntr_u = self.as_point(cntr, self.units, None, None)
        return ShapeGeometry(
            # centre
            centre=cntr_u,
            center=cntr_u,
            c=cntr_u,
            # vertices
            # perbii
            # length
            # other
            # meta
            t=_type,
            type=_type,
            shapetype=_type,
            name=self.simple_name(self),
        )

    @property
    def geometry(self) -> ShapeGeometry:
        """Geometry of Dot - alias for geo."""
        return self.geo

    @property  # do NOT cache because centre needs to be changed!
    def _shape_centre(self) -> Point:
        """Centre of Dot in points."""
        if self.use_abs_c:
            self.x_c = self._abs_cx
            self.y_c = self._abs_cy
        else:
            self.x_c = self._u.cx + self._o.delta_x
            self.y_c = self._u.cy + self._o.delta_y
        return Point(self.x_c, self.y_c)

    @cached_property
    def _shape_radius(self) -> float:
        """Radius of Dot in points."""
        return self.point_size

    def draw(self, cnv=None, off_x=0, off_y=0, ID=None, **kwargs):
        """Draw a Dot on a given canvas."""
        kwargs = self.kwargs | kwargs
        cnv = cnv if cnv else globals.canvas  # a new Page/Shape may now exist
        super().draw(cnv, off_x, off_y, ID, **kwargs)  # unit-based props
        # feedback(f"*** Dot {self._o.delta_x=} {self._o.delta_y=}")
        # ---- set centre
        ccentre = self._shape_centre
        x, y = ccentre.x, ccentre.y
        self.fill = self.stroke
        center = muPoint(x, y)
        # ---- draw dot
        # feedback(f'*** Dot {size=} {x=} {y=} {center=} {self._u.radius=}')
        cnv.draw_circle(center=center, radius=self._u.radius)
        kwargs["rotation"] = self.rotation
        kwargs["rotation_point"] = center
        self.set_canvas_props(cnv=cnv, index=ID, **kwargs)  # shape.finish()
        # ---- text
        self.draw_heading(cnv, ID, x, y, **kwargs)
        self.draw_label(cnv, ID, x, y, **kwargs)
        self.draw_title(cnv, ID, x, y, **kwargs)


class EllipseShape(BaseShape):
    """
    Ellipse on a given canvas.
    """

    @property
    def geo(self) -> ShapeGeometry:
        """Geometry of Ellipse in user units."""
        _type = type(self)
        cntr = self._shape_centre
        cntr_u = self.as_point(cntr, self.units, cntr, self.rotation)
        return ShapeGeometry(
            # centre
            centre=cntr_u,
            center=cntr_u,
            c=cntr_u,
            # vertices
            # perbii
            # length
            # other
            # meta
            t=_type,
            type=_type,
            shapetype=_type,
            name=self.simple_name(self),
        )

    @property
    def geometry(self) -> ShapeGeometry:
        """Geometry of Ellipse - alias for geo."""
        return self.geo

    @property  # do NOT cache because centre needs to be changed!
    def _shape_centre(self) -> Point:
        """Centre of Ellipse in points."""
        x, y = self.calculate_xy()
        # ---- overrides for grid layout
        if self.use_abs_c:
            x = self._abs_cx - self._u.width / 2.0
            y = self._abs_cy - self._u.height / 2.0
        x_d = x + self._u.width / 2.0  # centre
        y_d = y + self._u.height / 2.0  # centre
        return Point(x_d, y_d)

    def calculate_area(self):
        """Area of Ellipse in points."""
        return math.pi * self._u.height * self._u.width

    def calculate_xy(self, **kwargs):
        """Start point of Ellipse in points."""
        x, y = None, None
        # ---- adjust start
        if self.row is not None and self.col is not None:
            x = self.col * self._u.width + self._o.delta_x
            y = self.row * self._u.height + self._o.delta_y
        elif self.cx is not None and self.cy is not None:
            x = self._u.cx - self._u.width / 2.0 + self._o.delta_x
            y = self._u.cy - self._u.height / 2.0 + self._o.delta_y
        else:
            x = self._u.x + self._o.delta_x
            y = self._u.y + self._o.delta_y
        # ---- overrides to centre the shape
        if kwargs.get("cx") and kwargs.get("cy"):
            x = kwargs.get("cx") - self._u.width / 2.0
            y = kwargs.get("cy") - self._u.height / 2.0
        # ---- overrides for centering
        rotation = kwargs.get("rotation", None)
        if rotation:
            x = -self._u.width / 2.0
            y = -self._u.height / 2.0
        return x, y

    def draw_radii(self, cnv, ID, x_c: float, y_c: float):
        """Draw radius lines from Ellipse centre outwards to the circumference.

        The offset will start the line a certain distance away; and the length will
        determine how long the radial line is.  By default it stretches from centre
        to circumference.

        Args:
            x_c: x-centre of ellipse
            y_c: y-centre of ellipse
        """
        if self.radii:
            try:
                if isinstance(self.radii, str):
                    radii_list = tools.sequence_split(
                        self.radii, to_int=False, clean=True
                    )
                else:
                    radii_list = self.radii
                all_radii = [
                    (
                        geoms.compass_to_angle(angle)[1]
                        if isinstance(angle, str)
                        else angle
                    )
                    for angle in radii_list
                ]
                _radii = [
                    float(angle) for angle in all_radii if angle >= 0 and angle <= 360
                ]
            except Exception:
                feedback(
                    f'The ellipse radii "{self.radii}" are not valid - '
                    " must be a list of numbers from 0 to 360, or compass directions",
                    True,
                )
            if self.radii_length and self.radii_offset:
                outer_radius = self.radii_length + self.radii_offset
            elif self.radii_length:
                outer_radius = self.radii_length
            else:
                outer_radius = self.radius
            radius_offset = self.unit(self.radii_offset) or None
            # print(f"*** {x_c=} {y_c=} :: {self.radii=}")
            # print(f'*** {radius_length=} :: {radius_offset=} :: {outer_radius=}')
            _radii_labels = [self.radii_labels]
            if self.radii_labels:
                if isinstance(self.radii_labels, list):
                    _radii_labels = self.radii_labels
                else:
                    _radii_labels = tools.split(self.radii_labels)
            _radii_strokes = [self.radii_stroke]  # could be color tuple (or str?)
            if self.radii_stroke:
                if isinstance(self.radii_stroke, list):
                    _radii_strokes = self.radii_stroke
                else:
                    _radii_strokes = tools.split(self.radii_stroke, tuple_to_list=True)
            # print(f'*** {_radii_labels=} {_radii_strokes=}')
            label_key, stroke_key = 0, 0
            label_points = []
            # ---- set radii styles
            lkwargs = {}
            lkwargs["wave_style"] = self.kwargs.get("radii_wave_style", None)
            lkwargs["wave_height"] = self.kwargs.get("radii_wave_height", 0)
            # ---- calculate radii points
            cntr_pt = Point(x_c, y_c)
            for key, rad_angle in enumerate(_radii):
                # points based on length of line, offset and the angle in degrees
                mirror_angle = 360 - rad_angle  # inverse flip (y is reversed)
                diam_pt = geoms.point_on_ellipse(
                    point_centre=Point(x_c, y_c),
                    angle=mirror_angle,
                    height=self._u.height,
                    width=self._u.width,
                )
                natural_radii_length = geoms.length_of_line(cntr_pt, diam_pt)
                if self.radii_length:
                    radii_length = self.unit(outer_radius, label="radius length")
                else:
                    radii_length = natural_radii_length
                # print(f'*** {rad_angle=} {radii_length=}')
                if radius_offset is not None and radius_offset > 0:
                    offset_pt = geoms.point_on_line(cntr_pt, diam_pt, radius_offset)
                    extra_fraction = radius_offset / natural_radii_length
                    end_pt = geoms.point_in_direction(cntr_pt, diam_pt, extra_fraction)
                    x_start, y_start = offset_pt.x, offset_pt.y
                    x_end, y_end = end_pt.x, end_pt.y
                    # print(f'*** {rad_angle=} {radius_offset=} {cntr_pt=} {offset_pt=} {end_pt=}')
                else:
                    x_start, y_start = cntr_pt.x, cntr_pt.y
                    x_end, y_end = diam_pt.x, diam_pt.y
                # ---- track label points
                label_points.append(
                    (Point((x_start + x_end) / 2.0, (y_start + y_end) / 2.0), rad_angle)
                )
                # ---- draw a radii line
                draw_line(
                    cnv, (x_start, y_start), (x_end, y_end), shape=self, **lkwargs
                )
                # ---- style radii line
                _radii_stroke = _radii_strokes[stroke_key]
                self.set_canvas_props(
                    index=ID,
                    stroke=_radii_stroke,
                    stroke_width=self.radii_stroke_width,
                    stroke_ends=self.radii_ends,
                    dashed=self.radii_dashed,
                    dotted=self.radii_dotted,
                )
                stroke_key += 1
                if stroke_key > len(_radii_strokes) - 1:
                    stroke_key = 0
            # ---- draw radii text labels
            if self.radii_labels:
                for label_point in label_points:
                    self.radii_label = _radii_labels[label_key]
                    # print(f'*** {label_point[1]=}  {self.radii_labels_rotation=}')
                    self.draw_radii_label(
                        cnv,
                        ID,
                        label_point[0].x,
                        label_point[0].y,
                        rotation=label_point[1] + self.radii_labels_rotation,
                        centred=False,
                    )
                    label_key += 1
                    if label_key > len(_radii_labels) - 1:
                        label_key = 0

    def draw(self, cnv=None, off_x=0, off_y=0, ID=None, **kwargs):
        """Draw an Ellipse on a given canvas."""
        kwargs = self.kwargs | kwargs
        cnv = cnv if cnv else globals.canvas  # a new Page/Shape may now exist
        super().draw(cnv, off_x, off_y, ID, **kwargs)  # unit-based props
        # ---- calculate properties
        x, y = self.calculate_xy()
        # ---- overrides for grid layout
        if self.use_abs_c:
            x = self._abs_cx - self._u.width / 2.0
            y = self._abs_cy - self._u.height / 2.0
        self.centroid = self._shape_centre
        x_d, y_d = self._shape_centre.x, self._shape_centre.y
        self.area = self.calculate_area()
        delta_m_up, delta_m_down = 0.0, 0.0  # potential text offset from chevron
        # ---- handle rotation
        rotation = kwargs.get("rotation", self.rotation)
        if rotation:
            self.centroid = muPoint(x_d, y_d)
            kwargs["rotation"] = rotation
            kwargs["rotation_point"] = self.centroid
        # ---- set canvas
        self.set_canvas_props(index=ID)
        # ---- draw ellipse
        cnv.draw_oval((x, y, x + self._u.width, y + self._u.height))
        self.set_canvas_props(cnv=cnv, index=ID, **kwargs)  # shape.finish()
        # ---- draw radii
        if self.radii:
            self.draw_radii(cnv, ID, x_d, y_d)
        # ---- centred shape (with offset)
        if self.centre_shape:
            if self.can_draw_centred_shape(self.centre_shape):
                self.centre_shape.draw(
                    _abs_cx=x + self.unit(self.centre_shape_mx),
                    _abs_cy=y + self.unit(self.centre_shape_my),
                )
        # ---- centred shapes (with offsets)
        if self.centre_shapes:
            self.draw_centred_shapes(self.centre_shapes, x, y)
        # ---- cross
        self.draw_cross(cnv, x_d, y_d, rotation=kwargs.get("rotation"))
        # ---- dot
        self.draw_dot(cnv, x_d, y_d)
        # ---- text
        self.draw_heading(
            cnv, ID, x_d, y_d - 0.5 * self._u.height - delta_m_up, **kwargs
        )
        self.draw_label(cnv, ID, x_d, y_d, **kwargs)
        self.draw_title(
            cnv, ID, x_d, y_d + 0.5 * self._u.height + delta_m_down, **kwargs
        )


class LineShape(BaseShape):
    """
    Line on a given canvas.
    """

    def __init__(self, _object=None, canvas=None, **kwargs):
        super().__init__(_object=_object, canvas=canvas, **kwargs)

    @property
    def geo(self) -> ShapeGeometry:
        """Geometry of Line in user units."""
        _type = type(self)
        return ShapeGeometry(
            # centre
            # centre=cntr_u,
            # center=cntr_u,
            # c=cntr_u,
            # vertices
            # perbii
            # length
            # other
            # meta
            t=_type,
            type=_type,
            shapetype=_type,
            name=self.simple_name(self),
        )

    @property
    def geometry(self) -> ShapeGeometry:
        """Geometry of Line - alias for geo."""
        return self.geo

    def draw_links(
        self, cnv=None, off_x=0, off_y=0, ID=None, shapes: list | None = None, **kwargs
    ) -> list:
        """Draw a Line between two or more shapes."""
        if not isinstance(shapes, (list, tuple)) or len(shapes) < 2:
            feedback(
                "Links can only be made using a list of two or more shape/locations!",
                False,
                True,
            )
            return []

        all_links = []
        shape_loc_pairs = connections.link_pairs(shapes, self.links_style)
        for shape_pair in shape_loc_pairs:
            curve, links = connections.get_links(
                shape_pair, self.links_style, self.curve
            )
            all_links.extend(links)
            for conn in links:
                # ---- draw straight line
                if not self.curve:
                    klargs = draw_line(cnv, conn[0], conn[1], shape=self, **kwargs)
                else:
                    # ---- draw curve line
                    if kwargs.get("wave_height") or kwargs.get("wave_style"):
                        feedback("A link cannot use a wave and curve together", True)
                    klargs, curve_centre, circle_centre, radius = draw_line_curve(
                        cnv, conn[0], conn[1], curve, **kwargs
                    )
                    kwargs["circle_centre"] = circle_centre
                    kwargs["circle_radius"] = radius
                    klargs["fill"] = None
                    klargs["fill"] = None
                    kwargs["curve"] = curve  # used in draw_arrow() & draw_arrowhead()
                self.set_canvas_props(cnv=cnv, index=ID, **klargs)  # shape.finish()
                self.draw_arrow(cnv, conn[0], conn[1], **kwargs)
        return all_links

    def draw_arrow(self, cnv, point_a, point_b, **kwargs):
        """Draw arrow (head) on Line."""
        if (
            self.arrow
            or self.arrow_style
            or self.arrow_position
            or self.arrow_height
            or self.arrow_width
            or self.arrow_double
        ):
            self.draw_arrowhead(cnv, point_a, point_b, **kwargs)
            if self.arrow_double:
                self.draw_arrowhead(cnv, point_a, point_b, **kwargs)

    def draw(self, cnv=None, off_x=0, off_y=0, ID=None, **kwargs):
        """Draw a Line on a given canvas."""
        kwargs = self.kwargs | kwargs
        cnv = cnv if cnv else globals.canvas  # a new Page/Shape may now exist
        super().draw(cnv, off_x, off_y, ID, **kwargs)  # unit-based props
        x, y, x_1, y_1 = None, None, None, None
        (
            ccx,
            ccy,
        ) = (
            None,
            None,
        )
        # ---- EITHER links draw
        if self.links:
            conns = self.draw_links(cnv, off_x, off_y, ID, self.links, **kwargs)
        # ---- OR "normal" draw
        else:
            if self.use_abs:
                x = self._abs_x
                y = self._abs_y
            else:
                x = self._u.x + self._o.delta_x
                y = self._u.y + self._o.delta_y
            if self.use_abs_1:
                x_1 = self._abs_x1
                y_1 = self._abs_y1
            elif self.x_1 or self.y_1:
                x_1 = self.unit(self.x_1) + self._o.delta_x
                y_1 = self.unit(self.y_1) + self._o.delta_y
            elif self.angle != 0 and self.cx and self.cy and self.length:
                # calc points for line "sticking out" both sides of a centre points
                _len = self.unit(self.length) / 2.0
                _cx = self.unit(self.cx) + self._o.delta_x
                _cy = self.unit(self.cy) + self._o.delta_y
                angle1 = max(self.angle + 180.0, self.angle - 180.0)
                delta_pt_2 = geoms.point_from_angle(Point(0, 0), _len, self.angle)
                delta_pt_1 = geoms.point_from_angle(Point(0, 0), _len, angle1)
                # use delta point as offset because function works in Euclidian space
                x, y = _cx + delta_pt_1.x, _cy - delta_pt_1.y
                x_1, y_1 = _cx + delta_pt_2.x, _cy - delta_pt_2.y
            else:
                if self.angle != 0:
                    angle = math.radians(self.angle)
                    x_1 = x + (self._u.length * math.cos(angle))
                    y_1 = y - (self._u.length * math.sin(angle))
                else:
                    x_1 = x + self._u.length
                    y_1 = y

            if self.row is not None and self.row >= 0:
                y = y + self.row * self._u.height
                y_1 = y_1 + self.row * self._u.height  # - self._u.margin_bottom
            if self.col is not None and self.col >= 0:
                x = x + self.col * self._u.width
                x_1 = x_1 + self.col * self._u.width  # - self._u.margin_left
            # feedback(f"*** Line {x=} {x_1=} {y=} {y_1=}")
            # ---- calculate line rotation
            match self.rotation_point:
                case "centre" | "center" | "c" | None:  # default
                    mid_point = geoms.fraction_along_line(
                        Point(x, y), Point(x_1, y_1), 0.5
                    )
                    the_point = muPoint(mid_point[0], mid_point[1])
                case "start" | "s":
                    the_point = muPoint(x, y)
                case "end" | "e":
                    the_point = muPoint(x_1, y_1)
                case _:
                    raise ValueError(
                        f'Cannot calculate rotation point "{self.rotation_point}"', True
                    )
            # ---- draw straight line
            if not self.curve:
                klargs = draw_line(
                    cnv, Point(x, y), Point(x_1, y_1), shape=self, **kwargs
                )
            else:
                # ---- draw curve line
                if kwargs.get("wave_height") or kwargs.get("wave_style"):
                    feedback("A line cannot use a wave and curve together", True)
                klargs, curve_centre, circle_centre, radius = draw_line_curve(
                    cnv, Point(x, y), Point(x_1, y_1), self.curve, **kwargs
                )
                kwargs["circle_centre"] = circle_centre
                kwargs["circle_radius"] = radius
                klargs["fill"] = None
                ccx, ccy = curve_centre.x, curve_centre.y
                # print(f"*** Line {tools._p2v(curve_centre)} {circle_centre=} {radius=}")
            self.set_canvas_props(cnv=cnv, index=ID, **klargs)  # shape.finish()
            # ---- draw arrowhead
            self.draw_arrow(cnv, Point(x, y), Point(x_1, y_1), **kwargs)
            # store line points to match links (for more drawing)
            conns = [(Point(x, y), Point(x_1, y_1))]
        # ---- other line properties
        if conns and len(conns) == 1:
            conn = conns[0]
            x, y = conn[0].x, conn[0].y
            x_1, y_1 = conn[1].x, conn[1].y
            if ccx and ccy:
                cx, cy = ccx, ccy  # centre of point of curve line
            else:
                cx, cy = (x_1 + x) / 2.0, (y_1 + y) / 2.0
            # ---- * centre shapes (with offsets)
            if self.centre_shapes:
                _, _angle = geoms.angles_from_points(Point(x_1, y_1), Point(x, y))
                if self.centre_shapes_offset:
                    # recalculate offset centre
                    _edge = "bottom" if self.centre_shapes_offset > 0 else "top"
                    _offset = self.centre_shapes_offset * globals.units
                    result = geoms.rectangle_vertices(
                        p1=Point(x, y),
                        p2=Point(x_1, y_1),
                        height=abs(_offset),
                        angle_deg=180 - _angle,
                        given_edge=_edge,
                    )
                    l2s, l2e = result[0], result[1]
                    _cx, _cy = (l2s.x + l2e.x) / 2.0, (l2s.y + l2e.y) / 2.0
                else:
                    _cx, _cy = cx, cy
                self.draw_centred_shapes(
                    self.centre_shapes, _cx, _cy, rotation=180 - _angle
                )
            # ---- * dot
            self.draw_dot(cnv, cx, cy)
            # ---- * text
            if self.label_rotation is None:
                _, _rotation = geoms.angles_from_points(Point(x, y), Point(x_1, y_1))
                kwargs["rotation"] = -1 * _rotation
            else:
                kwargs["rotation"] = self.label_rotation
            # kwargs["rotation_point"] = the_point
            self.draw_label(
                cnv,
                ID,
                cx,
                cy + self.font_size / 4.0,
                centred=False,
                **kwargs,
            )


class PodShape(BaseShape):
    """
    Symmetrical curved shape on a given canvas.
    """

    def __init__(self, _object=None, canvas=None, **kwargs):
        super().__init__(_object=_object, canvas=canvas, **kwargs)
        if not self.length:
            self.length = 1.0
        if not self.dx_1:
            self.dx_1 = self.length / 2.0
        if not self.dy_1:
            self.dy_1 = self.length / 2.0
        # ---- RESET UNIT PROPS (last!)
        self.set_unit_properties()

    @property
    def geo(self) -> ShapeGeometry:
        """Geometry of Pod in user units."""
        _type = type(self)
        cntr = self._shape_centre
        cntr_u = self.as_point(cntr, self.units, cntr, self.rotation)
        return ShapeGeometry(
            # centre
            centre=cntr_u,
            center=cntr_u,
            c=cntr_u,
            # vertices
            # perbii
            # length
            # other
            # meta
            t=_type,
            type=_type,
            shapetype=_type,
            name=self.simple_name(self),
        )

    @property
    def geometry(self) -> ShapeGeometry:
        """Geometry of Pod - alias for geo."""
        return self.geo

    @property  # do NOT cache because centre needs to be changed!
    def _shape_centre(self) -> Point:
        """Centre of Pod in points."""
        if self.use_abs_c:
            x_d = self._abs_cx - self._u.margin_left  # centre
            y_d = self._abs_cy  # centre
        else:
            x, y = self.calculate_xy()
            x_d = x + self._u.length / 2.0  # centre
            y_d = y  # centre
        return Point(x_d, y_d)

    def calculate_xy(self, **kwargs):
        """Start of Pod in points."""
        # ---- adjust start
        if self.row is not None and self.col is not None:
            x = self.col * self._u.length + self._o.delta_x
            y = self.row + self._o.delta_y
        elif self.cx is not None and self.cy is not None:
            x = self._u.cx - self._u.length / 2.0 + self._o.delta_x
            y = self._u.cy + self._o.delta_y
        else:
            x = self._u.x + self._o.delta_x
            y = self._u.y + self._o.delta_y
        # ---- overrides to recentre the shape
        if kwargs.get("cx") and kwargs.get("cy"):
            x = kwargs.get("cx") - self._u.length / 2.0
            y = kwargs.get("cy")
        return x, y

    def draw(self, cnv=None, off_x=0, off_y=0, ID=None, **kwargs):
        """Draw a Pod on a given canvas."""
        kwargs = self.kwargs | kwargs
        cnv = cnv if cnv else globals.canvas  # a new Page/Shape may now exist
        super().draw(cnv, off_x, off_y, ID, **kwargs)  # unit-based props
        # ---- calculate properties
        # ---- overrides for grid layout
        if self.use_abs_c:
            x = self._abs_cx - self._u.length / 2.0
            y = self._abs_cy
        else:
            x, y = self.calculate_xy()
        # ---- centre
        self._centre = self._shape_centre
        x_d, y_d = self._centre.x, self._centre.y
        # ---- handle rotation
        rotation = kwargs.get("rotation", self.rotation)
        if rotation:
            self.centroid = muPoint(x_d, y_d)
            kwargs["rotation"] = rotation
            kwargs["rotation_point"] = self.centroid
        # ---- set canvas
        self.set_canvas_props(index=ID)
        # ---- draw pod
        start_point = Point(x, y)
        end_point = Point(x + self._u.length, y)
        dx_1 = self.unit(self.dx_1)
        dy_1 = self.unit(self.dy_1)
        if not self.dx_2 or not self.dy_2:
            dx_2, dy_2 = 0.0, 0.0
            # ---- * single curve
            curve_point1 = Point(x + dx_1, y + dy_1)
            curve_point2 = Point(x + dx_1, y - dy_1)
            # print('*** POD', self._p2v(curve_point1.y), self._p2v(curve_point2.y),)
            cnv.draw_curve(start_point, curve_point1, end_point)
            cnv.draw_curve(start_point, curve_point2, end_point)
        else:
            dx_2 = self.unit(self.dx_2)
            dy_2 = self.unit(self.dy_2)
            # ---- * bezier curve
            curve_point1a = Point(x + dx_1, y + dy_1)
            curve_point1b = Point(x + dx_2, y + dy_2)
            curve_point2a = Point(x + dx_1, y - dy_1)
            curve_point2b = Point(x + dx_2, y - dy_2)
            cnv.draw_bezier(start_point, curve_point1a, curve_point1b, end_point)
            cnv.draw_bezier(start_point, curve_point2a, curve_point2b, end_point)

        if self.centre_line:
            kwargs["closed"] = True
        self.set_canvas_props(cnv=cnv, index=ID, **kwargs)  # shape.finish()
        # ---- centred shape (with offset)
        if self.centre_shape:
            if self.can_draw_centred_shape(self.centre_shape):
                self.centre_shape.draw(
                    _abs_cx=x + self.unit(self.centre_shape_mx),
                    _abs_cy=y + self.unit(self.centre_shape_my),
                )
        # ---- centred shapes (with offsets)
        if self.centre_shapes:
            self.draw_centred_shapes(self.centre_shapes, x_d, y_d)
        # ---- cross
        self.draw_cross(cnv, x_d, y_d, rotation=kwargs.get("rotation"))
        # ---- dot
        self.draw_dot(cnv, x_d, y_d)
        # ---- text
        delta_y = max(abs(dy_1), abs(dy_2)) / 2.0
        self.draw_heading(cnv, ID, x_d, y_d - delta_y, **kwargs)
        self.draw_label(cnv, ID, x_d, y_d, **kwargs)
        self.draw_title(cnv, ID, x_d, y_d + delta_y, **kwargs)


class PolylineShape(BasePolyShape):
    """
    Multi-part line on a given canvas.
    """

    def __init__(self, _object=None, canvas=None, **kwargs):
        super().__init__(_object=_object, canvas=canvas, **kwargs)
        # overrides / extra args
        self.scaling = tools.as_float(kwargs.get("scaling", 1.0), "scaling")

    @property
    def geo(self) -> ShapeGeometry:
        """Geometry of Polyline in user units."""
        return ShapeGeometry()

    @property
    def geometry(self) -> ShapeGeometry:
        """Geometry of Polyline - alias for geo."""
        return self.geo

    def polyline_links(self) -> list:
        """Get vertex Points to link sets of two shapes."""
        if not isinstance(self.links, list) and len(self.links) < 2:
            feedback(
                "Links can only be made using a list of two or more shapes!",
                False,
                True,
            )
            return None
        curve, links = connections.get_links(self.links, self.links_style)
        return links

    def draw(self, cnv=None, off_x=0, off_y=0, ID=None, **kwargs):
        """Draw a Polyline (multi-part line) on a given canvas."""
        kwargs = self.kwargs | kwargs
        cnv = cnv if cnv else globals.canvas  # a new Page/Shape may now exist
        super().draw(cnv, off_x, off_y, ID, **kwargs)  # unit-based props
        # ---- set line style
        lkwargs = {}
        lkwargs["wave_style"] = self.kwargs.get("wave_style", None)
        lkwargs["wave_height"] = self.kwargs.get("wave_height", 0)
        if lkwargs["wave_style"] and self.curve:
            feedback("A polyline cannot use a wave_style and curve together", True)
        # ---- set vertices
        self.vertexes = self._shape_vertexes  # BasePoly method
        # ---- draw polyline by vertices
        # feedback(f'***POLYLINE {x=} {y=} {self.vertexes=}')
        if self.vertexes and self.links:
            feedback("Links can only be used with a snail!", True)
        if self.vertexes:
            for key, vertex in enumerate(self._shape_vertexes):
                if key < len(self.vertexes) - 1:
                    draw_line(
                        cnv, vertex, self.vertexes[key + 1], shape=self, **lkwargs
                    )
            kwargs["closed"] = False
            kwargs["fill"] = None
            self.set_canvas_props(cnv=cnv, index=ID, **kwargs)
        # ---- draw polyline by snail
        if self.snail:
            # ---- EITHER links draw (possible multiple lines)
            if self.links:
                links = self.polyline_links()
                for link in links:
                    kwargs["start_point"] = link[0]
                    kwargs["end_point"] = link[1]
                    self.draw_snail(cnv=cnv, off_x=off_x, off_y=off_y, ID=ID, **kwargs)
            # ----- OR "normal" draw
            else:
                self.draw_snail(cnv=cnv, off_x=off_x, off_y=off_y, ID=ID, **kwargs)
            kwargs["closed"] = False
            kwargs["fill"] = None  # line ONLY
            self.set_canvas_props(cnv=cnv, index=ID, **kwargs)
        # ---- arrowhead for vertices
        if (
            self.arrow
            or self.arrow_style
            or self.arrow_position
            or self.arrow_height
            or self.arrow_width
            or self.arrow_double
        ) and self.vertexes:
            _vertexes = tools.as_point(self.vertexes)
            start, end = _vertexes[-2], _vertexes[-1]
            self.draw_arrowhead(cnv, start, end, **kwargs)
            if self.arrow_double:
                start, end = _vertexes[1], _vertexes[0]
                self.draw_arrowhead(cnv, start, end, **kwargs)


class QRCodeShape(BaseShape):
    """
    QRCode on a given canvas.
    """

    def __init__(self, _object=None, canvas=None, **kwargs):
        super().__init__(_object=_object, canvas=canvas, **kwargs)
        # overrides / extra args
        _cache_directory = get_cache(**kwargs)
        self.cache_directory = Path(_cache_directory, "qrcodes")
        self.cache_directory.mkdir(parents=True, exist_ok=True)

    @property
    def geo(self) -> ShapeGeometry:
        """Geometry of QRCode in user units."""
        _type = type(self)
        return ShapeGeometry(
            # centre
            # vertices
            # perbii
            # length
            # other
            # meta
            t=_type,
            type=_type,
            shapetype=_type,
            name=self.simple_name(self),
        )

    @property
    def geometry(self) -> ShapeGeometry:
        """Geometry of QRCode - alias for geo."""
        return self.geo

    def draw(self, cnv=None, off_x=0, off_y=0, ID=None, **kwargs):
        """Draw a QRCode on a given canvas."""
        kwargs = self.kwargs | kwargs
        cnv = cnv if cnv else globals.canvas  # a new Page/Shape may now exist
        super().draw(cnv, off_x, off_y, ID, **kwargs)  # unit-based props
        img = None
        # ---- check for Card usage
        cache_directory = str(self.cache_directory)
        _source = self.source
        # feedback(f'*** QRCode {ID=} {self.source=}')
        if ID is not None and isinstance(self.source, list):
            _source = self.source[ID]
        elif ID is not None and isinstance(self.source, str):
            _source = self.source
        else:
            pass
        if not _source:
            _source = Path(globals.filename).stem + ".png"
        # if no directory in _source, use qrcodes cache directory!
        if Path(_source).name:
            _source = os.path.join(cache_directory, _source)
        # feedback(f"*** QRC {self._o.delta_x=} {self._o.delta_y=}")
        if self.use_abs_c:
            x = self._abs_cx
            y = self._abs_cy
        else:
            x = self._u.x + self._o.delta_x
            y = self._u.y + self._o.delta_y
        self.set_canvas_props(index=ID)
        # ---- convert to using units
        height = self._u.height
        width = self._u.width
        if self.cx is not None and self.cy is not None:
            if width and height:
                x = self._u.cx - width / 2.0 + self._o.delta_x
                y = self._u.cy - height / 2.0 + self._o.delta_y
            else:
                feedback(
                    "Must supply width and height for use with cx and cy.", stop=True
                )
        else:
            x = self._u.x + self._o.delta_x
            y = self._u.y + self._o.delta_y
        # ---- set canvas
        self.set_canvas_props(index=ID)
        # ---- overrides for the_text / text value
        _locale = kwargs.get("locale", None)
        if _locale:
            the_text = tools.eval_template(self.text, _locale)
        _text = self.textify(ID)
        # feedback(f'*** QRC {_locale=} {self.text=} {_text=}', False)
        if _text is None or _text == "":
            feedback("No text supplied for the QRCode shape!", False, True)
            return
        _text = str(_text)  # card data could be numeric
        if "\\u" in _text:
            _text = codecs.decode(_text, "unicode_escape")
        # ---- create QR code
        qrcode = segno.make_qr(_text)
        qrcode.save(
            _source,
            scale=self.scaling or 1,
            light=colrs.rgb_to_hex(colrs.get_color(self.fill)),
            dark=colrs.rgb_to_hex(colrs.get_color(self.stroke)),
        )
        rotation = kwargs.get("rotation", self.rotation)
        # ---- load QR image
        # feedback(f'*** IMAGE {ID=} {_source=} {x=} {y=} {self.rotation=}')
        img, filename = self.load_image(
            image_location=_source, cache_directory=cache_directory
        )
        if not img:
            feedback(
                f'Unable to load image "{_source}!" - please check name and location',
                True,
            )
        else:
            self.insert_image(  # via base.BaseShape
                globals.doc_page,
                image=img,
                filename=filename,
                origin=(x, y),
                sliced=self.sliced,
                width_height=(width, height),
                rotation=rotation,
            )
        # ---- QR shape other text
        if kwargs and kwargs.get("text"):
            kwargs.pop("text")  # otherwise labels use text!
        xc = x + width / 2.0
        yc = y + height / 2.0
        _off = self.heading_size / 2.0
        self.draw_heading(cnv, ID, xc, yc - height / 2.0 - _off, **kwargs)
        self.draw_label(cnv, ID, xc, yc + _off, **kwargs)
        self.draw_title(cnv, ID, xc, yc + height / 2.0 + _off * 3.5, **kwargs)


class RhombusShape(BaseShape):
    """
    Rhombus on a given canvas.
    """

    def __init__(self, _object=None, canvas=None, **kwargs):
        super().__init__(_object=_object, canvas=canvas, **kwargs)
        # feedback(f'*** RHMBS {self.kwargs=}')
        if self.kwargs.get("side") and (
            self.kwargs.get("height") or self.kwargs.get("width")
        ):
            feedback("Set either side OR height and width for a Rhombus")
        if (
            self.kwargs.get("side")
            and not self.kwargs.get("height")
            and not self.kwargs.get("width")
        ):
            radii = math.sqrt(self.side**2 / 2.0)
            self.height, self.width = 2.0 * radii, 2.0 * radii
        elif self.kwargs.get("height") and self.kwargs.get("width"):
            self.side = math.sqrt((self.height / 2.0) ** 2 + (self.width / 2.0) ** 2)
        # ---- RESET UNIT PROPS (last!)
        self.set_unit_properties()

    @property
    def shape_vertices(self) -> dict:
        """Vertices of Rhombus."""
        vtc = self._shape_vertexes_named
        shape_vtc = {
            key: Point(self._p2v(value.point.x, 3), self._p2v(value.point.y, 3))
            for key, value in vtc.items()
        }
        return shape_vtc

    @property
    def geo(self) -> ShapeGeometry:
        """Geometry of Rhombus in user units."""
        _type = type(self)
        cntr = self._shape_centre
        cntr_u = self.as_point(cntr, self.units, cntr, self.rotation)
        vtcs = self._shape_vertexes
        w = self.as_point(vtcs[0], self.units, cntr, self.rotation)
        s = self.as_point(vtcs[1], self.units, cntr, self.rotation)
        e = self.as_point(vtcs[2], self.units, cntr, self.rotation)
        n = self.as_point(vtcs[3], self.units, cntr, self.rotation)
        perim = (self.height + self.width) * 2
        area = self.height * self.width
        return ShapeGeometry(
            # centre
            centre=cntr_u,
            center=cntr_u,
            c=cntr_u,
            # vertices
            n=n,
            s=s,
            e=e,
            w=w,
            # perbii
            ne=geoms.fraction_along_line(n, e, 0.5),
            se=geoms.fraction_along_line(s, e, 0.5),
            sw=geoms.fraction_along_line(s, w, 0.5),
            nw=geoms.fraction_along_line(n, w, 0.5),
            # length
            perimeter=perim,
            # other
            area=area,
            # meta
            t=_type,
            type=_type,
            shapetype=_type,
            name=self.simple_name(self),
        )

    @property
    def geometry(self) -> ShapeGeometry:
        """Geometry of Rhombus - alias for geo."""
        return self.geo

    @property  # do NOT cache because centre needs to be changed!
    def _shape_centre(self) -> Point:
        """Centre of Rhombus in points."""
        cx, cy, x, y = None, None, None, None
        if self.use_abs_c:
            # ---- overrides for grid layout or centred shape
            cx = self._abs_cx
            cy = self._abs_cy
        elif self.cx is not None and self.cy is not None:
            x = self._u.cx - self._u.width / 2.0 + self._o.delta_x
            y = self._u.cy - self._u.height / 2.0 + self._o.delta_y
        elif self.use_abs:
            x = self._abs_x
            y = self._abs_y
        else:
            x = self._u.x + self._o.delta_x
            y = self._u.y + self._o.delta_y
        if cx is None and cy is None:
            cx = x + self._u.width / 2.0
            cy = y + self._u.height / 2.0
        # _cx, _cy = self._p2v(cx), self._p2v(cy)
        # print(f"*** RHOMBUS perbii centre {_cx=} {_cy=} {self.fill=}")
        return Point(x=cx, y=cy)

    @property  # must be able to change e.g. for layout
    def _shape_vertexes(self):
        """Vertices of Rhombus in points."""
        centre = self._shape_centre
        cx, cy = centre.x, centre.y  # shortcuts
        vertices = []
        vertices.append(Point(cx - self._u.width / 2.0, cy))  # w
        vertices.append(Point(cx, cy + self._u.height / 2.0))  # s
        vertices.append(Point(cx + self._u.width / 2.0, cy))  # e
        vertices.append(Point(cx, cy - self._u.height / 2.0))  # n
        return vertices

    @property
    def _shape_vertexes_named(self):
        """Get named vertices for Rhombus."""
        vertices = self._shape_vertexes
        # anti-clockwise from top-left; relative to centre
        directions = ["w", "s", "e", "n"]
        vertex_dict = {}
        for key, vertex in enumerate(vertices):
            _vertex = Vertex(
                point=vertex,
                direction=directions[key],
            )
            vertex_dict[directions[key]] = _vertex
        return vertex_dict

    def calculate_perbii(self, centre: Point) -> dict:
        """Calculate centre points for each Rhombus edge and angles from centre.

        Args:
            centre (Point):
                the centre Point of the Rhombus
            rotation (float):
                degrees of rotation anti-clockwise around the centre

        Returns:
            dict of Perbis objects keyed on direction
        """
        directions = ["sw", "se", "ne", "nw"]
        vertices = self._shape_vertexes
        perbii_dict = {}
        _perbii_pts = []
        # print(f"*** RHOMBUS perbii {centre=} {_vprint(vertices)=}")
        for key, vertex in enumerate(vertices):
            if key == 3:
                p1 = Point(vertex.x, vertex.y)
                p2 = Point(vertices[0].x, vertices[0].y)
            else:
                p1 = Point(vertex.x, vertex.y)
                p2 = Point(vertices[key + 1].x, vertices[key + 1].y)
            pc = geoms.fraction_along_line(p1, p2, 0.5)  # centre pt of edge
            _perbii_pts.append(pc)  # debug use
            compass, angle = geoms.angles_from_points(centre, pc)
            # f"*** RHOMBUS *** perbii {key=} {directions[key]=} {pc=} {compass=} {angle=}"
            _perbii = Perbis(
                point=pc,
                direction=directions[key],
                v1=p1,
                v2=p2,
                compass=compass,
                angle=angle,
            )
            perbii_dict[directions[key]] = _perbii
        return perbii_dict

    def calculate_radii(self, cnv, centre: Point, debug: bool = False) -> dict:
        """Calculate radii for each Rhombus vertex and angles from centre.

        Args:
            centre (Point):
                the centre Point of the Rhombus

        Returns:
            dict of Radius objects keyed on direction
        """
        directions = ["w", "s", "e", "n"]
        vertices = self._shape_vertexes
        radii_dict = {}
        # print(f"*** RHOMBUS radii {centre=} {vertices=}")
        for key, vertex in enumerate(vertices):
            compass, angle = geoms.angles_from_points(centre, vertex)
            # print(f"*** RHMB *** radii {key=} {directions[key]=} {compass=} {angle=}")
            _radii = Radius(
                point=vertex,
                direction=directions[key],
                compass=compass,
                angle=360 - angle,  # inverse flip (y is reversed)
            )
            # print(f"*** RHMB radii {_radii}")
            radii_dict[directions[key]] = _radii
        return radii_dict

    def draw_hatches(
        self,
        cnv,
        ID,
        centre: Point,
        side: float,
        vertices: list,
        num: int,
        rotation: float = 0.0,
    ):
        """Draw lines connecting two opposite sides and parallel to adjacent sides.

        Args:
            ID: unique ID
            centre: centre of rhombus
            side: length of rhombus edge
            vertices: the rhombus's nodes
            num: number of lines
            rotation: degrees anti-clockwise from horizontal "east"
        """

        def draw_lines(num, _dirs, _num, lines):
            if num >= 1:
                if any(item in _dirs for item in ["e", "w", "o"]):
                    cnv.draw_line(vertices[0], vertices[2])
                if any(item in _dirs for item in ["n", "s", "o"]):  # vertical
                    cnv.draw_line(vertices[1], vertices[3])
                if any(item in _dirs for item in ["ne", "sw", "d"]):
                    self.draw_lines_between_sides(
                        cnv, side, _num, vertices, (1, 0), (2, 3)
                    )
                if any(item in _dirs for item in ["se", "nw", "d"]):
                    self.draw_lines_between_sides(
                        cnv, side, _num, vertices, (0, 3), (1, 2)
                    )
            if num >= 3:
                _lines = lines - 1
                if any(item in _dirs for item in ["ne", "sw", "d"]):
                    self.draw_lines_between_sides(
                        cnv, side, _num, vertices, (1, 0), (2, 3)
                    )
                if any(item in _dirs for item in ["se", "nw", "d"]):
                    self.draw_lines_between_sides(
                        cnv, side, _num, vertices, (0, 3), (1, 2)
                    )
                if any(item in _dirs for item in ["s", "n", "o"]):
                    self.draw_lines_between_sides(
                        cnv, side, _lines, vertices, (0, 3), (0, 1)
                    )
                    self.draw_lines_between_sides(
                        cnv, side, _lines, vertices, (3, 2), (1, 2)
                    )
                if any(item in _dirs for item in ["e", "w", "o"]):
                    self.draw_lines_between_sides(
                        cnv, side, _lines, vertices, (0, 3), (2, 3)
                    )
                    self.draw_lines_between_sides(
                        cnv, side, _lines, vertices, (1, 0), (1, 2)
                    )

        # feedback(f'*** RHOMB {num=} {vertices=} {side=}', False)
        if not self.hatches:
            return
        # print("rhomb verts", self._l2v(vertices))
        x_c, y_c = centre.x, centre.y
        # ---- draw lines
        if isinstance(self.hatches, list):
            for item in self.hatches:
                if not isinstance(item, tuple) and len(item) < 2:
                    feedback(
                        "Rhombus hatches list must consist of (direction, count) values",
                        True,
                    )
                _dirs = tools.validated_directions(
                    item[0], DirectionGroup.CARDINAL, "rhombus hatch"
                )
                _num = tools.as_int(item[1], label="hatch count", minimum=1)
                lines = _num
                draw_lines(_num, _dirs, _num, lines)
        else:
            _num = tools.as_int(num, "hatches_count")
            lines = int((_num - 1) / 2 + 1)
            _dirs = tools.validated_directions(
                self.hatches, DirectionGroup.CARDINAL, "rhombus hatch"
            )
            if lines >= 0:
                draw_lines(num, _dirs, _num, lines)

        # ---- set canvas
        self.set_canvas_props(
            index=ID,
            stroke=self.hatches_stroke,
            stroke_width=self.hatches_stroke_width,
            stroke_ends=self.hatches_ends,
            stroke_transparency=self.hatches_transparency,
            dashed=self.hatches_dashed,
            dotted=self.hatches_dotted,
            rotation=rotation,
            rotation_point=muPoint(x_c, y_c),
        )

    def draw_perbii(
        self, cnv, ID, centre: Point, vertices: list, rotation: float = 0.0
    ):
        """Draw lines connecting the Rhombus centre to the centre of each edge.

        Args:
            ID (str):
                unique ID for the shape
            vertices (list):
                the Rhombus nodes as Points
            centre (Point):
                the centre of the Rhombus
            rotation (float):
                degrees anti-clockwise from horizontal "east"

        Notes:
            A perpendicular bisector ("perbis") of a chord is:
                A line passing through the center of circle such that it divides
                the chord into two equal parts and meets the chord at a right angle;
                for a polygon, each edge is effectively a chord.
        """
        # ---- set perbii props
        if self.perbii:
            perbii_dirs = tools.validated_directions(
                self.perbii,
                DirectionGroup.ORDINAL,
                "rhombus perbii",
            )
        else:
            perbii_dirs = []
        perbii_dict = self.calculate_perbii(centre=centre)
        pb_offset = self.unit(self.perbii_offset, label="perbii offset") or 0
        pb_length = (
            self.unit(self.perbii_length, label="perbii length")
            if self.perbii_length
            else self.radius
        )
        # ---- set perbii waves
        lkwargs = {}
        lkwargs["wave_style"] = self.kwargs.get("perbii_wave_style", None)
        lkwargs["wave_height"] = self.kwargs.get("perbii_wave_height", 0)
        # ---- draw perbii lines
        for key, a_perbii in perbii_dict.items():
            if self.perbii and key not in perbii_dirs:
                continue
            # points based on length of line, offset and the angle in degrees
            edge_pt = a_perbii.point
            if pb_offset is not None and pb_offset != 0:
                offset_pt = geoms.point_on_circle(centre, pb_offset, a_perbii.angle)
                end_pt = geoms.point_on_line(offset_pt, edge_pt, pb_length)
                # print(f'*** RHOMBUS {pb_angle=} {offset_pt=} {x_c=}, {y_c=}')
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
        # ---- style all perbii
        rotation_point = centre if rotation else None
        self.set_canvas_props(
            index=ID,
            stroke=self.perbii_stroke,
            stroke_width=self.perbii_stroke_width,
            stroke_ends=self.perbii_ends,
            dashed=self.perbii_dashed,
            dotted=self.perbii_dotted,
            rotation=rotation,
            rotation_point=rotation_point,
        )

    def draw_radii(self, cnv, ID, centre: Point, vertices: list, rotation: float = 0.0):
        """Draw line(s) connecting the Rhombus centre to a vertex.

        Args:
            ID (str):
                unique ID for the shape
            vertices (list):
                the Rhombus nodes as Points
            centre (Point):
                the centre of the Rhombus
            rotation (float):
                degrees anti-clockwise from horizontal "east"

        Note:
            * vertices start on left and are ordered anti-clockwise
        """
        # ---- set radii props
        _dirs = tools.validated_directions(
            self.radii, DirectionGroup.CARDINAL, "rhombus radii"
        )
        # ---- set radii waves
        lkwargs = {}
        lkwargs["wave_style"] = self.kwargs.get("radii_wave_style", None)
        lkwargs["wave_height"] = self.kwargs.get("radii_wave_height", 0)
        # ---- draw radii lines
        if "w" in _dirs:  # slope to the left
            draw_line(cnv, centre, vertices[0], shape=self, **lkwargs)
        if "s" in _dirs:  # slope DOWN
            draw_line(cnv, centre, vertices[1], shape=self, **lkwargs)
        if "e" in _dirs:  # slope to the right
            draw_line(cnv, centre, vertices[2], shape=self, **lkwargs)
        if "n" in _dirs:  # slope UP
            draw_line(cnv, centre, vertices[3], shape=self, **lkwargs)
        # ---- style all radiii
        rotation_point = centre if rotation else None
        self.set_canvas_props(
            index=ID,
            stroke=self.radii_stroke or self.stroke,
            stroke_width=self.radii_stroke_width or self.stroke_width,
            stroke_ends=self.radii_ends,
            dashed=self.radii_dashed,
            dotted=self.radii_dotted,
            rotation=rotation,
            rotation_point=rotation_point,
        )

    def draw_slices(self, cnv, ID, vertexes, centre: tuple, rotation=0):
        """Draw triangles inside the Rhombus

        Args:
            ID: unique ID
            vertexes: the Rhombus's nodes
            centre: the centre Point of the Rhombus
            rotation: degrees anti-clockwise from horizontal "east"
        """
        # ---- get slices color list from string
        if isinstance(self.slices, str):
            _slices = tools.split(self.slices.strip())
        else:
            _slices = self.slices
        # ---- validate slices color settings
        err = ("slices must be a list of colors - either 2 or 4",)
        if not isinstance(_slices, list):
            feedback(err, True)
        else:
            if len(_slices) not in [2, 3, 4]:
                feedback(err, True)
        slices_colors = [
            colrs.get_color(slcolor)
            for slcolor in _slices
            if not isinstance(slcolor, bool)
        ]
        # ---- draw 2 triangles
        if len(_slices) == 2:
            # left
            vertexes_left = [vertexes[1], vertexes[2], vertexes[3]]
            cnv.draw_polyline(vertexes_left)
            self.set_canvas_props(
                index=ID,
                stroke=self.slices_stroke or slices_colors[0],
                stroke_ends=self.slices_ends,
                stroke_transparency=self.slices_stroke_transparency,
                fill=slices_colors[0],
                transparency=self.slices_transparency,
                closed=True,
                rotation=rotation,
                rotation_point=self.centroid,
            )
            # right
            vertexes_right = [vertexes[0], vertexes[1], vertexes[3]]
            cnv.draw_polyline(vertexes_right)
            self.set_canvas_props(
                index=ID,
                stroke=self.slices_stroke or slices_colors[1],
                stroke_ends=self.slices_ends,
                stroke_transparency=self.slices_stroke_transparency,
                fill=slices_colors[1],
                transparency=self.slices_transparency,
                closed=True,
                rotation=rotation,
                rotation_point=self.centroid,
            )

        elif len(_slices) == 3 and _slices[2]:
            # top
            vertexes_top = [vertexes[0], vertexes[3], vertexes[2]]
            cnv.draw_polyline(vertexes_top)
            self.set_canvas_props(
                index=ID,
                stroke=self.slices_stroke or slices_colors[0],
                stroke_ends=self.slices_ends,
                stroke_transparency=self.slices_stroke_transparency,
                fill=slices_colors[0],
                transparency=self.slices_transparency,
                closed=True,
                rotation=rotation,
                rotation_point=self.centroid,
            )
            # bottom
            vertexes_btm = [vertexes[0], vertexes[1], vertexes[2]]
            cnv.draw_polyline(vertexes_btm)
            self.set_canvas_props(
                index=ID,
                stroke=self.slices_stroke or slices_colors[1],
                stroke_ends=self.slices_ends,
                stroke_transparency=self.slices_stroke_transparency,
                fill=slices_colors[1],
                transparency=self.slices_transparency,
                closed=True,
                rotation=rotation,
                rotation_point=self.centroid,
            )

        # ---- draw 4 triangles
        elif len(_slices) == 4:
            midpt = Point(centre[0], centre[1])
            vert_bl = [vertexes[0], midpt, vertexes[1]]
            vert_br = [vertexes[1], midpt, vertexes[2]]
            vert_tr = [vertexes[2], midpt, vertexes[3]]
            vert_tl = [vertexes[3], midpt, vertexes[0]]
            parts = [vert_tr, vert_br, vert_bl, vert_tl]  # order is important!
            for key, part in enumerate(parts):
                cnv.draw_polyline(part)
                self.set_canvas_props(
                    index=ID,
                    stroke=self.slices_stroke or slices_colors[key],
                    stroke_ends=self.slices_ends,
                    stroke_transparency=self.slices_stroke_transparency,
                    fill=slices_colors[key],
                    transparency=self.slices_transparency,
                    closed=True,
                    rotation=rotation,
                    rotation_point=self.centroid,
                )

    def draw(self, cnv=None, off_x=0, off_y=0, ID=None, **kwargs):
        """Draw a Rhombus (diamond) on a given canvas."""
        kwargs = self.kwargs | kwargs
        cnv = cnv if cnv else globals.canvas  # a new Page/Shape may now exist
        super().draw(cnv, off_x, off_y, ID, **kwargs)  # unit-based props
        centre = self._shape_centre  # shortcut
        # ---- calculated properties
        self.area = (self._u.width * self._u.height) / 2.0
        # ---- handle rotation
        rotation = kwargs.get("rotation", self.rotation)
        if rotation:
            self.centroid = muPoint(centre.x, centre.y)
            kwargs["rotation"] = rotation
            kwargs["rotation_point"] = self.centroid
        else:
            self.centroid = None
        # ---- draw rhombus
        self.vertexes = self._shape_vertexes  # used in base for draw_border
        # feedback(f'***Rhombus {x=} {y=} {self._shape_vertexes=}')
        cnv.draw_polyline(self._shape_vertexes)
        kwargs["closed"] = True
        self.set_canvas_props(cnv=cnv, index=ID, **kwargs)
        # ---- * draw slices
        if self.slices:
            self.draw_slices(cnv, ID, self._shape_vertexes, centre, rotation)
        # ---- * draw hatches
        if self.hatches_count or isinstance(self.hatches, list):
            self.side = math.sqrt(
                (self._u.width / 2.0) ** 2 + (self._u.height / 2.0) ** 2
            )
            self.draw_hatches(
                cnv,
                ID,
                centre,
                self.side,
                self._shape_vertexes,
                self.hatches_count,
                rotation,
            )
        # ---- * borders (override)
        if self.borders:
            if isinstance(self.borders, tuple):
                self.borders = [
                    self.borders,
                ]
            if not isinstance(self.borders, list):
                feedback('The "borders" property must be a list of sets or a set')
            for border in self.borders:
                self.draw_border(cnv, border, ID, **kwargs)
        # ---- * draw perbii
        if self.perbii:
            self.draw_perbii(cnv, ID, centre, self._shape_vertexes, rotation=rotation)
        # ---- * draw radii
        if self.radii:
            self.draw_radii(cnv, ID, centre, self._shape_vertexes, rotation=rotation)
        # ---- * draw radii_shapes
        if self.radii_shapes:
            self.draw_radii_shapes(
                cnv,
                self.radii_shapes,
                self._shape_vertexes,
                centre,
                direction_group=DirectionGroup.CARDINAL,
                rotation=rotation,
                rotated=self.radii_shapes_rotated,
            )
        # ---- * draw perbii_shapes
        if self.perbii_shapes:
            self.draw_perbii_shapes(
                cnv,
                perbii_shapes=self.perbii_shapes,
                vertexes=self._shape_vertexes,
                centre=centre,
                direction_group=DirectionGroup.ORDINAL,  # for the sides!
                rotation=rotation,
                rotated=self.perbii_shapes_rotated,
            )
        # ---- * centred shape (with offset)
        if self.centre_shape:
            if self.can_draw_centred_shape(self.centre_shape):
                self.centre_shape.draw(
                    _abs_cx=centre.x + self.unit(self.centre_shape_mx),
                    _abs_cy=centre.y + self.unit(self.centre_shape_my),
                )
        # ---- * centred shapes (with offsets)
        if self.centre_shapes:
            self.draw_centred_shapes(self.centre_shapes, centre.x, centre.y)
        # ---- * draw dot
        self.draw_dot(cnv, centre.x, centre.y)
        # ---- * draw cross
        self.draw_cross(
            cnv,
            centre.x,
            centre.y,
            rotation=kwargs.get("rotation"),
        )
        # ---- * draw text
        y_off = self._u.height / 2.0
        self.draw_heading(cnv, ID, centre.x, centre.y - y_off, **kwargs)
        self.draw_label(cnv, ID, centre.x, centre.y, **kwargs)
        self.draw_title(cnv, ID, centre.x, centre.y + y_off, **kwargs)


class SectorShape(BaseShape):
    """
    Sector on a given canvas.

    Note:
        * Sector can be referred to as a "slice" or "pie slice".
        * User supplies a "compass" angle i.e. degrees anti-clockwise from East;
          which determines the "width" of the sector at the circumference;
          default is 90°
        * User also supplies a start angle; where 0 corresponds to East,
          which determines the second point on the circumference;
          default is 0°
    """

    def __init__(self, _object=None, canvas=None, **kwargs):
        super().__init__(_object=_object, canvas=canvas, **kwargs)
        # ---- perform overrides
        self.radius = self.radius or self.diameter / 2.0
        if self.cx is None and self.x is None:
            feedback("Either provide x or cx for a Sector", True)
        if self.cy is None and self.y is None:
            feedback("Either provide y or cy for a Sector", True)
        if self.cx is not None and self.cy is not None:
            self.x = self.cx - self.radius
            self.y = self.cy - self.radius
        # feedback(f'*** Sector {self.cx=} {self.cy=} {self.x=} {self.y=}')
        # ---- calculate centre
        radius = self.unit(self.radius)  # changed aboveCross
        if self.row is not None and self.col is not None:
            self.x_c = self.col * 2.0 * radius + radius
            self.y_c = self.row * 2.0 * radius + radius
            # log.debug(f"{self.col=}, {self.row=}, {self.x_c=}, {self.y_c=}")
        elif self.cx is not None and self.cy is not None:
            self.x_c = self._u.cx
            self.y_c = self._u.cy
        else:
            self.x_c = self._u.x + radius
            self.y_c = self._u.y + radius
        # feedback(f'*** Sector {self.x_c=} {self.y_c=} {self.radius=}')

    @cached_property
    def geo(self) -> ShapeGeometry:
        """Geometry of Sector in user units."""
        _type = type(self)
        cntr = self._shape_centre
        cntr_u = self.as_point(cntr, self.units, cntr, self.rotation)
        return ShapeGeometry(
            # centre
            centre=cntr_u,
            center=cntr_u,
            c=cntr_u,
            # vertices
            # perbii
            # length
            # other
            # meta
            t=_type,
            type=_type,
            shapetype=_type,
            name=self.simple_name(self),
        )

    @cached_property
    def geometry(self) -> ShapeGeometry:
        """Geometry of Sector - alias for geo."""
        return self.geo

    @property  # do NOT cache because centre needs to be changed!
    def _shape_centre(self) -> Point:
        """Centre of Sector arc in points."""
        if self.use_abs_c:
            self.x_c = self._abs_cx
            self.y_c = self._abs_cy
        pt_c = Point(self.x_c + self._o.delta_x, self.y_c + self._o.delta_y)
        # ---- mid point in units
        pt_mid = geoms.point_on_circle(
            pt_c, self.unit(self.radius) / 2.0, self.angle_start
        )
        return pt_mid

    def draw(self, cnv=None, off_x=0, off_y=0, ID=None, **kwargs):
        """Draw a Sector on a given canvas."""
        cnv = cnv if cnv else globals.canvas  # a new Page/Shape may now exist
        super().draw(cnv, off_x, off_y, ID, **kwargs)  # unit-based props
        if self.use_abs_c:
            self.x_c = self._abs_cx
            self.y_c = self._abs_cy
        # ---- centre point of circle in units
        pt_c = Point(self.x_c + self._o.delta_x, self.y_c + self._o.delta_y)
        # ---- circumference/perimeter point in units
        pt_p = geoms.point_on_circle(pt_c, self.unit(self.radius), self.angle_start)
        # ---- centre point of arc in units
        pt_mid = geoms.point_on_circle(
            pt_c, self.unit(self.radius) / 2.0, self.angle_start
        )
        # ---- draw sector
        # feedback(
        #     f'***Sector: {pt_p=} {pt_c=} {self.angle_start=} {self.angle_width=}')
        cnv.draw_sector(  # anti-clockwise from pt_p; 90° default
            (pt_c.x, pt_c.y), (pt_p.x, pt_p.y), self.angle_width, fullSector=True
        )
        kwargs["closed"] = False
        self.set_canvas_props(cnv=cnv, index=ID, **kwargs)
        # ---- * draw text
        self.draw_heading(cnv, ID, pt_p.x, pt_p.y, **kwargs)
        self.draw_label(cnv, ID, pt_mid.x, pt_mid.y, **kwargs)
        self.draw_title(cnv, ID, pt_c.x, pt_c.y, **kwargs)


class ShapeShape(BasePolyShape):
    """
    Irregular polygon, based on a set of points, on a given canvas.
    """

    def __init__(self, _object=None, canvas=None, **kwargs):
        super().__init__(_object=_object, canvas=canvas, **kwargs)
        # overrides
        self.x = kwargs.get("x", kwargs.get("left", 0.0))
        self.y = kwargs.get("y", kwargs.get("bottom", 0.0))
        self.scaling = tools.as_float(kwargs.get("scaling", 1.0), "scaling")

    @property
    def shape_centre(self) -> Point:
        """Centre of PolyShape."""
        if self.cx and self.cy:
            return Point(self.cx, self.cy)
            x = self._u.cx + self._o.delta_x
            y = self._u.cy + self._o.delta_y
        return None

    @property
    def geo(self) -> ShapeGeometry:
        """Geometry of PolyShape in user units."""
        return ShapeGeometry()

    @property
    def geometry(self) -> ShapeGeometry:
        """Geometry of PolyShape - alias for geo."""
        return self.geo

    @property  # do NOT cache because centre needs to be changed!
    def _shape_centre(self) -> Point:
        """Centre of PolyShape in points."""
        if self.cx and self.cy:
            x = self._u.cx + self._o.delta_x
            y = self._u.cy + self._o.delta_y
            return Point(x, y)
        return None

    def draw(self, cnv=None, off_x=0, off_y=0, ID=None, **kwargs):
        """Draw an irregular polygon on a given canvas."""
        super().draw(cnv, off_x, off_y, ID, **kwargs)  # unit-based props
        cnv = cnv if cnv else globals.canvas  # a new Page/Shape may now exist
        # ---- set canvas
        self.set_canvas_props(index=ID)
        x_offset, y_offset = self.unit(self.x or 0.0), self.unit(self.y or 0.0)
        # ---- set vertices for point-based draw
        self.vertexes = self._shape_vertexes
        # ---- set line style
        lkwargs = {}
        lkwargs["wave_style"] = self.kwargs.get("wave_style", None)
        lkwargs["wave_height"] = self.kwargs.get("wave_height", 0.0)
        # ---- draw polyshape by vertices
        # feedback(f'***PolyShape{x=} {y=} {self.vertexes=}')
        if self.vertexes:
            for key, vertex in enumerate(self.vertexes):
                if key < len(self.vertexes) - 1:
                    draw_line(
                        cnv, vertex, self.vertexes[key + 1], shape=self, **lkwargs
                    )
                else:
                    draw_line(cnv, vertex, self.vertexes[0], shape=self, **lkwargs)
            kwargs["closed"] = True
            if kwargs.get("rounded"):
                kwargs["lineJoin"] = 1
            self.set_canvas_props(cnv=cnv, index=ID, **kwargs)
        # ---- draw polyshape by snail
        if self.snail:
            self.draw_snail(cnv=cnv, off_x=off_x, off_y=off_y, ID=ID, **kwargs)
            kwargs["closed"] = True
            self.set_canvas_props(cnv=cnv, index=ID, **kwargs)
        # ---- is there a centre?
        if self.cx and self.cy:
            x = self._u.cx + self._o.delta_x
            y = self._u.cy + self._o.delta_y
            # ---- * dot
            self.draw_dot(cnv, x, y)
            # ---- * cross
            self.draw_cross(cnv, x, y, rotation=kwargs.get("rotation"))
            # ---- * text
            self.draw_label(cnv, ID, x, y, **kwargs)


class SquareShape(RectangleShape):
    """
    Square on a given canvas.
    """

    def __init__(self, _object=None, canvas=None, **kwargs):
        super().__init__(_object=_object, canvas=canvas, **kwargs)
        # overrides to make a "square rectangle"
        # feedback(f'*** SQUARE {self.kwargs=}')
        if self.kwargs.get("side") and not self.kwargs.get("width"):
            self.width = self.side  # square
        if self.kwargs.get("side") and not self.kwargs.get("height"):
            self.height = self.side  # square
        if self.kwargs.get("width") and not self.kwargs.get("side"):
            self.side = self.width
        if self.kwargs.get("height") and not self.kwargs.get("side"):
            self.side = self.height
        # ---- RESET UNIT PROPS (last!)
        self.set_unit_properties()

    @property
    def geo(self) -> ShapeGeometry:
        """Geometry of Square in user units."""
        return super().geo  # via Rectangle

    @property
    def geometry(self) -> ShapeGeometry:
        """Geometry of Square - alias for geo."""
        return super().geometry  # via Rectangle

    @property  # do NOT cache because centre needs to be changed!
    def _shape_centre(self) -> Point:
        """Centre of Square in points."""
        return super()._shape_centre  # via Rectangle

    def draw(self, cnv=None, off_x=0, off_y=0, ID=None, **kwargs):
        """Draw a Square on a given canvas."""
        # feedback(f'@Square@ {self.label=} // {off_x=}, {off_y=} {kwargs=}')
        return super().draw(cnv, off_x, off_y, ID, **kwargs)


class StadiumShape(BaseShape):
    """
    Stadium ("pill") on a given canvas.
    """

    def __init__(self, _object=None, canvas=None, **kwargs):
        super().__init__(_object=_object, canvas=canvas, **kwargs)
        # check dimensions
        if self.kwargs.get("side") and (
            self.kwargs.get("height") or self.kwargs.get("width")
        ):
            feedback("Set either side OR height and width for a Stadium")
        if (
            self.kwargs.get("side")
            and not self.kwargs.get("height")
            and not self.kwargs.get("width")
        ):
            radii = math.sqrt(self.side**2 / 2.0)
            self.height, self.width = 2.0 * radii, 2.0 * radii
        elif self.kwargs.get("height") and self.kwargs.get("width"):
            self.side = math.sqrt((self.height / 2.0) ** 2 + (self.width / 2.0) ** 2)
        # overrides to centre shape
        self._centre = None
        if self.cx is not None and self.cy is not None:
            self.x = self.cx - self.width / 2.0
            self.y = self.cy - self.height / 2.0
            # feedback(f"*** STADIUM OldX:{x} OldY:{y} NewX:{self.x} NewY:{self.y}")
        # ---- RESET UNIT PROPS (last!)
        self.set_unit_properties()

    @property
    def geo(self) -> ShapeGeometry:
        """Geometry of Stadium in user units."""
        _type = type(self)
        cntr = self._shape_centre
        cntr_u = self.as_point(cntr, self.units, cntr, self.rotation)
        vtcs = self._shape_vertexes
        nw = self.as_point(vtcs[0], self.units, cntr, self.rotation)
        sw = self.as_point(vtcs[1], self.units, cntr, self.rotation)
        se = self.as_point(vtcs[2], self.units, cntr, self.rotation)
        ne = self.as_point(vtcs[3], self.units, cntr, self.rotation)
        # defaults
        n = geoms.fraction_along_line(nw, ne, 0.5)
        s = geoms.fraction_along_line(sw, se, 0.5)
        e = geoms.fraction_along_line(ne, se, 0.5)
        w = geoms.fraction_along_line(nw, sw, 0.5)
        # override defaults for curves
        area_n, area_s, area_e, area_w = 0.0, 0.0, 0.0, 0.0
        perim_n, perim_s, perim_e, perim_w = 0.0, 0.0, 0.0, 0.0
        _edges = tools.validated_directions(
            self.edges, DirectionGroup.CARDINAL, "stadium edges"
        )
        if "w" in _edges:
            w_o = geoms.fraction_along_line(vtcs[0], vtcs[1], 0.5)
            w_m = Point(w_o.x - self._u.height / 2.0, w_o.y)
            w = self.as_point(w_m, self.units, cntr, self.rotation)
            area_w = 0.5 * math.pi * (self.height / 2.0) ** 2
            perim_w = math.pi * self.height / 2.0 - self.height
        if "e" in _edges:
            e_o = geoms.fraction_along_line(vtcs[2], vtcs[3], 0.5)
            e_m = Point(e_o.x + self._u.height / 2.0, e_o.y)
            e = self.as_point(e_m, self.units, cntr, self.rotation)
            area_e = 0.5 * math.pi * (self.height / 2.0) ** 2
            perim_e = math.pi * self.height / 2.0 - self.height
        if "n" in _edges:
            n_o = geoms.fraction_along_line(vtcs[0], vtcs[3], 0.5)
            n_m = Point(n_o.x, n_o.y - self._u.width / 2.0)
            n = self.as_point(n_m, self.units, cntr, self.rotation)
            area_n = 0.5 * math.pi * (self.width / 2.0) ** 2
            perim_n = math.pi * self.width / 2.0 - self.width
        if "s" in _edges:
            s_o = geoms.fraction_along_line(vtcs[1], vtcs[2], 0.5)
            s_m = Point(s_o.x, s_o.y + self._u.width / 2.0)
            s = self.as_point(s_m, self.units, cntr, self.rotation)
            area_s = 0.5 * math.pi * (self.width / 2.0) ** 2
            perim_s = math.pi * self.width / 2.0 - self.width
        # values with possible rounding
        perim = (self.height + self.width) * 2
        perim += perim_n + perim_s + perim_e + perim_w
        area = self.height * self.width + area_n + area_s + area_e + area_w
        return ShapeGeometry(
            # centre
            centre=cntr_u,
            center=cntr_u,
            c=cntr_u,
            # vertices
            ne=ne,
            nw=nw,
            se=se,
            sw=sw,
            # perbii
            n=n,
            s=s,
            e=e,
            w=w,
            # length
            perimeter=perim,
            # other
            area=area,
            # meta
            t=_type,
            type=_type,
            shapetype=_type,
            name=self.simple_name(self),
        )

    @property
    def geometry(self) -> ShapeGeometry:
        """Geometry of Stadium - alias for geo."""
        return self.geo

    @property  # do NOT cache because centre needs to be changed!
    def _shape_centre(self) -> Point:
        """Get centre point of the Rectangle."""
        x, y = self.calculate_xy()
        if self.use_abs_c:
            x = self._abs_cx - self._u.width / 2.0
            y = self._abs_cy - self._u.height / 2.0
        x_d = x + self._u.width / 2.0
        y_d = y + self._u.height / 2.0
        return Point(x=x_d, y=y_d)

    @property  # must be able to change e.g. for layout
    def _shape_vertexes(self):
        """Vertices of Stadium in points."""
        x, y = self.calculate_xy()
        vertexes = [  # clockwise from top-left; relative to centre
            Point(x, y),
            Point(x, y + self._u.height),
            Point(x + self._u.width, y + self._u.height),
            Point(x + self._u.width, y),
        ]
        return vertexes

    def calculate_xy(self, **kwargs) -> tuple:
        """Calculate top-left point of Stadium."""
        # ---- adjust start
        if self.row is not None and self.col is not None:
            x = self.col * self._u.width + self._o.delta_x
            y = self.row * self._u.height + self._o.delta_y
        elif self.cx is not None and self.cy is not None:
            x = self._u.cx - self._u.width / 2.0 + self._o.delta_x
            y = self._u.cy - self._u.height / 2.0 + self._o.delta_y
        else:
            x = self._u.x + self._o.delta_x
            y = self._u.y + self._o.delta_y
        # ---- overrides for grid layout
        if self._abs_cx is not None and self._abs_cy is not None:
            cx = self._abs_cx
            cy = self._abs_cy
            x = cx - self._u.width / 2.0
            y = cy - self._u.height / 2.0
        return x, y

    def draw(self, cnv=None, off_x=0, off_y=0, ID=None, **kwargs):
        """Draw a Stadium on a given canvas."""
        kwargs = self.kwargs | kwargs
        cnv = cnv if cnv else globals.canvas  # a new Page/Shape may now exist
        super().draw(cnv, off_x, off_y, ID, **kwargs)  # unit-based props
        if "fill" in kwargs.keys():
            if kwargs.get("fill") is None:
                feedback("Cannot have no fill for a Stadium!", True)
        # ---- calculate centre of the shape
        x, y = self.calculate_xy(**kwargs)
        self._centre = self._shape_centre
        cx, cy = self._centre.x, self._centre.y
        # ---- handle rotation
        rotation = kwargs.get("rotation", self.rotation)
        if rotation:
            self.centroid = muPoint(cx, cy)
            kwargs["rotation"] = rotation
            kwargs["rotation_point"] = self.centroid
        # ---- vertices
        self.vertexes = self._shape_vertexes
        # feedback(f'*** Stad{len(self.vertexes)=}')
        # ---- edges
        _edges = tools.validated_directions(
            self.edges, DirectionGroup.CARDINAL, "stadium edges"
        )  # need curves on these edges
        self.vertexes.append(self.vertexes[0])
        # ---- draw rect fill only
        # feedback(f'***Stadium:Rect {x=} {y=} {self.vertexes=}')
        keys = copy.copy(kwargs)
        keys["stroke"] = None
        cnv.draw_polyline(self.vertexes)
        self.set_canvas_props(cnv=cnv, index=ID, **keys)
        # ---- draw stadium - lines or curves
        # radius_lr = self._u.height / 2.0
        radius_tb = self._u.width / 2.0
        for key, vertex in enumerate(self.vertexes):
            if key + 1 == len(self.vertexes):
                continue
            if key == 0 and "w" in _edges:
                midpt = geoms.fraction_along_line(vertex, self.vertexes[1], 0.5)
                cnv.draw_sector(
                    (midpt.x, midpt.y),
                    (self.vertexes[1].x, self.vertexes[1].y),
                    -180.0,
                    fullSector=False,
                )
            elif key == 2 and "e" in _edges:
                midpt = geoms.fraction_along_line(vertex, self.vertexes[3], 0.5)
                cnv.draw_sector(
                    (midpt.x, midpt.y),
                    (self.vertexes[3].x, self.vertexes[3].y),
                    -180.0,
                    fullSector=False,
                )
            elif key == 1 and "s" in _edges:
                midpt = geoms.fraction_along_line(vertex, self.vertexes[2], 0.5)
                cnv.draw_sector(
                    (midpt.x, midpt.y),
                    (self.vertexes[2].x, self.vertexes[2].y),
                    -180.0,
                    fullSector=False,
                )
            elif key == 3 and "n" in _edges:
                midpt = geoms.fraction_along_line(vertex, self.vertexes[0], 0.5)
                # TEST ONLY cnv.draw_circle((midpt.x, midpt.y), 1)
                cnv.draw_sector(
                    (midpt.x, midpt.y),
                    (self.vertexes[3].x, self.vertexes[3].y),
                    180.0,
                    fullSector=False,
                )
            else:
                vertex1 = self.vertexes[key + 1]
                cnv.draw_line((vertex.x, vertex.y), (vertex1.x, vertex1.y))

        kwargs["closed"] = False
        self.set_canvas_props(cnv=cnv, index=ID, **kwargs)

        # ---- centred shape (with offset)
        if self.centre_shape:
            if self.can_draw_centred_shape(self.centre_shape):
                self.centre_shape.draw(
                    _abs_cx=cx + self.unit(self.centre_shape_mx),
                    _abs_cy=cy + self.unit(self.centre_shape_my),
                )
        # ---- centred shapes (with offsets)
        if self.centre_shapes:
            self.draw_centred_shapes(self.centre_shapes, cx, cy)
        # ---- cross
        self.draw_cross(
            cnv,
            cx,
            cy,
            rotation=kwargs.get("rotation"),
        )
        # ---- dot
        self.draw_dot(cnv, cx, cy)
        # ---- text
        delta_top = radius_tb if "n" in _edges or "north" in _edges else 0.0
        delta_btm = radius_tb if "s" in _edges or "south" in _edges else 0.0
        self.draw_heading(
            cnv,
            ID,
            cx,
            cy - 0.5 * self._u.height - delta_top,
            **kwargs,
        )
        self.draw_label(cnv, ID, cx, cy, **kwargs)
        self.draw_title(
            cnv,
            ID,
            cx,
            cy + 0.5 * self._u.height + delta_btm,
            **kwargs,
        )


class StarShape(BaseShape):
    """
    Star on a given canvas.
    """

    def __init__(self, _object=None, canvas=None, **kwargs):
        super().__init__(_object=_object, canvas=canvas, **kwargs)
        self.vertexes_list = []

    @property
    def geo(self) -> ShapeGeometry:
        """Geometry of Star in user units."""
        _type = type(self)
        cntr = self._shape_centre
        cntr_u = self.as_point(cntr, self.units, cntr, self.rotation)
        radius = self._u.radius / self.units
        vtcs = self._shape_vertexes
        vtcs_user = [
            self.as_point(value, self.units, cntr, self.rotation) for value in vtcs
        ]
        return ShapeGeometry(
            # centre
            centre=cntr_u,
            center=cntr_u,
            c=cntr_u,
            # vertices
            v=vtcs_user,
            vertices=vtcs_user,
            # perbii
            # length
            radius=radius,
            r=radius,
            # other
            # meta
            t=_type,
            type=_type,
            shapetype=_type,
            name=self.simple_name(self),
        )

    @property
    def geometry(self) -> ShapeGeometry:
        """Geometry of Star - alias for geo."""
        return self.geo

    @property  # do NOT cache because centre needs to be changed!
    def _shape_centre(self) -> Point:
        # convert to using units
        x = self._u.x + self._o.delta_x
        y = self._u.y + self._o.delta_y
        # ---- overrides to centre the shape
        if self.use_abs_c:
            x = self._abs_cx
            y = self._abs_cy
        elif self.cx is not None and self.cy is not None:
            x = self._u.cx + self._o.delta_x
            y = self._u.cy + self._o.delta_y
        return Point(x, y)

    @property  # must be able to change e.g. for layout
    def _shape_vertexes(self) -> tuple:
        """Calculate vertices of Star

        Returns:
            list of all 'ray' (outer) vertices
        """
        _, self.vertices = self.get_vertexes()
        return self.vertices

    def get_vertexes(self) -> tuple:
        """Calculate vertices of Star

        Returns:
            tuple:
                list of all vertices; list of 'ray' (outer) vertices
        """
        center = self._shape_centre
        outer_vertices, all_vertices = [], []
        inner = self.inner_fraction or 0.5
        inner_radius = self._u.radius * inner
        gap = 360.0 / self.rays
        angles = support.steps(90, 450, gap)
        for index, angle in enumerate(angles):
            _angle = angle
            angle = _angle - 360.0 if _angle > 360.0 else _angle
            if index == 0:
                start_angle = angle
            else:
                if round(start_angle, 3) == round(angle, 3):
                    break  # avoid a repeat
            outer_vertices.append(geoms.point_on_circle(center, self._u.radius, angle))
            all_vertices.append(geoms.point_on_circle(center, self._u.radius, angle))
            all_vertices.append(
                geoms.point_on_circle(center, inner_radius, angle + gap / 2.0)
            )
        return list(reversed(all_vertices)), list(reversed(outer_vertices))

    @property
    def _shape_vertexes_named(self):
        """Get named (by number) vertices for Star."""
        vertices = self._shape_vertexes  # these are only outer vertices!
        vertex_dict = {}
        for key, vertex in enumerate(vertices):
            _vertex = Vertex(
                point=vertex,
                direction=key + 1,
            )
            vertex_dict[key + 1] = _vertex
        return vertex_dict

    def draw_radii(self, cnv, ID, rotation: float, all_vertexes: list):
        """Draw radius lines from the centre to the inner and outer vertices.

        Args:
            rotation (float):
                degrees of rotation of Star
            all_vertexes (list):
                outer- and inner- Points used to draw Star
        """
        _center = self._shape_centre
        centre = muPoint(_center.x, _center.y)
        # ---- set radii styles
        lkwargs = {}
        lkwargs["wave_style"] = self.kwargs.get("radii_wave_style", None)
        lkwargs["wfave_height"] = self.kwargs.get("radii_wave_height", 0)
        for diam_pt in all_vertexes:
            x_start, y_start = _center.x, _center.y
            x_end, y_end = diam_pt.x, diam_pt.y
            # ---- draw the radii line
            draw_line(cnv, (x_start, y_start), (x_end, y_end), shape=self, **lkwargs)
        # ---- style radii lines
        self.set_canvas_props(
            index=ID,
            stroke=self.radii_stroke,
            stroke_width=self.radii_stroke_width,
            stroke_ends=self.radii_ends,
            dashed=self.radii_dashed,
            dotted=self.radii_dotted,
            rotation=rotation,
            rotation_point=centre,
        )

    def draw_slices(self, cnv, ID, centre: Point, vertexes: list, rotation=0):
        """Draw two triangles on each arm of Star

        Args:
            ID: unique ID
            vertexes: list of Star's vertices as Points
            centre: the centre Point of the Star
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
        # ---- draw pair of triangles per arm
        sid = 0
        for idx in range(0, len(vertexes) - 1, 2):
            if sid > len(slices_colors) - 1:
                sid = 0  # reuse slice colors
            # trailing
            trail_id = idx - 1 if idx > 0 else len(vertexes) - 1
            vertexes_slice = [vertexes[idx], centre, vertexes[trail_id]]
            cnv.draw_polyline(vertexes_slice)
            self.set_canvas_props(
                index=ID,
                stroke=self.slices_stroke or slices_colors[sid],
                stroke_width=0.01,  # self.slices_stroke_width or 0.01,
                stroke_ends=self.slices_ends,
                stroke_transparency=self.slices_stroke_transparency,
                fill=slices_colors[sid],
                transparency=self.slices_transparency,
                closed=True,
                rotation=rotation,
                rotation_point=muPoint(centre[0], centre[1]),
            )
            sid += 1
            # leading
            if sid > len(slices_colors) - 1:
                sid = 0  # reuse slice colors
            vertexes_slice = [vertexes[idx], centre, vertexes[idx + 1]]
            cnv.draw_polyline(vertexes_slice)
            self.set_canvas_props(
                index=ID,
                stroke=self.slices_stroke or slices_colors[sid],
                stroke_width=0.01,  # self.slices_stroke_width or 0.01,
                stroke_ends=self.slices_ends,
                stroke_transparency=self.slices_stroke_transparency,
                fill=slices_colors[sid],
                transparency=self.slices_transparency,
                closed=True,
                rotation=rotation,
                rotation_point=muPoint(centre[0], centre[1]),
            )
            sid += 1

    def draw(self, cnv=None, off_x=0, off_y=0, ID=None, **kwargs):
        """Draw a Star on a given canvas."""
        super().draw(cnv, off_x, off_y, ID, **kwargs)  # unit-based props
        cnv = cnv if cnv else globals.canvas  # a new Page/Shape may now exist
        # ---- validate
        if self.rays < 3:
            feedback("Cannot draw a Star with less than 3 rays!", True)
        self.centre = self._shape_centre
        # calc - assumes x and y are the centre!
        radius = self._u.radius
        # ---- set canvas
        self.set_canvas_props(index=ID)
        # ---- handle rotation
        rotation = kwargs.get("rotation", self.rotation)
        if rotation:
            self.centroid = muPoint(self.centre.x, self.centre.y)
            kwargs["rotation"] = rotation
            kwargs["rotation_point"] = self.centroid
        # ---- draw star
        if self.inner_fraction > 1 or self.inner_fraction < 0:
            feedback(
                "The inner_fraction must be greater than 0 and less than 1"
                f' (not "{self.inner_fraction}"',
                True,
            )
        self.vertexes_list, self.vertices = self.get_vertexes()
        # feedback(f'***Star {self.vertexes_list=}')
        cnv.draw_polyline(self.vertexes_list)
        kwargs["closed"] = True
        self.set_canvas_props(cnv=cnv, index=ID, **kwargs)
        # ---- draw centre shape (with offset)
        if self.centre_shape:
            if self.can_draw_centred_shape(self.centre_shape):
                self.centre_shape.draw(
                    _abs_cx=self.centre.x + self.unit(self.centre_shape_mx),
                    _abs_cy=self.centre.y + self.unit(self.centre_shape_my),
                )
        # ---- draw slieces
        if self.slices:
            self.draw_slices(
                cnv,
                ID,
                self.centre,
                self.vertexes_list,
                rotation=rotation,
            )
        # ---- draw radii
        if self.show_radii:
            self.draw_radii(cnv, ID, rotation, self.vertexes_list)
        # ---- draw centre shapes (with offsets)
        if self.centre_shapes:
            self.draw_centred_shapes(self.centre_shapes, self.centre.x, self.centre.y)
        # ---- draw vertex shapes
        if self.vertex_shapes:
            self.draw_vertex_shapes(
                self.vertex_shapes,
                self.vertices,
                self.centre,
                self.vertex_shapes_rotated,
            )
        # ---- dot
        self.draw_dot(cnv, self.centre.x, self.centre.y)
        # ---- cross
        self.draw_cross(
            cnv, self.centre.x, self.centre.y, rotation=kwargs.get("rotation")
        )
        # ---- text
        self.draw_heading(cnv, ID, self.centre.x, self.centre.y - radius, **kwargs)
        self.draw_label(cnv, ID, self.centre.x, self.centre.y, **kwargs)
        self.draw_title(cnv, ID, self.centre.x, self.centre.y + radius, **kwargs)


class StarLineShape(BaseShape):
    """
    Star made of line on a given canvas.
    """

    def __init__(self, _object=None, canvas=None, **kwargs):
        super().__init__(_object=_object, canvas=canvas, **kwargs)
        self.vertexes_list = []

    @property  # do NOT cache because centre needs to be changed!
    def _shape_centre(self) -> Point:
        """Calculate centre Point of StarLine"""
        # convert to using units
        x = self._u.x + self._o.delta_x
        y = self._u.y + self._o.delta_y
        # ---- overrides to centre the shape
        if self.use_abs_c:
            x = self._abs_cx
            y = self._abs_cy
        elif self.cx is not None and self.cy is not None:
            x = self._u.cx + self._o.delta_x
            y = self._u.cy + self._o.delta_y
        return Point(x=x, y=y)

    @property  # must be able to change e.g. for layout
    def _shape_vertexes(self):
        """Calculate vertices of StarLine"""
        vertices = []
        centre = self._shape_centre
        x, y = centre.x, centre.y
        radius = self._u.radius
        vertices.append(muPoint(x, y + radius))
        angle = (2 * math.pi) * 2.0 / 5.0
        start_angle = math.pi / 2.0
        log.debug("Start # self.vertices:%s", self.vertices)
        for vertex in range(self.vertices - 1):
            next_angle = angle * (vertex + 1) + start_angle
            x_1 = x + radius * math.cos(next_angle)
            y_1 = y + radius * math.sin(next_angle)
            vertices.append(muPoint(x_1, y_1))
        return vertices

    def draw(self, cnv=None, off_x=0, off_y=0, ID=None, **kwargs):
        """Draw a StarLine on a given canvas."""
        super().draw(cnv, off_x, off_y, ID, **kwargs)  # unit-based props
        cnv = cnv if cnv else globals.canvas  # a new Page/Shape may now exist
        self.centre = self._shape_centre
        # calc - assumes x and y are the centre!
        radius = self._u.radius
        # ---- set canvas
        self.set_canvas_props(index=ID)
        # ---- handle rotation
        rotation = kwargs.get("rotation", self.rotation)
        if rotation:
            self.centroid = muPoint(self.centre.x, self.centre.y)
            kwargs["rotation"] = rotation
            kwargs["rotation_point"] = self.centroid
        # ---- draw starline
        # feedback(f'***StarLine {x=} {y=} {self.vertexes_list=}')
        self.vertexes_list = self._shape_vertexes
        cnv.draw_polyline(self.vertexes_list)
        kwargs["closed"] = True
        self.set_canvas_props(cnv=cnv, index=ID, **kwargs)
        # ---- dot
        self.draw_dot(cnv, self.centre.x, self.centre.y)
        # ---- cross
        self.draw_cross(
            cnv, self.centre.x, self.centre.y, rotation=kwargs.get("rotation")
        )
        # ---- text
        self.draw_heading(cnv, ID, self.centre.x, self.centre.y - radius, **kwargs)
        self.draw_label(cnv, ID, self.centre.x, self.centre.y, **kwargs)
        self.draw_title(cnv, ID, self.centre.x, self.centre.y + radius, **kwargs)


class TextShape(BaseShape):
    """
    Text on a given canvas.
    """

    def __init__(self, _object=None, canvas=None, **kwargs):
        super().__init__(_object=_object, canvas=canvas, **kwargs)
        # feedback(f'*** Text init {self.kwargs=}')
        self.height_used = None
        if self.kwargs.get("cx") and self.kwargs.get("cy"):
            self.x = self.kwargs.get("cx")
            self.y = self.kwargs.get("cy") - self.points_to_value(self.font_size)
        self.grid = self._commons("grid") or kwargs.get("grid") or None
        self.data = self._commons("data") or kwargs.get("data") or None
        # ---- RESET UNIT PROPS (last!)
        self.set_unit_properties()

    def __call__(self, *args, **kwargs):
        """do something when I'm called"""
        log.debug("calling TextShape...")

    @property
    def geo(self) -> ShapeGeometry:
        """Geometry of Text in user units."""
        _type = type(self)
        cntr_u, perim, radius, area = None, None, None, None
        n, s, e, w, ne, nw, se, sw = None, None, None, None, None, None, None, None
        cntr = self._shape_centre
        if cntr:
            cntr_u = self.as_point(cntr, self.units, cntr, self.rotation)
            area = self.height * self.width
            radius = (
                math.hypot(self.height, self.width)
                if self.height == self.width
                else None
            )
            perim = (self.height + self.width) * 2
            vtcs = self._shape_vertexes
            if vtcs:
                ne = self.as_point(vtcs[0], self.units, cntr, self.rotation)
                se = self.as_point(vtcs[1], self.units, cntr, self.rotation)
                sw = self.as_point(vtcs[2], self.units, cntr, self.rotation)
                nw = self.as_point(vtcs[3], self.units, cntr, self.rotation)
                n = geoms.fraction_along_line(nw, ne, 0.5)
                s = geoms.fraction_along_line(sw, se, 0.5)
                e = geoms.fraction_along_line(ne, se, 0.5)
                w = geoms.fraction_along_line(nw, sw, 0.5)
        return ShapeGeometry(
            # centre
            centre=cntr_u,
            center=cntr_u,
            c=cntr_u,
            # vertices
            ne=ne,
            nw=nw,
            se=se,
            sw=sw,
            # perbii
            n=n,
            s=s,
            e=e,
            w=w,
            # length
            perimeter=perim,
            radius=radius,
            r=radius,
            # other
            area=area,
            # meta
            t=_type,
            type=_type,
            shapetype=_type,
            name=self.simple_name(self),
        )

    @property
    def geometry(self) -> ShapeGeometry:
        """Geometry of Text - alias for geo."""
        return self.geo

    @property  # do NOT cache because centre needs to be changed!
    def _shape_centre(self) -> Point:
        """Centre of Text in points."""
        ux = (self._u.x,)
        uy = (self._u.y,)
        x, y = self.calculate_xy(ux, uy)
        height, width = 0, 0
        if self.height:
            height = self._u.height
        if self.width:
            width = self._u.width
        if height and width:
            # ---- overrides for grid layout
            if self.use_abs_c:
                x = self._abs_cx - self._u.width / 2.0
                y = self._abs_cy - self._u.height / 2.0
            x_d = x + self._u.width / 2.0  # centre
            y_d = y + self._u.height / 2.0  # centre
            return Point(x_d, y_d)
        return None

    @property  # must be able to change e.g. for layout
    def _shape_vertexes(self):
        """Vertices of Text in points."""
        centre = self._shape_centre
        if centre:
            cx, cy = centre.x, centre.y  # shortcuts
            hh, hw = self._u.height / 2.0, self._u.width / 2.0
            vertices = []
            vertices.append(Point(cx + hw, cy - hh))  # ne
            vertices.append(Point(cx + hw, cy + hh))  # se
            vertices.append(Point(cx - hw, cy + hh))  # sw
            vertices.append(Point(cx - hw, cy - hh))  # nw
            return vertices
        return None

    def calculate_xy(self, ux, uy, **kwargs):
        """Start point of Text in points."""
        # ---- convert to using units
        x_t = ux + self._o.delta_x
        y_t = uy + self._o.delta_y
        # ---- overrides if shape centred
        if self.use_abs_c:
            x_t = self._abs_cx
            y_t = self._abs_cy  # + self.font_size / 2.0
            self.align = "centre"  # NB otherwise base.draw_multi_string() will shift x
            self.valign = "centre"
        # ---- override if offpage (used for e.g. cards to calculate height_used)
        if kwargs.get("offpage"):
            x_t = 1e6
            y_t = 1e6
        return x_t, y_t

    def draw_text(
        self,
        cnv: object = None,
        the_text: str = "",
        height: float = 0.0,
        width: float = 0.0,
        x_t: float = 0.0,
        y_t: float = 0.0,
        ID: int = None,
        use_align: bool = True,
        **kwargs,
    ):
        """Draw a single piece of Text on the canvas.

        Args:
            cnv ():
            the_text (str): the text string to draw
            height (float): the height of the box around the text
            width (float): the width of the box around the text
            x_t (float): the left start positon of the text
            y_t (float): the top start positon of the text
            use_align (bool): if False, do NOT move text based on alignments
        """

        # ---- overrides for the_text / text value
        _locale = kwargs.get("locale", None)
        if _locale:
            the_text = tools.eval_template(the_text, _locale)
        _text = self.textify(index=ID, text=the_text)
        # feedback(f'*** Text {ID=} {_locale=} {the_text=} {_text=}', False)
        if _text is None or _text == "":
            feedback("No text supplied for the Text shape!", False, True)
            return
        _text = str(_text)  # card data could be numeric
        if "\\u" in _text:
            _text = codecs.decode(_text, "unicode_escape")

        # ---- validations
        if self.transform is not None:
            _trans = _lower(self.transform)
            if _trans in ["u", "up", "upper", "uppercase"]:
                _text = _text.upper()
            elif _trans in ["l", "low", "lower", "lowercase"]:
                _text = _text.lower()
            elif _trans in [
                "c",
                "capitalise",
                "capitalize",
                "t",
                "title",
                "titlecase",
                "titlelise",
                "titlelize",
            ]:
                _text = _text.title()
            else:
                feedback(f"The transform {self.transform} is unknown.", False, True)

        # ---- rectangle for text
        current_page = globals.doc_page
        rect = muRect(x_t, y_t, x_t + width, y_t + height)
        if self.box_stroke or self.box_fill or self.box_dashed or self.box_dotted:
            rkwargs = copy.copy(kwargs)
            rkwargs["fill"] = self.box_fill
            rkwargs["stroke"] = self.box_stroke
            rkwargs["stroke_width"] = self.box_stroke_width or self.stroke_width
            rkwargs["stroke_transparency"] = self.box_stroke_transparency
            rkwargs["dashed"] = self.box_dashed
            rkwargs["dotted"] = self.box_dotted
            rkwargs["transparency"] = self.box_transparency
            pymu_props = tools.get_pymupdf_props(**rkwargs)
            globals.doc_page.draw_rect(
                rect,
                width=pymu_props.width,
                color=pymu_props.color,
                fill=pymu_props.fill,
                lineCap=pymu_props.lineCap,
                dashes=pymu_props.dashes,
                fill_opacity=pymu_props.fill_opacity,
                stroke_opacity=pymu_props.stroke_opacity,
            )
            # self.set_canvas_props(cnv=cnv, index=ID, **rkwargs)

        # ---- WRAP text
        if self.wrap:
            # insert_textbox(
            #     rect, buffer, *, fontsize=11, fontname='helv', fontfile=None,
            #     set_simple=False, encoding=TEXT_ENCODING_LATIN, color=None, fill=None,
            #     render_mode=0, miter_limit=1, border_width=1, expandtabs=8,
            #     align=TEXT_ALIGN_LEFT, rotate=0, lineheight=None, morph=None,
            #     stroke_opacity=1, fill_opacity=1, oc=0)
            def _measure_unused_height():
                temp_pdf = pymupdf.open()
                temp_page = temp_pdf.new_page(width=rect.width, height=rect.height)
                temp_page.insert_textbox(temp_page.rect, _text, **keys)
                blocks = temp_page.get_text("blocks")
                if len(blocks) == 0:
                    return rect.height
                last_y = blocks[-1][3]
                unused_height = temp_page.rect.y1 - last_y
                return unused_height

            if self.valign:
                if _lower(self.valign) in ["top", "t"]:
                    self.valign = "top"
                elif _lower(self.valign) in ["centre", "center", "c", "middle", "m"]:
                    self.valign = "centre"
                elif _lower(self.valign) in ["bottom", "b"]:
                    self.valign = "bottom"
            if self.rotation is None or self.rotation == 0:
                text_rotation = 0
            else:
                text_rotation = self.rotation // 90 * 90  # multiple of 90 for HTML/Box
            # text styles
            # https://pymupdf.readthedocs.io/en/latest/page.html#Page.insert_htmlbox
            # https://pymupdf.readthedocs.io/en/latest/shape.html#Shape.insert_textbox
            try:
                keys = self.text_properties(string=_text, **kwargs)
                keys["rotate"] = text_rotation
                # feedback(f'*** Text WRAP {kwargs=}=> \n{keys=} \n{rect=} \n{_text=}')
                if self.run_debug:
                    globals.doc_page.draw_rect(
                        rect, color=self.debug_color, dashes="[1 2] 0"
                    )
                keys["fontname"] = keys["mu_font"]
                keys.pop("mu_font")
                _height_left = _measure_unused_height()
                if use_align and self.valign:
                    if self.valign in ["c", "centre", "center", "bottom", "b"]:
                        _offset = (
                            _height_left
                            if self.valign in ["bottom", "b"]
                            else _height_left / 2
                        )
                        rect.y0 += _offset
                        rect.y1 += _offset
                current_page.insert_textbox(rect, _text, **keys)  # pts
                self.height_used = self.height - self.points_to_value(_height_left)
                # feedback(f"\n*** Text WRAP {_height_left=}  {self.height_used=}")
                if _height_left < 0:
                    feedback(f'Text "{_text}" overflowed the available space!', True)
            except ValueError as err:
                feedback(f"Cannot create Text! - {err}", True)
            except IOError as err:
                _err = str(err)
                cause, thefile = "", ""
                if "caused exception" in _err:
                    cause = (
                        _err.split("caused exception", maxsplit=1)[0]
                        .strip("\n")
                        .strip(" ")
                    )
                    cause = f" in {cause}"
                if "Cannot open resource" in _err:
                    thefile = _err.split("Cannot open resource")[1].strip("\n")
                    thefile = f" - unable to open or find {thefile}"
                msg = f"Cannot create Text{thefile}{cause}"
                feedback(msg, True, True)

        # ---- HTML text
        elif self.html or self.style:
            # insert_htmlbox(rect, text, *, css=None, scale_low=0,
            #   archive=None, rotate=0, oc=0, opacity=1, overlay=True)
            keys = {}
            try:
                keys["opacity"] = colrs.get_opacity(self.transparency)
                _font_name = self.font_name.replace(" ", "-")
                if not fonts.builtin_font(self.font_name):  # local check
                    _, _path, _ = tools.get_font_file(self.font_name)
                keys["css"] = globals.css
                if self.style:
                    _text = f'<div style="{self.style}">{_text}</div>'
                else:
                    # create a wrapper for the text
                    css_style = []
                    if self.font_name:
                        css_style.append(f"font-family: {_font_name};")
                    if self.font_size:
                        css_style.append(f"font-size: {self.font_size}px;")
                    if self.stroke:
                        if isinstance(self.stroke, tuple):
                            _stroke = colrs.rgb_to_hex(self.stroke)
                        else:
                            _stroke = self.stroke
                        css_style.append(f"color: {_stroke};")
                    if self.align:
                        if _lower(self.align) in ["centre", "center", "c"]:
                            self.align = "center"
                        css_style.append(f"text-align: {self.align};")
                    styling = " ".join(css_style)
                    _text = f'<div style="{styling}">{_text}</div>'

                script_dir = os.path.dirname(os.path.abspath(sys.argv[0]))
                # NOTE - this add stores ALL filenames in the subarchives dict
                # {'_subarchives': [{'fmt': 'dir', 'entries': ['foo.png', ...
                globals.archive.add(script_dir)  # append "current" to use img in HTML
                globals.archive.add(".")  # append "current" to use img in HTML
                keys["archive"] = globals.archive
                # feedback(f'*** Text HTML {keys=} {rect=} {_text=} {keys=}')
                if self.run_debug:
                    globals.doc_page.draw_rect(
                        rect, color=self.debug_color, dashes="[1 2] 0"
                    )
                # image placeholders => <img> tags
                _text = tools.html_img(_text)
                # glyph placeholders => <span> tags with font style
                try:
                    icon_font = globals.base.icon_font_name
                    icon_size = globals.base.icon_font_size
                except Exception:
                    icon_font = "Helvetica"
                _text = tools.html_glyph(_text, icon_font, icon_size)
                _height_left, _success = current_page.insert_htmlbox(
                    rect, _text, **keys
                )
                self.height_used = self.height - self.points_to_value(_height_left)
                # feedback(f"\n*** Text HTML {_height_left=}  {self.height_used=}")
            except ValueError as err:
                feedback(f"Cannot create Text - {err}", True)

        # ---- PLAIN Text string
        else:
            keys = {}
            keys["rotation"] = self.rotation
            if self.use_abs_c:
                keys["absolute"] = True
            # if not use_align:
            #     kwargs['valign'] = None
            #     self.valign = None
            # feedback(f"\n*** Text PLAIN {_text=} {x_t=} {y_t=}")
            # breakpoint()
            self.draw_multi_string(
                cnv,
                x_t,
                y_t,
                _text,
                **{**kwargs, **keys},
            )  # use morph to rotate
            # TODO - calculate self.height_used

    def draw(self, cnv=None, off_x=0, off_y=0, ID=None, **kwargs):
        """Draw Text on a given canvas.

        Args:
            cnv: PyMuPDF page canvas
            off_x: offset from left
            off_y: offset from top
            ID: identifier

        Note:
            * Any text in a Template should already have been rendered by
              base.handle_custom_values()
            * Wrap and HTML text boxes set `height_used` in user units
            * If offpage=True in kwargs, then draw text waaay off the page!
        """
        from protograf.shapes.layouts import TableShape

        # feedback(f'*** Text {ID=} {self.text=}')
        kwargs = self.kwargs | kwargs
        cnv = cnv if cnv else globals.canvas  # a new Page/Shape may now exist
        super().draw(cnv, off_x, off_y, ID, **kwargs)  # unit-based props
        # ---- text rotation set by draw()
        self.rotation = kwargs.get("rotation", self.rotation)
        # ---- set canvas
        self.set_canvas_props(index=ID)
        if (self.text is None or self.text == "") and not self.data:
            feedback("No text supplied for the Text shape!", False, True)
            return

        # ---- load data for grid display
        grid_data = None
        if self.data:
            if isinstance(self.data, (list, tuple)):
                grid_data = self.data
            elif isinstance(self.data, str):
                grid_data = loadr.load_csv(self.data)
            else:
                feedback(
                    "Text data must be sourced from a CSV, by filename, or as list-of-lists",
                    True,
                    True,
                )
        if self.grid and not isinstance(self.grid, TableShape):
            feedback("Text grid must be a protograf Table", True, True)

        # ---- grid-based text
        if self.grid and grid_data:  # list-of-lists of Text
            # print(f"&&& Text Grid {self.grid=} {self.align=} {self.valign=}")
            kwargs.pop("width", None)
            kwargs.pop("height", None)
            padding = 0
            try:
                padding = self.grid.padding  # will work for TableShape
            except AttributeError:
                pass
            for row_num, row in enumerate(grid_data):
                for col_num, item in enumerate(row):
                    col_alpha = tools.as_excel(col_num + 1, False)
                    cell_id = f"{col_alpha}{row_num + 1}"
                    cell_geo = getattr(self.grid, cell_id)
                    if not cell_geo:
                        feedback(
                            f'"{cell_id}" is not available in the Table; check available rows and columns',
                            True,
                            True,
                        )
                    # ---- * alignments
                    match self.align:
                        case "left" | "l":
                            x_t = (
                                cell_geo.w.x + self.margin_left + padding
                            ) * globals.units
                        case "centre" | "center" | "c" | None:
                            x_t = (cell_geo.c.x + self.margin_left) * globals.units
                        case "right" | "r":
                            x_t = (
                                cell_geo.e.x + self.margin_left - padding
                            ) * globals.units
                        case _:
                            feedback(
                                f'Unable to use a Text align of "{self.align}".',
                                True,
                                True,
                            )
                    match self.valign:
                        case "top" | "t":
                            y_t = (
                                cell_geo.n.y + self.margin_top + padding
                            ) * globals.units + self.font_size * (2 / 3)
                        case "middle" | "m" | "centre" | "center" | "c" | None:
                            y_t = (
                                cell_geo.c.y + self.margin_top
                            ) * globals.units - self.font_size * (1 / 10)
                        case "bottom" | "b":
                            y_t = (
                                cell_geo.s.y + self.margin_top - padding
                            ) * globals.units
                        case _:
                            feedback(
                                f'Unable to use a Text valign of "{self.valign}".',
                                True,
                                True,
                            )
                    # ---- * HTML or box text: top-let
                    if self.style or self.html or self.wrap:
                        x_t = (cell_geo.w.x + self.margin_left) * globals.units
                        y_t = (cell_geo.n.y + self.margin_top) * globals.units
                    # ---- * draw
                    self.draw_text(
                        cnv=cnv,
                        the_text=str(item),
                        height=cell_geo.height * globals.units,
                        width=cell_geo.width * globals.units,
                        x_t=x_t,
                        y_t=y_t,
                        ID=ID,
                        use_align=False,  # already set by above
                        **kwargs,
                    )
        # ---- simple text
        else:  # Plain Old Text
            height, width = 0, 0
            if self.height:
                kwargs.pop("height", None)
                height = self._u.height
            if self.width:
                kwargs.pop("width", None)
                width = self._u.width
            x_t, y_t = self.calculate_xy(ux=self._u.x, uy=self._u.y, **kwargs)
            self.draw_text(
                cnv=cnv,
                the_text=self.text,
                height=height,
                width=width,
                x_t=x_t,
                y_t=y_t,
                ID=ID,
                **kwargs,
            )


class TrapezoidShape(BaseShape):
    """
    Trapezoid on a given canvas.
    """

    def __init__(self, _object=None, canvas=None, **kwargs):
        """."""
        super().__init__(_object=_object, canvas=canvas, **kwargs)
        if self.top >= self.width:
            feedback("The top cannot be longer than the width!", True)
        self.delta_width = self._u.width - self._u.top
        # overrides to centre shape
        if self.cx is not None and self.cy is not None:
            self.x = self.cx - self.width / 2.0
            self.y = self.cy - self.height / 2.0

    @property
    def geo(self) -> ShapeGeometry:
        """Geometry of Trapezoid in user units."""
        _type = type(self)
        cntr = self._shape_centre
        cntr_u = self.as_point(cntr, self.units, cntr, self.rotation)
        vtcs = self._shape_vertexes
        nw = self.as_point(vtcs[0], self.units, cntr, self.rotation)
        sw = self.as_point(vtcs[1], self.units, cntr, self.rotation)
        se = self.as_point(vtcs[2], self.units, cntr, self.rotation)
        ne = self.as_point(vtcs[3], self.units, cntr, self.rotation)
        perim = (self.height + self.width) * 2
        area = self.height * self.width
        return ShapeGeometry(
            # centre
            centre=cntr_u,
            center=cntr_u,
            c=cntr_u,
            # vertices
            ne=ne,
            nw=nw,
            se=se,
            sw=sw,
            # perbii
            n=geoms.fraction_along_line(nw, ne, 0.5),
            s=geoms.fraction_along_line(sw, se, 0.5),
            e=geoms.fraction_along_line(ne, se, 0.5),
            w=geoms.fraction_along_line(nw, sw, 0.5),
            # length
            perimeter=perim,
            # other
            area=area,
            # meta
            t=_type,
            type=_type,
            shapetype=_type,
            name=self.simple_name(self),
        )

    @property
    def geometry(self) -> ShapeGeometry:
        """Geometry of Trapezoid - alias for geo."""
        return self.geo

    @property  # do NOT cache because centre needs to be changed!
    def _shape_centre(self) -> Point:
        """Centre of Trapezoid in points."""
        cx, cy, x, y = self.calculate_xy()
        sign = -1 if self.flip and _lower(self.flip) in ["s", "south"] else 1
        x_d, y_d = x + self._u.width / 2.0, y + sign * self._u.height / 2.0
        return Point(x_d, y_d)

    def calculate_area(self):
        """Calculate area of Trapezoid."""
        return self._u.top * self._u.height + 2.0 * self.delta_width * self._u.height

    def calculate_perimeter(self, units: bool = False) -> float:
        """Total length of Trapezoid bounding perimeter."""
        length = (
            2.0 * math.sqrt(self.delta_width + self._u.height)
            + self._u.top
            + self._u.width
        )
        if units:
            return self.points_to_value(length)
        return length

    def calculate_perbii(
        self, centre: Point, rotation: float | None = None, **kwargs
    ) -> dict:
        """Calculate centre points for each Trapezoid edge and angles from centre.

        Args:
            centre (Point):
                the centre Point of the Trapezoid
            rotation (float):
                degrees of rotation anti-clockwise around the centre

        Returns:
            dict of Perbis objects keyed on direction
        """
        directions = ["n", "w", "s", "e"]
        perbii_dict = {}
        vertices = self._shape_vertexes
        vcount = len(vertices) - 1
        _perbii_pts = []
        # print(f"*** RECT perbii {centre=} {vertices=}")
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
            # f"*** RECT *** perbii {key=} {directions[key]=} {pc=} {compass=} {angle=}"
            _perbii = Perbis(
                point=pc,
                direction=directions[key],
                v1=p1,
                v2=p2,
                compass=compass,
                angle=angle,
            )
            perbii_dict[directions[key]] = _perbii
        return perbii_dict

    def calculate_xy(self):
        """Calculate start point of Trapezoid."""
        # ---- adjust start
        if self.cx is not None and self.cy is not None:
            x = self._u.cx - self._u.width / 2.0 + self._o.delta_x
            y = self._u.cy - self._u.height / 2.0 + self._o.delta_y
        elif self.use_abs:
            x = self._abs_x
            y = self._abs_y
        else:
            x = self._u.x + self._o.delta_x
            y = self._u.y + self._o.delta_y
        # ---- overrides for grid layout
        if self.use_abs_c:
            cx = self._abs_cx
            cy = self._abs_cy
            x = cx - self._u.width / 2.0
            y = cy - self._u.height / 2.0
        else:
            cx = x + self._u.width / 2.0
            cy = y + self._u.height / 2.0
        if self.flip:
            if _lower(self.flip) in ["s", "south"]:
                y = y + self._u.height
                cy = y - self._u.height / 2.0
        if self.cx is not None and self.cy is not None:
            return self._u.cx, self._u.cy, x, y
        return cx, cy, x, y

    @property  # must be able to change e.g. for layout
    def _shape_vertexes(self):
        """Calculate vertices of Trapezoid."""
        # set start
        _cx, _cy, x, y = self.calculate_xy()  # for direct call without draw()
        # cx = kwargs.get("cx", _cx)
        # cy = kwargs.get("cy", _cy)
        # x = kwargs.get("x", _x)
        # y = kwargs.get("y", _y)
        # build array
        sign = 1
        if self.flip and _lower(self.flip) in ["s", "south"]:
            sign = -1
        self.delta_width = self._u.width - self._u.top
        vertices = []
        vertices.append(Point(x, y))
        vertices.append(Point(x + 0.5 * self.delta_width, y + sign * self._u.height))
        vertices.append(
            Point(x + 0.5 * self.delta_width + self._u.top, y + sign * self._u.height)
        )
        vertices.append(Point(x + self._u.width, y))
        return vertices

    @property
    def _shape_vertexes_named(self):
        """Get named vertices for Trapezoid."""
        vertices = self._shape_vertexes
        # anti-clockwise from top-left; relative to centre
        directions = ["nw", "sw", "se", "ne"]
        vertex_dict = {}
        for key, vertex in enumerate(vertices):
            _vertex = Vertex(
                point=vertex,
                direction=directions[key],
            )
            vertex_dict[directions[key]] = _vertex
        return vertex_dict

    def draw(self, cnv=None, off_x=0, off_y=0, ID=None, **kwargs):
        """Draw a Trapezoid on a given canvas."""
        kwargs = self.kwargs | kwargs
        cnv = cnv if cnv else globals.canvas  # a new Page/Shape may now exist
        super().draw(cnv, off_x, off_y, ID, **kwargs)  # unit-based props
        # ---- set canvas
        self.set_canvas_props(index=ID)
        cx, cy, x, y = self.calculate_xy()
        # ---- sign & centroid
        sign = 1
        if self.flip and _lower(self.flip) in ["s", "south"]:
            sign = -1
        self.centroid = self._shape_centre
        # ---- handle rotation
        rotation = kwargs.get("rotation", self.rotation)
        if rotation:
            kwargs["rotation"] = rotation
            kwargs["rotation_point"] = muPoint(self.centroid.x, self.centroid.y)
        # ---- draw trapezoid
        self.vertexes = self._shape_vertexes
        # feedback(f'*** Trapezoid {x=} {y=} {cx=} {cy=} {self.vertexes=}')
        cnv.draw_polyline(self.vertexes)
        kwargs["closed"] = True
        self.set_canvas_props(cnv=cnv, index=ID, **kwargs)
        # ---- borders (override)
        if self.borders:
            if isinstance(self.borders, tuple):
                self.borders = [
                    self.borders,
                ]
            if not isinstance(self.borders, list):
                feedback('The "borders" property must be a list of sets or a set')
            for border in self.borders:
                self.draw_border(cnv, border, ID, **kwargs)
        # ---- draw vertex shapes
        if self.vertex_shapes:
            self.draw_vertex_shapes(
                self.vertex_shapes,
                self.vertexes,
                self.centroid,
                self.vertex_shapes_rotated,
            )
        # ---- dot
        self.draw_dot(cnv, self.centroid.x, self.centroid.y)
        # ---- cross
        self.draw_cross(
            cnv, self.centroid.x, self.centroid.y, rotation=kwargs.get("rotation")
        )
        # ---- text
        self.draw_label(cnv, ID, self.centroid.x, self.centroid.y, **kwargs)
        if sign == 1:
            self.draw_heading(cnv, ID, x + self._u.width / 2.0, y, **kwargs)
            self.draw_title(
                cnv, ID, x + self._u.width / 2.0, y + sign * self._u.height, **kwargs
            )
        elif sign == -1:
            self.draw_title(cnv, ID, x + self._u.width / 2.0, y, **kwargs)
            self.draw_heading(
                cnv, ID, x + self._u.width / 2.0, y + sign * self._u.height, **kwargs
            )
        else:
            raise ValueError("Invalid Trapezoid sign")


class TriangleShape(BaseShape):
    """
    Triangle on a given canvas.
    """

    def __init__(self, _object=None, canvas=None, **kwargs):
        super().__init__(_oject=_object, canvas=canvas, **kwargs)
        self.triangle_type = None
        if self.kwargs.get("side"):
            self.triangle_type = TriangleType.EQUILATERAL
        if self.kwargs.get("side") and self.kwargs.get("height"):
            self.triangle_type = TriangleType.ISOSCELES
        if (
            self.kwargs.get("side")
            and self.kwargs.get("side2")
            and self.kwargs.get("side3")
        ):
            self.triangle_type = TriangleType.IRREGULAR
            if self.side2 + self.side3 < self.side:
                feedback(
                    "The total length of the second and third sides must exceed the first!",
                    True,
                )
        if self.kwargs.get("side") and self.kwargs.get("side2"):
            self.triangle_type = TriangleType.IRREGULAR
            if not self.kwargs.get("side3"):
                self.angle = kwargs.get("angle", 90)  # default is RA triangle
        # print(f'*** {self.triangle_type=}')
        if not self.triangle_type:
            if self.side:
                self.triangle_type = TriangleType.EQUILATERAL
            else:
                feedback("Insufficient settings to construct a Triangle!", True)
        # ---- validate
        if self.triangle_type == TriangleType.EQUILATERAL:
            if self.kwargs.get("pivot") and (
                self.kwargs.get("cx") or self.kwargs.get("cy")
            ):
                feedback(
                    "An equilateral Triangle, with a defined centre,"
                    " cannot also have a pivot set!",
                    True,
                )

    @property
    def geo(self) -> ShapeGeometry:
        """Geometry of Triangle in user units."""
        _type = type(self)
        cntr = self._shape_centre
        cntr_u = self.as_point(cntr, self.units, cntr, self.rotation)
        vtcs = self._shape_vertexes
        n = self.as_point(vtcs[0], self.units, cntr, self.rotation)
        sw = self.as_point(vtcs[1], self.units, cntr, self.rotation)
        se = self.as_point(vtcs[2], self.units, cntr, self.rotation)
        return ShapeGeometry(
            # centre
            centre=cntr_u,
            center=cntr_u,
            c=cntr_u,
            # vertices
            n=n,
            se=se,
            sw=sw,
            # perbii
            ne=geoms.fraction_along_line(n, se, 0.5),
            s=geoms.fraction_along_line(sw, se, 0.5),
            w=geoms.fraction_along_line(sw, n, 0.5),
            # length
            # other
            # meta
            t=_type,
            type=_type,
            shapetype=_type,
            name=self.simple_name(self),
        )

    @property
    def geometry(self) -> ShapeGeometry:
        """Geometry of Triangle - alias for geo."""
        return self.geo

    @property  # do NOT cache because centre needs to be changed!
    def _shape_centre(self) -> Point:
        """Calculate centre of Triangle in points."""
        vertices = self._shape_vertexes
        sum_x = vertices[0].x + vertices[1].x + vertices[2].x
        sum_y = vertices[0].y + vertices[1].y + vertices[2].y
        centre = Point(sum_x / 3.0, sum_y / 3.0)
        return centre

    @property  # must be able to change e.g. for layout
    def _shape_vertexes(self) -> list:
        """Get vertices for a Triangle

                  0;n
                   /\\
                  /  \\
            1;sw /____\\ 2;se
        """
        vertices = []
        if self.triangle_type == TriangleType.EQUILATERAL:
            # print(f'*** calculate TriangleType.EQUILATERAL: {self.centroid=}')
            height = 0.5 * math.sqrt(3) * self._u.side  # ½√3(a)
            if self.centroid:
                x = self.centroid.x - 0.5 * self._u.side
                y = self.centroid.y + height * (1.0 / 3.0)
            else:
                x = self._u.x + self._o.delta_x
                y = self._u.y + self._o.delta_y
            pt_sw = Point(x, y)
            pt_se = Point(x + self._u.side, y)
            pt_north = Point(x + self._u.side / 2.0, y - height)
        elif self.triangle_type == TriangleType.ISOSCELES:
            # print(f'*** calculate TriangleType.ISOSCELES: {self.centroid=}')
            x = self._u.x + self._o.delta_x
            y = self._u.y + self._o.delta_y
            pt_sw = Point(x, y)
            pt_se = Point(x + self._u.side, y)
            pt_north = Point(x + self._u.side / 2.0, y - self._u.height)
        elif self.triangle_type == TriangleType.IRREGULAR:
            # print(f'*** calculate TriangleType.IRREGULAR: {self.centroid=}')
            x = self._u.x + self._o.delta_x
            y = self._u.y + self._o.delta_y
            pt_sw = Point(x, y)
            pt_se = Point(x + self._u.side, y)
            if self.angle:
                pt_north = geoms.point_from_angle(
                    pt_se, self.unit(self.side2), 180 + self.angle
                )
            elif self.side3:
                b, a, c = self._u.side, self.unit(self.side2), self.unit(self.side3)
                x = (a**2 + b**2 - c**2) / (2.0 * a * b)
                angle_a = math.acos(x)
                # print(f"{math.degrees(angle_a)}")
                pt_north = geoms.point_from_angle(pt_se, a, 180 + math.degrees(angle_a))
        else:
            raise NotImplementedError(
                f"Cannot handle triangle type {self.triangle_type}"
            )

        if self.pivot:
            pt_se = geoms.rotate_point_around_point(pt_se, pt_sw, self.pivot)
            pt_north = geoms.rotate_point_around_point(pt_north, pt_sw, self.pivot)

        vertices = [pt_north, pt_sw, pt_se]
        return vertices

    def calculate_sides(
        self, vertices, rotation: float = 0, units: bool = True
    ) -> tuple:
        """Determine length of sides for a Triangle

                  0;n
                   //\\
            side3 //  \\ side2
                 //    \\
           1;sw //______\\ 2;se
                ----------
                   side
        """
        if not vertices:
            vertices = self._shape_vertexes
        self.side = geoms.length_of_line(vertices[1], vertices[2])
        self.side2 = geoms.length_of_line(vertices[2], vertices[0])
        self.side3 = geoms.length_of_line(vertices[0], vertices[1])
        if units:
            return (
                self.points_to_value(self.side),
                self.points_to_value(self.side2),
                self.points_to_value(self.side3),
            )
        return (self.side, self.side2, self.side3)

    def calculate_area(
        self, vertices, rotation: float = 0, units: bool = False
    ) -> float:
        """
        Area of a triangle (A) with sides a, b, and c is:
            A = √[s(s-a)(s-b)(s-c)]
        where s is the semi-perimeter i.e. s = (a + b + c)/2
        """
        if not vertices:
            vertices = self._shape_vertexes
        _s1, _s2, _s3 = self.calculate_sides(vertices, rotation, units)
        # print(f"*** TRIANGLE SIDES {_s1=} {_s2=} {_s2=}")
        s = (_s1 + _s2 + _s3) / 2.0
        return math.sqrt(s * (s - _s1) * (s - _s2) * (s - _s3))

    def calculate_perimeter(self, units: bool = False) -> float:
        """Total length of bounding line in user units."""
        vertices = self._shape_vertexes
        _s1, _s2, _s3 = self.calculate_sides(vertices, rotation=0, units=units)
        length = _s1 + _s2 + _s3
        if units:
            return self.points_to_value(length)
        return length

    def calculate_perbii(
        self, centre: Point, rotation: float | None = None, **kwargs
    ) -> dict:
        """Calculate centre points for each Triangle edge and angles from centre.

        Args:
            centre (Point):
                the centre Point of the Triangle
            rotation (float):
                degrees of rotation anti-clockwise around the centre

        Returns:
            dict of Perbis objects keyed on direction
        """
        directions = ["nw", "s", "ne"]  # edge directions
        vertices = self._shape_vertexes
        perbii_dict = {}
        _perbii_pts = []
        # print(f"*** TRIANGLE perbii {centre=} {vertices=}")
        for key, vertex in enumerate(vertices):
            # print(f'*** TRIANGLE vertex {key=} {vertex.x:.1f}/{vertex.y:.1f}')
            if key == 2:
                p1 = Point(vertex.x, vertex.y)
                p2 = Point(vertices[0].x, vertices[0].y)
            else:
                p1 = Point(vertex.x, vertex.y)
                p2 = Point(vertices[key + 1].x, vertices[key + 1].y)
            pc = geoms.fraction_along_line(p1, p2, 0.5)  # centre pt of edge
            _perbii_pts.append(pc)  # debug use
            compass, angle = geoms.angles_from_points(centre, pc)
            # f"*** TRIANGLE *** perbii {key=} {directions[key]=} {pc=} {compass=} {angle=}"
            _perbii = Perbis(
                point=pc,
                direction=directions[key],
                v1=p1,
                v2=p2,
                compass=compass,
                angle=angle,
            )
            perbii_dict[directions[key]] = _perbii
        return perbii_dict

    def calculate_radii(self, cnv, centre: Point, debug: bool = False) -> dict:
        """Calculate radii for each Triangle vertex and angles from centre.

        Args:
            centre (Point):
                the centre Point of the Triangle

        Returns:
            dict of Radius objects keyed on direction
        """
        directions = ["n", "sw", "se"]
        vertices = self._shape_vertexes
        radii_dict = {}
        # print(f"*** TRIANGLE radii {centre=} {vertices=}")
        for key, vertex in enumerate(vertices):
            compass, angle = geoms.angles_from_points(centre, vertex)
            # print(f"*** TRIANGLE *** radii {key=} {directions[key]=} {compass=} {angle=}")
            _radii = Radius(
                point=vertex,
                direction=directions[key],
                compass=compass,
                angle=360 - angle,  # inverse flip (y is reversed)
            )
            # print(f*** TRIANGLE radii {_radii}")
            radii_dict[directions[key]] = _radii
        return radii_dict

    @property
    def _shape_vertexes_named(self):
        """Get named vertices for Triangle."""
        vertices = self._shape_vertexes
        # anti-clockwise from top; relative to centre
        directions = ["n", "se", "sw"]
        vertex_dict = {}
        for key, vertex in enumerate(vertices):
            _vertex = Vertex(
                point=vertex,
                direction=directions[key],
            )
            vertex_dict[directions[key]] = _vertex
        return vertex_dict

    def get_centroid(self, vertices: list) -> Point:
        """Get centroid Point for a Triangle from its vertices."""
        x_c = (vertices[0].x + vertices[1].x + vertices[2].x) / 3.0
        y_c = (vertices[0].y + vertices[1].y + vertices[2].y) / 3.0
        return Point(x_c, y_c)

    def draw_hatches(
        self, cnv, ID, side: float, vertices: list, num: int, rotation: float = 0.0
    ):
        """Draw hatch lines for a Triangle."""

        def draw_lines(_dirs: str, lines: int):
            """Draw the hatch lines"""
            # v_tl, v_tr, v_bl, v_br
            if "ne" in _dirs or "sw" in _dirs:  # slope UP to the right
                self.draw_lines_between_sides(
                    cnv, side, lines, vertices, (1, 2), (0, 2), True
                )
            if "se" in _dirs or "nw" in _dirs:  # slope DOWN to the right
                self.draw_lines_between_sides(
                    cnv, side, lines, vertices, (2, 1), (0, 1), True
                )
            if "e" in _dirs or "w" in _dirs:  # horizontal
                self.draw_lines_between_sides(
                    cnv, side, lines, vertices, (0, 2), (0, 1), True
                )

        if not self.hatches:
            return
        if isinstance(self.hatches, list):
            for item in self.hatches:
                if not isinstance(item, tuple) and len(item) < 2:
                    feedback(
                        "Triangle hatches list must consist of (direction, count) values",
                        True,
                    )
                _dirs = tools.validated_directions(
                    item[0], DirectionGroup.TRIANGULAR_HATCH, "triangle hatch"
                )
                # print(f"tri hatches {item[0]=} {item[1]=}")
                lines = tools.as_int(item[1], label="hatch count", minimum=0)
                draw_lines(_dirs, lines)
        else:
            lines = tools.as_int(num, "hatches_count")
            _dirs = tools.validated_directions(
                self.hatches, DirectionGroup.TRIANGULAR_HATCH, "triangle hatch"
            )
            if lines >= 0:
                draw_lines(_dirs, lines)

        # ---- set canvas
        centre = self.get_centroid(vertices)
        self.set_canvas_props(
            index=ID,
            stroke=self.hatches_stroke,
            stroke_width=self.hatches_stroke_width,
            stroke_ends=self.hatches_ends,
            stroke_transparency=self.hatches_transparency,
            dashed=self.hatches_dashed,
            dotted=self.hatches_dotted,
            rotation=rotation,
            rotation_point=centre,
        )

    def draw_perbii(
        self, cnv, ID, centre: Point, vertices: list, rotation: float | None = None
    ):
        """Draw lines connecting the Triangle centre to the centre of each edge.

        Args:
            ID (str):
                unique ID for the shape
            vertices (list):
                the Triangle nodes as Points
            centre (Point):
                the centre of the Triangle
            rotation (float):
                degrees anti-clockwise from horizontal "east"

        Notes:
            A perpendicular bisector ("perbis") of a chord is:
                A line passing through the center of circle such that it divides
                the chord into two equal parts and meets the chord at a right angle;
                for a polygon, each edge is effectively a chord.
        """
        # ---- set perbii props
        if self.perbii:
            perbii_dirs = tools.validated_directions(
                self.perbii,
                DirectionGroup.TRIANGULAR_EDGE,
                "triangle perbii",
            )
        else:
            perbii_dirs = []
        perbii_dict = self.calculate_perbii(centre=centre)
        pb_offset = self.unit(self.perbii_offset, label="perbii offset") or 0
        pb_length = (
            self.unit(self.perbii_length, label="perbii length")
            if self.perbii_length
            else self.radius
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
                # print(f'*** TRIANGLE {pb_angle=} {offset_pt=} {x_c=}, {y_c=}')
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
        rotation_point = centre if rotation else None
        # ---- style all perbii
        self.set_canvas_props(
            index=ID,
            stroke=self.perbii_stroke,
            stroke_width=self.perbii_stroke_width,
            stroke_ends=self.perbii_ends,
            dashed=self.perbii_dashed,
            dotted=self.perbii_dotted,
            rotation=rotation,
            rotation_point=rotation_point,
        )

    def draw_radii(
        self, cnv, ID, centre: Point, vertices: list, rotation: float | None = None
    ):
        """Draw line(s) connecting the Triangle centre to a vertex.

        Args:
            ID (str):
                unique ID for the shape
            vertices (list):
                the Triangle nodes as Points
            centre (Point):
                the centre of the Triangle
            rotation (float):
                degrees anti-clockwise from horizontal "east"

        Note:
            * vertices start at N and are ordered anti-clockwise
              [ "n", "sw", "se"]
        """
        # ---- set radii props
        _dirs = tools.validated_directions(
            self.radii, DirectionGroup.TRIANGULAR, "triangle radii"
        )
        # ---- set radii waves
        lkwargs = {}
        lkwargs["wave_style"] = self.kwargs.get("radii_wave_style", None)
        lkwargs["wave_height"] = self.kwargs.get("radii_wave_height", 0)
        # ---- draw radii lines
        if "n" in _dirs:  # slope UP
            draw_line(cnv, centre, vertices[0], shape=self, **lkwargs)
        if "sw" in _dirs:  # slope DOWN to the left
            draw_line(cnv, centre, vertices[1], shape=self, **lkwargs)
        if "se" in _dirs:  # slope DOWN to the right
            draw_line(cnv, centre, vertices[2], shape=self, **lkwargs)
        # ---- style all radii
        rotation_point = centre if rotation else None
        # print(f"*** TRIANGLE perbii {rotation_point=} {rotation=}")
        self.set_canvas_props(
            index=ID,
            stroke=self.radii_stroke or self.stroke,
            stroke_width=self.radii_stroke_width or self.stroke_width,
            stroke_ends=self.radii_ends,
            dashed=self.radii_dashed,
            dotted=self.radii_dotted,
            rotation=rotation,
            rotation_point=rotation_point,
        )

    def draw_slices(self, cnv, ID, centre: Point, vertexes: list, rotation=0):
        """Draw triangles inside the Triangle

        Args:
            ID: unique ID
            vertexes: list of Triangle's nodes as Points
            centre: the centre Point of the Triangle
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
        nodes = [0, 2, 1]
        for vid in nodes:
            if sid > len(slices_colors) - 1:
                sid = 0
            vnext = vid - 1 if vid > 0 else 2
            vertexes_slice = [vertexes[vid], centre, vertexes[vnext]]
            cnv.draw_polyline(vertexes_slice)
            self.set_canvas_props(
                index=ID,
                stroke=self.slices_stroke or slices_colors[sid],
                stroke_ends=self.slices_ends,
                stroke_transparency=self.slices_stroke_transparency,
                fill=slices_colors[sid],
                transparency=self.slices_transparency,
                closed=True,
                rotation=rotation,
                rotation_point=muPoint(centre[0], centre[1]),
            )
            sid += 1
            vid += 1

    def draw(self, cnv=None, off_x=0, off_y=0, ID=None, **kwargs):
        """Draw a Triangle on a given canvas."""
        # print(f'*** TRIANGLE {kwargs=}')
        kwargs = self.kwargs | kwargs
        cnv = cnv if cnv else globals.canvas  # a new Page/Shape may now exist
        super().draw(cnv, off_x, off_y, ID, **kwargs)  # unit-based props
        # ---- calculate key values
        self.side = self._u.side if self._u.side else self._u.width
        self.height = 0.5 * math.sqrt(3) * self.side  # ½√3(a)
        self.radius = (2.0 / 3.0) * self.height
        self.centroid = None
        # ---- handle rotation
        rotation = kwargs.get("rotation", self.rotation)
        if rotation:
            kwargs["rotation"] = rotation
        # ---- calculate centroid (I)
        if kwargs.get("cx") and kwargs.get("cy"):
            if self.triangle_type == TriangleType.EQUILATERAL:
                cx = self._u.cx + self._o.delta_x
                cy = self._u.cy + self._o.delta_y
                self.centroid = Point(cx, cy)
            else:
                feedback(
                    "Cannot draw Triangle via its centre unless it is EQUILATERAL", True
                )
        if self.use_abs_c:
            if self.triangle_type == TriangleType.EQUILATERAL:
                cx = self._abs_cx
                cy = self._abs_cy
                self.centroid = Point(cx, cy)
            else:
                feedback(
                    "Cannot draw Triangle via its centre unless it is EQUILATERAL", True
                )
        # ---- calculate vertexes
        # print(f'*** TRIANGLE {self.triangle_type=}'}
        # print(f'*** TRIANGLE {self._shape_vertexes=} {kwargs=}')
        # ---- calculate centroid (II)
        if self.triangle_type == TriangleType.EQUILATERAL and not self.centroid:
            self.centroid = self.get_centroid(self._shape_vertexes)
        elif self.triangle_type == TriangleType.ISOSCELES:
            self.centroid = self.get_centroid(self._shape_vertexes)
        elif self.triangle_type == TriangleType.IRREGULAR:
            self.centroid = self.get_centroid(self._shape_vertexes)
        else:
            pass
        if not self.centroid:
            raise NotImplementedError(
                f"Cannot handle triangle type {self.triangle_type}"
            )
        # print(f'*** TRIANGLE {self.centroid.x:.1f} {self.centroid.y:.1f}')

        # ---- determine ordering
        base_ordering = [
            "base",
            "slices",
            "hatches",
            "perbii",
            "radii",
            "radii_shapes",
            "perbii_shapes",
            "centre_shape",
            "centre_shapes",
            "vertex_shapes",
            "cross",
            "dot",
            "text",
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
        # feedback(f'*** Triangle: {ordering=}')

        # ---- draw in ORDER
        for item in ordering:
            if item == "base":
                # ---- * triangle - draw using vertices
                cnv.draw_polyline(self._shape_vertexes)
                kwargs["closed"] = True
                if rotation:
                    kwargs["rotation_point"] = self.centroid
                self.set_canvas_props(cnv=cnv, index=ID, **kwargs)
            if item == "slices":
                # ---- * draw slices
                if self.slices:
                    self.draw_slices(
                        cnv,
                        ID,
                        self.centroid,
                        self._shape_vertexes,
                        rotation=rotation,
                    )
            if item == "hatches":
                # ---- * draw hatches
                if self.hatches_count or isinstance(self.hatches, list):
                    self.draw_hatches(
                        cnv,
                        ID,
                        self.side,
                        self._shape_vertexes,
                        self.hatches_count,
                        rotation,
                    )
            if item == "radii":
                # ---- * draw radii
                if self.radii:
                    self.draw_radii(
                        cnv, ID, self.centroid, self._shape_vertexes, rotation
                    )
            if item == "perbii":
                # ---- * draw perbii
                if self.perbii:
                    self.draw_perbii(
                        cnv, ID, self.centroid, self._shape_vertexes, rotation
                    )
            if item == "radii_shapes":
                # ---- * draw radii_shapes
                if self.radii_shapes:
                    self.draw_radii_shapes(
                        cnv,
                        self.radii_shapes,
                        self._shape_vertexes,
                        self.centroid,
                        direction_group=DirectionGroup.TRIANGULAR,  # => the points!
                        rotation=rotation,
                        rotated=self.radii_shapes_rotated,
                    )
            if item == "perbii_shapes":
                # ---- * draw perbii_shapes
                if self.perbii_shapes:
                    self.draw_perbii_shapes(
                        cnv,
                        perbii_shapes=self.perbii_shapes,
                        vertexes=self._shape_vertexes,
                        centre=self.centroid,
                        direction_group=DirectionGroup.TRIANGULAR_EDGE,  # => the sides!
                        rotation=rotation,
                        rotated=self.perbii_shapes_rotated,
                    )
            if item in ["centre_shape", "center_shape"]:
                # ---- * centred shape (with offset)
                if self.centre_shape:
                    if self.can_draw_centred_shape(self.centre_shape):
                        self.centre_shape.draw(
                            _abs_cx=self.centroid.x + self.unit(self.centre_shape_mx),
                            _abs_cy=self.centroid.y + self.unit(self.centre_shape_my),
                        )
            if item in ["centre_shapes", "center_shapes"]:
                # ---- * centred shapes (with offsets)
                if self.centre_shapes:
                    self.draw_centred_shapes(
                        self.centre_shapes, self.centroid.x, self.centroid.y
                    )
            if item == "vertex_shapes":
                # ---- * draw vertex shapes
                if self.vertex_shapes:
                    self.draw_vertex_shapes(
                        self.vertex_shapes,
                        self._shape_vertexes,
                        Point(self.centroid.x, self.centroid.y),
                        self.vertex_shapes_rotated,
                    )
            if item == "cross":
                # ---- * cross
                self.draw_cross(
                    cnv,
                    self.centroid.x,
                    self.centroid.y,
                    rotation=kwargs.get("rotation"),
                )
            if item == "dot":
                # ---- * dot
                self.draw_dot(cnv, self.centroid.x, self.centroid.y)
            if item == "text":
                # ---- * text
                if self.triangle_type == TriangleType.EQUILATERAL:
                    heading_y = self._shape_vertexes[0].y
                    title_y = self._shape_vertexes[1].y
                elif self.triangle_type == TriangleType.ISOSCELES:
                    heading_y = self._shape_vertexes[0].y
                    title_y = self._u.y + self._o.delta_y
                elif self.triangle_type == TriangleType.IRREGULAR:
                    heading_y = self._shape_vertexes[0].y
                    title_y = self._u.y + self._o.delta_y
                else:
                    raise NotImplementedError(
                        f"Cannot handle triangle type {self.triangle_type}"
                    )
                self.draw_heading(cnv, ID, self.centroid.x, heading_y, **kwargs)
                self.draw_label(cnv, ID, self.centroid.x, self.centroid.y, **kwargs)
                self.draw_title(cnv, ID, self.centroid.x, title_y, **kwargs)

        # ---- debug
        self._debug(cnv, vertices=self._shape_vertexes)


# ---- Other


class CommonShape(BaseShape):
    """
    Attributes common to, or used by, multiple shapes BUT not overridden
    """

    def __init__(self, _object=None, canvas=None, common_kwargs=None, **kwargs):
        super().__init__(_object=_object, canvas=canvas, **kwargs)
        self._common_kwargs = common_kwargs
        self._kwargs = kwargs
        # set properties NOT present in BaseShape
        parent_props = self.get_parent_properties()
        for key, value in kwargs.items():
            if key not in parent_props.keys():
                setattr(self, key, value)

    def get_parent_properties(self):
        parent_class = self.__class__.__bases__[0]
        # filter out callables (functions/methods)
        properties = [
            (name, value)
            for name, value in inspect.getmembers(parent_class)
            if not callable(value) and not name.startswith("__")
        ]
        return dict(properties)

    def draw(self, cnv=None, off_x=0, off_y=0, ID=None, **kwargs):
        """Not applicable."""
        feedback("The Common shape cannot be drawn.", True)


class DefaultShape(BaseShape):
    """
    Attributes common to, or used by, multiple shapes that CAN be overridden
    """

    def __init__(self, _object=None, canvas=None, default_kwargs=None, **kwargs):
        super().__init__(_object=_object, canvas=canvas, **kwargs)
        self._default_kwargs = default_kwargs
        self._kwargs = kwargs

    def draw(self, cnv=None, off_x=0, off_y=0, ID=None, **kwargs):
        """Not applicable."""
        feedback("The Default shape cannot be drawn.", True)


class FooterShape(BaseShape):
    """
    Footer for a page.
    """

    def __init__(self, _object=None, canvas=None, **kwargs):
        super().__init__(_object=_object, canvas=canvas, **kwargs)
        # self.page_width = kwargs.get('paper', (canvas.width, canvas.height))[0]

    def draw(self, cnv=None, off_x=0, off_y=0, ID=None, **kwargs):
        """Draw footer on a given canvas page."""
        kwargs = self.kwargs | kwargs
        cnv = cnv if cnv else globals.canvas  # a new Page/Shape may now exist
        # super().draw(cnv, off_x, off_y, ID, **kwargs)  # unit-based props
        font_size = kwargs.get("font_size", self.font_size)
        # ---- set location and text
        x = self.kwargs.get("x", self._u.page_width / 2.0)  # centre across page
        y = self.unit(self.margin_bottom) / 2.0  # centre in margin
        text = kwargs.get("text") or f"Page {ID}"
        # feedback(f'*** FooterShape {ID=} {text=} {x=} {y=} {font_size=}')
        # ---- draw footer
        self.draw_multi_string(cnv, x, y, text, align="centre", font_size=font_size)
