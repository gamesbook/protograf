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
    paper_height=20,
    margin=1,
    page_grid=1)

# ---- blank tile
xtb = XX18Tiles(
    tiles=[
        XXTile(),
    ]
)
XX18State(tiles=xtb)

# ---- 1830 yellow tiles
PageBreak()
xt3 = XX18Tiles(
    tiles=[
        XXTile(id=1, features=[
            ("track", "sw,n,t,0.25"), ("track", "s,ne,t,0.75"),
            ('revenue', (120, .7), '10'), ('revenue', (300, .7), '10')
        ]),
        XXTile(id=2, features=[
            ("track", "s,n,t,0.8"), ("track", "se,ne,t"),
            ('revenue', (230, .6), '10'), ('revenue', (55, .5), '10')
        ]),
        XXTile(id=3, features=[("track", "s,sw,t"), ('revenue', (120, .1), '10')]),
        XXTile(id=4, copies=1, features=[
            ("track", "s,n,t"), ('revenue', (0, .4), '10')]),
        XXTile(id=7, features=[("track", "sw,s")]),
        XXTile(id=8, features=[("track", "s,nw")]),
        XXTile(id=9, features=[("track", "s,n")]),
        XXTile(id=55, features=[
            ("track", "s,n,t,0.8"), ("track", "se,nw,t,0.2"),
            ('revenue', (310, .66), '10'), ('revenue', (-10, .6), '10')
        ]),
        XXTile(id=56, copies=1, features=[
            ("track", "s,ne,t,0.8"), ("track", "se,sw,t,0.85"),
            ('revenue', (290, .6), '10'), ('revenue', (180, .7), '10')
        ]),
        XXTile(id=57, features=[
            ("track", "n,s"), ("city", ), ('revenue', (0, .6), '20')
        ]),
        XXTile(id=69, copies=1, features=[
            ("track", "s,n,t,0.75"), ("track", "sw,se,t,0.85"),
            ('revenue', (230, .6), '10'), ('revenue', (-5, .7), '10')
        ]),
    ]
)
XX18State(tiles=xt3)

# ---- existing tiles
PageBreak()
xtc = XX18Tiles(
    tiles=[
        XXTile(existing=1, copies=1),
        XXTile(existing=2, copies=1),
        XXTile(existing=9, copies=1),

        XXTile(existing=14, copies=1),
        XXTile(existing=19, copies=1),
        XXTile(existing=54, copies=1),

        XXTile(existing=61, copies=1),
        XXTile(existing=70, copies=1),

    ],
)
XX18State(tiles=xtc)

# ---- TEST tiles
PageBreak()
xtt = XX18Tiles(
    tiles=[
        # XXTile(existing=1, copies=1),
        # XXTile(existing=5, copies=1),
        # XXTile(existing=6, copies=1),
        # XXTile(existing=7, copies=1),
        # XXTile(existing=14, copies=1),
        # XXTile(existing=15, copies=1),
        # XXTile(existing=16, copies=1),
        # XXTile(existing=19, copies=1),
        # XXTile(existing=53, copies=1),
        # XXTile(existing=54, copies=1),
        # XXTile(existing=59, copies=1),
        # XXTile(existing=61, copies=1),
        # XXTile(existing=20, copies=1),
        # XXTile(existing=43, copies=1),
        # XXTile(existing=70, copies=1),
        # XXTile(existing=44, copies=1),
        XXTile(existing=45, copies=1),
        XXTile(existing=46, copies=1),
        XXTile(existing=47, copies=1),
        XXTile(existing=64, copies=1),
        XXTile(existing=65, copies=1),
        XXTile(existing=66, copies=1),
        XXTile(existing=59, copies=1),
        XXTile(existing=63, copies=1),
        XXTile(existing=62, copies=1),
        XXTile(existing=67, copies=1),
        XXTile(existing=68, copies=1),
    ],
)
XX18State(tiles=xtt)


# ---- unusual tiles
PageBreak()
xt3 = XX18Tiles(
    # bleed=0.4,
    # pins_stroke="red",
    # pins_stroke_width=0.75,
    # pins_length=0.5,
    tiles=[
        XXTile(id=56, fill="xbrown", features=[
            ("track", "s,ne s,se se,n n,ne"),
        ]),
        XXTile(id="PG01", features=[
            ("track", "s,n"),
            (polygon(sides=5, side=0.5, fill_stroke="olive"), (240, 0.66)),
        ]),
        XXTile(id="PG02", fill="xgreen", features=[
            ("track", "s,n"),
            (circle(sides=5, radius=0.25, fill_stroke="red"), (0, 0.66)),
        ]),
        XXTile(id="PG03", features=[
            ("track", "se,n"),
        ]),
        XXTile(id="PG04", features=[
            ("track", "sw,n"),
        ]),
    ]
)
XX18State(tiles=xt3)

Save(
    # output='png',
    # dpi=300,
    # directory="../docs/source/images/objects",
    # names=[
    #     'xx18_tiles_blank',
    #     'xx18_tiles_1830_yellow',
    #     'xx18_tiles_existing',
    #     'xx18_tiles_unusual',
    # ]
)
