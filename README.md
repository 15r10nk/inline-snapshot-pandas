<!-- -8<- [start:Header] -->

# inline-snapshot-pandas

![ci](https://github.com/15r10nk/inline-snapshot-pandas/actions/workflows/ci.yml/badge.svg?branch=main)
[![pypi version](https://img.shields.io/pypi/v/inline-snapshot-pandas.svg)](https://pypi.org/project/inline-snapshot-pandas/)
![Python Versions](https://img.shields.io/pypi/pyversions/inline-snapshot-pandas)
[![PyPI - Downloads](https://img.shields.io/pypi/dw/inline-snapshot-pandas)](https://pypacktrends.com/?packages=inline-snapshot-pandas&time_range=2years)
[![coverage](https://img.shields.io/badge/coverage-100%25-blue)](https://15r10nk.github.io/inline-snapshot-pandas/latest/contributing/#coverage)
[![GitHub Sponsors](https://img.shields.io/github/sponsors/15r10nk)](https://github.com/sponsors/15r10nk)

<!-- -8<- [end:Header] -->

Pandas integration for [inline-snapshot](https://github.com/15r10nk/inline-snapshot).

## Installation

This project is currently available to sponsors through the private insiders
repository:

```bash
pip install git+ssh://git@github.com/15r10nk-insiders/inline-snapshot-pandas.git@insiders
```

## Usage

### Explicit snapshots

Pass `snapshot()` as the expected value to record it.

```python
from inline_snapshot_pandas.explicit import assert_frame_equal, snapshot
from pandas import DataFrame


def test_frame():
    assert_frame_equal(DataFrame({"score": [5, 6]}), snapshot())
```

Create the missing inline snapshot with:

```bash
pytest --inline-snapshot=create
```

The existing imports from `inline_snapshot_pandas` use this API.

### Implicit snapshots

Import from `inline_snapshot_pandas.implicit` to let inline-snapshot manage the
expected argument. Omit it or pass `...` to create the snapshot.

```python
from inline_snapshot_pandas.implicit import assert_frame_equal
from pandas import DataFrame


def test_frame():
    assert_frame_equal(DataFrame({"score": [5, 6]}))
```

Use the explicit API for computed expectations with side effects. Inline-snapshot
can evaluate expressions again when it manages the expected argument.

Both modules provide `assert_frame_equal`, `assert_series_equal`, and
`assert_index_equal`. Call `setup()` from your chosen module in `conftest.py`
to make the corresponding functions in `pandas.testing` use that API.

```python
from inline_snapshot_pandas.explicit import setup

setup()
```

<!-- -8<- [start:Feedback] -->

## Issues

If you encounter any problems, please [report an issue](https://github.com/15r10nk/inline-snapshot-pandas/issues) along with a detailed description.

<!-- -8<- [end:Feedback] -->

## License

Distributed under the terms of the [MIT](http://opensource.org/licenses/MIT)
license, `inline-snapshot-pandas` is free and open source software.
