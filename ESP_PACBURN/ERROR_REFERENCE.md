# ESP PACBURN エラー番号一覧 / Error reference

エラー番号＋英語を表示します。日本語対訳を以下に示します。
番号は今後も変更・再利用しません。{...} は実際の値に置換されます。
Windows等の原文診断は必要時に別表示します。ファイル名等の実データは翻訳しません。

| Error code | English | 日本語 |
|---|---|---|
| PB-001 | Select a package and COM port. | パッケージとCOMポートを選択してください |
| PB-002 | No COM port is selected. Check the USB connection and select a COM port. | COMポートが選択されていません。USB接続を確認し、COMポートを選択してください。 |
| PB-003 | COM port {port} was not detected. Check the USB connection and select the port again. | 選択されたCOMポート {port} が見つかりません。USB接続を確認し、COMポートを選択し直してください。 |
| PB-004 | Could not enumerate COM ports. Check the USB connection and try again. | COMポート一覧を取得できません。USB接続を確認して、再度お試しください。 |
| PB-005 | This version requires esptool 5.6.0 or 5.7.0 (installed: {version}). | esptool 5.6.0 または 5.7.0 が必要です（現在: {version}） |
| PB-006 | Invalid ZIP entry path: {name!r} | 不正なZIP内パス: {name!r} |
| PB-007 | Unsafe ZIP entry path: {name} | 安全でないファイルパスがZIP内に含まれています: {name} |
| PB-008 | Invalid write offset: {value!r} | 書き込み開始アドレスが不正です: {value!r} |
| PB-009 | Duplicate file names in the ZIP. | ZIP内に同名ファイルが重複しています |
| PB-010 | ZIP uncompressed size exceeds the limit. | ZIP展開サイズが制限を超えています |
| PB-011 | An encrypted ZIP was found where a plain ZIP was expected. | 非暗号ZIPが必要な箇所に暗号化ZIPがあります |
| PB-012 | flasher_args.json is missing. | 書き込み設定ファイル（flasher_args.json）がありません。 |
| PB-013 | flash_files is missing or empty. | 書き込みファイルの情報（flash_files）がありません。 |
| PB-014 | target_chip is missing from manifest.json. Writing is blocked for safety. | manifest.json に対象チップの情報（target_chip）がありません。安全のため書き込みを中止します。 |
| PB-015 | Unsupported target chip: {chip} | 未対応の対象チップ: {chip} |
| PB-016 | BIN file is missing: {name} | BINファイルがありません: {name} |
| PB-017 | BIN file is empty: {name} | BINファイルが空です: {name} |
| PB-018 | Write regions overlap: {name} | 書き込み領域が重複しています: {name} |
| PB-019 | Write data exceeds the specified flash capacity. | 書き込みデータが指定されたフラッシュ容量を超えています。 |
| PB-021 | Invalid manifest.json format. | manifest.json の形式が不正です |
| PB-023 | Select a .pac file. | .pac を選択してください |
| PB-024 | Invalid ZIP structure or size. | ZIPの構成またはサイズが不正です |
| PB-025 | File extension and encryption format do not match. | 拡張子と暗号化形式が一致しません |
| PB-026 | manifest.json is missing. | パッケージ情報ファイル（manifest.json）がありません。 |
| PB-030 | Invalid flash mode. | フラッシュモードが不正です |
| PB-031 | Invalid flash frequency. | フラッシュ周波数が不正です |
| PB-032 | esptool exit code: {code} | esptool終了コード: {code} |
| PB-033 | Could not reliably identify the connected chip. Writing is blocked for safety. | 接続したチップを識別できません。安全のため書き込みを中止します。 |
| PB-900 | Unexpected application error. | 予期しないアプリケーションエラー。 |
| PB-901 | Package could not be read. | パッケージを読み込めませんでした。 |
| PB-902 | Package verification failed. | パッケージの検証に失敗しました。 |
| PB-903 | Flash writing or verification failed. | 書き込みまたは検証に失敗しました。 |
| PB-904 | Settings could not be saved. | 設定を保存できませんでした。 |
| PB-905 | Reset signal could not be sent. Reset manually. | 再起動信号を送信できませんでした。手動でリセットしてください。 |
