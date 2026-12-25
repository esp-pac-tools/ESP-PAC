# ESP PACMAN & ESP PACBURN

**Version 1.0.0** | [English](README.md)

ESP PAC は、ESPマイコンのファームウェアをパッケージ化し、書き込むための2つのGUIツールです。

- **ESP PACMAN**：ファームウェアのバイナリファイルと書き込みアドレスを、1つのノーマルパッケージ（`.pac`）にまとめます。
- **ESP PACBURN**：パッケージの内容を確認し、esptoolを使用してESPマイコンに書き込みます。

アプリのライセンス登録やインストーラーは不要です。

## 対応する開発環境

- **ESP-IDF**：buildフォルダーを含むプロジェクトフォルダーを選択します。
- **Arduino IDE 2**：スケッチフォルダーを選択します。このバージョンは標準の4つの書き込み領域を使用するESP32 Dev Moduleに対応しています。
- **MicroPython**：ESP32_GENERIC用の環境構築用ファームウェアイメージを選択します。このバージョンでは利用者が作成したPythonスクリプトの書き込みには対応していません。

このリリースではソースコードを公開します。Windows用のポータブルEXEはソースコードから作成できます。作成済みEXEの配布は、適用される再配布条件の確認が完了するまで保留します。

多言語表示には、各EXEと同じ場所に付属の `languages` フォルダーを置いてください。フォルダーがない場合は組み込みの英語で表示されます。ログと番号付きのエラーメッセージは英語です。

Linux・macOSでのPython実行はまだ十分な検証ができていません。Arduinoのビルドキャッシュの自動検索は現在Windows向けです。

## 使い方

### ESP PACMANでパッケージを作成する

1. 開発環境の種類を選び、プロジェクトまたはファームウェアイメージを指定します。
2. パッケージ内容を確認します。
3. ノーマルパッケージ（`.pac`）を作成します。

### ESP PACBURNでファームウェアを書き込む

1. `.pac` パッケージを選択します。
2. 対象のESPマイコンをPCに接続し、通信ポートを選択します。
3. 書き込みアドレスと範囲を確認します。
4. 書き込みを開始します。

フラッシュ全消去は既存データも消去するため、必要な場合のみ選択してください。書き込み完了後の再起動はオプションです。

`.pac` は暗号化されていない通常のZIP形式です。ファームウェアの機密性や発行元の電子署名による認証を保証する形式ではありません。信頼できる配布元のファームウェアを使用してください。

## 開発環境の作り方と関連資料

- [BUILD.md](BUILD.md)：ビルドコマンドと確認手順。
- [BUILD_JA.md](BUILD_JA.md)：WindowsとVS Codeを使用した詳しい開発環境構築手順。Pythonの仮想環境の新規作成からEXEの作成まで説明します。
- [PACKAGE_FORMAT.md](PACKAGE_FORMAT.md)：パッケージ仕様。
- [TEST_RESULTS.txt](TEST_RESULTS.txt)：テスト結果と検証範囲。
- [THIRD_PARTY_RELEASE.md](THIRD_PARTY_RELEASE.md)：第三者ライブラリのライセンスとEXE再配布の確認事項。

ソースコードの配布物には、アプリケーションのソースコードとリソースが含まれます。Windows用EXEや第三者の依存ライブラリの配布物は含まれません。

## ライセンス

Copyright © 2026 Nobuhiko Segi (瀬木 信彦).

ESP PACMANとESP PACBURNのプロジェクト独自部分は **GPL-3.0-or-later** で公開します。[LICENSE](LICENSE) および [COPYRIGHT.md](COPYRIGHT.md) を参照してください。

第三者コンポーネントには、それぞれのライセンスが適用されます。[THIRD_PARTY_NOTICES](THIRD_PARTY_NOTICES/) および [THIRD_PARTY_RELEASE.md](THIRD_PARTY_RELEASE.md) を参照してください。

これらのツールでパッケージ化や書き込みを行っただけで、そのファームウェアにGPLが適用されるわけではありません。
