# -*- coding: utf-8 -*-
"""
Example code for protograf XX18 tiles command

Written by: Derek Hohls
Created on: 11 December 2026

"""
from protograf import *

Create(
    filename="xx18_tiles.pdf",
    paper_width=20,
    paper_height=16,
    margin=1,
    page_grid=1)


# ---- single blank tile
xt1 = XX18Tiles(
    tiles=[
        XXTile(),
    ]
)
XX18State(tiles=xt1)


# ---- 1830 yellow tiles
PageBreak()
xt3 = XX18Tiles(
    tiles=[
        XXTile(id=9, features=[
            ("track", "s,n")]),
        XXTile(id=4, copies=1, features=[
            ("track", "s,n,t"),
            ('revenue', (0, .4), '10')]),
        XXTile(id=2, features=[
            ("track", "s,n,t,0.8"),
            ("track", "se,ne,t"),
            ('revenue', (230, .6), '10'),
            ('revenue', (55, .5), '10')]),

        XXTile(id=18, fill="xgreen", features=[
            ("track", "s,n ne,se")
        ]),
        XXTile(id=20, fill="xgreen", features=[
            ("track", "s,n sw,ne"),
            ("bridge", (0, 0), 120)
        ]),
        XXTile(id=53, fill="xgreen", features=[
            ("track", "s ne nw"),
            ("city",),
            ("revenue", (270, 0.6), "30"),
            ("letter", (30, 0.6), "B"),
        ]),

        XXTile(id=46, fill="xbrown", features=[
            ("track", "s,n nw,ne s,nw ne,n"),
            ("bridge", (270, 0.25), 90)
        ]),
        XXTile(id=63, fill="xbrown", features=[
            ("track", "s,n sw,ne se,nw"),
            ("cityx2",),
            ("revenue", (300, 0.66), "40"),
        ]),
        XXTile(id=66, fill="xbrown", copies=1, features=[
            ("track", "n,s sw,nw"),
            ("city", (270, 0.5)),
            ("revenue", (330, 0.6), "50"),
            ("city", (180, 0.5)),
            ("revenue", (120, 0.6), "50"),
            ("letter", (40, 0.6), "OO"),
        ]),
    ]
)
XX18State(tiles=xt3)


# ---- existing tiles
PageBreak()
xtx = XX18Tiles(
    tiles=[
        # yellow
        XXTile(existing=1, copies=1),
        XXTile(existing=2, copies=1),
        XXTile(existing=9, copies=1),
        # green
        XXTile(existing=14, copies=1),
        XXTile(existing=19, copies=1),
        XXTile(existing=54, copies=1),
        # brown
        XXTile(existing=61, copies=1),
        XXTile(existing=70, copies=2),
    ],
)
XX18State(tiles=xtx)


# ---- tiles with bleed
PageBreak()
xtb = XX18Tiles(
    bleed=0.4,
    pins_stroke="red",
    pins_stroke_width=0.75,
    pins_length=0.5,
    tiles=[
        # yellow
        XXTile(existing=1, copies=1),
        XXTile(existing=2, copies=1),
        XXTile(existing=9, copies=1),
        # green
        XXTile(existing=14, copies=1),
        XXTile(existing=19, copies=1),
        XXTile(existing=54, copies=1),
        # brown
        XXTile(existing=61, copies=1),
        XXTile(existing=70, copies=2),
    ],
)
XX18State(tiles=xtb)


# ---- unusual tiles
PageBreak()
xtu = XX18Tiles(
    tiles=[
        XXTile(id=56, fill="xtbrown", features=[
            ("track", "s,ne s,se se,n n,ne"),
        ]),
        XXTile(id="PG01", features=[
            ("track", "s,n"),
            (polygon(sides=5, side=0.5, fill_stroke="olive"), (240, 0.66)),
        ]),
        XXTile(id="PG02", fill="xtgreen", features=[
            ("track", "s,n"),
            (circle(sides=5, radius=0.25, fill_stroke="red"), (0, 0.66)),
        ]),
        XXTile(id="PG03", fill="xtgrey", features=[
            ("track", "se,n"),
            ('tunnel', (150, 0.4)),
        ]),
        XXTile(id="PG04", features=[
            ("track", "sw,n"),
            (text("BGM", font_name="Times-Bold", font_size=12, rotation=300), (330, 0.75)),
        ]),
        XXTile(id="PG05", fill="pink", features=[
            ("track", "sw,nw"),
            (image('images/Jinchu_Railway.svg', height=1.5, width=1.5), (0, 0.2)),
        ]),
    ]
)
XX18State(tiles=xtu)

Save(
    output='png',
    dpi=300,
    directory="../docs/source/images/objects",
    names=[
        'xx18_tiles_blank',
        'xx18_tiles_1830',
        'xx18_tiles_existing',
        'xx18_tiles_bleed',
        'xx18_tiles_unusual',
    ]
)
