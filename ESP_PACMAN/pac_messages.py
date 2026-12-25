"""Fixed English technical messages; never read from external language files.
Log and error wording is independent of the selected UI language.
エラー番号は公開後に変更・再利用しないこと。"""

LOG_MESSAGES = {
    # パッケージ作成準備完了
    'ready': 'Ready to create a package.',
    # プロジェクト選択: {path}
    'project_selected': 'Project selected: {path}',
    # プロジェクト名: {name}
    'project_name': 'Project: {name}',
    # 対象チップ: {chip} / ESP-IDF: {idf}
    'target': 'Target: {chip} / ESP-IDF: {idf}',
    # BINファイル確認済み: [{offset}] {name}
    'bin_ok': 'BIN file checked: [{offset}] {name}',
    # [エラー] {error}
    'error_log': '[Error] {error}',
    # パッケージ作成を開始します。
    'start': 'Starting package creation.',
    # ノーマルパッケージ（.pac）を作成中...
    'creating_zip': 'Creating normal package (.pac)...',
    # パッケージ作成完了: /   {path}
    'done_log': 'Package created:\n  {path}',
    # BINファイル                            サイズ       開始 - 終了
    'table_header': 'BIN file                              Size        Start - End',
    # MicroPython環境作成用のパッケージを作成中...
    'mp_start': 'Creating MicroPython environment package...',
}

# Stable error code (unique within application), English text.
ERROR_MESSAGES = {
    # 有効なESP-IDFプロジェクトフォルダを選択してください。
    'invalid_folder': ('PM-001', 'Select a valid ESP-IDF project folder.'),
    # ビルド情報が見つかりません。ESP-IDFでビルドしてから、再度お試しください。 / 確認対象: build/project_description.json、build/flasher_args.json
    'missing_build': ('PM-002', 'Missing build/project_description.json or build/flasher_args.json. Build the project with ESP-IDF first.'),
    # プロジェクト名（project_name）または対象チップ（target）を取得できませんでした。 / 確認対象: project_description.json
    'missing_project': ('PM-003', 'Cannot read project_name or target from project_description.json.'),
    # flasher_args.json に書き込みファイルの情報（flash_files）がありません。
    'missing_flash_files': ('PM-004', 'No flash_files found in flasher_args.json.'),
    # 必要なBINファイルが見つかりません: {path}
    'missing_bin': ('PM-005', 'Required BIN file not found: {path}'),
    # メインファームウェア ({name}) が flash_files に見つかりません。
    'missing_main_bin': ('PM-006', 'Main firmware ({name}) not found in flash_files.'),
    # BINのパスが不正です: {path}
    'invalid_bin_path': ('PM-007', 'Invalid BIN path: {path}'),
    # 書き込みアドレスが不正です: {offset}
    'invalid_offset': ('PM-008', 'Invalid flash offset: {offset}'),
    # BINファイルのサイズまたは書き込みアドレスが不正です: {name}
    'invalid_range': ('PM-009', 'Invalid BIN size or address: {name}'),
    # 書き込み領域が重複しています: {a} / {b}
    'overlap': ('PM-010', 'Overlapping flash ranges: {a} / {b}'),
    # MicroPythonファームウェアのBINファイルを選択してください。
    'mp_missing_bin': ('PM-011', 'Select a MicroPython firmware BIN file.'),
    # 書き込み開始アドレスを0x1000単位で指定してください。
    'mp_invalid_offset': ('PM-012', 'Invalid flash offset (must be aligned to 0x1000).'),
    # 現在はESP32_GENERIC-で始まるファームウェアBINのみ対応しています。
    'mp_unsupported_bin': ('PM-013', 'Only ESP32_GENERIC- firmware BIN files are supported at this stage.'),
    # ESP32ファームウェアの形式を確認できません。
    'mp_invalid_image': ('PM-014', 'Not a valid ESP32 firmware image.'),
    # パッケージ出力先を指定してください。
    'mp_missing_output': ('PM-015', 'Select an output folder.'),
    # 有効なパッケージ出力先フォルダーを指定してください。
    'invalid_output_folder': ('PM-016', 'Select a valid package output folder.'),
    # パッケージ内容を確認してください。確認後、再度パッケージを作成してください。
    'build_review_required': ('PM-017', 'Package contents are unconfirmed or have changed. Review the package contents, then create the package again.'),
    # Arduinoスケッチ（.ino）の保存先フォルダーを選択してください。
    'arduino_missing_folder': ('PM-029', 'Select the folder containing the Arduino INO file.'),
    # スケッチが見つかりません: {name}
    'arduino_missing_sketch': ('PM-030', 'Sketch not found: {name}'),
    # Arduinoのビルド結果が見つかりません。Arduino IDEで検証（コンパイル）してください。 / {path}
    'arduino_missing_build': ('PM-031', 'Arduino build results not found. Compile the sketch in Arduino IDE.\n{path}'),
    # スケッチ名とビルド済みBINが一致しません。 / {path}
    'arduino_build_mismatch': ('PM-032', 'Sketch name and built BIN do not match.\n{path}'),
    # 書き込みに必要な4個のBINファイルが揃っていません。
    'arduino_missing_bins': ('PM-033', 'The four required BIN files are not all present.'),
    # ブートローダーのヘッダーが不正です。
    'arduino_invalid_header': ('PM-034', 'Invalid bootloader header.'),
    # ブートローダーのフラッシュ設定に対応していません。
    'arduino_unsupported_header': ('PM-035', 'Unsupported flash header.'),
    # BINファイルのサイズまたは書き込み領域が不正です: {name}
    'arduino_invalid_range': ('PM-036', 'Invalid BIN size or flash range: {name}'),
    # 予期しないアプリケーションエラー。
    'unexpected_error': ('PM-900', 'Unexpected application error.'),
    # パッケージ内容を確認できません。
    'inspection_failed': ('PM-901', 'Package contents could not be inspected.'),
    # パッケージ作成に失敗しました。
    'creation_failed': ('PM-902', 'Package creation failed.'),
    # 説明書設定を保存できませんでした。
    'readme_save_failed': ('PM-903', 'README settings could not be saved.'),
}


class ErrorReport(str):
    """English message and optional original diagnostic; str(report) excludes details."""
    def __new__(cls, message, details=""):
        report = super().__new__(cls, message)
        report.details = details
        return report


def log_text(key, **values):
    return LOG_MESSAGES[key].format(**values)


def error_message(key, **values):
    code, template = ERROR_MESSAGES[key]
    return ErrorReport(f"[{code}] {template.format(**values)}")


class _CodedError:
    def __init__(self, key, **values):
        self.key = key
        self.values = values
        super().__init__(error_message(key, **values))


class LocalizedError(_CodedError, ValueError):
    """Legacy class name; errors are always English and numbered."""


class LocalizedRuntimeError(_CodedError, RuntimeError):
    pass


class CodedPermissionError(_CodedError, PermissionError):
    pass


class CodedFileNotFoundError(_CodedError, FileNotFoundError):
    pass


def error_text(_tr, exc, fallback="unexpected_error"):
    """Preserve numeric diagnostics in English; keep original text separate.

    _tr is retained for previous callers, but intentionally never used.
    Do not include local-language OS messages in the main log.
    """
    if isinstance(exc, _CodedError):
        return error_message(exc.key, **exc.values)
    summary = type(exc).__name__
    for attr in ("errno", "winerror"):
        number = getattr(exc, attr, None)
        if isinstance(number, int):
            summary += f"; {attr}={number}"
    message = error_message(fallback)
    return ErrorReport(f"{message} ({summary})", str(exc))
