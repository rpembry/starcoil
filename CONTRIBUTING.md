# Contributing to Starcoil

[Licenses by component](LICENSING.md) · [Credits](ATTRIBUTION.md) · [Firmware modules](firmware/keymap/hooks.h)

## Choose a home for the change

- **Independent tools.** Use MIT for original desktop applications, diagrams, layout data and independent build or validation programs. Keep them useful without compiling them into the keyboard. Communicate with firmware through a documented interface. Retain all required MIT notices in source and substantial copies.
- **Keyboard firmware.** Add a dedicated directory under `firmware/keymap/modules/` for a feature. Keep QMK-specific changes and the linked C tests on the GPL side. Use GPL-2.0-or-later for new original overlay code where possible. Keep each imported module’s actual license. A directory boundary does not erase a dependency or make a derivative work independent.
- **Existing GPL projects.** A compatible GPL module is welcome. For example, an independently maintained GPL-3.0-only lighting effect can reside in its own directory with that exact SPDX identifier. Check whether the combined target can be provided under GPLv3. Do not label that module MIT or GPL-2.0-or-later. Avoid GPL-2.0-only modules for the current target unless an applicable exception or separate grant resolves the version conflict. Keep independent GPL host programs in their own licensed directories.

## Record the source before merging

For each imported file or component, record the upstream URL, author, copyright notice, immutable revision, source and destination paths, SPDX expression, applicable exceptions, notices, changes and date in [ATTRIBUTION.md](ATTRIBUTION.md). Include the exact license text for any new license and add a path-specific entry to [LICENSING.md](LICENSING.md). Keep the two current license texts at the repository root. Use `docs/reference/` for license texts that apply only to external dependencies. Check each source file and its dependencies. Preserve any required notices and mark modifications in the changed files. Do not import material with missing or unclear permission.

Wire the module into the existing hooks and add a test. Rebuild from the pinned sources and compare program ranges separately from device settings. Keep the explicit allowlist current. Exclude raw exports, private macros, personal text replacements, signed-in application data, recordings and user configuration.

## Before distributing a compiled image

This package ships source only. Review the **whole linked image** against its actual dependency revisions and license exceptions. Plan for GPLv3 on the current board because of the pinned real-time kernel. Retain compatible notices, including for MIT components. A mixed source repository does not place the linked firmware under MIT.

Release only a generic build and provide its complete corresponding source alongside the binary. Include the exact upstream code and used submodules, modifications, build configuration, scripts controlling compilation and installation, notices and any required installation information. Verify a clean rebuild. A profile and patch archive alone are insufficient for this release process. See [GPLv3 sections 1, 5 and 6](https://spdx.org/licenses/GPL-3.0-only.html), [GPLv2 section 9](https://spdx.org/licenses/GPL-2.0-or-later.html) and [Apache’s compatibility guidance](https://www.apache.org/licenses/GPL-compatibility.html).
