========================
Development of protograf
========================

.. |dash| unicode:: U+2014 .. EM DASH SIGN
.. |check| unicode:: U+2610 .. BALLOT BOX

These notes are aimed at those who might be developing the
`protograf code <https://github.com/gamesbook/protograf>`_ further,
or who just want to use :doc:`protograf <index>` as part of other Python
projects.

.. _table-of-contents-dev:

- `Structure`_
- `Coding`_
- `Testing`_
- `Package Management`_
- `Documentation`_


Structure
=========
`↑ <table-of-contents-dev_>`_

The following are the key sections of **protograf** along with their
intended purpose.

- *"shapes"* : single geometric shapes, including text and images |dash| shared
  properties for such shapes can be stored in a common or default shape;
  or layout shapes for grid-based arrangements (actual or virtual)

- *"protos"* : commands issued by the user to deal with flow and files
  |dash| create & save |dash|; create or draw shapes, objects,
  cards |dash| either singly or with repeats

- *"objects"* : things made from compound, or customised, shapes; typically
  representing "real world" items such as dice, dominoes etc.

- *"games"* : in-depth support for creating features (boards, pieces, tiles,
  cards, etc.) for sets of actual games - at present, Abstract boardgames and
  18xx-series games

- *"utils"* : support and helper functions used for calculations;
  for example, geometries

- *"scripts"* : functions used for "quick start" setup of a **protograf**
  script

The "root" section contains the primary parent class for shape properties
and functions shared across all shapes and many objects (``BaseShape``);
as well as the ``global`` variables for the document, which are accessed
and updated by various classes (*especially* the card-related ones).


Coding
======
`↑ <table-of-contents-dev_>`_

In general, follow the `Zen of Python <https://peps.python.org/pep-0020/>`_
|dash| which is much easier to say than do |dash| but also try to follow
the style of the code in the rest of the project.

Conventions
-----------

Note, however, that this project "breaks" a few normal conventions:

- Use of ``global`` variables in the ``proto.py`` file to share document settings
- Extensive use of ``**kwargs**`` for the various shapes. This means that a user
  can pass in a key+value setting that simply gets ignored, without raising an
  error. This could be improved by creating numerous subclasses with a more
  extensive inheritance framework, but these soon start getting very tricky to
  juggle...
- Use of ``from protograf import *`` for running scripts; you could force a
  user to import only what they need but that makes it really tedious for them,
  and much harder to do if you're not a programmer!  If you are using this as
  part of another Python project, then of course you should follow the normal
  approach of only importing **exactly** what you need!

Local Usage
-----------

To use the module while developing, install it with a "development" setting
using ``uv``::

    uv add --editable --dev /local/path/to/protograf

Formatting
----------

Code is formatted using ``black`` (https://black.readthedocs.io/) which is
also triggered as a GitHub action |dash| see the ``.github/workflows/``
directory.


Testing
=======
`↑ <table-of-contents-dev_>`_

GitHub Actions
--------------

GitHub Actions are tested with Act which is an open-source tool that lets you
run workflows locally using a Docker-based approach.

Install on Linux via::

    curl https://raw.githubusercontent.com/nektos/act/master/install.sh | sudo bash

For example, to test the effects of a push command::

    act push --verbose

(You may need to use act via ``./bin/act``)


Package Management
==================
`↑ <table-of-contents-dev_>`_

Project packaging is handling via *poetry* (https://python-poetry.org/).  You
must have installed this before starting development. Follow the guides to
setup a virtual environment in which to work.

Poetry Workflow
---------------

As you work, you can update the changes locally by running::

    poetry install

New package dependencies should be added via::

    poetry add MyNewPackage

Or added with a specific version via::

    poetry add MyNewPackage^3.1.4

Check existing dependencies via::

    poetry show

Upgrade a dependency via::

    poetry add MyExistingPackage

Upgrade a dependency to a specific version via::

    poetry add MyExistingPackage^3.1.5

Update a patch / feature version (the most common case) via::

    poetry version patch


protograf version updates
~~~~~~~~~~~~~~~~~~~~~~~~~

Update a minor version via::

    poetry version minor

Update a major version via::

    poetry version major


Examples of version updates:

===================== ====== ======
command               before after
===================== ====== ======
poetry version patch   4.1.6  4.1.7
poetry version minor   2.1.4  2.2.0
poetry version major   1.3.2  2.0.0
===================== ====== ======

Releases to pypi
----------------

The software includes a GitHub workflow |dash| see the ``.github/workflows/``
directory |dash| which handles pushing new, tagged releases onto
https://pypi.org for distribution.

Once all code changes have been made and tested |dash| all examples must
run as normal |dash| then a new version can be released.

Follow this process:

- |check| Format the primary code base with black
  ``black --target-version py313 protograf`` and
  update the Python version if needed
- |check| Ensure all the examples can be run by using shell script(s); change
  to the ``examples`` directory and run ``all.sh`` and then ``_all.sh``
- |check| Update the ``examples.zip`` file with latest example code
  (remove all PDFs in examples - except ``colorset`` and ``colorset_svg``;
  also delete the ``temp`` directory)
- |check| Finalise release date and notes in ``CHANGES.txt``
- |check| Update the ``release`` in ``docs/source/conf.py``
- |check| Update the ``__version_info__`` in ``_version.py``
- |check| If working in a branch, now merge changes into master on GitHub
- |check| Ensure you are on the ``master`` branch and ``git pull`` changes
- |check| Update the version using poetry e.g. ``poetry version patch``
  and inspect ``pyproject.toml`` to ensure it has changed
- [check] Ensure ``pyproject.toml`` is up-to-date by running ``poetry lock```
- |check| Git commit and push all these changes to GitHub
- |check| Add a tag that matches the poetry version e.g. ``git tag 0.1.2``
- |check| Push tag to GitHub i.e. ``git push origin --tags``

If you check the *Actions* tab on the GitHub project page, you should now see
the workflow in action.

When complete, there should now be an updated version showing, if you do a
refresh of the home page of the project at https://pypi.org/project/protograf/

Bear in mind that the underlying libraries for actions also need to be updated
(via the version reference) from time-to-time.

Using the latest
----------------

If you're just interested in installing the latest version via ``pip``,
then use::

    pip install git+https://github.com/gamesbook/protograf

Or ``uv pip install git+https://github.com/gamesbook/protograf`` if using
``uv``.


Documentation
=============
`↑ <table-of-contents-dev_>`_

Writing Documentation
---------------------

Documentation is written in reStructuredText and hosted on *ReadTheDocs*
at https://app.readthedocs.org/projects/protograf/

Every time you push a commit to GitHub, the documentation workflow |dash|
see the ``.github/workflows/`` directory |dash| will trigger a build,
which can be accessed here:
https://app.readthedocs.org/projects/protograf/builds/

Viewing Documentation
---------------------

It can be helpful to view the documentation during development and writing.

For this, one option is to use ``sphinx-autobuild``.

Install the following packages (assuming you are using ``uv``)::

    uv pip install -U sphinx sphinx-autobuild
    uv pip install -U sphinx-rtd-theme

Then, from the project folder, display the documentation via::

    sphinx-autobuild docs/source docs/_build/html --open-browser

This should open the index documentation page in your default browser; pages
will automatically refresh as you make changes to the source ``.rst`` files.

Documentation Notes
-------------------

Some helpful reStructuredText web resources:

- https://github.com/DevDungeon/reStructuredText-Documentation-Reference - guide
- https://docutils.sourceforge.io/docs/user/rst/quickstart.html - quick start
- https://docutils.sourceforge.io/docs/user/rst/quickref.html - detailed summary
- https://jwodder.github.io/kbits/posts/rst-hyperlinks/ - all about using URLs
- https://docutils.sourceforge.io/docs/ref/rst/directives.html - directives

Some useful tools:

- https://github.com/retext-project/retext - a reStructuredText editor
- https://github.com/mgedmin/restview - a reStructuredText viewer in your browser;
  it currently does **not** support Sphinx directives
- https://pypi.org/project/sphinx-view/ - a reStructuredText viewer in your
  browser that **does** support Sphinx directives (but is quite dated)
