"""Pandas assertions that accept an explicit snapshot as the expected value."""

from inline_snapshot import snapshot

from ._assertions import make_assertions

assert_frame_equal, assert_series_equal, assert_index_equal, setup = make_assertions(
    implicit=False
)

__all__ = (
    "assert_frame_equal",
    "assert_index_equal",
    "assert_series_equal",
    "setup",
    "snapshot",
)
