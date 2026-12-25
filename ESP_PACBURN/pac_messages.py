"""Fixed English technical messages; never read from external language files.
Log and error wording is independent of the selected UI language.
エラー番号は公開後に変更・再利用しないこと。"""

from pac_esptool_support import SUPPORTED_VERSIONS_TEXT

LOG_MESSAGES = {
    # 使用しているesptoolのバージョン
    'esptool_version_log': 'esptool version: {version}',
    # パッケージ選択: {name}
    'overview_ok': 'Package selected: {name}',
    # パッケージの読み込みに失敗しました: {error}
    'overview_error': 'Package read failed: {error}',
    # 書き込み前のパッケージ検査完了: {mode}
    'auth_ok': 'Pre-write package verification completed: {mode}',
    # パッケージの検査に失敗しました: {error}
    'auth_error': 'Package verification failed: {error}',
    # 完了: 
    'done_prefix': 'Complete: ',
    # エラー: 
    'error_prefix': 'Error: ',
    # 選択中のCOMポート {port} が見つかりません。
    'port_missing': 'Selected COM port {port} was not detected.',
    # 検出されたCOMポート: {ports}
    'ports': 'Detected COM ports: {ports}',
    # なし
    'none': 'None',
    # ノーマル
    'mode_plain': 'Normal',
    # パッケージ対象チップ: {chip}
    'log_target_chip': 'Package target chip: {chip}',
    # 1回の接続で、チップの確認・書き込み・検証を行います。
    'log_single_connection': 'Connecting, checking the chip, writing and verifying in one esptool session.',
    # パッケージから読み込んだデータを直接書き込みます（一時BINファイルは作成しません）。
    'log_ram_write': 'Firmware data is used directly from memory (no temporary BIN files).',
    # マイコンへの接続を開始します（対象チップを確認します）。
    'log_connect': 'Connecting to the target device (with chip verification).',
    # フラッシュ全消去開始（完了するまで電源を切らないでください）
    'log_erase_start': 'Erasing entire flash. Do not disconnect power until completed.',
    # フラッシュ全消去完了
    'log_erase_done': 'Entire flash erased.',
    # 全消去せずに書き込みます。
    'log_no_erase': 'Writing without full flash erase.',
    # ファームウェア種別: {family} / 適用するフラッシュ設定: {settings}
    'log_flash_settings': 'Firmware type: {family} / Applied flash settings: {settings}',
    # 注意: esptoolが書き込み時にBINデータのヘッダーを変更する場合があります（元のパッケージは変更しません）。
    'log_header_warning': 'Note: esptool may modify the BIN header when writing. The package file is unchanged.',
    # 書き込み開始: {count}ファイル、{size:,} バイト
    'log_write_start': 'Writing started: {count} files, {size:,} bytes.',
    # 書き込んだデータの追加照合を開始します。
    'log_verify_start': 'Starting additional verification of written data.',
    # 書き込んだデータの照合完了（一致）
    'log_verify_done': 'Written data verification completed (match).',
    # 書き込みの検証が完了しました。再起動を実行します。
    'log_restart_request': 'Write verification completed. Requesting a restart.',
    # 再起動信号を送信しました（ファームウェアが正常に起動したかは未確認）。
    'log_restart_sent': 'Reset signal sent (successful firmware boot has not been verified).',
    # 再起動は行っていません。必要に応じて手動でリセットしてください。
    'log_no_restart': 'No restart requested. Reset manually if needed.',
    # 書き込み完了（esptoolの検証を含む）
    'log_write_done': 'Write completed (including esptool verification).',
    # 不明
    'unknown': 'Unknown',
}

# Stable error code (unique within application), English text.
ERROR_MESSAGES = {
    # パッケージとCOMポートを選択してください
    'missing': ('PB-001', 'Select a package and COM port.'),
    # COMポートが選択されていません。USB接続を確認し、COMポートを選択してください。
    'port_unselected': ('PB-002', 'No COM port is selected. Check the USB connection and select a COM port.'),
    # 選択されたCOMポート {port} が見つかりません。USB接続を確認し、COMポートを選択し直してください。
    'port_unavailable': ('PB-003', 'COM port {port} was not detected. Check the USB connection and select the port again.'),
    # COMポート一覧を取得できません。USB接続を確認して、再度お試しください。
    'port_scan_error': ('PB-004', 'Could not enumerate COM ports. Check the USB connection and try again.'),
    # esptool 5.6.0 または 5.7.0 が必要です（現在: {version}）
    'esptool_version': ('PB-005', f"This version requires esptool {SUPPORTED_VERSIONS_TEXT} (installed: {{version}})."),
    # 不正なZIP内パス: {name!r}
    'error_zip_name': ('PB-006', 'Invalid ZIP entry path: {name!r}'),
    # 安全でないファイルパスがZIP内に含まれています: {name}
    'error_zip_unsafe': ('PB-007', 'Unsafe ZIP entry path: {name}'),
    # 書き込み開始アドレスが不正です: {value!r}
    'error_offset': ('PB-008', 'Invalid write offset: {value!r}'),
    # ZIP内に同名ファイルが重複しています
    'error_zip_duplicate': ('PB-009', 'Duplicate file names in the ZIP.'),
    # ZIP展開サイズが制限を超えています
    'error_zip_size': ('PB-010', 'ZIP uncompressed size exceeds the limit.'),
    # 非暗号ZIPが必要な箇所に暗号化ZIPがあります
    'error_plain_encrypted': ('PB-011', 'An encrypted ZIP was found where a plain ZIP was expected.'),
    # 書き込み設定ファイル（flasher_args.json）がありません。
    'error_missing_args': ('PB-012', 'flasher_args.json is missing.'),
    # 書き込みファイルの情報（flash_files）がありません。
    'error_missing_flash_files': ('PB-013', 'flash_files is missing or empty.'),
    # manifest.json に対象チップの情報（target_chip）がありません。安全のため書き込みを中止します。
    'error_missing_chip': ('PB-014', 'target_chip is missing from manifest.json. Writing is blocked for safety.'),
    # 未対応の対象チップ: {chip}
    'error_chip': ('PB-015', 'Unsupported target chip: {chip}'),
    # BINファイルがありません: {name}
    'error_missing_bin': ('PB-016', 'BIN file is missing: {name}'),
    # BINファイルが空です: {name}
    'error_empty_bin': ('PB-017', 'BIN file is empty: {name}'),
    # 書き込み領域が重複しています: {name}
    'error_overlap': ('PB-018', 'Write regions overlap: {name}'),
    # 書き込みデータが指定されたフラッシュ容量を超えています。
    'error_flash_size': ('PB-019', 'Write data exceeds the specified flash capacity.'),
    # manifest.json の形式が不正です
    'error_manifest_type': ('PB-021', 'Invalid manifest.json format.'),
    # .pac を選択してください
    'error_extension': ('PB-023', 'Select a .pac file.'),
    # ZIPの構成またはサイズが不正です
    'error_zip_structure': ('PB-024', 'Invalid ZIP structure or size.'),
    # 拡張子と暗号化形式が一致しません
    'error_extension_mismatch': ('PB-025', 'File extension and encryption format do not match.'),
    # パッケージ情報ファイル（manifest.json）がありません。
    'error_missing_manifest': ('PB-026', 'manifest.json is missing.'),
    # フラッシュモードが不正です
    'error_flash_mode': ('PB-030', 'Invalid flash mode.'),
    # フラッシュ周波数が不正です
    'error_flash_freq': ('PB-031', 'Invalid flash frequency.'),
    # esptool終了コード: {code}
    'error_esptool_exit': ('PB-032', 'esptool exit code: {code}'),
    # 接続したチップを識別できません。安全のため書き込みを中止します。
    'error_identify_chip': ('PB-033', 'Could not reliably identify the connected chip. Writing is blocked for safety.'),
    # 予期しないアプリケーションエラー。
    'unexpected_error': ('PB-900', 'Unexpected application error.'),
    # パッケージを読み込めませんでした。
    'package_read_failed': ('PB-901', 'Package could not be read.'),
    # パッケージの検証に失敗しました。
    'package_check_failed': ('PB-902', 'Package verification failed.'),
    # 書き込みまたは検証に失敗しました。
    'flash_failed': ('PB-903', 'Flash writing or verification failed.'),
    # 設定を保存できませんでした。
    'settings_save_warning': ('PB-904', 'Settings could not be saved.'),
    # 再起動信号を送信できませんでした。手動でリセットしてください。
    'log_restart_failed': ('PB-905', 'Reset signal could not be sent. Reset manually.'),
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
