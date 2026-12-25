# ESP PACMAN & ESP PACBURN

**Version 1.0.0**

ESP PACMAN bundles firmware binaries and their flash addressing information into a single normal package (.pac).
ESP PACBURN checks the package and writes it to an ESP device with esptool.
No application license registration or installer is required.

## Supported development environments
- ESP-IDF: select the project directory containing the build folder.
- Arduino IDE 2: ESP32 Dev Module with the standard four flash regions; select the sketch folder.
- MicroPython: ESP32_GENERIC firmware installation image; does not deploy user Python scripts.

Windows portable EXEs can be built from this source. Public executable distribution requires the matching source and applicable third-party notices. Keep the supplied languages folder next to each executable.
Without the folder, English UI is available. Logs and numbered errors are in English.
Linux/macOS Python execution is a future verification item; the Arduino cache detection currently targets Windows.

## 使い方
PACMANで対象を選び、パッケージ内容を確認して .pac を作成します。
PACBURNで .pac とCOMポートを選び、書き込み範囲を確認して実行します。
フラッシュ全消去は既存データも消去するため必要な場合のみ選択してください。
書き込み完了後の再起動はオプションです。

.pac is an ordinary unencrypted ZIP archive. Firmware content is not secret or authenticated by a publisher signature.
Use firmware only from a source you trust.

See [BUILD.md](BUILD.md) and [BUILD_JA.md](BUILD_JA.md) (detailed Japanese guide) for build instructions, [PACKAGE_FORMAT.md](PACKAGE_FORMAT.md) for the archive layout, [TEST_RESULTS.txt](TEST_RESULTS.txt) for the verification scope, and [THIRD_PARTY_RELEASE.md](THIRD_PARTY_RELEASE.md) for binary redistribution checks.
The source archive includes application source and resources, not Windows executables or third-party dependency distributions.

## 開発環境の作り方
Windows / VS Codeでの仮想環境の新規作成からEXEの作成まで、[日本語の手順書](BUILD_JA.md)にまとめています。
配布済みEXEではなく、ソースコードから自分でビルドしたい方が対象です。

## License / ライセンス

Copyright © 2026 Nobuhiko Segi (瀬木 信彦).
ESP PACMAN and ESP PACBURN project originals: **GPL-3.0-or-later**.
See LICENSE and COPYRIGHT.md. Third-party components retain their original
licenses. See THIRD_PARTY_RELEASE.md for binary redistribution checks.
The firmware you package does not become GPL simply by using these tools.
