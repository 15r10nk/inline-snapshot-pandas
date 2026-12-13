import os
import platform
import sys

import pandas
import pytest
from inline_snapshot import snapshot
from inline_snapshot.testing import Example
from pandas import DataFrame, Index, Series

from inline_snapshot_pandas import (
    assert_frame_equal,
    assert_index_equal,
    assert_series_equal,
    setup,
)
from inline_snapshot_pandas._pandas import PandasValue, customize_pandas

requires_snapshot_updates = pytest.mark.skipif(
    platform.python_implementation() == "PyPy" and "PYTEST_XDIST_WORKER" in os.environ,
    reason="inline-snapshot disables snapshot updates with xdist on PyPy",
)


def test_assert_equal():
    df = DataFrame({"col0": [1, 2], "col1": [1, 5j], "col3": ["a", "b"]})

    # the second argument can be a snapshot
    assert_frame_equal(
        df,
        snapshot(
            DataFrame(
                [
                    {"col0": 1, "col1": (1 + 0j), "col3": "a"},
                    {"col0": 2, "col1": 5j, "col3": "b"},
                ]
            )
        ),
    )

    # and can also be used without a snapshot
    assert_frame_equal(df, df)

    # for Index
    index = Index([0, 1, 2, 3, 4])
    assert_index_equal(index, snapshot(Index([0, 1, 2, 3, 4])))

    # for Series
    index = Series({1: 8, 5: 4})
    assert_series_equal(index, snapshot(Series({1: 8, 5: 4})))


def test_assert_equal_twice():
    df = DataFrame({"col0": [1, 2], "col1": [1, 5j], "col3": ["a", "b"]})

    s = snapshot(
        DataFrame(
            [
                {"col0": 1, "col1": (1 + 0j), "col3": "a"},
                {"col0": 2, "col1": 5j, "col3": "b"},
            ]
        )
    )

    assert_frame_equal(df, s)

    assert_frame_equal(df, s)


def test_pandas_value_defers_different_types():
    value = PandasValue(DataFrame({"value": [1]}), lambda left, right: True)

    assert value.__eq__(Series([1])) is NotImplemented


def test_customization_ignores_unsupported_values():
    value = PandasValue(None, lambda left, right: True)

    assert customize_pandas(value, None) is None


def test_assert_equal_rejects_different_types():
    with pytest.raises(AssertionError, match="DataFrame Expected type"):
        assert_frame_equal(DataFrame({"value": [1]}), Series([1]))


def test_setup_functions(monkeypatch):
    monkeypatch.setattr(pandas.testing, "assert_frame_equal", None)
    monkeypatch.setattr(pandas.testing, "assert_series_equal", None)
    monkeypatch.setattr(pandas.testing, "assert_index_equal", None)

    setup()

    assert pandas.testing.assert_frame_equal is assert_frame_equal
    assert pandas.testing.assert_series_equal is assert_series_equal
    assert pandas.testing.assert_index_equal is assert_index_equal


@requires_snapshot_updates
def test_setup():

    Example(
        {
            "conftest.py": """\
from inline_snapshot_pandas import setup
setup()
""",
            "test_pandas.py": """\
from pandas import DataFrame
from pandas.testing import assert_frame_equal
from inline_snapshot import snapshot


def test_assert_equal():
    df = DataFrame({"col0": [1, 2], "col1": [1, 5j], "col3": ["a", "b"]})

    # the second argument can be a snapshot
    assert_frame_equal(
        df,
        snapshot(),
    )
""",
        }
    ).run_pytest(
        ["--inline-snapshot=create"],
        changed_files=snapshot(
            {
                "test_pandas.py": """\
from pandas import DataFrame
from pandas.testing import assert_frame_equal
from inline_snapshot import snapshot


def test_assert_equal():
    df = DataFrame({"col0": [1, 2], "col1": [1, 5j], "col3": ["a", "b"]})

    # the second argument can be a snapshot
    assert_frame_equal(
        df,
        snapshot(
            DataFrame(
                [
                    {"col0": 1, "col1": (1 + 0j), "col3": "a"},
                    {"col0": 2, "col1": 5j, "col3": "b"},
                ]
            )
        ),
    )
"""
            }
        ),
        returncode=1,
        outcomes={"passed": 1, "errors": 1},
    )


def test_dataframp_eq():
    df = DataFrame({"col0": [1, 2], "col1": [1, 5j], "col3": ["a", "b"]})

    with pytest.raises(ValueError, match="truth value of a DataFrame is ambiguous"):
        assert df == df


@requires_snapshot_updates
def test_not_equal():
    Example(
        """\
from pandas import DataFrame
from inline_snapshot_pandas import assert_frame_equal
from inline_snapshot import snapshot


def test_assert_equal():
    df = DataFrame({"col0": [1, 2]})

    # the second argument can be a snapshot
    assert_frame_equal(
        df,
        snapshot(DataFrame({"col0": [1, 3]})),
    )
"""
    ).run_inline(
        raises=(
            snapshot(
                """\
AssertionError:
DataFrame.iloc[:, 0] (column name="col0") are different

DataFrame.iloc[:, 0] (column name="col0") values are different (50.0 %)
[index]: [0, 1]
[left]:  [1, 2]
[right]: [1, 3]
At positional index 1, first diff: 2 != 3\
"""
            )
            if sys.version_info < (3, 9)
            else snapshot(
                """\
AssertionError:
DataFrame.iloc[:, 0] (column name="col0") are different

DataFrame.iloc[:, 0] (column name="col0") values are different (50.0 %)
[index]: [0, 1]
[left]:  [1, 2]
[right]: [1, 3]\
"""
            )
        ),
        reported_categories={"fix"},
    ).run_inline(
        ["--inline-snapshot=fix"],
        changed_files=snapshot(
            {
                "tests/test_something.py": """\
from pandas import DataFrame
from inline_snapshot_pandas import assert_frame_equal
from inline_snapshot import snapshot


def test_assert_equal():
    df = DataFrame({"col0": [1, 2]})

    # the second argument can be a snapshot
    assert_frame_equal(
        df,
        snapshot(DataFrame([{"col0": 1}, {"col0": 2}])),
    )
"""
            }
        ),
    )


@requires_snapshot_updates
def test_create_inline_snapshots_for_pandas_values():
    Example(
        """\
from inline_snapshot import snapshot
from inline_snapshot_pandas import assert_frame_equal, assert_index_equal, assert_series_equal
from pandas import DataFrame, Index, MultiIndex, RangeIndex, Series


def test_pandas_values():
    assert_series_equal(Series({"a": 1}), snapshot())
    assert_index_equal(Index(["a"]), snapshot())
    named = DataFrame({"value": [1]}, index=Index(["a"], name="row"))
    ranged = DataFrame({"value": [1]}, index=RangeIndex(2, 4, 2, name="row"))
    multi = DataFrame(
        {"value": [1]},
        index=MultiIndex.from_tuples([("a", "b")], names=["first", "second"]),
    )
    assert_frame_equal(named, snapshot())
    assert_frame_equal(ranged, snapshot())
    assert_frame_equal(multi, snapshot())
"""
    ).run_inline(
        ["--inline-snapshot=create"],
        changed_files=snapshot(
            {
                "tests/test_something.py": """\
from inline_snapshot import snapshot
from inline_snapshot_pandas import assert_frame_equal, assert_index_equal, assert_series_equal
from pandas import DataFrame, Index, MultiIndex, RangeIndex, Series


def test_pandas_values():
    assert_series_equal(Series({"a": 1}), snapshot(Series({"a": 1})))
    assert_index_equal(Index(["a"]), snapshot(Index(["a"])))
    named = DataFrame({"value": [1]}, index=Index(["a"], name="row"))
    ranged = DataFrame({"value": [1]}, index=RangeIndex(2, 4, 2, name="row"))
    multi = DataFrame(
        {"value": [1]},
        index=MultiIndex.from_tuples([("a", "b")], names=["first", "second"]),
    )
    assert_frame_equal(named, snapshot(DataFrame([{"value": 1}], index=Index(["a"], name="row"))))
    assert_frame_equal(ranged, snapshot(DataFrame([{"value": 1}], index=RangeIndex(2, 4, 2, name="row"))))
    assert_frame_equal(multi, snapshot(DataFrame(
    [{"value": 1}],
    index=MultiIndex.from_tuples([("a", "b")], names=["first", "second"]),
)))
"""
            }
        ),
    ).run_inline()
