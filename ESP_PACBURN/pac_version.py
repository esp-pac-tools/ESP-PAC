"""Single source for the release number in the GUI, log and Windows EXE.
タイトル・ログ・EXEのバージョンをここで一元管理します。
"""
from pathlib import Path

PRODUCT_NAME = "ESP PACBURN"
APP_VERSION = "1.0.0"
APP_TITLE = f"{PRODUCT_NAME} {APP_VERSION}"
# Windows 固定バージョン情報（正式版は第4要素が0）。
WINDOWS_VERSION = (1, 0, 0, 0)
EXE_NAME = "esp_pacburn.exe"


def window_title(translated_title):
    """Keep the release number visible even after changing UI language."""
    if translated_title.startswith(PRODUCT_NAME):
        return APP_TITLE + translated_title[len(PRODUCT_NAME):]
    return f"{APP_TITLE} - {translated_title}"


def write_version_resource(path):
    """Generate the PyInstaller Windows version resource at build time."""
    fields = {
        "FileDescription": APP_TITLE,
        "FileVersion": APP_VERSION,
        "InternalName": EXE_NAME[:-4],
        "OriginalFilename": EXE_NAME,
        "ProductName": PRODUCT_NAME,
        "ProductVersion": APP_VERSION,
    }
    strings = ",\n                ".join(
        f"StringStruct({key!r}, {value!r})" for key, value in fields.items()
    )
    resource = f"""VSVersionInfo(
    ffi=FixedFileInfo(filevers={WINDOWS_VERSION!r},
        prodvers={WINDOWS_VERSION!r}, mask=0x3f, flags=0x0,
        OS=0x40004, fileType=0x1, subtype=0x0, date=(0, 0)),
    kids=[
        StringFileInfo([StringTable('040904B0', [
                {strings}
        ])]),
        VarFileInfo([VarStruct('Translation', [1033, 1200])])
    ]
)
"""
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(resource, encoding="utf-8")
    return str(path)
