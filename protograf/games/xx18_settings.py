# -*- coding: utf-8 -*-
"""
protograf 18XX game default settings (color and sizes)
"""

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
    "XX18_TRACK_SOLID_WIDTH": 0.25,  # cm
    "XX18_TRACK_DASHED_WIDTH": 0.25,  # cm
    "XX18_TRACK_INNER_WIDTH": 0.33,  # cm
    "XX18_TRACK_OUTER_WIDTH": 0.45,  # cm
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
    "XX18_STROKE_WIDTH": 1.5,  # points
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
    "XX18_TEXT_LETTER": 20,  # points
    "XX18_TEXT_FONT_LETTER": "Times-Bold",
    # ---- color constants
    "XX18_TILE_YELLOW": "#FDD800",
    "XX18_TILE_GREEN": "#91BE2E",
    "XX18_TILE_BROWN": "#D46C27",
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
