# Changelog

All notable changes to this project will be documented in this file.

The format is based on [Keep a Changelog](http://keepachangelog.com/en/1.0.0/)
and this project adheres to [Semantic Versioning](http://semver.org/spec/v2.0.0.html).

## 1.2.0

### Deprecated

- The package is deprecated and will be removed in Flet 1.5.0: `DataTable2` is now `flet.DataTable` with `scroll` set. `DataTable2`, `DataColumn2` and `DataRow2` send `DataTable`, `DataColumn` and `DataRow`, map their renamed properties, and warn when created. `DataColumnSize` is an alias of `flet.DataColumnSize`.
- The package no longer has a Flutter part.

## 0.80.0

## Added

- Deployed online documentation: https://flet.dev/docs/datatable2/
- New enums: `DataColumnSize`

### Changed

- Refactored all controls to use `@flet.control` dataclass-style definition.
- Additionally, they are now all based on their flet counterparts:
    - `DataTable2` is now based on `flet.DataTable`
    - `DataColumn2` is now based on `flet.DataColumn`
    - `DataRow2` is now based on `flet.DataRow`

## 0.1.0

Initial release.
