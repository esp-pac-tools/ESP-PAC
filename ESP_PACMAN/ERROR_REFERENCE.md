# ESP PACMAN エラー番号一覧 / Error reference

エラー番号＋英語を表示します。日本語対訳を以下に示します。
番号は今後も変更・再利用しません。{...} は実際の値に置換されます。
Windows等の原文診断は必要時に別表示します。ファイル名等の実データは翻訳しません。

| Error code | English | 日本語 |
|---|---|---|
| PM-001 | Select a valid ESP-IDF project folder. | 有効なESP-IDFプロジェクトフォルダを選択してください。 |
| PM-002 | Missing build/project_description.json or build/flasher_args.json. Build the project with ESP-IDF first. | ビルド情報が見つかりません。ESP-IDFでビルドしてから、再度お試しください。 / 確認対象: build/project_description.json、build/flasher_args.json |
| PM-003 | Cannot read project_name or target from project_description.json. | プロジェクト名（project_name）または対象チップ（target）を取得できませんでした。 / 確認対象: project_description.json |
| PM-004 | No flash_files found in flasher_args.json. | flasher_args.json に書き込みファイルの情報（flash_files）がありません。 |
| PM-005 | Required BIN file not found: {path} | 必要なBINファイルが見つかりません: {path} |
| PM-006 | Main firmware ({name}) not found in flash_files. | メインファームウェア ({name}) が flash_files に見つかりません。 |
| PM-007 | Invalid BIN path: {path} | BINのパスが不正です: {path} |
| PM-008 | Invalid flash offset: {offset} | 書き込みアドレスが不正です: {offset} |
| PM-009 | Invalid BIN size or address: {name} | BINファイルのサイズまたは書き込みアドレスが不正です: {name} |
| PM-010 | Overlapping flash ranges: {a} / {b} | 書き込み領域が重複しています: {a} / {b} |
| PM-011 | Select a MicroPython firmware BIN file. | MicroPythonファームウェアのBINファイルを選択してください。 |
| PM-012 | Invalid flash offset (must be aligned to 0x1000). | 書き込み開始アドレスを0x1000単位で指定してください。 |
| PM-013 | Only ESP32_GENERIC- firmware BIN files are supported at this stage. | 現在はESP32_GENERIC-で始まるファームウェアBINのみ対応しています。 |
| PM-014 | Not a valid ESP32 firmware image. | ESP32ファームウェアの形式を確認できません。 |
| PM-015 | Select an output folder. | パッケージ出力先を指定してください。 |
| PM-016 | Select a valid package output folder. | 有効なパッケージ出力先フォルダーを指定してください。 |
| PM-017 | Package contents are unconfirmed or have changed. Review the package contents, then create the package again. | パッケージ内容を確認してください。確認後、再度パッケージを作成してください。 |
| PM-029 | Select the folder containing the Arduino INO file. | Arduinoスケッチ（.ino）の保存先フォルダーを選択してください。 |
| PM-030 | Sketch not found: {name} | スケッチが見つかりません: {name} |
| PM-031 | Arduino build results not found. Compile the sketch in Arduino IDE. / {path} | Arduinoのビルド結果が見つかりません。Arduino IDEで検証（コンパイル）してください。 / {path} |
| PM-032 | Sketch name and built BIN do not match. / {path} | スケッチ名とビルド済みBINが一致しません。 / {path} |
| PM-033 | The four required BIN files are not all present. | 書き込みに必要な4個のBINファイルが揃っていません。 |
| PM-034 | Invalid bootloader header. | ブートローダーのヘッダーが不正です。 |
| PM-035 | Unsupported flash header. | ブートローダーのフラッシュ設定に対応していません。 |
| PM-036 | Invalid BIN size or flash range: {name} | BINファイルのサイズまたは書き込み領域が不正です: {name} |
| PM-900 | Unexpected application error. | 予期しないアプリケーションエラー。 |
| PM-901 | Package contents could not be inspected. | パッケージ内容を確認できません。 |
| PM-902 | Package creation failed. | パッケージ作成に失敗しました。 |
| PM-903 | README settings could not be saved. | 説明書設定を保存できませんでした。 |
