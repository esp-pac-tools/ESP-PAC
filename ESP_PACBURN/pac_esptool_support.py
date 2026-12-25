"""Explicit esptool compatibility policy.
未評価の新バージョンで無条件に書き込み処理を実行しない。
"""
from inspect import signature

SUPPORTED_ESPTOOL_VERSIONS = ("5.6.0", "5.7.0")
SUPPORTED_VERSIONS_TEXT = " or ".join(SUPPORTED_ESPTOOL_VERSIONS)


def check_build_api(esptool_module, cmds):
    """Check version and call signatures, without connecting to hardware."""
    version = getattr(esptool_module, "__version__", "Unknown")
    if version not in SUPPORTED_ESPTOOL_VERSIONS:
        raise RuntimeError(
            f"[PB-005] This version requires esptool {SUPPORTED_VERSIONS_TEXT} (installed: {version})."
        )
    # PACBURNの実際の呼び出し形式を検査する。実機の動作保証とは異なる。
    esp = object()
    images = [(0x1000, b"")]
    options = dict(flash_mode="dio", flash_freq="40m", flash_size="4MB")
    calls = (
        ("connect_esp", (), dict(port="COM1", chip="esp32", before="default-reset")),
        ("run_stub", (esp,), {}),
        ("attach_flash", (esp,), {}),
        ("write_flash", (esp, images), options),
        ("verify_flash", (esp, images), options),
    )
    for name, args, kwargs in calls:
        try:
            signature(getattr(cmds, name)).bind(*args, **kwargs)
        except (AttributeError, TypeError, ValueError) as exc:
            raise RuntimeError(f"Incompatible esptool {version} API: {name}: {exc}") from exc
    return version
