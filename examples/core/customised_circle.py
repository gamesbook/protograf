"""
Show customised Circles - and useful overides - for protograf

Written by: Derek Hohls
Created on: 29 September 2024
"""

from protograf import *

Create(filename="customised_circles.pdf",
       paper="A8",
       margin_left=0.5,
       margin_right=0.3,
       margin_bottom=0.2,
       margin_top=0.5,
       font_size=8,
       stroke_width=0.5)


txt = Common(x=0, y=0, font_size=8, align="left")

Text(common=txt, text="Circle START...")
PageBreak()

# ---- circle hatches
Blueprint(frame=1)
Text(common=txt, text="Circle: hatches")
htc = Common(radius=0.7, hatches_count=5, hatches_stroke="red", hatches_stroke_width=0.5)
Circle(common=htc, cx=2, cy=5.2, label='5')  # all directions
Circle(common=htc, cx=1, cy=3.7, hatches='o', label='o')
Circle(common=htc, cx=3, cy=3.7, hatches='d', label='d')
Circle(common=htc, cx=1, cy=2.2, hatches='e', label='e')
Circle(common=htc, cx=3, cy=2.2, hatches='n', label='n')
Circle(common=htc, cx=1, cy=0.7, hatches='ne', label='ne')
Circle(common=htc, cx=3, cy=0.7, hatches='nw', label='nw')
PageBreak()

# ---- circle hatches - variable
Blueprint(frame=1)
Text(common=txt, text="Circle: hatches; variable")
Circle(
    radius=1,
    hatches=[('e', 3), ('d', 5)],
    hatches_stroke_width=0.5,
    hatches_stroke="red")
PageBreak()

# ---- circle dot_cross
Blueprint(frame=1)
Text(common=txt, text="Circle: Dot & Cross")
Circle(cx=1, cy=3, radius=1, dot=0.1, dot_stroke="green")
Circle(cx=3, cy=3, radius=1, cross=0.25, cross_stroke="green", cross_stroke_width=1)
PageBreak()

# ---- circle radii
Blueprint(frame=1)
Text(common=txt, text="Circle: radii (single & overlapped)")
Circle(x=0, y=0,
       radius=2,
       fill=None,
       radii=[45,135,225,315],
       radii_stroke_width=1,
       radii_dotted=True,
       radii_offset=1,
       radii_length=1.25
       )
Circle(x=0, y=0,
       radius=2,
       fill=None,
       radii=[0,90,180,270],
       radii_stroke_width=3,
       radii_stroke="red")
Circle(cx=3, cy=5,
       radius=1,
       fill="green",
       stroke="orange",
       stroke_width=1,
       radii=[0,90,180,270,45,135,225,315],
       radii_stroke_width=8,
       radii_stroke="orange",
       radii_length=0.8)
PageBreak()

# ---- circle petals_triangle
Blueprint(frame=1)
Text(common=txt, text="Circle: petals; triangle style")
Circle(cx=2, cy=1.5, radius=1,
        petals=11,
        petals_offset=0.25,
        petals_stroke_width=1,
        petals_dotted=1,
        petals_height=0.25,
        petals_fill="gray")
Circle(cx=2, cy=4.5, radius=1,
       stroke="yellow",
       fill=None,
       stroke_width=0.001,
       petals=8,
       petals_stroke_width=3,
       petals_height=0.25,
       petals_stroke="red",
       petals_fill="yellow"
)
PageBreak()

# ---- circle petals_petal
Blueprint(frame=1)
Text(common=txt, text="Circle: petals; petal style")
Circle(cx=2, cy=1.5, radius=1,
       petals=11,
       petals_style="petal",
       petals_offset=0.2,
       petals_stroke_width=1,
       petals_dotted=1,
       petals_height=0.25,
       petals_fill="gray")

Circle(cx=2, cy=4.5, radius=1,
       fill_stroke="yellow",
       petals=8,
       petals_style="p",
       petals_offset=0.1,
       petals_stroke_width=2,
       petals_height=0.25,
       petals_stroke="red",
       petals_fill="yellow")
PageBreak()

# ---- circle petals_sun
Blueprint(frame=1)
Text(common=txt, text="Circle: petals; sun style")
Circle(cx=2, cy=1.5, radius=1,
       petals=11,
       petals_style="sun",
       petals_offset=0.2,
       petals_stroke_width=1,
       petals_dotted=1,
       petals_height=0.5,
       petals_fill="gray")

Circle(cx=2, cy=4.5, radius=1,
       fill_stroke="yellow",
       petals=8,
       petals_style="s",
       petals_offset=0.1,
       petals_stroke_width=2,
       petals_height=0.5,
       petals_stroke="red",
       petals_fill="yellow")
PageBreak()

# ---- circle radi_labels
Blueprint(frame=1)
Text(common=txt, text="Radii: Labels")
Circle(cx=1, cy=5, radius=1,
       radii=[30, 150, 270],
       radii_labels="ABC",
       dot=0.05)
Circle(cx=3, cy=3, radius=1,
       radii=[30, 150, 270],
       radii_labels="A,B,C",
       radii_labels_rotation=90,
       dot=0.05)
Circle(cx=1, cy=1, radius=1,
       radii=[30, 150, 270],
       radii_stroke="white",
       radii_labels=["A", "B", "C"],
       radii_labels_rotation=270,
       radii_labels_stroke="red",
       radii_labels_font="Courier",
       dot=0.05)
PageBreak()

# ---- circle slices
Blueprint(frame=1)
Text(common=txt, text="Circle: Slices")
Circle(cx=1, cy=1, radius=1,
       slices=["red", "gold", "aqua"],
       dot=0.05)
Circle(cx=2, cy=3, radius=1,
       slices=["red", None, "red", None, "red", None],
       dot=0.05)
Circle(cx=3, cy=5, radius=1,
       slices=["red", "gold", "aqua", "red", "gold", "aqua"],
       rotation=30,
       dot=0.05)
Circle(cx=3, cy=1, radius=1,
       slices=["black", "grey", "silver"],
       slices_fractions=[0.33, 0.75, 0.5])
Circle(cx=1, cy=5, radius=1, fill="gold",
       slices=["black", None, "grey", "silver"],
       slices_fractions=[0.33, None, 1.5, 0.75],
       slices_angles=[60, 45, 45, 120])
PageBreak()

# ---- circle nested
Blueprint(stroke_width=0.5, frame=1)
Text(common=txt, text="Circle: Nested")
Circle(cx=1, cy=1, radius=1, nested=2)
Circle(cx=2, cy=3, radius=1, nested=[0.8, 0.1, 0.4])
Circle(cx=3, cy=5, radius=1, nested=4,
       dotted=True, stroke="red", fill="yellow")
PageBreak()

# ---- circle strip
Blueprint(stroke_width=0.5, frame=1)
Text(common=txt, text="Circle: Strip")
Circle(
   cx=1, cy=1.2,
   radius=1.1,
   strip_breadth=0.25,
   )
Circle(
   cx=3, cy=3,
   radius=1.1,
   fill="navy",
   strip_angles=[0, 90],
   strip_breadth=0.25,
   strip_fill="gold",
   strip_stroke="black",
   )
Circle(
   cx=1, cy=5,
   radius=1.1,
   strip_angles='35, 85',
   strip_breadth=0.25,
   strip_fill_stroke="red",
   strip_transparency=50,
   )
PageBreak()

# ---- END
Text(common=txt, text="Circle END...")

Save(
     output='png',
     dpi=300,
     directory="../docs/source/images/custom/circle",
     names=[
        None,
        "hatches",
        "hatches_variable",
        "dot_cross",
        "radii",
        "petals_triangle",
        "petals_petal",
        "petals_sun",
        "radii_labels",
        "circle_slices",
        "circle_nested",
        "circle_strip",
        None])
