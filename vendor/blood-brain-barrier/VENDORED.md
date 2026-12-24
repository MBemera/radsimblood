# Vendored Blood Brain Barrier

Source: https://github.com/MBemera/blood-brain-barrier
Upstream commit: e2c6aa410c094a0a9c14c609beb97c827258382d

The benchmark datasets/results directory is omitted to keep this repository small. The application, libraries, build script, tests and documentation are included so RadSim Blood can build and operate `bbb` as a sibling binary.

Shared Blood libraries (`http`, `regex`, `schedule`, `tls`, `tls_io`) are intentionally not duplicated here. The root `build.sh` stages a temporary BBB workspace and copies those libraries from `blood/lib/` so RadSim Blood and BBB build against one shared copy.
