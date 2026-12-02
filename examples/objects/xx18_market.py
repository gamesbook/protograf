# -*- coding: utf-8 -*-
"""
Example code for protograf XX18 command

Written by: Derek Hohls
Created on: 22 November 2026
"""
from protograf import *

Create(
    filename="xx18_market.pdf",
    paper="A5-l",
    margin=1,
    page_grid=1)

header = Common(x=0, y=0, font_size=18, align="left")
footer = Common(x=0, y=19.5, font_size=18, align="left")

# ---- XX18Market
Text("XX18Market: Default", common=header)
xgp = XX18Market()
XX18State(market=xgp)

the_values=[
"0;0;90;100;110;120;135;150;170",
"0;75;80;90;100;110;120;135;150",
"65;70;75;80;90;100;110;120;135",
"60;65;70;75;80;90;100;110;120",
"55;60;65;70;75;80;90",
"50;55;60;65;70;75;80",
"40;50;55;60;65;70",
"30;40;50;55;60",
]

# ---- XX18Market: unstyled
PageBreak()
Text("XX18Market: Unstyled", common=header)
xgu = XX18Market(
    values=the_values,
    values_separator=';',
)
XX18State(market=xgu)

# ---- XX18Market: sized
PageBreak()
Text("XX18Market: Sized", common=header)
xgs = XX18Market(
    x=0, y=0,
    height=1.5, width=2,
    font_name='Times-Roman',
    stroke_width=1,
    values=the_values,
    values_separator=';',
)
XX18State(market=xgs)


# ---- XX18Market: colors & borders
PageBreak()
Text("XX18Market: Colors and Borders", common=header)
xgs = XX18Market(
    x=0, y=0,
    height=1.5, width=2,
    font_name='Times-Roman',
    stroke_width=1,
    fill="bisque",
    market_colors=[(1, "sienna", "white"), (2, "lime"), (3, "gold")],
    values_direction='sw',
    values=[
    " 0  0 90 100 110 120 135 150 170",
    " 0 75 80  90,,,o 100 110 120 135 150",
    "65 70 75  80,,,o  90 100 110 120 135",
    "60 65 70  75,,,o  80  90 100 110 120",
    "55,3 60 65  70,,,o  75  80  90",
    "50,3 55,3 60  65  70  75  80",
    "40,2 50,3 55,3  60  65  70",
    "30,1 40,2 50,3  55,3  60   0   0  ~",
    ],
)
XX18State(market=xgs)

# ---- XX18Market: arrows default
PageBreak()
Text("XX18Market: Default Arrows", common=header)
xga = XX18Market(
    x=0, y=0,
    height=1.5, width=2,
    font_name='Times-Roman',
    stroke_width=1,
    values_direction='se',
    values=[
    " 0  0 90,,l 100 110 120 135 150 170",
    " 0 75,,l 80  90 100 110 120 135 150,,u",
    "65,,d 70 75  80  90 100 110 120 135,,u",
    "60,,d 65 70  75  80  90 100 110 120,,u",
    "55,,d 60 65  70  75  80  90,,u",
    "50,,d 55 60  65  70  75  80,,u",
    "40,,d 50 55  60  65  70,,u",
    "30 40,,r 50,,r  55,,r  60,,u",
    ],
)
XX18State(market=xga)

# ---- XX18Market: arrows
PageBreak()
Text("XX18Market: Custom Arrows", common=header)

arrows = Common(
    fill="black",
    height=0.6, width=0.1,
    head_height=0.3, head_width=0.3,)
arr_up = arrow(
    common=arrows,
    offset_x=0.7, offset_y=0.6)
arr_down = arrow(
    common=arrows,
    rotation=180,
    offset_x=-0.7, offset_y=-0.6)

xgr = XX18Market(
    x=0, y=0,
    height=1.5, width=2,
    font_name='Times-Roman',
    stroke_width=1,
    values_direction='s',
    arrow_up=arr_up,
    arrow_down=arr_down,
    values=[
    " 0  0 90 100 110 120 135 150 170",
    " 0 75 80  90 100 110 120 135 150,,u",
    "65,,d 70 75  80  90 100 110 120 135,,u",
    "60,,d 65 70  75  80  90 100 110 120,,u",
    "55,,d 60 65  70  75  80  90,,u",
    "50,,d 55 60  65  70  75  80,,u",
    "40,,d 50 55  60  65  70,,u",
    "30 40 50  55  60,,u",
    ],
)
XX18State(market=xgr)

# ---- XX18Market: Full
PageBreak()
Text("XX18Market", common=header)

arrows = Default(
    fill="black",
    height=0.6, width=0.1,
    head_height=0.3, head_width=0.3,)
arr_up = arrow(
    default=arrows,
    offset_x=0.7, offset_y=0.6)
arr_down = arrow(
    default=arrows,
    rotation=180,
    offset_x=-0.7, offset_y=-0.6)
arr = arrow(
    default=arrows,
    offset_x=0.7, offset_y=0.6,
    fill=None)

xgf = XX18Market(
    x=0, y=0,
    height=1.5, width=2,
    font_name='Times-Bold',
    stroke_width=1,
    values_direction='s',
    fill="pearl",
    market_colors=[(1, "sienna", "white"), (2, "lime"), (3, "gold")],
    arrow_up=arr_up,
    arrow_down=arr_down,
    arrow=arr,
    values=[
    " 0  0 90 100,,,o 110 120 135 150 170",
    " 0 75 80  90,,,o 100 110 120,,a 135 150,,u",
    "65,,d 70 75 80,,,o 90 100 110,,a 120 135,,u",
    "60,,d 65 70 75,,,o 80 90 100,,a 110 120,,u",
    "55,3,d 60 65 70,,,o 75 80 90,,u",
    "50,3,d 55,3 60 65 70 75 80,,u",
    "40,2,d 50,3 55 60 65 70,,u",
    "30,1 40,2 50,3 55 60,,u",
    ],
)
XX18State(market=xgf)

Text("Central", xy=xgf.D3.c, stroke="firebrick")
Image(
    "images/king.png",
    x=xgf.I1.c.x,
    y=xgf.I1.c.y - 0.9)
Polyshape(points=[
    xgs.A1.nw,
    xgs.B1.ne, xgs.B1.se, xgs.B1.sw,
    xgs.A2.se, xgs.A2.sw,
    ],
    fill="silver",
    stroke=None)

# ---- * export CSV data
# xgf.csv_values()
xgf.csv_values("xgf.csv", ";")


# ---- XX18Market: Overlay
PageBreak()
Text("XX18Market: Overlay", common=header)

setup = Common(
    x=0, y=0,
    height=1.5, width=2,
    font_name='Times-Roman',
    stroke_width=1,
    )
xgul = XX18Market(
    common=setup,
    values_direction='nw',
    fill="bisque",
    values=[
        " 0  0 90 100 110 120 135 150 170",
        " 0 75 80  90 100 110 120 135 150",
        "65 70 75  80  90 100 110 120 135",
        "60 65 70  75  80  90 100 110 120",
        "55 60 65  70  75  80  90",
        "50 55 60  65  70  75  80",
        "40 50 55  60  65  70",
        "30 40 50  55  60",
    ]
    )
XX18State(market=xgul)

xgov = XX18Market(
    common=setup,
    values_direction='se',
    fill=None,
    font_stroke="red",
    values=[
        " 0  0 75 80 90 100 110 120 135",
        " 0 65 70 75 80  90 100 110 120",
        "55 60 65 70 75  80  90 100 110",
        "50 55 60 65 70  75  80  90 100",
        "45 50 55 60 65  70  75",
        "30 40 50 55 60  65  70",
        "25 30 40 50 55  60",
        "20 30 40 50 55",
    ]
)
XX18State(market=xgov)

# ---- XX18Market: zzz
PageBreak()
xgzz = XX18Market()
XX18State(market=xgzz)
Text("XX18Market: zzz", common=footer)


# ---- *Save* images
Save(
    output='png',
    dpi=300,
    directory="../docs/source/images/objects",
    names=[
        'xx18_market_default',
        'xx18_market_unstyled',
        'xx18_market_sized',
        'xx18_market_colored',
        'xx18_market_arrows_default',
        'xx18_market_arrows_custom',
        'xx18_market_full',
        'xx18_market_overlay',
        'xx18_market_zz',
    ]
)
