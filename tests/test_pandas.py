import os
import platform
import sys

import pandas
import pytest
from inline_snapshot import Is, snapshot
from inline_snapshot.testing import Example
from pandas import DataFrame, Index, Series

from inline_snapshot_pandas import (
    assert_frame_equal,
    assert_index_equal,
    assert_series_equal,
    explicit,
    implicit,
    setup,
)
from inline_snapshot_pandas import snapshot as pandas_snapshot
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
    value = PandasValue(DataFrame({"value": [1]}), lambda left, right: True, DataFrame)

    assert value.__eq__(Series([1])) is NotImplemented


def test_customization_ignores_unsupported_values():
    value = PandasValue(None, lambda left, right: True, DataFrame)

    assert customize_pandas(value, None) is None


def test_assert_equal_rejects_different_types():
    with pytest.raises(AssertionError, match="DataFrame Expected type"):
        assert_frame_equal(DataFrame({"value": [1]}), Series([1]))


def test_explicit_imports_remain_compatible():
    assert pandas_snapshot is explicit.snapshot is snapshot
    assert assert_frame_equal is explicit.assert_frame_equal
    assert assert_series_equal is explicit.assert_series_equal
    assert assert_index_equal is explicit.assert_index_equal
    assert setup is explicit.setup

    frame = DataFrame({"value": [1]})
    assert_frame_equal(df=frame, df_snapshot=frame.copy())


@pytest.mark.parametrize("api", [explicit, implicit])
def test_setup_functions(monkeypatch, api):
    monkeypatch.setattr(pandas.testing, "assert_frame_equal", None)
    monkeypatch.setattr(pandas.testing, "assert_series_equal", None)
    monkeypatch.setattr(pandas.testing, "assert_index_equal", None)

    api.setup()

    assert pandas.testing.assert_frame_equal is api.assert_frame_equal
    assert pandas.testing.assert_series_equal is api.assert_series_equal
    assert pandas.testing.assert_index_equal is api.assert_index_equal


@requires_snapshot_updates
def test_explicit_uses_the_evaluated_expected_argument():
    Example(
        """\
import pytest
from inline_snapshot_pandas import assert_frame_equal
from pandas import DataFrame


def test_frame():
    values = iter([1, 2])

    def make_expected():
        return DataFrame({"value": [next(values)]})

    with pytest.raises(AssertionError, match="values are different"):
        assert_frame_equal(DataFrame({"value": [2]}), make_expected())
    assert next(values) == 2
"""
    ).run_inline()


@requires_snapshot_updates
def test_implicit_preserves_pandas_operand_order():
    Example(
        """\
import pytest
from inline_snapshot_pandas.implicit import assert_series_equal
from pandas import Series, testing


def test_series():
    actual = Series([2.0])
    expected = Series([1.0])
    with pytest.raises(AssertionError) as original:
        testing.assert_series_equal(actual, expected, rtol=0, atol=0)
    with pytest.raises(AssertionError) as implicit:
        assert_series_equal(actual, expected, rtol=0, atol=0)
    assert str(implicit.value) == str(original.value)
"""
    ).run_inline(reported_categories={"fix"})


@requires_snapshot_updates
def test_index_equivalence_and_invalid_options():
    Example(
        """\
import pytest
from inline_snapshot_pandas.explicit import assert_index_equal, snapshot
from pandas import CategoricalIndex, Index


def test_index():
    assert_index_equal(
        CategoricalIndex(["a"]), snapshot(Index(["a"])),
        exact=False, check_categorical=False,
    )
    with pytest.raises(TypeError, match="unexpected keyword argument 'unknown'"):
        assert_index_equal(Index(["a"]), snapshot(Index(["a"])), unknown=True)
"""
    ).run_inline()


@requires_snapshot_updates
def test_snapshot_with_the_wrong_pandas_type():
    Example(
        """\
import pytest
from inline_snapshot import snapshot
from inline_snapshot_pandas.implicit import assert_frame_equal
from pandas import DataFrame, Series


def test_frame():
    with pytest.raises(AssertionError, match="Pandas comparison failed"):
        assert_frame_equal(DataFrame({"value": [1]}), snapshot(Series([1])))
"""
    ).run_inline(reported_categories={"fix"})


@requires_snapshot_updates
def test_implicit_creates_and_fixes_snapshots():
    created = Example(
        """\
from inline_snapshot_pandas.implicit import assert_frame_equal
from pandas import DataFrame, Index


def test_frames():
    frame = DataFrame({"value": [1]}, index=Index(["a"], name="row"))
    assert_frame_equal(left=frame)
    assert_frame_equal(frame, ...)
"""
    ).run_inline(
        ["--inline-snapshot=create"],
        changed_files={
            "tests/test_something.py": """\
from inline_snapshot_pandas.implicit import assert_frame_equal
from pandas import DataFrame, Index


def test_frames():
    frame = DataFrame({"value": [1]}, index=Index(["a"], name="row"))
    assert_frame_equal(
        left=frame, right=DataFrame([{"value": 1}], index=Index(["a"], name="row"))
    )
    assert_frame_equal(frame, DataFrame([{"value": 1}], index=Index(["a"], name="row")))
"""
        },
    )
    created.run_inline().run_inline(
        ["--inline-snapshot=disable"], reported_categories=set()
    )
    created.replace('DataFrame({"value": [1]}', 'DataFrame({"value": [2]}').run_inline(
        ["--inline-snapshot=fix"],
        changed_files={
            "tests/test_something.py": """\
from inline_snapshot_pandas.implicit import assert_frame_equal
from pandas import DataFrame, Index


def test_frames():
    frame = DataFrame({"value": [2]}, index=Index(["a"], name="row"))
    assert_frame_equal(
        left=frame, right=DataFrame([{"value": 2}], index=Index(["a"], name="row"))
    )
    assert_frame_equal(frame, DataFrame([{"value": 2}], index=Index(["a"], name="row")))
"""
        },
    ).run_inline()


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
@pytest.mark.parametrize(
    ("pandas_import", "constructor"),
    [
        ("import pandas as pd", "pd.DataFrame"),
        ("from pandas import DataFrame as DF", "DF"),
    ],
)
def test_fix_snapshot_reuses_the_pandas_import(pandas_import, constructor):
    source = f"""\
{pandas_import}
from inline_snapshot_pandas.explicit import assert_frame_equal, snapshot


def test_frame():
    frame = {constructor}({{"score": [5]}})
    assert_frame_equal(frame, snapshot({constructor}([{{"score": 4}}])))
"""
    expected = source.replace('"score": 4', '"score": 5')
    Example(source).run_inline(
        ["--inline-snapshot=fix"],
        changed_files=Is({"tests/test_something.py": expected}),
    ).run_inline()


@requires_snapshot_updates
def test_create_inline_snapshots_for_pandas_values():
    Example(
        """\
from inline_snapshot import snapshot
from inline_snapshot_pandas import assert_frame_equal, assert_index_equal, assert_series_equal
import pandas as pd


def test_pandas_values():
    assert_series_equal(pd.Series({"a": 1}), snapshot())
    assert_index_equal(pd.Index(["a"]), snapshot())
    named = pd.DataFrame({"value": [1]}, index=pd.Index(["a"], name="row"))
    ranged = pd.DataFrame({"value": [1]}, index=pd.RangeIndex(2, 4, 2, name="row"))
    multi = pd.DataFrame(
        {"value": [1]},
        index=pd.MultiIndex.from_tuples([("a", "b")], names=["first", "second"]),
    )
    assert_frame_equal(named, snapshot())
    assert_frame_equal(ranged, snapshot())
    assert_frame_equal(multi, snapshot())
    assert_index_equal(ranged.index, snapshot())
    assert_index_equal(multi.index, snapshot())
"""
    ).run_inline(
        ["--inline-snapshot=create"],
        changed_files=snapshot(
            {
                "tests/test_something.py": """\
from inline_snapshot import snapshot
from inline_snapshot_pandas import assert_frame_equal, assert_index_equal, assert_series_equal
import pandas as pd


def test_pandas_values():
    assert_series_equal(pd.Series({"a": 1}), snapshot(pd.Series({"a": 1})))
    assert_index_equal(pd.Index(["a"]), snapshot(pd.Index(["a"])))
    named = pd.DataFrame({"value": [1]}, index=pd.Index(["a"], name="row"))
    ranged = pd.DataFrame({"value": [1]}, index=pd.RangeIndex(2, 4, 2, name="row"))
    multi = pd.DataFrame(
        {"value": [1]},
        index=pd.MultiIndex.from_tuples([("a", "b")], names=["first", "second"]),
    )
    assert_frame_equal(named, snapshot(pd.DataFrame([{"value": 1}], index=pd.Index(["a"], name="row"))))
    assert_frame_equal(ranged, snapshot(pd.DataFrame([{"value": 1}], index=pd.RangeIndex(2, 4, 2, name="row"))))
    assert_frame_equal(multi, snapshot(pd.DataFrame(
    [{"value": 1}],
    index=pd.MultiIndex(
        levels=[["a"], ["b"]], codes=[[0], [0]], names=["first", "second"]
    ),
)))
    assert_index_equal(ranged.index, snapshot(pd.RangeIndex(2, 4, 2, name="row")))
    assert_index_equal(multi.index, snapshot(pd.MultiIndex(levels=[["a"], ["b"]], codes=[[0], [0]], names=["first", "second"])))
"""
            }
        ),
    ).run_inline()
