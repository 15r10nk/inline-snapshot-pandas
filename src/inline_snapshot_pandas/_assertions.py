from functools import wraps

import pandas
import pandas.testing
from inline_snapshot import is_snapshot, snapshot_arg

from ._pandas import ExpectedPandasValue, PandasValue

_PANDAS_ASSERTIONS = (
    (pandas.testing.assert_frame_equal, pandas.DataFrame),
    (pandas.testing.assert_series_equal, pandas.Series),
    (pandas.testing.assert_index_equal, pandas.Index),
)


def _make_assert_equal(assert_equal, expected_type, *, implicit):
    def compare(actual, desired, args, kwargs):
        if not is_snapshot(desired):
            assert_equal(actual, desired, *args, **kwargs)
            return

        error = None

        def compare_pandas(left, right):
            nonlocal error
            try:
                assert_equal(left, right, *args, **kwargs)
            except AssertionError as exception:
                error = exception
                return False
            return True

        if not (PandasValue(actual, compare_pandas, expected_type) == desired):
            if error is not None:
                raise error
            raise AssertionError("Pandas comparison failed")

    if implicit:

        @wraps(assert_equal)
        def implicit_assert_equal(actual, desired=..., *args, **kwargs):
            if isinstance(desired, expected_type):
                desired = ExpectedPandasValue(desired)
            if desired is ... or isinstance(desired, ExpectedPandasValue):
                desired = snapshot_arg(desired)
            if isinstance(desired, ExpectedPandasValue):
                desired = desired.value
            compare(actual, desired, args, kwargs)

        return implicit_assert_equal

    @wraps(assert_equal)
    def explicit_assert_equal(df, df_snapshot, *args, **kwargs):
        compare(df, df_snapshot, args, kwargs)

    return explicit_assert_equal


def make_assertions(*, implicit):
    assert_frame_equal, assert_series_equal, assert_index_equal = (
        _make_assert_equal(assert_equal, expected_type, implicit=implicit)
        for assert_equal, expected_type in _PANDAS_ASSERTIONS
    )

    def setup():
        """Make Pandas' testing helpers accept inline snapshots."""

        pandas.testing.assert_frame_equal = assert_frame_equal
        pandas.testing.assert_series_equal = assert_series_equal
        pandas.testing.assert_index_equal = assert_index_equal

    return assert_frame_equal, assert_series_equal, assert_index_equal, setup
