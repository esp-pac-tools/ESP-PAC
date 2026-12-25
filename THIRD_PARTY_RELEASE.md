# Third-party components and binary redistribution

ESP PACMAN and ESP PACBURN original code is GPL-3.0-or-later.
Copyright © 2026 Nobuhiko Segi (瀬木 信彦). Third-party software remains
under its own licenses and copyright notices.

## Evaluated Windows build

CPython 3.15.2 x64; PyInstaller 6.22.3; PACBURN esptool 5.7.0.
The version bindings and build instructions in this source tree are the
same as the evaluated 1.0.0-rc1, except that application version metadata
has been changed to 1.0.0. The owner reported both 1.0.0 EXEs built from a newly created virtual
environment and flash-writing success for all three targets. Confirm the
actual final binary inventory against the collected source and notices
before distributing the executables.

THIRD_PARTY_NOTICES/common contains notices for the Python runtime,
PyInstaller and associated libraries. THIRD_PARTY_NOTICES/pacburn
contains additional esptool and dependency notices, including the two
flasher stub implementations, cryptography, PyPI and native Rust
dependencies. These folders include additional upstream build/test
component notices retained during review; this is not a claim that
every notice corresponds to a linked binary.

Important evaluated versions:
- esptool 5.7.0 (GPL-2.0-or-later), legacy stub v1.11.1, newer stub v2.0.0.
- esp-stub-lib commit 91e85dc3b84abdaf398773170c237e7056ce0906.
- Python 3.15.2; Tcl/Tk 9.0.4; runtime OpenSSL 3.5.9.
- cryptography 51.0.1, its reported OpenSSL 4.1.1 and Cargo.lock dependencies.
- CPython external sources: bzip2-1.0.8, libffi-3.4.4, tcl-9.0.4.0,
  tk-9.0.4.1, xz-5.8.1.1, zlib-ng-2.2.4, zstd-1.5.7, mpdecimal-4.0.0.
- Other exact Python-package versions in requirements-evaluated.txt and
  the notice directory names.

The primary notices were collected from the actual Windows environment
and matching source archives. Full license and notice text, including the
Windows Python LICENSE, is preserved. The review recorded the exact
versions and source archive hashes. The mpdecimal notice is added when
the owner assembles the corresponding-source bundle. Check the
distribution's actual content, including native library notices, before
release; an archive inventory or a successful build is not by itself
proof of license compliance.

## Binary releases

When redistributing the combined executable, maintain the applicable
license terms, third-party notices and corresponding source, including
build/control scripts and matching esptool/stub sources. Make the
corresponding source accessible alongside the binaries without extra
charge, using the GPLv3 distribution conditions. The owner-side bundle
assembler collects the reviewed matching upstream archives and verifies
their recorded hashes. Confirm completeness against the actual 1.0.0
build (including the native dependencies).

The Microsoft Distributable Code included by the Python Windows build
has separate conditions stated in Python's Windows LICENSE and the
applicable Microsoft terms. Do not apply Microsoft-only restrictions
to ESP PAC's GPL-covered code or treat the runtime DLLs as project code.
Confirm the right and conditions to redistribute the specific Microsoft
components before distributing the executables. If not confirmed, the
source code can be prepared separately from the Windows executable release.

Official references:
- https://opensource.org/license/gpl-3-0
- https://www.apache.org/licenses/GPL-compatibility.html
- https://pypi.org/project/esptool/5.7.0/
- https://pyinstaller.org/en/stable/license.html
- https://learn.microsoft.com/en-us/cpp/windows/redistributing-visual-cpp-files
- https://github.com/python/cpython/blob/main/PC/crtlicense.txt
