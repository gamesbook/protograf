# -*- coding: utf-8 -*-
"""
protograf 18XX game tile sets
"""
# project
# from protograf.utils.structures import XXTile  # named tuples; enums
# from protograf.utils import tools

# local
from .xx18_settings import DEFAULT_SETTINGS

YELLOW = DEFAULT_SETTINGS["XX18_TILE_YELLOW"]
GREEN = DEFAULT_SETTINGS["XX18_TILE_GREEN"]
BROWN = DEFAULT_SETTINGS["XX18_TILE_BROWN"]
GRAY = DEFAULT_SETTINGS["XX18_TILE_GRAY"]
GREY = DEFAULT_SETTINGS["XX18_TILE_GREY"]

XX18_EXISTING = {
    "1": {
        "fill": YELLOW,
        "features": [
            ("track", "sw,n,t,0.25"), ("track", "s,ne,t,0.75"),
            ('revenue', (120, .7), '10'), ('revenue', (300, .7), '10')],
        },
    "2": {
        "fill": YELLOW,
        "features": [
            ("track", "s,n,t,0.8"), ("track", "se,ne,t"),
            ('revenue', (230, .6), '10'), ('revenue', (55, .5), '10')],
        },
    "3": {
        "fill": YELLOW,
        "features": [("track", "s,sw,t"), ('revenue', (120, .1), '10')],
        },
    "4": {
        "fill": YELLOW,
        "features": [("track", "s,n,t"), ('revenue', (0, .4), '10')],
        },
    "5": {
        "fill": YELLOW,
        "features": [("track", "s se"), ('city', ), ('revenue', (220, .6), '20')],
        },
    "6": {
        "fill": YELLOW,
        "features": [("track", "s ne"), ('city', ), ('revenue', (220, .6), '20')],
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
        "fill": YELLOW,
        "features": [],
        },
    "11": {
        "fill": YELLOW,
        "features": [],
        },
    "12": {
        "fill": YELLOW,
        "features": [],
        },
    "13": {
        "fill": YELLOW,
        "features": [],
        },
    "14": {
        "fill": GREEN,
        "features": [("track", "s,n sw,ne"), ('cityx2se', ), ('revenue', (300, .66), '30')],
        },
    "15": {
        "fill": GREEN,
        "features": [("track", "s,n nw sw"), ('cityx2', ), ('revenue', (240, .66), '30')],
        },
    "16": {
        "fill": GREEN,
        "features": [("track", "s,nw sw,n"), ("bridge", (180, 0.3), 320)],
        },
    "17": {
        "fill": GREEN,
        "features": [],
        },
    "18": {
        "fill": GREEN,
        "features": [("track", "s,n ne,sw")],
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
        "features": [],
        },
    "22": {
        "fill": GREEN,
        "features": [],
        },
    "23": {
        "fill": GREEN,
        "features": [("track", "s,n n,sw")],
        },
    "24": {
        "fill": GREEN,
        "features": [("track", "s,n s,nw")],
        },
    "25": {
        "fill": GREEN,
        "features": [("track", "s,nw s,ne0")],
        },
    "26": {
        "fill": GREEN,
        "features": [("track", "s,n n,nw")],
        },
    "27": {
        "fill": GREEN,
        "features": [("track", "s,n s,sw")],
        },
    "28": {
        "fill": GREEN,
        "features": [("track", "s,nw se,nw")],
        },
    "29": {
        "fill": GREEN,
        "features": [("track", "s,nw s,se")],
        },
    "30": {
        "fill": BROWN,
        "features": [],
        },
    "31": {
        "fill": BROWN,
        "features": [],
        },
    "32": {
        "fill": BROWN,
        "features": [],
        },
    "33": {
        "fill": BROWN,
        "features": [],
        },
    "34": {
        "fill": BROWN,
        "features": [],
        },
    "35": {
        "fill": BROWN,
        "features": [],
        },
    "36": {
        "fill": BROWN,
        "features": [],
        },
    "37": {
        "fill": BROWN,
        "features": [],
        },
    "38": {
        "fill": BROWN,
        "features": [],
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
        "fill": BROWN,
        "features": [],
        },
    "49": {
        "fill": BROWN,
        "features": [],
        },
    "50": {
        "fill": GREEN,
        "features": [],
        },
    "51": {
        "fill": GREEN,
        "features": [],
        },
    "52": {
        "fill": GREEN,
        "features": [],
        },
    "53": {
        "fill": GREEN,
        "features": [
            ("track", "s ne nw"),
            ('city', ), ('revenue', (270, .6), '30'),
            ('tile_letter', (30, 0.6), "B")],
        },
    "54": {
        "fill": GREEN,
        "features": [
            ("track", "nw,n s,sw"),
            ('city', (240, .5)), ('revenue', (315, .6), '60'),
            ('city', (120, .5)), ('revenue', (45, .6), '60'),
            ('tile_letter', (15, 0.5), "NY")]
        },
    "55": {
        "fill": YELLOW,
        "features": [
            ("track", "s,n,t,0.8"), ("track", "se,nw,t,0.2"),
            ('revenue', (310, .66), '10'), ('revenue', (-10, .6), '10')],
        },
    "56": {
        "fill": YELLOW,
        "features": [
            ("track", "s,ne,t,0.8"), ("track", "se,sw,t,0.85"),
            ('revenue', (290, .6), '10'), ('revenue', (180, .7), '10')],
        },
    "57": {
        "fill": YELLOW,
        "features": [ ("track", "n,s"), ("city", ), ('revenue', (0, .6), '20')],
        },
    "58": {
        "fill": GREEN,
        "features": [],
        },
    "59": {
        "fill": GREEN,
        "features": [],
        },
    "60": {
        "fill": BROWN,
        "features": [],
        },
    "61": {
        "fill": BROWN,
        "features": [
            ("track", "n,s ne nw"),
            ('city', ), ('revenue', (300, .6), '60'),
            ('tile_letter', (150, 0.6), "B")],
        },
    "62": {
        "fill": BROWN,
        "features": [],
        },
    "63": {
        "fill": BROWN,
        "features": [],
        },
    "64": {
        "fill": BROWN,
        "features": [],
        },
    "65": {
        "fill": BROWN,
        "features": [],
        },
    "66": {
        "fill": BROWN,
        "features": [],
        },
    "67": {
        "fill": BROWN,
        "features": [],
        },
    "68": {
        "fill": BROWN,
        "features": [],
        },
    "69": {
        "fill": YELLOW,
        "features": [
            ("track", "s,n,t,0.75"), ("track", "sw,se,t,0.85"),
            ('revenue', (230, .6), '10'), ('revenue', (-5, .7), '10')],
        },
    "70": {
        "fill": BROWN,
        "features": [("track", "s,sw s,nw sw,n nw,n"), ("bridge", (180, 0.3), 35)],
        },
    "80": {
        "fill": GREY,
        "features": [],
        },
}
