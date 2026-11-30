# -*- coding: utf-8 -*-
"""
Example code for protograf XX18 command

Written by: Derek Hohls
Created on: 16 November 2026

Notes:
    * Map source is: https://simplemaps.com/svg/country/gh#all
"""
from protograf import *

Create(
    filename="xx18_map.pdf",
    paper="A4",
    margin=1.25,
    fill='skyblue')

Rectangle(
    x=-1.25, y=-1.25,
    height=22.5, width=21,
    fill_stroke="limegreen")
Rectangle(
    x=-1.25, y=19.5,
    height=6.2, width=4,
    fill_stroke="limegreen")

Image(
    "images/gh.svg",
    height=30, width=20,
    y=-1.7, x=-0.5)

map_pattern ="""
O O O O
 O O O .
. O O O
 O O O O
O O O O
 O O O O
O O O .
"""

xgh = XX18Game(
    rows=7,
    cols=4,
    fill=None,
    pattern=map_pattern)
XX18State(board=xgh)

Polyshape(
    fill_stroke="xred",
    points=[
      xgh.A7.se,
      xgh.A7.s,
      xgh.B8.sw,
      xgh.B8.s,
      xgh.D8.n,
      xgh.D8.ne,
      (21, xgh.D8.ne.y),
      (21, xgh.A7.se.y)
    ]
)
Polyshape(
    fill_stroke="xgray",
    points=[
      xgh.G7.n,
      xgh.G7.nw,
      xgh.G7.sw,
      xgh.G7.ne
    ]
)


def plot(**kwargs):
    for loc in kwargs['hexes']:
        Circle(cxy=loc.e, radius=0.5, fill="blue")
        Circle(cxy=loc.ssw, radius=0.5, fill="red")


xgf = XX18Game(
    rows=7,
    cols=4,
    label=True,
    label_size=21,
    fill=None,
    pattern=map_pattern,
    features=[
        ('B8', 'spike', 'w sw', 'medium',),
        ('G7', 'track', 'w,ne', ),
        ('C3 D4', plot),
    ]
)
XX18State(board=xgf)

# "on map"
Text("Togo", xy=xgf.B8.c, stroke="white", font_size=18)

# "off map"
Text("Map: https://simplemaps.com/svg/country/gh#all", x=xgf.F8.s.x, y=24.75, font_size=8)
Text(
   wrap=True,
   x=xgf.G5.se.x + 1,
   y=xgf.G5.se.y,
   width=6, height=3,
   box_stroke="black",
   box_stroke_width=4,
   box_fill="peachorange",
   valign="middle",
   align="centre",
   font_name="Georgia",
   font_size=36,
   text='18Ghana'
)

tt = Table(
    y=xgf.G1.s.y + 0.4,
    x=xgf.G1.w.x,
    cols=[3.5, 1.5, 1.5, 1.5, 1.5],
    rows=[0.5, 0.5, 0.5],
    fill="pearl",
    stroke_width=1,
)
start = [
    ["No. of Players", "2", "3", "4", "5"],
    ["Starting Capital", "$600", "$400", "$300", "$250"],
    ["Certificate Limit", "30", "20", "15", "12"]]
Text(data=start, grid=tt, align="centre", valign="centre")

Rectangle(
    x=xgf.B2.s.x - 5,
    y=xgf.B2.sw.y + 0.5 ,
    height=3.5, width=3.5,
    fill="xgray",
    rounded=True)
sx = xgf.B2.s.x - 4
sy = xgf.B2.sw.y + 1.5
or1 = Circle(
    radius=0.6,
    cx=sx,
    cy=sy,
    fill="yellow",
    label="OR1")
or2 = Circle(
    radius=0.6,
    cx=sx + 1.5,
    cy=sy,
    fill="sienna",
    label="OR2")
sm = Circle(
    radius=0.6,
    cx=sx + 0.75,
    cy=sy + 1.5,
    fill="white",
    label="SM")
Line(
    links=[or1, or2, sm, or1],
    stroke_width=1,
    curve=0.5,
    arrow=True)

Save(
    output='png',
    dpi=300,
    directory="../docs/source/images/objects",
    names=['xx18_map']
)
