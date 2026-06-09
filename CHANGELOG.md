# Changelog

All notable changes to this project are documented in this file.

The format is based on [Keep a Changelog](https://keepachangelog.com/en/1.1.0/),
and this project adheres to [Semantic Versioning](https://semver.org/spec/v2.0.0.html).

## [0.1.1] - 2026-06-09

### Security

- The History Search UI and REST API now require the `core.view_objectchange`
  permission — the same permission NetBox enforces for its built-in changelog.
  Previously any authenticated user (and, with `LOGIN_REQUIRED = False`,
  unauthenticated API clients) could read changelog snapshots. Results are now
  restricted per user via NetBox's object-permission system; users without the
  permission receive a 403 (UI and API) and the navigation menu item is hidden.

## [0.1.0] - 2026-06-07

### Added

- Initial release.
- UI search view for `core.ObjectChange` snapshots by field value, including data
  from objects that have since been deleted.
- REST API endpoints to list searchable models, inspect a model's field structure,
  and execute a changelog search.
- Built-in searchable-field registry for `ipam.ipaddress`, `ipam.prefix`,
  `dcim.device`, and `dcim.site`.

[0.1.1]: https://github.com/averyhabbott/netbox-history/releases/tag/v0.1.1
[0.1.0]: https://github.com/averyhabbott/netbox-history/releases/tag/v0.1.0
