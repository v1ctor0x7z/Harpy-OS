# Build configuration

The package list in this directory is the project-maintained source list. The configuration script copies it into `build/config/package-lists/`, where Debian live-build expects it.

Keep the source list minimal until each package has been checked for:
- availability in the selected Debian Stable release;
- license and redistribution terms;
- dependency and service behavior;
- expected disk and memory footprint;
- a repeatable validation test.

Do not add third-party APT repositories directly to the Debian build without a documented security and compatibility review.
