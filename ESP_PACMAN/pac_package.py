"""Firmware archive construction shared by all PACMAN targets.

Package layout, filename numbering are unchanged from RC4.
This module deliberately has no GUI dependencies.
"""
import os
import re
import zipfile

FORMAT_VERSION = "1.0"


def get_next_package_filename(packages_dir: str, project_name: str, extension: str = ".pac") -> str:
    pattern = re.compile(rf"^{re.escape(project_name)}_(\d+){re.escape(extension)}$", re.IGNORECASE)
    max_num = 0

    if os.path.isdir(packages_dir):
        for fname in os.listdir(packages_dir):
            match = pattern.match(fname)
            if match:
                num = int(match.group(1))
                if num > max_num:
                    max_num = num

    next_num = max_num + 1
    seq_str = f"{next_num:02d}"
    return f"{project_name}_{seq_str}{extension}"


def create_plain_zip(
    output_path: str,
    manifest_bytes: bytes,
    flasher_args_path: str,
    bin_entries: list[tuple[str, str]],
    readme_bytes: bytes | None = None,
):
    with zipfile.ZipFile(output_path, mode="w", compression=zipfile.ZIP_DEFLATED) as out_zip:
        out_zip.writestr("manifest.json", manifest_bytes)
        if readme_bytes is not None:
            out_zip.writestr("readme.txt", readme_bytes)
        out_zip.write(flasher_args_path, arcname="flasher_args.json")
        for arcname, full_path in bin_entries:
            out_zip.write(full_path, arcname=arcname)

