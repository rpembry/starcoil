# Starcoil licensing by component

Each part of Starcoil has its own license. Use the row for the files you are
reusing. The two licenses shown on GitHub apply to different parts of the
project.

| Files | License | Covers |
| --- | --- | --- |
| [host/](host/) | [MIT](LICENSE-MIT) | Linux session adapter, indicator service and their tests |
| [via/](via/) | [MIT](LICENSE-MIT) | Portable profile, offline tools, tests and guides |
| [tools/](tools/) | [MIT](LICENSE-MIT) | Standalone build and test drivers |
| README.md, ATTRIBUTION.md, CONTRIBUTING.md, LICENSING.md and .gitignore | [MIT](LICENSE-MIT) | Original project documentation and repository configuration |
| [firmware/](firmware/) | [GPL-2.0-or-later](LICENSE-GPL) | Keychron QMK keymap, modules and VIA patch |
| [tests/](tests/) | [GPL-2.0-or-later](LICENSE-GPL) | Native firmware harness and C fixtures |

GitHub labels the GPL text **GPL-2.0**. The firmware notices permit version 2
or any later version. Preserve existing notices and third-party terms when
redistributing files. License texts retain their own terms.

## Building and distributing firmware

This repository ships source only. The pinned external build uses components
under GPLv3. The [GPLv3 text](docs/reference/GPL-3.0-only.txt) is included for
reference. A compiled image needs a review of all linked dependencies and
corresponding source before distribution.

See [upstream credits](ATTRIBUTION.md) and the [release checklist](CONTRIBUTING.md#before-distributing-a-compiled-image).
