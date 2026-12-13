### Added

- Added `inline_snapshot_pandas.implicit` for Pandas assertions that manage the
  expected value with `snapshot_arg`.
- Added `inline_snapshot_pandas.explicit` for assertions with `snapshot()`.
  The existing top-level imports continue to use this API.

### Changed

- Updated the repository template and split the plugin implementation into
  focused internal modules.

### Fixed

- Reused existing Pandas imports, including aliases like `pd`, when generating
  or updating snapshots.
