# -*- coding: utf-8 -*-
"""
protograf 18XX existing tiles & game tile sets
"""

# project
from protograf.utils.structures import XXTile

# local
from .xx18_settings import DEFAULT_SETTINGS
from protograf.protos import text, Text

# ---- base tile colors
YELLOW = DEFAULT_SETTINGS["XX18_TILE_YELLOW"]
GREEN = DEFAULT_SETTINGS["XX18_TILE_GREEN"]
BROWN = DEFAULT_SETTINGS["XX18_TILE_BROWN"]
GRAY = DEFAULT_SETTINGS["XX18_TILE_GRAY"]
GREY = DEFAULT_SETTINGS["XX18_TILE_GREY"]
LETTER = DEFAULT_SETTINGS["XX18_TEXT_FONT_LETTER"]


# ---- Common Single Tiles
XX18_EXISTING = {
    "1": {
        "fill": YELLOW,
        "features": [
            ("track", "sw,n,t,0.25"),
            ("track", "s,ne,t,0.75"),
            ("revenue", (120, 0.7), "10"),
            ("revenue", (300, 0.7), "10"),
        ],
    },
    "2": {
        "fill": YELLOW,
        "features": [
            ("track", "s,n,t,0.8"),
            ("track", "se,ne,t"),
            ("revenue", (230, 0.6), "10"),
            ("revenue", (55, 0.5), "10"),
        ],
    },
    "3": {
        "fill": YELLOW,
        "features": [("track", "s,sw,t"), ("revenue", (120, 0.1), "10")],
    },
    "4": {
        "fill": YELLOW,
        "features": [("track", "s,n,t"), ("revenue", (0, 0.4), "10")],
    },
    "5": {
        "fill": YELLOW,
        "features": [("track", "s se"), ("city",), ("revenue", (220, 0.6), "20")],
    },
    "6": {
        "fill": YELLOW,
        "features": [("track", "s ne"), ("city",), ("revenue", (220, 0.6), "20")],
    },
    "7": {
        "fill": YELLOW,
        "features": [("track", "sw,s")],
    },
    "8": {
        "fill": YELLOW,
        "features": [("track", "s,nw")],
    },
    "9": {
        "fill": YELLOW,
        "features": [("track", "s,n")],
    },
    "10": {
        "fill": GREEN,
        "features": [
            ("track_edge", (290, 0.3), "n", 0.1),
            ("city", (300, 0.5)),
            ("track_edge", (140, 0.3), "s", 0.1),
            ("city", (120, 0.5)),
            ("revenue", (45, 0.5), "30"),
            ("revenue", (225, 0.5), "30"),
        ],
    },
    "11": {
        "fill": GREEN,
        "features": [
            ("track", "s,ne s,nw nw,ne,t"),
            ("letter", (270, 0.5), "HALT"),
        ],
    },
    "12": {
        "fill": GREEN,
        "features": [("track", "s se sw"), ("city",), ("revenue", (220, 0.6), "30")],
    },
    "13": {
        "fill": GREEN,
        "features": [("track", "s ne nw"), ("city",), ("revenue", (270, 0.6), "30")],
    },
    "14": {
        "fill": GREEN,
        "features": [
            ("track", "s,n sw,ne"),
            ("cityx2",),
            ("revenue", (300, 0.66), "30"),
        ],
    },
    "15": {
        "fill": GREEN,
        "features": [
            ("track", "s,n nw sw"),
            ("cityx2",),
            ("revenue", (300, 0.66), "30"),
        ],
    },
    "16": {
        "fill": GREEN,
        "features": [("track", "s,nw sw,n"), ("bridge", (180, 0.3), 320)],
    },
    "17": {
        "fill": GREEN,
        "features": [("track", "sw,n"), ("track", "s,ne")],
    },
    "18": {
        "fill": GREEN,
        "features": [("track", "s,n ne,se")],
    },
    "19": {
        "fill": GREEN,
        "features": [("track", "s,n nw,ne"), ("bridge", (270, 0.25), 90)],
    },
    "20": {
        "fill": GREEN,
        "features": [("track", "s,n sw,ne"), ("bridge", (0, 0), 120)],
    },
    "21": {
        "fill": GREEN,
        "features": [
            ("track", "s,nw ne,n"),
        ],
    },
    "22": {
        "fill": GREEN,
        "features": [
            ("track", "s,ne nw,n"),
        ],
    },
    "23": {
        "fill": GREEN,
        "features": [("track", "s,n s,ne")],
    },
    "24": {
        "fill": GREEN,
        "features": [("track", "s,n s,nw")],
    },
    "25": {
        "fill": GREEN,
        "features": [("track", "s,nw s,ne")],
    },
    "26": {
        "fill": GREEN,
        "features": [("track", "s,n nw,n")],
    },
    "27": {
        "fill": GREEN,
        "features": [("track", "s,n s,sw")],
    },
    "28": {
        "fill": GREEN,
        "features": [("track", "s,nw sw,nw")],
    },
    "29": {
        "fill": GREEN,
        "features": [("track", "s,nw s,sw")],
    },
    "30": {
        "fill": GREEN,
        "features": [("track", "s,ne s,sw")],
    },
    "31": {
        "fill": GREEN,
        "features": [("track", "s,se s,nw")],
    },
    "32": {
        "fill": BROWN,
        "features": [
            ("revenue", (270, 0.2), "70"),
            (text("London"), (90, 0.1)),
        ],
    },
    "33": {
        "fill": BROWN,
        "features": [
            ("track_edge", (240, 0.47), "nw", 0.1),
            ("track_edge", (60, 0.5), "s", -0.1),
            ("track_edge", (150, 0.28), "sw", 0),
            ("city", (240, 0.5)),
            ("city", (45, 0.5)),
            ("city", (150, 0.45)),
            ("letter", (330, 0.4), "L"),
        ],
    },
    "34": {
        "fill": BROWN,
        "features": [
            ("track", "s,n"),
            ("city", (270, 0.5)),
            ("track_edge", (20, 0.6), "ne", 0.27),
            ("track_edge", (160, 0.6), "nw", -0.27),
            ("city", (10, 0.5)),
            ("city", (170, 0.5)),
            ("revenue", (118, 0.7), "50"),
            (text("BGM", font_name=LETTER, font_size=12, rotation=300), (305, 0.75)),
        ],
    },
    "35": {
        "fill": BROWN,
        "features": [
            ("track", "s,nw sw,se"),
            ("city", (225, 0.5)),
            ("city", (15, 0.5)),
            ("revenue", (320, 0.66), "40"),
            ("revenue", (280, 0.66), "40"),
            ("bridge", (120, 0.3), 95),
        ],
    },
    "36": {
        "fill": BROWN,
        "features": [
            ("track", "s,ne sw,n"),
            ("city", (335, 0.5)),
            ("city", (160, 0.5)),
            ("revenue", (115, 0.73), "40"),
            ("revenue", (292, 0.73), "40"),
        ],
    },
    "37": {
        "fill": BROWN,
        "features": [
            ("track", "s,n"),
            ("track_edge", (340, 0.4), "s", -0.19),
            ("track", "s,n,l"),
            ("track_edge", (160, 0.4), "n", -0.19),
            ("track", "n,s,l"),
            ("city", (0, 0.5)),
            ("city", (180, 0.5)),
            ("revenue", (125, 0.66), "40"),
            ("revenue", (305, 0.66), "40"),
        ],
    },
    "38": {
        "fill": BROWN,
        "features": [
            ("track", "s,n ne nw"),
            ("cityx2",),
            ("revenue", (300, 0.66), "40"),
        ],
    },
    "39": {
        "fill": BROWN,
        "features": [("track", "s,nw s,sw sw,nw")],
    },
    "40": {
        "fill": BROWN,
        "features": [("track", "s,nw s,ne nw,ne")],
    },
    "41": {
        "fill": BROWN,
        "features": [("track", "s,n s,sw sw,n")],
    },
    "42": {
        "fill": BROWN,
        "features": [("track", "s,n s,nw nw,n")],
    },
    "43": {
        "fill": BROWN,
        "features": [("track", "s,nw sw,n sw,nw"), ("bridge", (180, 0.3), 320)],
    },
    "44": {
        "fill": BROWN,
        "features": [("track", "s,n s,sw ne,n sw,ne"), ("bridge", (0, 0), 120)],
    },
    "45": {
        "fill": BROWN,
        "features": [("track", "nw,ne s,nw s,sw sw,ne"), ("bridge", (150, 0.25), 30)],
    },
    "46": {
        "fill": BROWN,
        "features": [("track", "s,n nw,ne s,nw ne,n"), ("bridge", (270, 0.25), 90)],
    },
    "47": {
        "fill": BROWN,
        "features": [("track", "s,n sw,ne sw,n s,ne"), ("bridge", (0, 0), 120)],
    },
    "48": {
        "fill": GREY,
        "features": [
            ("revenue", (270, 0.2), "70"),
            (text("London"), (90, 0.1)),
        ],
    },
    "49": {
        "fill": GREY,
        "features": [
            ("track", "s sw nw"),
            ("cityx3",),
            ("revenue", (120, 0.77), "70"),
            ("letter", (320, 0.66), "L"),
        ],
    },
    "50": {
        "fill": GREY,
        "features": [
            ("track", "s,n se,ne"),
            ("city", (270, 0.5)),
            ("city", (0, 0.5)),
            ("revenue", (60, 0.6), "70"),
            ("letter", (170, 0.45), "BGM"),
        ],
    },
    "51": {
        "fill": GREY,
        "features": [
            ("track", "s sw,ne, se,nw"),
            ("cityx2",),
            ("revenue", (270, 0.6), "50"),
        ],
    },
    "52": {
        "fill": GREEN,
        "features": [
            ("track_edge", (260, 0.26), "nw", 0.1),
            ("track_edge", (60, 0.24), "s", -0.1),
            ("city", (240, 0.5)),
            ("city", (60, 0.4)),
            ("revenue", (305, 0.5), "40"),
            ("revenue", (0, 0.6), "40"),
        ],
    },
    "53": {
        "fill": GREEN,
        "features": [
            ("track", "s ne nw"),
            ("city",),
            ("revenue", (270, 0.6), "30"),
            ("letter", (30, 0.6), "B"),
        ],
    },
    "54": {
        "fill": GREEN,
        "features": [
            ("track", "nw,n s,sw"),
            ("city", (240, 0.5)),
            ("revenue", (315, 0.6), "60"),
            ("city", (120, 0.5)),
            ("revenue", (45, 0.6), "60"),
            ("letter", (15, 0.5), "NY"),
        ],
    },
    "55": {
        "fill": YELLOW,
        "features": [
            ("track", "s,n,t,0.8"),
            ("track", "se,nw,t,0.2"),
            ("revenue", (310, 0.66), "10"),
            ("revenue", (-10, 0.6), "10"),
        ],
    },
    "56": {
        "fill": YELLOW,
        "features": [
            ("track", "s,ne,t,0.8"),
            ("track", "se,sw,t,0.85"),
            ("revenue", (290, 0.6), "10"),
            ("revenue", (180, 0.7), "10"),
        ],
    },
    "57": {
        "fill": YELLOW,
        "features": [("track", "s,n"), ("city",), ("revenue", (0, 0.6), "20")],
    },
    "58": {
        "fill": YELLOW,
        "features": [("track", "se,n,t"), ("revenue", (150, 0.3), "10")],
    },
    "59": {
        "fill": GREEN,
        "features": [
            ("track_edge", (280, 0.3), "ne", -0.1),
            ("city", (300, 0.5)),
            ("track_edge", (140, 0.3), "s", 0.1),
            ("city", (120, 0.5)),
            ("revenue", (30, 0.4), "40"),
            ("letter", (210, 0.5), "OO"),
        ],
    },
    "60": {
        "fill": GREY,
        "features": [
            ("track", "n,s ne,sw se,nw"),
        ],
    },
    "61": {
        "fill": BROWN,
        "features": [
            ("track", "n,s ne nw"),
            ("city",),
            ("revenue", (300, 0.6), "60"),
            ("letter", (150, 0.6), "B"),
        ],
    },
    "62": {
        "fill": BROWN,
        "features": [
            ("track_edge", (100, 0.3), "sw", -0.1),
            ("track_edge", (240, 0.3), "nw", 0.1),
            ("track_edge", (90, 0.3), "s"),
            ("track_edge", (270, 0.3), "n"),
            ("cityx2", (270, 0.4)),
            ("revenue", (0, 0.66), "80"),
            ("cityx2", (90, 0.4)),
            ("revenue", (180, 0.66), "80"),
            ("letter", (90, 0.12), "NY"),
        ],
    },
    "63": {
        "fill": BROWN,
        "features": [
            ("track", "s,n sw,ne se,nw"),
            ("cityx2",),
            ("revenue", (300, 0.66), "40"),
        ],
    },
    "64": {
        "fill": BROWN,
        "features": [
            ("track", "s,nw ne,n"),
            ("city", (160, 0.25)),
            ("revenue", (185, 0.73), "50"),
            ("city", (300, 0.5)),
            ("revenue", (0, 0.7), "50"),
            ("letter", (235, 0.6), "OO"),
        ],
    },
    "65": {
        "fill": BROWN,
        "features": [
            ("track", "s,nw se,ne"),
            ("city", (180, 0.5)),
            ("revenue", (300, 0.6), "50"),
            ("city", (0, 0.5)),
            ("revenue", (120, 0.7), "50"),
            ("letter", (250, 0.55), "OO"),
        ],
    },
    "66": {
        "fill": BROWN,
        "features": [
            ("track", "n,s sw,nw"),
            ("city", (270, 0.5)),
            ("revenue", (330, 0.6), "50"),
            ("city", (180, 0.5)),
            ("revenue", (120, 0.6), "50"),
            ("letter", (40, 0.6), "OO"),
        ],
    },
    "67": {
        "fill": BROWN,
        "features": [
            ("track", "s,ne se,nw"),
            ("bridge", (30, 0.25), 150),
            ("city", (210, 0.5)),
            ("revenue", (140, 0.5), "50"),
            ("city", (320, 0.5)),
            ("revenue", (6, 0.73), "50"),
            ("letter", (260, 0.6), "OO"),
        ],
    },
    "68": {
        "fill": BROWN,
        "features": [
            ("track", "s,n se,nw"),
            ("bridge", (0, 0), 60),
            ("city", (185, 0.5)),
            ("revenue", (125, 0.6), "50"),
            ("city", (290, 0.5)),
            ("revenue", (350, 0.6), "50"),
            ("letter", (230, 0.6), "OO"),
        ],
    },
    "69": {
        "fill": YELLOW,
        "features": [
            ("track", "s,n,t,0.75"),
            ("track", "sw,se,t,0.85"),
            ("revenue", (230, 0.6), "10"),
            ("revenue", (-5, 0.7), "10"),
        ],
    },
    "70": {
        "fill": BROWN,
        "features": [("track", "s,sw s,nw sw,n nw,n"), ("bridge", (180, 0.3), 35)],
    },
    "80": {
        "fill": GREY,
        "features": [],
    },
    # ---- 1870 Extra Tiles
    "141": {
        "fill": GREEN,
        "features": [
            ("track", "n,s ne"),
            ("town_border",),
            ("revenue", (210, 0.4), "10"),
        ],
    },
    "142": {
        "fill": GREEN,
        "features": [
            ("track", "n,s se"),
            ("town_border",),
            ("revenue", (210, 0.4), "10"),
        ],
    },
    "143": {
        "fill": GREEN,
        "features": [
            ("track", "se s ne"),
            ("town_border",),
            ("revenue", (240, 0.4), "10"),
        ],
    },
    "144": {
        "fill": GREEN,
        "features": [
            ("track", "nw s ne"),
            ("town_border",),
            ("revenue", (270, 0.4), "10"),
        ],
    },
    "145": {
        "fill": BROWN,
        "features": [
            ("track", "n,s sw,ne"),
            ("town_border",),
            ("revenue", (210, 0.5), "20"),
        ],
    },
    "146": {
        "fill": BROWN,
        "features": [
            ("track", "n,s ne se"),
            ("town_border",),
            ("revenue", (210, 0.5), "20"),
        ],
    },
    "147": {
        "fill": BROWN,
        "features": [
            ("track", "n,s ne nw"),
            ("town_border",),
            ("revenue", (150, 0.5), "20"),
        ],
    },
    "170": {
        "fill": BROWN,
        "features": [
            ("track", "s sw,ne, se,nw"),
            ("cityx2",),
            ("letter", (175, 0.75), "P"),
            ("revenue", (270, 0.6), "50"),
        ],
    },
    "171": {
        "fill": GREY,
        "features": [
            ("track", "n,s sw,ne se,nw"),
            ("cityx3",),
            ("revenue", (120, 0.77), "60"),
        ],
    },
    "172": {
        "fill": GREY,
        "features": [
            ("track", "n,s sw,ne se,nw"),
            ("cityx2",),
            ("revenue", (240, 0.7), "60"),
        ],
    },
    # ---- 1882 Extra Tiles
    "R1": {
        "fill": GREEN,
        "features": [
            ("track", "se,ne s,sw"),
            ("city", (0, 0.5)),
            ("revenue", (240, 0.1), "60"),
            ("city", (120, 0.5)),
        ],
    },
    "R2": {
        "fill": BROWN,
        "features": [
            ("track", "sw,ne s sw se"),
            ("cityx2",),
            ("revenue", (240, 0.66), "70"),
        ],
    },
    # ---- 1889 Extra Tiles
    "437": {
        "fill": YELLOW,
        "features": [
            ("track", "n se"),
            ("town_border",),
            ("revenue", (150, 0.4), "30"),
        ],
    },
    "438": {
        "fill": YELLOW,
        "features": [
            ("track", "n se"),
            ("city",),
            ("revenue", (150, 0.6), "40"),
        ],
    },
    "205": {
        "fill": GREEN,
        "features": [
            ("track", "n,s sw"),
            ("city",),
            ("revenue", (300, 0.66), "30"),
        ],
    },
    "206": {
        "fill": GREEN,
        "features": [
            ("track", "n,s se"),
            ("city",),
            ("revenue", (300, 0.66), "30"),
        ],
    },
    "439": {
        "fill": GREEN,
        "features": [
            ("track", "s nw ne"),
            ("cityx2",),
            ("letter", (240, 0.6), "H"),
            ("revenue", (300, 0.7), "60"),
        ],
    },
    "440": {
        "fill": GREEN,
        "features": [
            ("track", "s nw sw"),
            ("cityx2",),
            ("letter", (240, 0.6), "T"),
            ("revenue", (300, 0.7), "40"),
        ],
    },
    "448": {
        "fill": BROWN,
        "features": [
            ("track", "s,n nw sw"),
            ("cityx2",),
            ("revenue", (300, 0.66), "40"),
        ],
    },
    "465": {
        "fill": BROWN,
        "features": [
            ("track", "n sw ne nw"),
            ("cityx3",),
            ("revenue", (90, 0.68), "60"),
        ],
    },
    "466": {
        "fill": BROWN,
        "features": [
            ("track", "s nw sw"),
            ("cityx2",),
            ("letter", (240, 0.6), "T"),
            ("revenue", (300, 0.7), "60"),
        ],
    },
    "492": {
        "fill": BROWN,
        "features": [
            ("track", "s,n ne,sw se,nw"),
            ("cityx3",),
            ("letter", (170, 0.8), "H"),
            ("revenue", (300, 0.77), "80"),
        ],
    },
    "611": {
        "fill": BROWN,
        "features": [
            ("track", "s,n nw sw ne"),
            ("cityx2",),
            ("revenue", (300, 0.66), "40"),
        ],
    },
    # ---- 1825 Kit D1 Extra Tiles
    "81": {
        "fill": GREEN,
        "features": [
            ("track", "s,ne s,nw nw,ne"),
        ],
    },
    "82": {
        "fill": GREEN,
        "features": [
            ("track", "s,ne s,n ne,n"),
        ],
    },
    "83": {
        "fill": GREEN,
        "features": [
            ("track", "s,n s,nw nw,n"),
        ],
    },
}

# ---- Game Manifests
XX18_MANIFESTS = {
    # ---- 1830
    "XX18_1830": [
        # ---- * yellow
        XXTile(existing=1, copies=1),
        XXTile(existing=2, copies=1),
        XXTile(existing=3, copies=2),
        XXTile(existing=4, copies=2),
        XXTile(existing=7, copies=4),
        XXTile(existing=8, copies=8),
        XXTile(existing=9, copies=7),
        XXTile(existing=55, copies=1),
        XXTile(existing=56, copies=1),
        XXTile(existing=57, copies=4),
        XXTile(existing=58, copies=2),
        XXTile(existing=69, copies=1),
        # ---- * green
        XXTile(existing=14, copies=3),
        XXTile(existing=15, copies=2),
        XXTile(existing=16, copies=1),
        XXTile(existing=18, copies=1),
        XXTile(existing=19, copies=1),
        XXTile(existing=20, copies=1),
        XXTile(existing=23, copies=3),
        XXTile(existing=24, copies=3),
        XXTile(existing=25, copies=1),
        XXTile(existing=26, copies=1),
        XXTile(existing=27, copies=1),
        XXTile(existing=28, copies=1),
        XXTile(existing=29, copies=1),
        XXTile(existing=53, copies=2),
        XXTile(existing=54, copies=1),
        XXTile(existing=59, copies=2),
        # ---- * brown
        XXTile(existing=39, copies=1),
        XXTile(existing=40, copies=1),
        XXTile(existing=41, copies=2),
        XXTile(existing=42, copies=2),
        XXTile(existing=43, copies=2),
        XXTile(existing=44, copies=1),
        XXTile(existing=45, copies=2),
        XXTile(existing=46, copies=2),
        XXTile(existing=47, copies=1),
        XXTile(existing=61, copies=2),
        XXTile(existing=62, copies=1),
        XXTile(existing=63, copies=3),
        XXTile(existing=64, copies=1),
        XXTile(existing=65, copies=1),
        XXTile(existing=66, copies=1),
        XXTile(existing=67, copies=1),
        XXTile(existing=68, copies=1),
        XXTile(existing=70, copies=1),
    ],
    # ---- 1870
    "XX18_1870": [
        # ---- * yellow
        XXTile(existing=1, copies=1),
        XXTile(existing=2, copies=1),
        XXTile(existing=3, copies=3),
        XXTile(existing=4, copies=6),
        XXTile(existing=5, copies=2),
        XXTile(existing=6, copies=2),
        XXTile(existing=7, copies=9),
        XXTile(existing=8, copies=22),
        XXTile(existing=9, copies=23),
        XXTile(existing=55, copies=1),
        XXTile(existing=56, copies=1),
        XXTile(existing=57, copies=5),
        XXTile(existing=58, copies=4),
        XXTile(existing=69, copies=1),
        # ---- * green
        XXTile(existing=14, copies=4),
        XXTile(existing=15, copies=4),
        XXTile(existing=16, copies=2),
        XXTile(existing=17, copies=2),
        XXTile(existing=18, copies=2),
        XXTile(existing=19, copies=2),
        XXTile(existing=20, copies=2),
        XXTile(existing=23, copies=4),
        XXTile(existing=24, copies=4),
        XXTile(existing=25, copies=3),
        XXTile(existing=26, copies=2),
        XXTile(existing=27, copies=2),
        XXTile(existing=28, copies=2),
        XXTile(existing=29, copies=2),
        XXTile(existing=141, copies=2),
        XXTile(existing=142, copies=2),
        XXTile(existing=143, copies=1),
        XXTile(existing=144, copies=1),
        # ---- * brown
        XXTile(existing=39, copies=1),
        XXTile(existing=40, copies=2),
        XXTile(existing=41, copies=3),
        XXTile(existing=42, copies=3),
        XXTile(existing=43, copies=2),
        XXTile(existing=44, copies=1),
        XXTile(existing=45, copies=2),
        XXTile(existing=46, copies=2),
        XXTile(existing=47, copies=3),
        XXTile(existing=63, copies=5),
        XXTile(existing=70, copies=1),
        XXTile(existing=145, copies=2),
        XXTile(existing=146, copies=2),
        XXTile(existing=147, copies=2),
        XXTile(existing=170, copies=4),
        # ---- * grey
        XXTile(existing=171, copies=1),
        XXTile(existing=172, copies=1),
    ],
    # ---- 1882
    "XX18_1882": [
        # ---- * yellow
        XXTile(existing=1, copies=1),
        XXTile(existing=2, copies=1),
        XXTile(existing=3, copies=1),
        XXTile(existing=4, copies=1),
        XXTile(existing=7, copies=5),
        XXTile(existing=8, copies=10),
        XXTile(existing=9, copies=10),
        XXTile(existing=55, copies=1),
        XXTile(existing=56, copies=1),
        XXTile(existing=57, copies=4),
        XXTile(existing=58, copies=1),
        XXTile(existing=69, copies=1),
        # ---- * green
        XXTile(existing=14, copies=3),
        XXTile(existing=15, copies=2),
        XXTile(existing=18, copies=1),
        XXTile(existing=19, copies=1),
        XXTile(existing=20, copies=1),
        XXTile(existing=23, copies=3),
        XXTile(existing=24, copies=3),
        XXTile(existing=26, copies=1),
        XXTile(existing=27, copies=1),
        XXTile(existing=59, copies=1),
        XXTile(existing="R1", copies=1),
        # ---- * brown
        XXTile(existing=41, copies=2),
        XXTile(existing=42, copies=2),
        XXTile(existing=43, copies=2),
        XXTile(existing=44, copies=1),
        XXTile(existing=45, copies=2),
        XXTile(existing=46, copies=2),
        XXTile(existing=47, copies=1),
        XXTile(existing=63, copies=3),
        XXTile(existing=66, copies=1),
        XXTile(existing=67, copies=1),
        XXTile(existing=68, copies=1),
        XXTile(existing="R2", copies=1),
    ],
    # ---- 1889
    "XX18_1889": [
        # ---- * yellow
        XXTile(existing=3, copies=2),
        XXTile(existing=5, copies=2),
        XXTile(existing=6, copies=4),
        XXTile(existing=7, copies=3),
        XXTile(existing=8, copies=6),
        XXTile(existing=9, copies=6),
        XXTile(existing=57, copies=3),
        XXTile(existing=58, copies=3),
        XXTile(existing=437, copies=1),
        XXTile(existing=438, copies=1),
        # ---- * green
        XXTile(existing=12, copies=1),
        XXTile(existing=13, copies=1),
        XXTile(existing=14, copies=1),
        XXTile(existing=15, copies=3),
        XXTile(existing=16, copies=1),
        XXTile(existing=19, copies=1),
        XXTile(existing=20, copies=1),
        XXTile(existing=23, copies=3),
        XXTile(existing=24, copies=3),
        XXTile(existing=25, copies=1),
        XXTile(existing=26, copies=1),
        XXTile(existing=27, copies=1),
        XXTile(existing=28, copies=1),
        XXTile(existing=29, copies=1),
        XXTile(existing=205, copies=1),
        XXTile(existing=206, copies=1),
        XXTile(existing=439, copies=1),
        XXTile(existing=440, copies=1),
        # ---- * brown
        XXTile(existing=39, copies=1),
        XXTile(existing=40, copies=1),
        XXTile(existing=41, copies=1),
        XXTile(existing=42, copies=1),
        XXTile(existing=45, copies=1),
        XXTile(existing=46, copies=1),
        XXTile(existing=47, copies=1),
        XXTile(existing=448, copies=4),
        XXTile(existing=465, copies=1),
        XXTile(existing=466, copies=1),
        XXTile(existing=492, copies=1),
        XXTile(existing=611, copies=2),
    ],
    # ---- ALL
    "XX18_ALL": [
        # ---- * yellow
        XXTile(existing=1, copies=1),
        XXTile(existing=2, copies=1),
        XXTile(existing=3, copies=1),
        XXTile(existing=4, copies=1),
        XXTile(existing=5, copies=1),
        XXTile(existing=6, copies=1),
        XXTile(existing=7, copies=1),
        XXTile(existing=8, copies=1),
        XXTile(existing=9, copies=1),
        XXTile(existing=10, copies=1),
        XXTile(existing=11, copies=1),
        XXTile(existing=55, copies=1),
        XXTile(existing=56, copies=1),
        XXTile(existing=57, copies=1),
        XXTile(existing=58, copies=1),
        XXTile(existing=69, copies=1),
        XXTile(existing=437, copies=1),
        XXTile(existing=438, copies=1),
        # ---- * green
        XXTile(existing=12, copies=1),
        XXTile(existing=13, copies=1),
        XXTile(existing=14, copies=1),
        XXTile(existing=15, copies=1),
        XXTile(existing=16, copies=1),
        XXTile(existing=17, copies=1),
        XXTile(existing=18, copies=1),
        XXTile(existing=19, copies=1),
        XXTile(existing=20, copies=1),
        XXTile(existing=21, copies=1),
        XXTile(existing=22, copies=1),
        XXTile(existing=23, copies=1),
        XXTile(existing=24, copies=1),
        XXTile(existing=25, copies=1),
        XXTile(existing=26, copies=1),
        XXTile(existing=27, copies=1),
        XXTile(existing=28, copies=1),
        XXTile(existing=29, copies=1),
        XXTile(existing=30, copies=1),
        XXTile(existing=31, copies=1),
        XXTile(existing=52, copies=1),
        XXTile(existing=53, copies=1),
        XXTile(existing=54, copies=1),
        XXTile(existing=59, copies=1),
        XXTile(existing=81, copies=1),
        XXTile(existing=82, copies=1),
        XXTile(existing=83, copies=1),
        XXTile(existing="R1", copies=1),
        XXTile(existing=141, copies=1),
        XXTile(existing=142, copies=1),
        XXTile(existing=143, copies=1),
        XXTile(existing=144, copies=1),
        XXTile(existing=205, copies=1),
        XXTile(existing=206, copies=1),
        XXTile(existing=439, copies=1),
        XXTile(existing=440, copies=1),
        # ---- * brown
        XXTile(existing=32, copies=1),
        XXTile(existing=33, copies=1),
        XXTile(existing=34, copies=1),
        XXTile(existing=35, copies=1),
        XXTile(existing=36, copies=1),
        XXTile(existing=37, copies=1),
        XXTile(existing=38, copies=1),
        XXTile(existing=39, copies=1),
        XXTile(existing=40, copies=1),
        XXTile(existing=41, copies=1),
        XXTile(existing=42, copies=1),
        XXTile(existing=43, copies=1),
        XXTile(existing=44, copies=1),
        XXTile(existing=45, copies=1),
        XXTile(existing=46, copies=1),
        XXTile(existing=47, copies=1),
        XXTile(existing=61, copies=1),
        XXTile(existing=62, copies=1),
        XXTile(existing=63, copies=1),
        XXTile(existing=64, copies=1),
        XXTile(existing=65, copies=1),
        XXTile(existing=66, copies=1),
        XXTile(existing=67, copies=1),
        XXTile(existing=68, copies=1),
        XXTile(existing=70, copies=1),
        XXTile(existing=145, copies=2),
        XXTile(existing=146, copies=1),
        XXTile(existing=147, copies=1),
        XXTile(existing=170, copies=1),
        XXTile(existing="R2", copies=1),
        XXTile(existing=448, copies=1),
        XXTile(existing=465, copies=1),
        XXTile(existing=466, copies=1),
        XXTile(existing=492, copies=1),
        XXTile(existing=611, copies=1),
        # ---- * grey
        XXTile(existing=48, copies=1),
        XXTile(existing=49, copies=1),
        XXTile(existing=50, copies=1),
        XXTile(existing=51, copies=1),
        XXTile(existing=60, copies=1),
        XXTile(existing=171, copies=1),
        XXTile(existing=172, copies=1),
    ],
}
