# -*- coding: utf-8 -*-
"""
Mathematical utility functions for protograf
"""

# lib
import cmath
from functools import lru_cache
import logging
import math
import sys
from typing import Any, List

# third party
import numpy as np

# local
from protograf.utils.messaging import feedback
from protograf.utils.structures import Point, Corner
from protograf.utils.support import numbers, round_tiny_float

log = logging.getLogger(__name__)
DEBUG = False


def polygon_vertices(
    sides: int, radius: float, centre: Point, starting_angle: float | None = None
) -> list:
    """Calculate array of Points for a polygon's vertices.

    Args:
        sides:  number of sides of polygon
        radius: distance from centre
        centre: the Point of origin
        starting_angle: effectively the "rotation"

    Doc Test:

    >>> P = polygon_vertices(6, 1.0, Point(2,2))
    >>> assert P == [ \
    Point(x=2.5, y=1.1339745962155614), \
    Point(x=3.0, y=2.0), \
    Point(x=2.5, y=2.8660254037844384), \
    Point(x=1.5000000000000002, y=2.866025403784439), \
    Point(x=1.0, y=2.0), \
    Point(x=1.4999999999999996, y=1.1339745962155616)]
    """
    try:
        sides = max(int(sides), 3)
    except ValueError:
        feedback("Polygon's sides must be an integer of 3 or more.")
        return []
    points = []
    # starting_angle is effectively the "rotation"
    interior_angle = ((sides - 2) * 180.0) / sides
    if sides % 2 != 0:
        _start = -90.0  # odd sides
    else:
        _start = -interior_angle / 2.0  # even sides
    starting_angle = _start if starting_angle is None else starting_angle
    try:
        _starting_angle = float(starting_angle)
    except ValueError:
        feedback("Polygon's start angle must be an decimal or integer number.")
        return []
    # print(f'\n+++ poly_vert {sides=} {interior_angle=} {starting_angle=} {_starting_angle=} +++')
    # angles go around a full circle, anti-clockwise, starting from the "top"
    _step = 360.0 / sides
    data_generator = numbers(_starting_angle, 360.0 + _starting_angle, _step)
    try:
        _rotate = next(data_generator)
        while True:
            points.append(degrees_to_xy(_rotate, radius, centre))
            _rotate = next(data_generator)
    except (StopIteration, RuntimeError):
        pass  # ignore StopIteration
    finally:
        del data_generator
    return points


def degrees_to_xy(degrees: float, radius: float, origin: Point) -> Point:
    """Calculates a Point that is at an angle from the origin; 0 is to the right.

    Args:
        degrees: normal angle (NOT radians) in anti-clockwise direction
        radius: length of line originating at origin
        origin: the (x, y) coordinates of the point of origin

    Doc Test:

    >>> R = degrees_to_xy(300, 5, Point(0,0))
    >>> assert round(R.x, 2) == 2.5
    >>> assert round(R.y, 2) == -4.33
    >>> R = degrees_to_xy(210, 5, Point(0,0))
    >>> assert round(R.x, 2) == -4.33
    >>> assert round(R.y, 2) == -2.5
    >>> R = degrees_to_xy(120, 5, Point(0,0))
    >>> assert round(R.x, 2) == -2.5
    >>> assert round(R.y, 2) == 4.33
    >>> R = degrees_to_xy(30, 5, Point(0,0))
    >>> assert round(R.x, 2) == 4.33
    >>> assert round(R.y, 2) == 2.5

    >>> R = degrees_to_xy(120, 19, Point(85,113))
    >>> assert round(R.x, 2) == 75.5
    >>> assert round(R.y, 2) == 129.45
    """
    # print(f'+++ degrees_to_xy :: {degrees=}, {radius=}, {origin=}')
    radians = float(degrees) * math.pi / 180.0
    x_o = math.cos(radians) * radius + origin.x
    y_o = math.sin(radians) * radius + origin.y
    # print('+++ +++', Point(x_o, y_o))
    return Point(x_o, y_o)


def compass_to_angle(direction: str) -> tuple:
    """Convert a 16-point compass bearing abbreviation to angles

    Args:
        direction (str): name of compass bearing

    Returns:
        compass (float): degrees clockwise from North
        rotation (float): degrees anti-clockwise from East

    Doc Test:

    >>> compass_to_angle('ene')
    (67.5, 22.5)
    >>> compass_to_angle('W')
    (270.0, 180.0)
    """
    data = {
        "N": 0.0,
        "NNE": 22.5,
        "NE": 45.0,
        "ENE": 67.5,
        "E": 90.0,
        "ESE": 112.5,
        "SE": 135.0,
        "SSE": 157.5,
        "S": 180.0,
        "SSW": 202.5,
        "SW": 225.0,
        "WSW": 247.5,
        "W": 270.0,
        "WNW": 292.5,
        "NW": 315.0,
        "NNW": 337.5,
    }
    if not isinstance(direction, str):
        feedback(f'The compass bearing "{direction}" must be a string!', True)
    if direction.upper() not in data.keys():
        feedback(f'The compass bearing "{direction}" is not valid!', True)
    compass = data.get(direction.upper(), 0.0)
    if isinstance(compass, (int, float)):
        rotation = (450 - compass) % 360.0
        # print(f'compass-angle fn: {compass=}, {rotation=}')
        return round_tiny_float(compass), round_tiny_float(rotation)
    return None, None


def point_in_polygon(point: Point, vertices: List[Point], valid_border=False) -> bool:
    """Wrapper for is_inside_polygon() function.

    Args:
        point: the (x, y) coordinates of the Point to check
        vertices: a list of (x, y) Point coordinates of the enclosing shape

    Doc Test:

    >>> point_in_polygon(Point(1,1), [Point(1, 1), Point(2, 2), Point(3, 3)])
    False
    >>> point_in_polygon(Point(1,1), [Point(0, 0), Point(1, 2), Point(2, 0)])
    True
    """
    _point = (point.x, point.y)
    _vertices = [(pnt.x, pnt.y) for pnt in vertices]
    return is_inside_polygon(_point, _vertices, valid_border)


def is_point_on_line(
    point_a: Point, point_b: Point, point_c: Point, tolerance: float = 1e-6
):
    """Check if point C is on the finite line defined by points A and B.

    Doc Test:

    >>> point_a = Point(1, 2)
    >>> point_b = Point(4, 8)
    >>> point_c = Point(2, 4)
    >>> point_d = Point(2, 5)
    >>> is_point_on_line(point_a, point_b, point_c)
    True
    >>> is_point_on_line(point_a, point_b, point_d)
    False
    >>> point_a = Point(0, 0)
    >>> point_b = Point(10, 10)
    >>> point_P1 = Point(5, 5)     # On the segment
    >>> point_P2 = Point(15, 15)   # Collinear, but outside the segment's end
    >>> is_point_on_line(point_a, point_b, point_P1)
    True
    >>> is_point_on_line(point_a, point_b, point_P2)
    False
    """
    # Vector AB: (b.x - a.x, b.y - a.y)
    ab_x = point_b.x - point_a.x
    ab_y = point_b.y - point_a.y
    # Vector AC: (c.x - a.x, c.y - a.y)
    ac_x = point_c.x - point_a.x
    ac_y = point_c.y - point_a.y
    # Cross product (magnitude for 2D vectors): AB_x * AC_y - AB_y * AC_x
    cross_product = ab_x * ac_y - ab_y * ac_x
    # 1. Check if the cross product is close to zero (using math.isclose for floats)
    if not math.isclose(cross_product, 0.0, abs_tol=tolerance):
        return False  # point is NOT collinear
    # 2. Bound Check (point is between endpoints)
    # Check if C's coordinates are within the range of A and B's coordinates
    # use max and min to handle segments defined in any order
    if (
        min(point_a.x, point_b.x) - tolerance
        <= point_c.x
        <= max(point_a.x, point_b.x) + tolerance
        and min(point_a.y, point_b.y) - tolerance
        <= point_c.y
        <= max(point_a.y, point_b.y) + tolerance
    ):
        # point is collinear AND within the bounds
        return True
    # point is collinear BUT outside the segment endpoints
    return False


def is_inside_polygon(point: tuple, vertices: list, valid_border=False) -> bool:
    """Check if point inside a polygon defined by set of vertices.

    Ref:
        https://www.linkedin.com/pulse/~
        short-formula-check-given-point-lies-inside-outside-polygon-ziemecki/

    Doc Test:

    >>> is_inside_polygon(Point(1,1), [ Point(1, 1), Point(2, 2), Point(3, 3)])
    False
    >>> is_inside_polygon(Point(1,1), [ Point(0, 0), Point(1, 2), Point(2, 0)])
    True
    """

    def _is_point_in_segment(point, point_0, point_1):
        p_0 = point_0[0] - point[0], point_0[1] - point[1]
        p_1 = point_1[0] - point[0], point_1[1] - point[1]
        det = p_0[0] * p_1[1] - p_1[0] * p_0[1]
        prod = p_0[0] * p_1[0] + p_0[1] * p_1[1]
        return (
            (det == 0 and prod < 0)
            or (p_0[0] == 0 and p_0[1] == 0)
            or (p_1[0] == 0 and p_1[1] == 0)
        )

    sum_ = complex(0, 0)
    for vertex in range(1, len(vertices) + 1):
        v0, v1 = vertices[vertex - 1], vertices[vertex % len(vertices)]
        if _is_point_in_segment(point, v0, v1):
            return valid_border
        sum_ += cmath.log(
            (complex(*v1) - complex(*point)) / (complex(*v0) - complex(*point))
        )
    return abs(sum_) > 1


def length_of_line(start: Point | None = None, end: Point | None = None) -> float:
    """Calculate length of line between two Points.

    Doc Test:

    >>> length_of_line(Point(0, 0), Point(0, 1))
    1.0
    >>> length_of_line(Point(0, 0), Point(3, 4))
    5.0
    """
    if start is None or end is None:
        return 0.0
    # √[(x₂ - x₁)² + (y₂ - y₁)²]
    return math.sqrt((end.x - start.x) ** 2 + (end.y - start.y) ** 2)


def point_on_line(point_start: Point, point_end: Point, distance: float) -> Point:
    """Calculate new Point at a distance along a line defined by its end Points

    Args:
        point_start: the (x, y) coordinates of the start point
        point_end: the (x, y) coordinates of the end point
        distance: the distance of the line to use (from the point_start)

    Doc Test:

    >>> P = Point(0,2)
    >>> Q = Point(4,4)
    >>> D = 3
    >>> R = point_on_line(P, Q, D)
    >>> assert round(R.x, 4) == 2.6833
    >>> assert round(R.y, 4) == 3.3416
    >>> P = Point(4,4)
    >>> Q = Point(0,2)
    >>> D = 3
    >>> R = point_on_line(P, Q, D)
    >>> assert round(R.x, 4) == 1.3167
    >>> assert round(R.y, 4) == 2.6584
    >>> R = point_on_line(Point(0,5), Point(0,2), 1)  # downwards
    >>> assert round(R.x, 4) == 0
    >>> assert round(R.y, 4) == 4
    >>> R = point_on_line(Point(0,2), Point(0,5), 1)  # upwards
    >>> assert round(R.x, 4) == 0
    >>> assert round(R.y, 4) == 3
    >>> R = point_on_line(Point(2,0), Point(5,0), 1)  # right
    >>> assert round(R.x, 4) == 3
    >>> assert round(R.y, 4) == 0
    >>> R = point_on_line(Point(5,0), Point(2,0), 1)  # left
    >>> assert round(R.x, 4) == 4
    >>> assert round(R.y, 4) == 0
    """
    if point_end.x == point_start.x and point_end.y == point_start.y:
        return point_start
    distance = abs(distance)
    if point_end.x != point_start.x and point_end.y != point_start.y:
        line = math.sqrt(
            (point_end.x - point_start.x) ** 2 + (point_end.y - point_start.y) ** 2
        )
        ratio = distance / line
        x = (1.0 - ratio) * point_start.x + ratio * point_end.x
        y = (1.0 - ratio) * point_start.y + ratio * point_end.y
    elif point_end.y == point_start.y:
        distance = distance * -1.0 if point_start.x > point_end.x else distance
        x = point_start.x + distance
        y = point_end.y
    elif point_end.x == point_start.x:
        distance = distance * -1.0 if point_start.y > point_end.y else distance
        y = point_start.y + distance
        x = point_end.x
    else:
        raise NotImplementedError(
            f"Cannot calculate line on point for: {point_start} and {point_end}"
        )
    return Point(x, y)


def point_on_circle(point_centre: Point, radius: float, angle: float) -> Point:
    """Calculate Point on circumference of a circle at a specific angle in degrees

    Args:
        point_center: the (x, y) coordinates of the circle centre
        angle: the rotation angle in degrees (anti-clockwise from x-axis baseline)
        radius: length of circle radius

    Doc Test:

    >>> P = Point(0,0)
    >>> R = 3.0
    >>> T = 45.0
    >>> R = point_on_circle(P, R, T)
    >>> round(R.x, 4) == 2.1213
    True
    >>> round(R.y, 4) == -2.1213
    True
    """
    if radius == 0.0:
        return point_centre
    try:
        theta = float(angle) * math.pi / 180.0
        x = math.cos(theta) * radius + point_centre.x
        y = point_centre.y - math.sin(theta) * radius  # + point_centre.y
    except Exception as exc:
        raise ValueError(f"Cannot calculate point on circle for: {
                point_centre}, {radius} and {angle}") from exc
    return Point(x, y)


def point_on_ellipse(
    point_centre: Point, angle: float, height: float, width: float
) -> Point:
    """Calculate Point on circumference of an ellipse at a specific angle in degrees

    Args:
        point_center: the (x, y) coordinates of the ellipse centre
        angle: the rotation angle in degrees (anti-clockwise from x-axis baseline)
        height: length of ellipse vertical axis
        width: length of ellipse horizontal axis

    Doc Test:

    >>> P = Point(3, 4)
    >>> T = 30.0
    >>> H = 4.0
    >>> W = 10.0
    >>> R = point_on_ellipse(P, T, H, W)
    >>> round(R.x, 4)
    5.8475
    >>> round(R.y, 4)
    5.644
    """
    try:
        h2 = float(height / 2.0)
        w2 = float(width / 2.0)
    except ValueError:
        feedback("Ellipse's height and width must be decimal or integer numbers.")
        return point_centre
    try:
        theta = float(angle) * math.pi / 180.0
        divisor = math.sqrt((h2 * math.cos(theta)) ** 2 + (w2 * math.sin(theta)) ** 2)
        x = point_centre.x + (h2 * w2 * math.cos(theta)) / divisor
        y = point_centre.y + (h2 * w2 * math.sin(theta)) / divisor
    except Exception as exc:
        raise ValueError(
            f"Cannot calculate point on ellipse for: {point_centre} and angle: {angle}"
        ) from exc
    return Point(x, y)


def fraction_along_line(point_start: Point, point_end: Point, fraction: float) -> Point:
    """Calculate new Point at a fractional distance along line defined by end Points

    Args:
        point_start: the (x, y) coordinates of the start point
        point_end: the (x, y) coordinates of the end point
        fraction: the fraction of the line to use (from the point_start)

    """
    if fraction > 1.0 or fraction < 0.0:
        raise ValueError("The fraction cannot be greater than 1 or less than 0.")
    line_length = length_of_line(start=point_start, end=point_end)
    fraction_length = fraction * line_length
    fraction_point = point_on_line(
        point_start=point_start, point_end=point_end, distance=fraction_length
    )
    return fraction_point


def point_beyond_line(point_start: Point, point_end: Point, distance: float) -> Point:
    """
    Calculate new Point a specific distance beyond point_end in the same direction
    as a line segment defined by end Points

    Args:
        point_start (Point):
            coordinates of the first point (x1, y1)
        point_end (Point):
            coordinates of the second point (x2, y2)
        distance (float):
            The distance to extend past point_end

    Returns:
         Point: coordinates of the extended point (x3, y3)

    Doc Test:

    >>> point1 = Point(0, 0)
    >>> point2 = Point(3, 4)
    >>> point_beyond_line(point1, point2, 10)
    Point(x=9.0, y=12.0)
    """
    x1, y1 = point_start
    x2, y2 = point_end
    # direction vector components
    dx = x2 - x1
    dy = y2 - y1
    # total distance between points
    line_len = math.hypot(dx, dy)
    # edge case where point_start & point_end are the exact same
    if line_len == 0:
        raise ValueError(
            "point_start & point_end cannot be the same point; direction is undefined."
        )
    # normalize the direction vector (make its length 1)
    ux = dx / line_len
    uy = dy / line_len
    # extrapolate from point_end by scaling unit vector by target distance
    x3 = x2 + (ux * distance)
    y3 = y2 + (uy * distance)

    return Point(x3, y3)


def point_in_direction(
    point_start: Point, point_end: Point, distance_factor: float = 1.0
) -> Point:
    """
    Calculate new Point in the same direction as a line segment defined by end Points

    Args:
        point_start (Point):
            coordinates of the first point (x1, y1)
        point_end (Point):
            coordinates of the second point (x2, y2)
        distance_factor (float):
             Distance of the third point relative to the line segment.
             If 1.0, then third point is same distance from point_end as
             point_end is from point_start

    Returns:
        Point: coordinates of the third point (x3, y3).

    Doc Test:

    >>> point1 = Point(1, 2)
    >>> point2 = Point(4, 6)
    >>> point_in_direction(point1, point2)
    Point(x=7.0, y=10.0)
    >>> point_in_direction(point1, point2, distance_factor=0.5)
    Point(x=5.5, y=8.0)
    """
    # direction vector from point_start to point_end
    dx = point_end.x - point_start.x
    dy = point_end.y - point_start.y
    # extend the vector from point_end by the distance_factor
    x3 = point_end.x + dx * distance_factor
    y3 = point_end.y + dy * distance_factor
    return Point(x3, y3)  # coordinates of the third point


def point_from_angle(start: Point, length: float, angle: float) -> Point:
    """Given a point, line length, and an angle, calculate the second point.

    Args:
        start: coordinates of first point
        length: length of line
        angle: angle of line in degrees (anti-clockwise from East)

    Returns:
        coordinates of second point

    Notes:
        Operates in the Euclidian plane

    Doc Test:

    >>> # angle anti-clockwise around circle from 0 degrees at East
    >>> point_from_angle(Point(0, 0), 1, 0)
    Point(x=1.0, y=0.0)
    >>> point_from_angle(Point(0, 0), 1, 90)
    Point(x=0.0, y=1.0)
    >>> R = point_from_angle(Point(0, 0), 1, 45)
    >>> # Point(x=0.7071067811865476, y=0.7071067811865475)
    >>> round(R.x, 5) == 0.70711
    True
    >>> round(R.y, 5) == 0.70711
    True
    >>> R = point_from_angle(Point(0, 0), 1, 225)
    >>> # Point(x=-0.7071067811865476, y=-0.7071067811865475)
    >>> round(R.x, 5) == -0.70711
    True
    >>> round(R.y, 5) == -0.70711
    True
    >>> R = point_from_angle(Point(0, 0), 1, -45)
    >>> # Point(x=0.7071067811865476, y=-0.7071067811865475)
    >>> round(R.x, 5) == 0.70711
    True
    >>> round(R.y, 5) == -0.70711
    True
    """
    theta = math.radians(angle)
    x1, y1 = start.x + length * math.cos(theta), start.y + length * math.sin(theta)
    return Point(round_tiny_float(x1), round_tiny_float(y1))


def point_at_arc_fraction(
    centre: Point, start: Point, end: Point, arc_fraction: float, clockwise: bool = True
) -> Point:
    """Calculates a new Point on a circle given an arc length fraction.

    Args:
        centre: coordinates of the circle's centre
        start: coordinates of the starting point on the circle
        end: coordinates of the ending point on the circle
        arc_fraction: fraction of arc between starting and ending points
        clockwise: direction along the circle (True for CW, False for CCW)

    Returns:
        Point: new point's coordinates

    Source:
        Google AI!

    Notes:
        * Uses top-left origin coordinate system (+x right, +y down).

    Doc Test:

    >>> centre = Point(100, 100)
    >>> start_pt = Point(150, 100)  # Rightmost point (radius = 50, angle = 0)
    >>> end_pt = Point(50, 100)
    >>> fraction = 0.5
    >>> result = point_at_arc_fraction(centre, start_pt, end_pt, fraction, clockwise=True)
    >>> assert result == Point(100.00, 150.00)
    """
    # ---- get point values
    cx, cy = centre.x, centre.y
    x0, y0 = start.x, start.y
    x1, y1 = end.x, end.y

    # 0. Calculate radius from centre to starting point
    dx = x0 - cx
    dy = y0 - cy
    radius = math.hypot(dx, dy)

    if radius == 0:
        raise ValueError("Starting point cannot be the same as the circle centre.")

    # 1. Calculate arc_length
    chord = math.hypot(x1 - x0, y1 - y0)  # straight-line chord length
    cos_theta = max(-1.0, min(1.0, 1.0 - (chord**2) / (2 * radius**2)))
    theta = math.acos(cos_theta)  # central angle using the Law of Cosines
    arc_length_minor = radius * theta
    arc_length = arc_fraction * arc_length_minor

    # 2. Find starting angle in radians (atan2 handles top-left origin naturally)
    start_angle = math.atan2(dy, dx)

    # 3. Convert arc length to angular displacement (theta = s / r)
    delta_angle = arc_length / radius

    # 4. Apply direction (+ is clockwise in a top-left y-down coordinate system)
    if clockwise:
        new_angle = start_angle + delta_angle
    else:
        new_angle = start_angle - delta_angle

    # 5. Convert polar coordinates back to Cartesian (x, y)
    xn = cx + radius * math.cos(new_angle)
    yn = cy + radius * math.sin(new_angle)

    return Point(xn, yn)


def angles_from_points(first: Point, second: Point) -> tuple:
    """Given two points, calculate the compass and rotation angles between them

    Args:
        first: coordinates of first point
        second: coordinates of second point

    Returns:
        compass (float): degrees clockwise from North
        rotation (float): degrees anti-clockwise from East

    Doc Test:

    >>> # clockwise around circle from 0 degrees at North
    >>> angles_from_points(Point(0, 0), Point(0, 4))
    (0.0, 90.0)
    >>> angles_from_points(Point(0, 0), Point(4, 4))
    (45.0, 45.0)
    >>> angles_from_points(Point(0, 0), Point(4, 0))
    (90.0, 0.0)
    >>> angles_from_points(Point(0, 0), Point(4, -4))
    (135.0, 315.0)
    >>> angles_from_points(Point(0, 0), Point(0, -4))
    (180.0, 270.0)
    >>> angles_from_points(Point(0, 0), Point(-4, -4))
    (225.0, 225.0)
    >>> angles_from_points(Point(0, 0), Point(-4, 0))
    (270.0, 180.0)
    >>> angles_from_points(Point(0, 0), Point(-4, 4))
    (315.0, 135.0)
    >>> angles_from_points(Point(2.5, 3.5), Point(3.25, 2.2))
    (150.01836063115067, 299.9816393688493)
    """
    compass = 0
    a, b = second.x - first.x, second.y - first.y
    if second.x != first.x:
        gradient = (second.y - first.y) / (second.x - first.x)
        theta = math.atan(gradient)
        angle = theta * 180.0 / math.pi
        # print(f'{x1-x1=} {y1-y1=} {a=} {b=} {angle=}')
        if a > 0 and b >= 0:
            compass = 90.0 - angle
        if a > 0 and b < 0:
            compass = 90 - angle
        if a < 0 and b < 0:
            compass = 270.0 - angle
        if a < 0 and b >= 0:
            compass = 270.0 - angle
    else:
        compass = 0.0
        if second.y - first.y < 0:
            compass = 180.0
    rotation = (450 - compass) % 360.0
    # print(f'angle fn: {compass=}, {rotation=}')
    return round_tiny_float(compass), round_tiny_float(rotation)


def angle_between_points(first: Point, second: Point) -> float:
    """Calculate the angle in degrees between first and second points.

    Notes:
        * Angle is measured counter-clockwise from the horizontal x-axis.
        * Assumes y-axis increases downwards (top-left origin).

    Doc Test:

    >>> p1 = Point(100, 100)
    >>> p2 = Point(200, 50)  # point is "right and up" from p1
    >>> angle = angle_between_points(p1, p2)
    >>> assert angle == 26.56505117707799
    >>> p1 = Point(2, 3)
    >>> p2 = Point(1, 4)  # point is "down and left" from p1
    >>> angle = angle_between_points(p1, p2)
    >>> assert angle == 225

    >>> p1 = Point(2, 3)
    >>> p2 = Point(3, 3)  # point is right of p1
    >>> angle = angle_between_points(p1, p2)
    >>> assert angle == 0

    >>> p1 = Point(2, 3)
    >>> p2 = Point(2, 2)  # This point above p1
    >>> angle = angle_between_points(p1, p2)
    >>> assert angle == 90

    >>> p1 = Point(2, 3)
    >>> p2 = Point(1, 3)  # point is left of p1
    >>> angle = angle_between_points(p1, p2)
    >>> assert angle == 180

    >>> p1 = Point(2, 3)
    >>> p2 = Point(2, 4)  # point is below p1
    >>> angle = angle_between_points(p1, p2)
    >>> assert angle == 270

    """
    dx = second.x - first.x
    dy = second.y - first.y
    # negate dy because in screen coordinates (y-down), 'up' direction is negative y
    # Negating it maps it to a standard Cartesian system (y-up) where atan2
    # naturally measures counter-clockwise.
    angle_rad = math.atan2(-dy, dx)
    # Convert from radians to degrees
    angle_deg = math.degrees(angle_rad)
    # Normalize the result to a 0-360 degree range
    return angle_deg % 360


def centre_radius_from_points(pt_a: Point, pt_b: Point, pt_c: Point) -> tuple:
    """Return (center, radius) of the circle passing through three Points.

    Args:
        pt_a (Point)
        pt_b (Point)
        pt_c (Point)

    Returns:
        tuple:
            centre (Point), radius (float)

    Notes:
        If points are colinear, feedback "colinear error" and return empty tuple.

    Source:
        https://math.stackexchange.com/questions/213658/

    Doc Test:

    >>> centre_radius_from_points(Point(1, 1), Point(2, 4), Point(5, 3))
    (Point(x=3.0, y=2.0), 2.23606797749979)
    >>> R = centre_radius_from_points(Point(10, 10), Point(3, 7), Point(6, 10))
    >>> round(R[0].x, 5)
    8.0
    >>> round(R[0].y, 5)
    5.0
    >>> round(R[1], 5)
    5.38516
    """
    z_1 = complex(pt_a.x, pt_a.y)
    z_2 = complex(pt_b.x, pt_b.y)
    z_3 = complex(pt_c.x, pt_c.y)

    if z_1 == z_2:
        feedback("Points are colinear and no circle can be determined", True)
        return (None, None)

    w_3 = (z_3 - z_1) / (z_2 - z_1)
    if abs(w_3.imag) < sys.float_info.epsilon:
        feedback("Points are colinear and no circle can be determined", True)
        return (None, None)

    d_1 = (w_3 - w_3 * w_3.conjugate()) / (w_3 - w_3.conjugate())
    c_1 = z_1 + (z_2 - z_1) * d_1
    radius = abs(z_1 - c_1)
    centre = Point(c_1.real, c_1.imag)
    return (centre, radius)


def separation_between_hexsides(side_a: int, side_b: int) -> int:
    """Levels of separation between two sides of a hexagon.

    Args:
        side_a: the ID number of the first side
        side_b: the ID number of the second side

    Notes:
        Sides are numbered from 1 to 6 (by convention starting at furthest left).

    Doc Test:

    >>> separation_between_hexsides(1, 1)
    0
    >>> separation_between_hexsides(1, 2)
    1
    >>> separation_between_hexsides(1, 3)
    2
    >>> separation_between_hexsides(1, 4)
    3
    >>> separation_between_hexsides(1, 5)
    2
    >>> separation_between_hexsides(1, 6)
    1
    >>> separation_between_hexsides(6, 1)
    1
    >>> separation_between_hexsides('a', 1)
    Traceback (most recent call last):
    ...
    ValueError: Cannot use 'a' and/or '1' as side numbers.
    """
    try:
        _side_a = 6 if (side_a % 6 == 0) else side_a % 6
        _side_b = 6 if (side_b % 6 == 0) else side_b % 6
    except TypeError as e:
        raise ValueError(
            f"Cannot use '{side_a}' and/or '{side_b}' as side numbers."
        ) from e
    if _side_a - _side_b > 3:
        result = (_side_b, _side_a)
    else:
        result = (_side_b, _side_a) if _side_b > _side_a else (_side_a, _side_b)
    dist = (result[0] - result[1]) % 6
    if _side_a == 2 and _side_b == 6:
        dist = 2
    if _side_a == 1 and _side_b == 5:
        dist = 2
    if _side_a == 1 and _side_b == 6:
        dist = 1
    return dist


def lines_intersect(a_start: Point, a_end: Point, c_start: Point, c_end: Point) -> bool:
    """Return True if line segments AB and CD intersect

    Args:
        a_start: (x, y) coordinates of start point of line AB
        a_end: (x, y) coordinates of end point of line AB
        c_start: (x, y) coordinates of start point of line CD
        c_end: (x, y) coordinates of end point of line CD

    Ref:
        https://stackoverflow.com/questions/3838329

    Doc Test:

    >>> lines_intersect(Point(0, 0), Point(1, 1), Point(2, 2), Point(3, 3))
    False
    >>> lines_intersect(Point(0, 0), Point(2, 2), Point(2, 0), Point(0, 2))
    True
    """

    def ccw(a_start: Point, a_end: Point, c_start: Point):
        return (c_start.y - a_start.y) * (a_end.x - a_start.x) > (
            a_end.y - a_start.y
        ) * (c_start.x - a_start.x)

    return ccw(a_start, c_start, c_end) != ccw(a_end, c_start, c_end) and ccw(
        a_start, a_end, c_start
    ) != ccw(a_start, a_end, c_end)


def line_intersection_point(
    p1: Point, p2: Point, p3: Point, p4: Point, intersects_primary: bool = False
) -> Point | None:
    """Calculate intersection of two extended lines (p1-p2) and (p3-p4).

    Args:
        p1 (Point): start of primary line
        p2 (Point): end of primary line
        p3 (Point): start of secondary line
        p4 (Point): end of secondary line
        intersects_primary (bool): only return point if it is on primary line

    Doc Test:

    >>> line_intersection_point(Point(0, 0), Point(10, 10), Point(0, 10), Point(10, 0))
    Point(x=5.0, y=5.0)
    >>> line_intersection_point(Point(0, 0), Point(10, 10), Point(0, 10), Point(2.5, 7.5))
    Point(x=5.0, y=5.0)
    >>> line_intersection_point(Point(0, 10), Point(0, 0), Point(10, 10), Point(10, 0))
    """
    x1, y1 = p1.x, p1.y
    x2, y2 = p2.x, p2.y
    x3, y3 = p3.x, p3.y
    x4, y4 = p4.x, p4.y
    denom = (y4 - y3) * (x2 - x1) - (x4 - x3) * (y2 - y1)
    if denom == 0:
        return None  # parallel or coincident
    ua = ((x4 - x3) * (y1 - y3) - (y4 - y3) * (x1 - x3)) / denom
    # intersection point
    x = x1 + ua * (x2 - x1)
    y = y1 + ua * (y2 - y1)
    if intersects_primary:
        if not is_point_on_line(p1, p2, Point(x, y)):
            return None
    return Point(x, y)


def bezier_arc_segment(
    cx: float, cy: float, rx: float, ry: float, theta0: float, theta1: float
) -> tuple:
    """Compute the control points for a Bezier arc with angles theta1-theta0 <= 90.

    Points are computed for an arc with angle theta increasing in the
    anti-clockwise direction. Zero degrees is at the "East" position.

    Returns:
        tuple: starting point and 3 control points of a cubic Bezier curve

    Source:
        https://github.com/makinacorpus/reportlab-ecomobile/blob/master/src/reportlab/graphics/renderPM.py

    Doc Test:

    >>> bezier_arc_segment(cx=1, cy=2.5, rx=0.5, ry=0.5, theta0=90, theta1=180)
    ((1.0, 3.0), (0.7238576250846034, 3.0, 0.5, 2.7761423749153966, 0.5, 2.5))

    # SystemExit - cannot test
    # bezier_arc_segment(cx=1, cy=2.5, rx=0.5, ry=0.5, theta0=90, theta1=270)
    # FEEDBACK:: Angles must have a difference less than, or equal to, 90
    """

    # Requires theta1 - theta0 <= 90 for a good approximation
    if abs(theta1 - theta0) > 90:
        feedback("Angles must have a difference less than, or equal to, 90", True)
        return ()
    cos0 = math.cos(math.pi * theta0 / 180.0)
    sin0 = math.sin(math.pi * theta0 / 180.0)
    x0 = cx + rx * cos0
    y0 = cy + ry * sin0

    cos1 = math.cos(math.pi * theta1 / 180.0)
    sin1 = math.sin(math.pi * theta1 / 180.0)

    x3 = cx + rx * cos1
    y3 = cy + ry * sin1

    dx1 = -rx * sin0
    dy1 = ry * cos0

    half_angle = math.pi * (theta1 - theta0) / (2.0 * 180.0)
    k = abs(4.0 / 3.0 * (1.0 - math.cos(half_angle)) / (math.sin(half_angle)))
    x1 = x0 + dx1 * k
    y1 = y0 + dy1 * k

    dx2 = -rx * sin1
    dy2 = ry * cos1

    x2 = x3 - dx2 * k
    y2 = y3 - dy2 * k
    return (x0, y0), (x1, y1, x2, y2, x3, y3)


def bezier_arc_points(
    start_angle: float,
    width_angle: float,
    radius: float,
    centre: Point,
    invert: float = 0,
) -> tuple:
    """
    Calculates the 4 control points of a cubic Bezier curve to approximate a circular arc.

    Note:
        * This approximates a circular arc up to 180 degrees.
        * Angles are in degrees, measured from East (positive X-axis) anti-clockwise.
    """
    if abs(width_angle) > 180:
        feedback("Angle of width must be less than, or equal to, 180", True)
        return None, None, None, None

    # 0. Convert angles to radians
    theta0 = np.radians(start_angle)
    delta_theta = np.radians(width_angle)
    theta1 = theta0 + delta_theta
    cx, cy = centre.x, centre.y

    # 1. Calculate end points (P0 and P3)
    pt0 = np.array([cx + radius * np.cos(theta0), cy + radius * np.sin(theta0)])
    pt3 = np.array([cx + radius * np.cos(theta1), cy + radius * np.sin(theta1)])

    # 2. Calculate weight factor 'k' (distance to internal control points)
    k = (4.0 / 3.0) * np.tan(delta_theta / 4.0)

    # 3. Calculate internal control points (P1 and P2) using tangents
    # Tangent at theta0 points counter-clockwise: (-sin(theta0), cos(theta0))
    pt1 = pt0 + k * radius * np.array([-np.sin(theta0), np.cos(theta0)])
    # Tangent at theta1 points counter-clockwise: (-sin(theta1), cos(theta1))
    pt2 = pt3 - k * radius * np.array([-np.sin(theta1), np.cos(theta1)])

    # invert Y around the inversion value: 2 * L - y_old
    if invert:
        return (
            Point(pt0[0].item(), 2 * invert - pt0[1].item()),
            Point(pt1[0].item(), 2 * invert - pt1[1].item()),
            Point(pt2[0].item(), 2 * invert - pt2[1].item()),
            Point(pt3[0].item(), 2 * invert - pt3[1].item()),
        )
    return (
        Point(pt0[0].item(), pt0[1].item()),
        Point(pt1[0].item(), pt1[1].item()),
        Point(pt2[0].item(), pt2[1].item()),
        Point(pt3[0].item(), pt3[1].item()),
    )


def circle_angle_points(
    center: Point,
    radius: float,
    p1: Point,
    p2: Point,
    rel_tol: float = 1e-9,
    abs_tol: float = 1e-9,
) -> float:
    """Calculates the signed central angle in degrees in top-left screen coordinates.

    Validates that both points lie on the circle's circumference within a
    floating-point tolerance. In top-left screen coordinates (+x right, +y down),
    a positive angle indicates a clockwise rotation from p1 to p2, and a negative
    angle indicates a counter-clockwise rotation.

    Args:
        center: Point coordinates of the circle's center.
        radius: radius of the circle; must be greater than zero.
        p1: Point coordinates of the first point.
        p2: Point coordinates of the second point.
        rel_tol: relative tolerance for the radius check.
        abs_tol: absolute tolerance for the radius check.

    Returns:
        The signed angle from p1 to p2 in degrees within the range (-180.0, 180.0].

    Raises:
        ValueError: If the radius is not positive or if either point does not
            lie on the circle's circumference.

    Doc Test:

    >>> center = Point(100.0, 100.0)
    >>> radius = 50.0
    >>> p1 = Point(150.0, 100.0)
    >>> p2 = Point(100.0, 150.0)
    >>> angle = circle_angle_points(center, radius, p1, p2)
    >>> print(round(angle, 2))
    90.0
    """
    if radius <= 0:
        raise ValueError(f"Radius must be positive, got {radius}.")

    cx, cy = center
    x1, y1 = p1
    x2, y2 = p2

    dist1 = math.hypot(x1 - cx, y1 - cy)
    if not math.isclose(dist1, radius, rel_tol=rel_tol, abs_tol=abs_tol):
        raise ValueError(
            f"Point 1 {p1} is at distance {dist1}, expected radius {radius}."
        )

    dist2 = math.hypot(x2 - cx, y2 - cy)
    if not math.isclose(dist2, radius, rel_tol=rel_tol, abs_tol=abs_tol):
        raise ValueError(
            f"Point 2 {p2} is at distance {dist2}, expected radius {radius}."
        )

    angle1 = math.atan2(y1 - cy, x1 - cx)
    angle2 = math.atan2(y2 - cy, x2 - cx)

    diff_deg = (math.degrees(angle2 - angle1) + 180.0) % 360.0 - 180.0

    if math.isclose(diff_deg, -180.0, abs_tol=abs_tol):
        return 180.0

    return diff_deg


def circle_angles(radius: float, chord: float) -> tuple:
    """Calculate interior angles of isosceles triangle formed inside a circle.

    Args:
        radius (float): radius of circle
        chord (float): length of line between two points on circle

    Source:
        https://www.quora.com/How-do-you-find-the-angles-of-an-isosceles-triangle-given-three-sides

    Doc Test:

    >>> R = circle_angles(5., 6.)
    >>> assert round(R[0], 2) == 73.74
    >>> assert round(R[1], 2) == 53.13
    """
    top = math.acos((2.0 * radius**2 - chord**2) / (2.0 * radius**2))
    base = (180.0 - math.degrees(top)) / 2.0
    return math.degrees(top), base, base


def circle_angle_between_points(start: Point, end: Point, centre: Point) -> float:
    """Calculate angles between two points lying on a circle of known centre.

    Args:
        start: coordinates of first point
        end: coordinates of second point
        centre: coordinates of circle's centre

    Returns:
        angle (degrees)

    Source:
        Google AI!

    Doc Test:

    >>> P1 = Point(15, 10)
    >>> P2 = Point(10, 15)
    >>> C0 = Point(10, 10)
    >>> circle_angle_between_points(P1, P2, C0)
    90.0
    """
    # subtract center from each point
    angle1 = math.atan2(start.y - centre.y, start.x - centre.x)
    angle2 = math.atan2(end.y - centre.y, end.x - centre.x)
    # calculate difference and normalize
    diff = math.degrees(angle2 - angle1)
    angle_between = diff % 360
    return angle_between


def circle_tangent_angle(centre: Point, point: Point) -> float:
    """
    Calculates the angle of the tangent line at a given point on a circle.

    Args:
        centre: coordinates of circle's centre
        point: coordinates of point

    Returns:
        angle (float): tangent line in degrees (0 to 360).

    Source:
        Google AI!

    Doc Test:

    >>> P1 = Point(15, 10)
    >>> C0 = Point(10, 10)
    >>> circle_tangent_angle(C0, P1)
    90.0
    >>> C0 = Point(5, 5)
    >>> P1 = Point(7.5, 7.5)
    >>> circle_tangent_angle(C0, P1)
    135.0
    """
    # change in coordinates (vector from centre to point)
    dx = point.x - centre.x
    dy = point.y - centre.y
    # angle of the radius
    radius_angle_rad = math.atan2(dy, dx)
    # tangent is perpendicular, so add 90 degrees (pi/2 radians)
    tangent_angle_rad = radius_angle_rad + math.pi / 2
    tangent_angle_deg = math.degrees(tangent_angle_rad)
    # convert angle to range [0, 360]
    if tangent_angle_deg < 0:
        tangent_angle_deg += 360
    elif tangent_angle_deg >= 360:
        tangent_angle_deg -= 360
    return tangent_angle_deg


def circle_intersections(
    centre1: Point, radius1: float, centre2: Point, radius2: float
) -> list:
    """Calculate the intersection points of two circles.

    Args:
        centre1: coordinates of first circle's centre
        radius1: radius of first circle
        centre2: coordinates of second circle's centre
        radius2: radius of second circle

    Returns:
        list: any intersection points (0, 1 or 2)

    Source:
        Google AI!

    Doc Test:

    >>> circle_intersections(Point(0, 0), 5, Point(6, 0), 4)
    [Point(x=3.75, y=-3.307189138830738), Point(x=3.75, y=3.307189138830738)]
    >>> circle_intersections(Point(0, 0),1, Point(5, 0), 1)  # separate
    []
    >>> circle_intersections(Point(0, 0),10, Point(0, 0), 5)  # 2 inside 1
    []
    >>> circle_intersections(Point(0, 0),5, Point(9, 0), 4) # tangent
    [Point(x=5.0, y=0.0)]

    """
    # distance between centers
    c2c = math.sqrt((centre2.x - centre1.x) ** 2 + (centre2.y - centre1.y) ** 2)
    # non-intersecting cases?
    if c2c > radius1 + radius2:
        return []  # separate
    if c2c < abs(radius1 - radius2):
        return []  # circle is contained within the other
    if c2c == 0 and radius1 == radius2:
        return []  # coincident (infinite intersection points!)
    # intermediate values
    a = (radius1**2 - radius2**2 + c2c**2) / (2 * c2c)
    h = math.sqrt(radius1**2 - a**2)
    # point where common chord intersects line connecting centers
    x2 = centre1.x + a * (centre2.x - centre1.x) / c2c
    y2 = centre1.y + a * (centre2.y - centre1.y) / c2c
    # calculate the intersection points
    x3 = x2 + h * (centre2.y - centre1.y) / c2c
    y3 = y2 - h * (centre2.x - centre1.x) / c2c
    x4 = x2 - h * (centre2.y - centre1.y) / c2c
    y4 = y2 + h * (centre2.x - centre1.x) / c2c
    # return point(s)
    if h == 0:
        return [Point(x3, y3)]  # tangent circles (one point)
    return [Point(x3, y3), Point(x4, y4)]


def line_circle_intersections(
    p1: Point,
    p2: Point,
    center: Point,
    radius: float,
    segment_only: bool = True,
    eps: float = 1e-9,
) -> list[tuple[float, float]]:
    """Calculates the intersection points between a line (or segment) and a circle.

    The calculation is coordinate-orientation agnostic and works identically in
    both top-left screen coordinates (x right, y down) and standard Cartesian
    coordinates (x right, y up), provided all inputs share the same coordinate space.

    Source for code is Google AI

    Args:
        p1: Point `(x, y)` representing the starting point of the line.
        p2: Point `(x, y)` representing the ending point of the line.
        center: Point `(cx, cy)` representing the center point of the circle.
        radius: radius of the circle.
        segment_only: if True, restricts returned intersections to those lying
            on the finite line segment between `p1` and `p2`. If False, treats
            the line as infinite. Defaults to True.
        eps: Floating-point tolerance for zero comparisons, tangency checks,
            and segment boundary bounds. Defaults to 1e-9.

    Returns:
        list of `(x, y)` tuples representing the intersection points.

        Contains 0 points if there is no intersection, 1 point if the line is
        tangent to the circle (or only one endpoint crosses the boundary),
        and 2 points if the line passes cleanly through the circle.

    Doc Test:
        >>> points = line_circle_intersections((100, 100), (400, 400), (250, 250), 100)
        >>> assert points == [(179.28932188134524, 179.28932188134524), (320.71067811865476, 320.71067811865476)]
    """
    x1, y1 = p1
    x2, y2 = p2
    cx, cy = center
    dx = x2 - x1
    dy = y2 - y1
    fx = x1 - cx
    fy = y1 - cy
    a = dx**2 + dy**2
    if a < eps:
        if abs((fx**2 + fy**2) - radius**2) < eps:
            return [p1]
        return []
    b = 2 * (fx * dx + fy * dy)
    c = (fx**2 + fy**2) - radius**2

    discriminant = b**2 - 4 * a * c
    if discriminant < -eps:
        return []

    intersections = []
    sqrt_disc = math.sqrt(max(0.0, discriminant))

    t_values = [(-b - sqrt_disc) / (2 * a)]
    if discriminant > eps:
        t_values.append((-b + sqrt_disc) / (2 * a))

    for t in t_values:
        if not segment_only or (-eps <= t <= 1.0 + eps):
            ix = x1 + t * dx
            iy = y1 + t * dy
            intersections.append(Point(ix, iy))

    return intersections


def circle_line_intersections(
    centre: Point,
    radius: float,
    radial_angle: float,
    offset: float,
) -> list[tuple[float, float]]:
    """Calculate intersection points on a circle from line parallel to radius

    Args:
        centre (Point): circle centre coordinates (x, y)
        radius (float): circle radius
        radial_angle (float): radial angle in degrees
        offset (float): perpendicular distance of parallel line

    Returns:
        list: intersection Points (0, 1, or 2 points)

    Notes:
        Coordinates assume a top-left origin (x->right, y->down)

    Doc Test:

    >>> points = circle_line_intersections(Point(200,150), 100, 45, 60)
    >>> print("Intersection point 0:", points[0])
    Intersection point 0: Point(x=214.14213562373095, y=248.99494936611666)
    >>> print("Intersection point 1:", points[1])
    Intersection point 1: Point(x=101.00505063388334, y=135.85786437626905)
    >>> points = circle_line_intersections(Point(200,150), 100, 45, 600)
    >>> print("Intersection points:", points)  # no intersects
    Intersection points: []
    """
    # does line miss circle completely?
    if abs(offset) > radius:
        return []
    # setup calculation inputs
    cx, cy = centre.x, centre.y
    theta = math.radians(radial_angle)
    # unit vector along radial direction
    dx = math.cos(theta)
    dy = math.sin(theta)
    # unit vector perpendicular to radial direction (ninety degrees clockwise)
    nx = -dy
    ny = dx
    # closest point on parallel line to circle centre
    px = cx + offset * nx
    py = cy + offset * ny
    # tangent case (1 intersection point)
    if math.isclose(abs(offset), radius, rel_tol=1e-9):
        return [Point(px, py)]
    # distance from closest point to circle's edge along parallel line
    half_chord = math.sqrt(radius**2 - offset**2)
    # determine points
    p1 = Point(px + half_chord * dx, py + half_chord * dy)
    p2 = Point(px - half_chord * dx, py - half_chord * dy)

    return [p1, p2]


def circle_chord_endpoints(
    centre: Point, radius: float, start: Point, chord: float
) -> tuple:
    """Calculate the two possible endpoints of a chord.

    Args:
        centre (Point): coordinates of circle's centre
        radius (float): radius of circle
        chord (float): length of line between two points on circle
        start (Point): coordinates of point on circle

    Returns:
        tuple (Point, Point):
            coordinates of two possible endpoints

    Source:
        Google AI!

    Doc Test:

    >>> center = Point(0, 0)
    >>> radius = 5
    >>> start = Point(5, 0) # A point on the circle
    >>> chord = 8
    >>> circle_chord_endpoints(center, radius, start, chord)
    (Point(x=-1.4000000000000008, y=4.8), Point(x=-1.4000000000000008, y=-4.8))
    >>> chord = 80
    >>> # circle_chord_endpoints(center, radius, start, chord)
    >>> # "Chord length cannot be greater than the diameter."
    >>> chord = 8
    >>> start = Point(50, 50)
    >>> # circle_chord_endpoints(center, radius, start, chord)
    >>> # "Starting point is not on the circle."
    """
    # starting point is on the circle?
    distance_to_center = math.sqrt(
        (start.x - centre.x) ** 2 + (start.y - centre.y) ** 2
    )
    if not math.isclose(distance_to_center, radius):
        feedback("Starting point is not on the circle.", stop=True, warn=True)
    # chord length is valid?
    if chord > 2 * radius:
        feedback(
            "Chord length cannot be greater than the diameter.", stop=True, warn=True
        )
    # angle subtended by the chord at the center using Law of Cosines
    # L^2 = R^2 + R^2 - 2*R*R*cos(theta)
    # cos(theta) = (2*R^2 - L^2) / (2*R^2)
    # theta = acos(...)
    cos_theta = (2 * radius**2 - chord**2) / (2 * radius**2)
    # clamp the value to [-1, 1] to avoid math domain errors due to floating point inaccuracies
    cos_theta = max(-1, min(1, cos_theta))
    theta = math.acos(cos_theta)  # radians
    # initial angle of starting point relative to center
    alpha = math.atan2(start.y - centre.y, start.x - centre.x)
    # two possible angles for second endpoint: alpha + theta & alpha - theta
    angle1 = alpha + theta
    angle2 = alpha - theta
    # convert polar to Cartesian coordinates
    end_x1 = centre.x + radius * math.cos(angle1)
    end_y1 = centre.y + radius * math.sin(angle1)
    end_x2 = centre.x + radius * math.cos(angle2)
    end_y2 = centre.y + radius * math.sin(angle2)
    return Point(end_x1, end_y1), Point(end_x2, end_y2)


def circle_to_chord(radius: float, chord: float) -> float:
    """Calculate the distance between centre of a chord and the circumference

    Args:
        radius (float): radius of circle
        chord (float): length of line between two points on circle

    Returns:
        float:
            distance between centre of a chord and the diameter

    Doc Test:

    >>> circle_to_chord(15.0, 24.0)
    6.0
    """
    return radius - math.sqrt(radius**2 - (chord / 2.0) ** 2)


def hexhex_label(ring, position, num_rings, rows_from="bottom", lower=True):
    """
    Convert ring/position to a column-row label.

    Parameters
    ----------
    ring : int
        Ring number. 0 is the centre.

    position : int
        Position around the ring.
        Position 0 is the north-east hex.
        Positions increase clockwise.

    num_rings : int
        Number of rings outside the centre.

    rows_from : str, optional
        "bottom" (default): bottom row is row 1.
        "top": top row is row 1.

    Returns
    -------
    str
        A label such as "A1", "D4", or "G7".

    The south-west corner is A1 when rows_from="bottom".
    The north-west corner is A1 when rows_from="top".
    """

    def number_to_letters(n):
        """
        Convert zero-based column number to spreadsheet-style letters:
        0 -> A, 1 -> B, ..., 25 -> Z, 26 -> AA, etc.
        """
        result = ""

        while True:
            n, remainder = divmod(n, 26)
            result = chr(ord("A") + remainder) + result

            if n == 0:
                break

            n -= 1

        return result

    if not 0 <= ring <= num_rings:
        raise ValueError(f"ring must be between 0 and {num_rings}")

    if rows_from not in ("bottom", "top"):
        raise ValueError("rows_from must be either 'bottom' or 'top'")

    if ring == 0:
        if position != 0:
            raise ValueError("The centre hex has position 0 only")

        col_offset = 0
        row_offset = 0

    else:
        if not 0 <= position < 6 * ring:
            raise ValueError(f"position must be between 0 and {6 * ring - 1}")

        # Position 0 = north-east corner.
        col_offset = ring
        row_offset = ring

        # Clockwise directions around the ring.
        directions = [
            (0, -1),  # NE -> E
            (-1, -1),  # E  -> SE
            (-1, 0),  # SE -> SW
            (0, 1),  # SW -> W
            (1, 1),  # W  -> NW
            (1, 0),  # NW -> NE
        ]

        side, offset = divmod(position, ring)

        # Move around completed sides.
        for i in range(side):
            dc, dr = directions[i]
            col_offset += dc * ring
            row_offset += dr * ring

        # Move along current side.
        dc, dr = directions[side]
        col_offset += dc * offset
        row_offset += dr * offset

    # Column numbering is always left-to-right.
    column_index = num_rings + col_offset
    column = number_to_letters(column_index)
    if lower:
        column = column.lower()

    # Row numbering can run in either direction.
    if rows_from == "bottom":
        row = num_rings + row_offset + 1
    else:
        row = num_rings - row_offset + 1

    return column, row


@lru_cache(maxsize=None)
def hexgrid_diagonal_cells(cols: int, rows: int, start_cell: Corner) -> dict:
    """Return dict keyed on diagonals angled away from the start_cell for pointy grid.

    Args:
        cols (int): number of columns in the hexagonal grid
        rows (int): number of rows in the hexagonal grid
        start_cell (Corner): the location of the cell for the first diagonal

    Example:

    For cols=5 rows=5 start_cell='bl', the result is:
        {1: [[1, 5]],
         2: [[2, 5], [1, 4], [1, 3]],
         3: [[3, 5], [2, 4], [2, 3], [1, 2], [1, 1]],
         4: [[4, 5], [3, 4], [3, 3], [2, 2], [2, 1]],
         5: [[5, 5], [4, 4], [4, 3], [3, 2], [3, 1]],
         6: [[5, 4], [5, 3], [4, 2], [4, 1]],
         7: [[5, 2], [5, 1]]}

    Doc Test:

    >>> hexgrid_diagonal_cells(5, 5, Corner.TOP_LEFT)
    {1: [[1, 1]], 2: [[2, 1], [1, 2], [1, 3]], 3: [[3, 1], [2, 2], [2, 3], [1, 4], [1, 5]], 4: [[4, 1], [3, 2], [3, 3], [2, 4], [2, 5]], 5: [[5, 1], [4, 2], [4, 3], [3, 4], [3, 5]], 6: [[5, 2], [5, 3], [4, 4], [4, 5]], 7: [[5, 4], [5, 5]]}
    >>> hexgrid_diagonal_cells(5, 5, Corner.BOTTOM_LEFT)
    {1: [[1, 5]], 2: [[2, 5], [1, 4], [1, 3]], 3: [[3, 5], [2, 4], [2, 3], [1, 2], [1, 1]], 4: [[4, 5], [3, 4], [3, 3], [2, 2], [2, 1]], 5: [[5, 5], [4, 4], [4, 3], [3, 2], [3, 1]], 6: [[5, 4], [5, 3], [4, 2], [4, 1]], 7: [[5, 2], [5, 1]]}
    """
    # validate
    if start_cell not in [
        Corner.BOTTOM_LEFT,
        Corner.TOP_LEFT,
        Corner.BOTTOM_RIGHT,
        Corner.TOP_RIGHT,
    ]:
        raise ValueError("The start_cell must be of type Corner")

    # setup variables
    diagonals = {}
    even_rows = 1 if rows % 2 == 0 else 0
    even_cols = 1 if cols % 2 == 0 else 0
    no_of_diagonals = cols + rows // 2 - even_rows + even_cols
    odd_rows_in_grid = rows % 2 != 0
    # print(f"!!! {cols=} {rows=} {start_cell=} {no_of_diagonals=} {odd_rows_in_grid=}")

    match start_cell:
        case Corner.BOTTOM_LEFT:  # direction = "up_and_to_the_left"
            start_row = rows
            start_col = 1
        case Corner.TOP_LEFT:  # direction = "down_and_to_the_left"
            start_row = 1
            start_col = 1
        case Corner.BOTTOM_RIGHT:  # direction = "up_and_to_the_right"
            start_row = rows
            start_col = cols
        case Corner.TOP_RIGHT:  # direction = "down_and_to_the_right"
            start_row = 1
            start_col = cols
        case _:
            raise ValueError(f"start_cell must be: bl, br, tl, tr; not {start_cell}")

    diagonal = 1
    row = start_row
    col = start_col
    path = []

    while diagonal <= no_of_diagonals:
        # breakpoint()
        while True:
            if (col <= cols and col >= 1) and (row <= rows and row >= 1):
                path.append([col, row])

            match start_cell:
                case Corner.BOTTOM_LEFT:
                    row -= 1
                    even_row = 1 if row % 2 == 0 else 0
                    col = col - 1 if even_row else col
                case Corner.TOP_LEFT:
                    row += 1
                    even_row = 1 if row % 2 == 0 else 0
                    col = col - 1 if even_row else col
                case Corner.BOTTOM_RIGHT:
                    row -= 1
                    odd_row = row % 2 != 0
                    col = col + 1 if odd_row else col
                case Corner.TOP_RIGHT:
                    row += 1
                    odd_row = row % 2 != 0
                    col = col + 1 if odd_row else col

            match start_cell:
                case Corner.BOTTOM_LEFT:
                    if row < 1 or col < 1:
                        break
                case Corner.TOP_LEFT:
                    if row > rows or col < 1:
                        break
                case Corner.BOTTOM_RIGHT:
                    if row < 1 or col > cols:
                        break
                case Corner.TOP_RIGHT:
                    if row > rows or col > cols:
                        break

        if path:
            diagonals[diagonal] = path
        diagonal += 1

        match start_cell:
            case Corner.BOTTOM_LEFT | Corner.TOP_LEFT:
                row = start_row
                col = diagonal  # shift-to-right
            case Corner.BOTTOM_RIGHT | Corner.TOP_RIGHT:
                row = start_row
                col = cols - diagonal + 1  # shift-to-left

        if col > cols or col < 1:  # CAN'T exceed cols; move up/down row(s) instead
            match start_cell:
                case Corner.BOTTOM_LEFT:
                    row = row - (diagonal - cols) * 2
                    if odd_rows_in_grid:
                        row += 1
                    col = cols
                case Corner.TOP_LEFT:
                    row = (diagonal - cols) * 2
                    col = cols
                case Corner.BOTTOM_RIGHT:
                    row = row - (diagonal - cols) * 2
                    if not odd_rows_in_grid:
                        row += 1
                    col = 1
                case Corner.TOP_RIGHT:
                    row = (diagonal - cols) * 2 + 1
                    col = 1

        path = []

    return diagonals


# @lru_cache(maxsize=None) - can't hash grid !
def hexgrid_alphanumeric(
    diagonal_dict: dict, start_cell: Corner, lower: bool = True
) -> dict:
    """
    Create a dict of (diagonal_column, row_number) values keyed on each (col, row)
    coordinates value in a pointy-topped, even-offset hex grid

    Args:
    - diagonal_dict (dict)): a dict with key being a diagonal number;
      and value being a list of pairs of (col, row) values in that diagonal
    - start_cell (Corner): the location of the cell for the first diagonal
    - lower (bool): if True (default), make the diagonal letter lowercase

    Returns:
        tuple[str, int]: diagonal letter and the 1-based position of the row

    Doc Test:

    >>> grid = {1: [[1, 5]], 2: [[2, 5], [1, 4], [1, 3]], 3: [[3, 5], [2, 4], [2, 3], [1, 2], [1, 1]], 4: [[4, 5], [3, 4], [3, 3], [2, 2], [2, 1]], 5: [[5, 5], [4, 4], [4, 3], [3, 2], [3, 1]], 6: [[5, 4], [5, 3], [4, 2], [4, 1]], 7: [[5, 2], [5, 1]]}
    >>> hexgrid_alphanumeric(diagonal_dict=grid, start_cell=Corner.BOTTOM_LEFT)
    {(1, 5): ('a', 1), (2, 5): ('b', 1), (1, 4): ('b', 2), (1, 3): ('b', 3), (3, 5): ('c', 1), (2, 4): ('c', 2), (2, 3): ('c', 3), (1, 2): ('c', 4), (1, 1): ('c', 5), (4, 5): ('d', 1), (3, 4): ('d', 2), (3, 3): ('d', 3), (2, 2): ('d', 4), (2, 1): ('d', 5), (5, 5): ('e', 1), (4, 4): ('e', 2), (4, 3): ('e', 3), (3, 2): ('e', 4), (3, 1): ('e', 5), (5, 4): ('f', 2), (5, 3): ('f', 3), (4, 2): ('f', 4), (4, 1): ('f', 5), (5, 2): ('g', 4), (5, 1): ('g', 5)}
    """

    def numbers_to_letters(n: int) -> str:
        """
        Convert 0 -> A, 1 -> B, ..., 25 -> Z, 26 -> AA, etc.
        """
        result = ""
        while True:
            n, remainder = divmod(n, 26)
            result = chr(ord("A") + remainder) + result
            if n == 0:
                return result
            n -= 1

    result = {}
    if not diagonal_dict:
        return result
    # validate
    if not isinstance(diagonal_dict, dict):
        raise ValueError(f"diagonal_dict must be a dict, not a {type(diagonal_dict)}")
    if start_cell not in [
        Corner.BOTTOM_LEFT,
        Corner.TOP_LEFT,
        Corner.BOTTOM_RIGHT,
        Corner.TOP_RIGHT,
    ]:
        raise ValueError("The start_cell must be of type Corner")

    total_rows = 1
    for key, value in diagonal_dict.items():
        for col_row in value:
            total_rows = col_row[1] if col_row[1] > total_rows else total_rows

    for key, value in diagonal_dict.items():
        # print(key, value, numbers_to_letters(key - 1))
        for col_row in value:
            diagonal_letter = numbers_to_letters(key - 1)
            letter = numbers_to_letters(key)
            if lower:
                letter = diagonal_letter.lower()
            if start_cell in [Corner.BOTTOM_LEFT, Corner.BOTTOM_RIGHT]:
                _row = total_rows - col_row[1] + 1
            else:
                _row = col_row[1]
            result[col_row[0], col_row[1]] = (letter, _row)

    return result


# @lru_cache(maxsize=None) - can't hash grid !!!
def hexgrid_diagonal_coords(
    col: int,
    row: int,
    diagonal_dict: dict,
    number_from_bottom: bool = True,
    lower: bool = True,
) -> tuple[str, int]:
    """
    Convert a 1-based (row, col) coordinate for a pointy-topped
    offset hex grid into a (diagonal_column, row_number) identifier.

    Args:
    - col (int):  1-based column, counted from the LEFT.
    - row (int): 1-based row, counted from the TOP.
    - diagonal_dict (dict)): a dict with key being a diagonal number;
      and value being a list of pairs of (col, row) values in that diagonal
    - number_from_bottom(bool): if True (default), rows number from 1-upwards
    - lower (bool): if True (default), make the diagonal letter lowercase

    Returns:
        tuple[str, int]: diagonal letter and the 1-based position of the row

    Doc Test:

    >>> grid = {1: [[1, 5]], 2: [[2, 5], [1, 4], [1, 3]], 3: [[3, 5], [2, 4], [2, 3], [1, 2], [1, 1]], 4: [[4, 5], [3, 4], [3, 3], [2, 2], [2, 1]], 5: [[5, 5], [4, 4], [4, 3], [3, 2], [3, 1]], 6: [[5, 4], [5, 3], [4, 2], [4, 1]], 7: [[5, 2], [5, 1]]}
    >>> hexgrid_diagonal_coords(row=1, col=1, diagonal_dict=grid)
    ('d', 5)
    >>> hexgrid_diagonal_coords(row=1, col=4, diagonal_dict=grid)
    ('g', 5)
    >>> hexgrid_diagonal_coords(row=5, col=1, diagonal_dict=grid)
    ('b', 1)
    >>> hexgrid_diagonal_coords(row=5, col=3, diagonal_dict=grid)
    ('d', 1)
    """

    def numbers_to_letters(n: int) -> str:
        """
        Convert 0 -> A, 1 -> B, ..., 25 -> Z, 26 -> AA, etc.
        """
        result = ""
        while True:
            n, remainder = divmod(n, 26)
            result = chr(ord("A") + remainder) + result
            if n == 0:
                return result
            n -= 1

    if not diagonal_dict:
        return None
    if not isinstance(diagonal_dict, dict):
        raise ValueError(f"diagonal_dict must be a dict, not a {type(diagonal_dict)}")

    total_rows = 1
    for key, value in diagonal_dict.items():
        for col_row in value:
            total_rows = col_row[1] if col_row[1] > total_rows else total_rows

    for key, value in diagonal_dict.items():
        if [col, row] in value:
            diagonal_letter = numbers_to_letters(key)
            if lower:
                diagonal_letter = diagonal_letter.lower()
            if number_from_bottom:
                output_row = total_rows - row + 1
            else:
                output_row = row
            return diagonal_letter, output_row

    return None


def equilateral_height(side: Any) -> float:
    """Calculate height of equilateral triangle from a side.

    Doc Test:

    >>> equilateral_height(5)
    4.330127018922194
    """
    try:
        _side = float(side)
        return math.sqrt(_side**2 - (0.5 * _side) ** 2)
    except ValueError:
        feedback("Equilateral height must be an decimal or integer number.", True)
        return 0.0


def rotate_point_around_point(
    point_to_rotate: tuple, center_point: tuple, angle: float
) -> Point:
    """
    Rotates a point around another point by a specified angle.

    Args:
        point_to_rotate: the (x, y) coordinates of the point to rotate
        center_point: the (x, y) coordinates of the point to rotate around
        angle (float): the rotation angle in degrees (anti-clockwise)

    Returns:
        Point: The (x, y) coordinates of the rotated point (rounded to 8 decimals)

    Doc Test:

    >>> rotate_point_around_point((2,2), (1,1), 90)
    Point(x=2.0, y=0.0)
    >>> rotate_point_around_point((2,2), (1,3), 45)
    Point(x=1.0, y=1.58578644)
    >>> rotate_point_around_point((10,0), (0,0), 90)
    Point(x=0.0, y=-10.0)
    """
    x, y = point_to_rotate
    cx, cy = center_point
    angle_radians = math.radians(-angle)
    # Translate the point so that the center of rotation is the origin
    translated_x = x - cx
    translated_y = y - cy
    # Perform the rotation
    rotated_x = translated_x * math.cos(angle_radians) - translated_y * math.sin(
        angle_radians
    )
    rotated_y = translated_x * math.sin(angle_radians) + translated_y * math.cos(
        angle_radians
    )
    # Translate the rotated point back to the original center
    final_x = rotated_x + cx
    final_y = rotated_y + cy
    return Point(round(final_x, 8), round(final_y, 8))


def _rotate_point_around_point(
    point_to_rotate: Point, center_point: Point, angle: float
) -> Point:
    """
    Rotates a point around another point by a specified angle.

    Args:
        point_to_rotate: the Point to rotate
        center_point: the Point to rotate around
        angle (float): the rotation angle in degrees (anti-clockwise)

    Returns:
        Point: The (x, y) coordinates of the rotated point (rounded to 8 decimals)

    Doc Test:

    >>> rotate_point_around_point(Point(2,2), Point(1,1), 90)
    Point(x=2.0, y=0.0)
    >>> rotate_point_around_point(Point(2,2), Point(1,3), 45)
    Point(x=1.0, y=1.58578644)
    >>> rotate_point_around_point(Point(10,0), Point(0,0), 90)
    Point(x=0.0, y=-10.0)
    """
    return rotate_point_around_point(
        point_to_rotate=(point_to_rotate.x, point_to_rotate.y),
        center_point=(center_point.x, center_point.y),
        angle=angle,
    )


def rectangles_overlap(rect1: tuple, rect2: tuple) -> bool:
    """Check if rectangles overlap, given top-left and bottom-right coordinates

    Args:
        rect1 (tuple): (x1, y1, x2, y2) for the first rectangle.
        rect2 (tuple): (x1, y1, x2, y2) for the second rectangle.

    Returns:
        bool: True if rectangles overlap, else False

    Doc Test:

    >>> rect_a = (0, 0, 10, 10)  # Top-left (0,0), Bottom-right (10,10)
    >>> rect_b = (5, 5, 15, 15)  # Top-left (5,5), Bottom-right (15,15)
    >>> rect_c = (20, 20, 30, 30) # Top-left (20,20), Bottom-right (30,30)
    >>> rectangles_overlap(rect_a, rect_b)
    True
    >>> rectangles_overlap(rect_a, rect_c)
    False
    """
    x1_a, y1_a, x2_a, y2_a = rect1
    x1_b, y1_b, x2_b, y2_b = rect2
    # Check for horizontal separation
    if x2_a < x1_b or x1_a > x2_b:
        return False
    # Check for vertical separation (y-coordinates increase downwards)
    if y2_a < y1_b or y1_a > y2_b:
        return False
    # Overlap found
    return True


def rectangle_vertices(
    p1: Point,
    p2: Point,
    height: float,
    angle_deg: float,
    given_edge: str = "top",
) -> tuple[Point, Point]:
    """Calculates the two opposite vertices of a rotated rectangle.

    Coordinate system: (0, 0) is at the top-left (+x is right, +y is down).

    Args:
        p1: left vertex of the given edge (top-left or bottom-left).
        p2: right vertex of the given edge (top-right or bottom-right).
        height: height of the rectangle.
        angle_deg: rotation angle in degrees, anti-clockwise from East (+x).
        given_edge: either "top" (p1=TL, p2=TR) or "bottom" (p1=BL, p2=BR).

    Returns:
        A tuple containing the two calculated Points:
        - If given_edge == "top": returns (bottom_left, bottom_right)
        - If given_edge == "bottom": returns (top_left, top_right)

    Doc Test:

    >>> bl, br = rectangle_vertices(Point(10, 20), Point(60, 20), 30, 0, "top")
    >>> print(f"Bottom-Left: {bl}, Bottom-Right: {br}")
    Bottom-Left: Point(x=10.0, y=50.0), Bottom-Right: Point(x=60.0, y=50.0)
    >>> bl, br = rectangle_vertices((50, 100), (50, 50), 30, 90, "top")
    >>> print(f"Bottom-Left: ({bl[0]:.1f}, {bl[1]:.1f}), Bottom-Right: ({br[0]:.1f}, {br[1]:.1f})")
    Bottom-Left: (80.0, 100.0), Bottom-Right: (80.0, 50.0)
    """
    if given_edge not in ("top", "bottom"):
        raise ValueError("given_edge must be either 'top' or 'bottom'")

    # Convert angle to radians
    theta = math.radians(angle_deg)

    # In a top-left (0,0) coordinate system (+x right, +y down):
    # Moving anti-clockwise by theta from East (+x) means the "top" edge vector
    # points along (cos(theta), -sin(theta)).

    dx = height * math.sin(theta)
    dy = height * math.cos(theta)
    # If we are given the bottom edge, we need to move "up" (opposite to downward)
    if given_edge == "bottom":
        dx = -dx
        dy = -dy

    new_p1 = Point(p1[0] + dx, p1[1] + dy)
    new_p2 = Point(p2[0] + dx, p2[1] + dy)

    return new_p1, new_p2


def racetrack_rectangle_properties(ur: Point, lr: Point, width: float) -> tuple:
    """Calculate center point and anti-clockwise rotation of a Rectangle.

    Args:
        ur (Point): upper-right coordinate
        lr (Point): lower-right coordinate
        width (float): width of the rectangle

    Returns:
        tuple (Point, float): center, rotation in degrees

    Doc Test:

    >>> ur_pt = Point(2, 2)
    >>> lr_pt = Point(2, 0)
    >>> width = 2
    >>> center, rotation = racetrack_rectangle_properties(ur_pt, lr_pt, width)
    >>> assert center == Point(x=1.0, y=1.0)
    >>> assert rotation == 0.0

    >>> ur_pt = Point(3, 3)
    >>> lr_pt = Point(4, 2)
    >>> width = 2.82843  # sqrt 8
    >>> center, rotation = racetrack_rectangle_properties(ur_pt, lr_pt, width)
    >>> assert center == Point(x=2.499998983444267, y=1.4999989834442669)
    >>> assert rotation == 45.0
    """
    # ---- calculate the vector of the right edge (from LR to UR)
    dx = ur.x - lr.x
    dy = ur.y - lr.y
    # ---- calculate the height (length of the right edge)
    height = math.sqrt(dx**2 + dy**2)
    # ---- calculate the midpoint of the right edge
    midpoint_right = Point((ur.x + lr.x) / 2, (ur.y + lr.y) / 2)
    # ---- calculate the rotation angle
    # atan2(dy, dx) gives the angle of the right edge vector.
    # In an unrotated rectangle (0°), the right edge points straight up (90°).
    # Therefore, rotation = edge_angle - 90 degrees
    edge_angle_rad = math.atan2(dy, dx)
    rotation_deg = math.degrees(edge_angle_rad) - 90
    # Normalize angle to be within (0, 360) or (-180, 180)
    rotation_deg = rotation_deg % 360
    # ---- find the center point
    # Move from the midpoint_right towards the "left" (inside).
    # If the 'up' vector is (dx, dy), the 'left' vector is (-dy, dx).
    # Normalize this and multiply by half the width
    unit_inward_x = -dy / height
    unit_inward_y = dx / height
    center_x = midpoint_right.x + (width / 2) * unit_inward_x
    center_y = midpoint_right.y + (width / 2) * unit_inward_y
    center = Point(center_x, center_y)
    # print(center, rotation_deg)
    return center, rotation_deg


if __name__ == "__main__":
    import doctest

    doctest.testmod()
