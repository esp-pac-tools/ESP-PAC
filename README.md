# ESP PACMAN & ESP PACBURN

**Version 1.0.0** | [日本語](README_JA.md)

ESP PAC is a pair of GUI tools for packaging and flashing ESP firmware.

- **ESP PACMAN** bundles firmware binaries and their flash addresses into a single normal package (`.pac`).
- **ESP PACBURN** checks the package and writes the firmware to an ESP device using esptool.

No application license registration or installer is required.

## Supported development environments

- **ESP-IDF:** Select the project directory containing the build folder.
- **Arduino IDE 2:** Select the sketch directory. This version supports ESP32 Dev Module with the standard four flash regions.
- **MicroPython:** Select an ESP32_GENERIC firmware installation image. This version does not deploy user Python scripts.

This release provides source code. Windows portable executables can be built from the source; distribution of prebuilt executables is pending completion of the applicable redistribution checks.

Keep each application's supplied `languages` folder next to its executable. Without this folder, the interface uses built-in English. Logs and numbered errors are in English.

Linux and macOS Python execution have not yet been fully verified. Arduino build-cache detection currently targets Windows.

## How to use

### Create a package with ESP PACMAN

1. Select the development environment and the project or firmware image.
2. Review the package contents.
3. Create a normal package (`.pac`).

### Write a package with ESP PACBURN

1. Select the `.pac` package.
2. Connect the target ESP device and select its serial port.
3. Review the flash addresses and regions before writing.
4. Start writing.

Erase the entire flash only when necessary, since this also removes existing data. Restarting the device after writing is optional.

A `.pac` file is an ordinary, unencrypted ZIP archive. Its firmware is neither confidential nor authenticated by a publisher signature. Use firmware only from a source you trust.

## Build from source and documentation

- [BUILD.md](BUILD.md): build commands and checks (Japanese).
- [BUILD_JA.md](BUILD_JA.md): detailed Windows and VS Code setup guide in Japanese, including creation of a new Python virtual environment and executable builds.
- [PACKAGE_FORMAT.md](PACKAGE_FORMAT.md): package format.
- [TEST_RESULTS.txt](TEST_RESULTS.txt): test results and the scope of verification.
- [THIRD_PARTY_RELEASE.md](THIRD_PARTY_RELEASE.md): third-party licensing and executable redistribution checks.

The source distribution includes the application source code and resources, not Windows executables or third-party dependency distributions.

## License

Copyright © 2026 Nobuhiko Segi.

The original ESP PACMAN and ESP PACBURN project code is licensed under **GPL-3.0-or-later**. See [LICENSE](LICENSE) and [COPYRIGHT.md](COPYRIGHT.md).

Third-party components retain their own licenses. See [THIRD_PARTY_NOTICES](THIRD_PARTY_NOTICES/) and [THIRD_PARTY_RELEASE.md](THIRD_PARTY_RELEASE.md).

Firmware does not become subject to the GPL merely because it is packaged or written using these tools.
