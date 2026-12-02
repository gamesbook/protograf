.. protograf documentation master file, created by
   sphinx-quickstart on Sat Jan 11 20:23:56 2025.

Welcome to protograf's documentation!
=====================================

.. image:: logo.png
  :width: 511
  :alt: protograf logo
  :target: https://github.com/gamesbook/protograf

`protograf <https://github.com/gamesbook/protograf>`_ is a library written in
Python for designing and creating simple, regular, graphical outputs in PDF
(or PNG/GIF/SVG) format via a script.

**protograf** has been primarily created to handle the prototyping of cards,
counters, tiles, boards, playmats, and boxes for board games, including
hexagonal grids, but can also be used for creating any simple design that
has regular or repetitive elements; typically a mix of graphics and text.
It also supports common or custom abstract games as well 18xx-series boards
and markets.

**protograf** is written in Python (but you *don't* have to know Python to use it!).
Under-the-hood, its built on decades of well-tested tools and libraries and is
readily extensible with this solid and user-friendly language.

If it's your first time here, *please consult the* `guide <guide.html>`_
which provides a logical reading order.

.. toctree::
   :maxdepth: 2
   :caption: Introduction:

   overview
   guide

.. toctree::
   :maxdepth: 2
   :caption: Getting Setup:

   setting_up

.. toctree::
   :maxdepth: 2
   :caption: Concepts:

   basic_concepts
   script_anatomy
   additional_concepts
   terminology

.. toctree::
   :maxdepth: 2
   :caption: Shapes & Text:

   core_shapes
   customised_shapes
   shapes_geometry
   objects/index
   customised_text

.. toctree::
   :maxdepth: 2
   :caption: Making Cards:

   card_deck_introduction
   card_decks
   worked_example
   deck_command
   card_images

.. toctree::
   :maxdepth: 2
   :caption: Advanced Topics:

   layouts/index
   hexagonal_grids
   hexhex_grids
   additional_commands
   functions
   using_fonts
   python_commands

.. toctree::
   :maxdepth: 2
   :caption: Examples:

   examples/index
   examples/abstract
   examples/commercial
   examples/bgg
   examples/cards
   examples/counters
   examples/various

.. toctree::
   :maxdepth: 2
   :caption: Scripts:

   scripts/overview
   scripts/counter_extraction

.. toctree::
   :maxdepth: 2
   :caption: References:

   commands
   rationale
   development
   useful_resources


Indices and tables
==================

* :ref:`genindex`
* :ref:`modindex`
* :ref:`search`
