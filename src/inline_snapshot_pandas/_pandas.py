from typing import Callable

import pandas
from inline_snapshot import is_snapshot
from inline_snapshot.plugin import ImportFrom, customize


class ExpectedPandasValue:
    """Give inline-snapshot a scalar equality check when capturing a Pandas value."""

    def __init__(self, value):
        self.value = value

    def __eq__(self, other):
        if not isinstance(other, ExpectedPandasValue):
            return NotImplemented
        return self.value.equals(other.value)


class PandasValue:
    def __init__(
        self,
        value,
        compare: Callable[[object, object], bool],
        expected_type: type,
    ):
        self.value = value
        self.compare = compare
        self.expected_type = expected_type

    def __eq__(self, other):
        if isinstance(other, ExpectedPandasValue):
            other = other.value
        if not isinstance(other, self.expected_type):
            return NotImplemented
        return self.compare(self.value, other)


def _index_call(index, builder):
    if isinstance(index, pandas.MultiIndex):
        constructor = builder.create_code(
            "MultiIndex.from_tuples", imports=[ImportFrom("pandas", "MultiIndex")]
        )
        return builder.create_call(
            constructor, [index.to_list()], {"names": list(index.names)}
        )

    if isinstance(index, pandas.RangeIndex):
        constructor = builder.create_code(
            "RangeIndex", imports=[ImportFrom("pandas", "RangeIndex")]
        )
        return builder.create_call(
            constructor, [index.start, index.stop, index.step], {"name": index.name}
        )

    constructor = builder.create_code("Index", imports=[ImportFrom("pandas", "Index")])
    kwargs = {} if index.name is None else {"name": index.name}
    return builder.create_call(constructor, [index.to_list()], kwargs)


@customize
def customize_pandas(value, builder):
    if not isinstance(value, PandasValue):
        return None

    kwargs = {}
    if isinstance(value.value, pandas.DataFrame):
        representation = value.value.to_dict("records")
        index = value.value.index
        is_default_index = (
            isinstance(index, pandas.RangeIndex)
            and index.start == 0
            and index.stop == len(value.value)
            and index.step == 1
            and index.name is None
        )
        if not is_default_index:
            kwargs["index"] = _index_call(index, builder)
    elif isinstance(value.value, pandas.Series):
        representation = value.value.to_dict()
    elif isinstance(value.value, pandas.Index):
        return _index_call(value.value, builder)
    else:
        return None

    constructor_name = type(value.value).__name__
    constructor = builder.create_code(
        constructor_name, imports=[ImportFrom("pandas", constructor_name)]
    )
    return builder.create_call(constructor, [representation], kwargs)


def defer_snapshot_comparisons(data_type) -> None:
    original = data_type.__eq__

    def new_eq(left, right):
        if is_snapshot(right) or isinstance(right, PandasValue):
            return NotImplemented
        return original(left, right)

    data_type.__eq__ = new_eq


for _data_type in (pandas.DataFrame, pandas.Series, pandas.Index):
    defer_snapshot_comparisons(_data_type)
