"""Pandas assertions that capture the expected value with snapshot_arg."""

from ._assertions import make_assertions

assert_frame_equal, assert_series_equal, assert_index_equal, setup = make_assertions(
    implicit=True
)

__all__ = (
    "assert_frame_equal",
    "assert_index_equal",
    "assert_series_equal",
    "setup",
)
