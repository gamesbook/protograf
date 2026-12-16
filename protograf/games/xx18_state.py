# -*- coding: utf-8 -*-
"""
protograf XX1StateObject class

Notes:

    This class is responsible for accepting any of the three main XX18 class
    objects - XX18Game, XX18Market, and XX18Tiles - and calling their draw()
    functionality
"""

# lib

# third party

# module
from protograf import globals
from protograf.utils.messaging import feedback

# local
from .core_state import CoreStateObject
from .xx18_game import XX18GameObject
from .xx18_market import XX18MarketObject
from .xx18_tiles import XX18TilesObject


class XX18StateObject(CoreStateObject):
    """Draw XX18State composite shape on a given canvas."""

    def __init__(self, _object=None, canvas=None, **kwargs):
        super().__init__(_object=_object, canvas=canvas, **kwargs)
        # ---- unique properties
        self.game_class = "XX18State"
        # ---- unique properties
        self.board = self._commons("board") or kwargs.get("board") or None
        self.market = self._commons("market") or kwargs.get("market") or None
        self.tiles = self._commons("tiles") or kwargs.get("tiles") or None

    def draw_features(self):
        """Draw feature elements on the board."""
        if self.board:
            if self.board.features is not None and not isinstance(
                self.board.features, (tuple, list)
            ):
                feedback(
                    f"Feature must contain a set of values; not '{self.board.features}'.",
                    True,
                    True,
                )
            for feature in self.board.features:
                self.board.process_feature(feature)

    def draw(self, cnv=None, off_x=0, off_y=0, ID=None, **kwargs):
        """Draw the XX18StateObject on a given canvas."""
        # from protograf.protos import Layout

        kwargs = self.kwargs | kwargs
        cnv = cnv if cnv else globals.canvas  # a new Page/Shape may now exist
        super().draw(cnv, off_x, off_y, ID, **kwargs)  # unit-based props
        # ---- BOARD
        if self.board:
            # ---- validate
            if not isinstance(self.board, XX18GameObject):
                feedback(
                    f'The board property must be an existing XX18Game; not "{self.board}".',
                    False,
                    True,
                )
                return
            # ---- * draw the board frame
            if self.board.frame is True:
                self.board.draw_frame()
            # ---- * draw the board
            self.board.board_layout._draw_grid = True
            self.board.board_layout.draw_layout()
            # ---- * draw the board labels
            if self.board.label is True:
                self.board.draw_labels()
            # ---- * draw the features on the board
            if self.board.features:
                self.draw_features()
            if self.board.kwargs.get("debug", False):
                self.board.draw_debug_labels()
        # ---- MARKET
        if self.market:
            # ---- validate
            if not isinstance(self.market, XX18MarketObject):
                feedback(
                    f'The market property must be an existing XX18Market; not "{self.market}".',
                    False,
                    True,
                )
                return
            self.market.draw()
        # ---- TILES
        if self.tiles:
            # ---- validate
            if not isinstance(self.tiles, XX18TilesObject):
                feedback(
                    f'The tiles property must be an existing XX18Tiles; not "{self.tiles}".',
                    False,
                    True,
                )
                return
            self.tiles.draw()
