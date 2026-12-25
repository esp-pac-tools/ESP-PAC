"""MicroPython firmware environment setup and package creation window."""
import json
import tempfile
import webbrowser
from datetime import datetime
from pathlib import Path
import tkinter as tk
from tkinter import ttk, filedialog

from pac_common import PackageWindow
from pac_messages import LocalizedError, log_text
from pac_package import FORMAT_VERSION, get_next_package_filename, create_plain_zip
from pac_paths import documents_folder


class MicroPythonSettingsWindow(PackageWindow):
    readme_filename = "micropython_readme.json"
    readme_default_key = "readme_intro_micropython"
    readme_warning_key = "readme_micropython_warning"

    def __init__(self, parent, tr, log):
        super().__init__(parent, tr, log)
        self.offset = tk.StringVar(master=parent, value="0x1000")
        self.build_ui()

    def default_output(self):
        return str(documents_folder() / "pacman" / "MicroPython")

    def build_ui(self):
        body = self.create_window("ESP PACMAN - MicroPython", "780x720", (660, 610))
        self.intro = ttk.Label(body, wraplength=720)
        self.intro.pack(anchor="w", pady=(0, 6))
        self.link = ttk.Button(body, command=lambda: webbrowser.open("https://micropython.org/download/ESP32_GENERIC/"))
        self.link.pack(anchor="w", pady=(0, 12))
        self.bin_frame = ttk.LabelFrame(body, padding=8)
        self.bin_frame.pack(fill="x", pady=(0, 8))
        bin_row = ttk.Frame(self.bin_frame)
        bin_row.pack(fill="x")
        ttk.Entry(bin_row, textvariable=self.source, state="readonly").pack(
            side="left", fill="x", expand=True, padx=(0, 8))
        self.bin_button = ttk.Button(bin_row, command=self.select_bin)
        self.bin_button.pack(side="right")
        offset_row = ttk.Frame(self.bin_frame)
        offset_row.pack(fill="x", pady=(8, 0))
        self.offset_label = ttk.Label(offset_row)
        self.offset_label.pack(side="left", padx=(0, 8))
        ttk.Entry(offset_row, textvariable=self.offset, width=18).pack(side="left")
        self.build_package_sections(body)
        self.offset.trace_add("write", self.refresh_source)

    def update_language(self):
        super().update_language()
        self.intro.configure(text=self.tr("mp_intro"))
        self.link.configure(text=self.tr("mp_link"))
        self.bin_frame.configure(text=self.tr("mp_bin_label"))
        self.bin_button.configure(text=self.tr("select_bin"))
        self.offset_label.configure(text=self.tr("mp_offset_label"))

    def select_bin(self):
        path = filedialog.askopenfilename(parent=self.window, filetypes=[(self.tr("firmware_bin_filter"), "*.bin")])
        self.select_source(path)

    def inspect_source(self, path):
        source = Path(path)
        if not source.is_file() or source.suffix.lower() != ".bin":
            raise LocalizedError("mp_missing_bin")
        try:
            address = int(self.offset.get().strip(), 0)
        except ValueError as exc:
            raise LocalizedError("mp_invalid_offset") from exc
        size = source.stat().st_size
        if address < 0 or address % 0x1000 or size <= 0 or address + size > 0x100000000:
            raise LocalizedError("mp_invalid_offset")
        # Only the ESP32_GENERIC combined image is supported in this phase.
        if not source.name.startswith("ESP32_GENERIC-"):
            raise LocalizedError("mp_unsupported_bin")
        with source.open("rb") as fp:
            if fp.read(1) != bytes([0xe9]):
                raise LocalizedError("mp_invalid_image")
        return {"source": source.resolve(), "address": address, "size": size}

    def build_details(self, info):
        source, address, size = info["source"], info["address"], info["size"]
        return source.stem, "ESP32", [(source.name, size, address, address + size - 1)], None

    def build_files(self, info):
        return [info["source"]]

    def create_package(self, info, output):
        source, address = info["source"], info["address"]
        output.mkdir(parents=True, exist_ok=True)
        name = source.stem
        ext = ".pac"
        filename = get_next_package_filename(str(output), name, ext)
        destination = output / filename
        manifest = {
            "format_version": FORMAT_VERSION,
            "project_name": name,
            "target_chip": "esp32",
            "idf_version": "MicroPython",
            "build_date": datetime.fromtimestamp(source.stat().st_mtime).astimezone().isoformat(timespec="seconds"),
            "package_date": datetime.now().astimezone().isoformat(timespec="seconds"),
            "package_purpose": "MicroPython環境作成",
        }
        manifest_bytes = json.dumps(manifest, ensure_ascii=False, indent=2).encode("utf-8")
        args = {"flash_files": {f"0x{address:x}": source.name},
                "flash_settings": {"flash_mode": "dio", "flash_freq": "40m", "flash_size": "detect"}}
        readme = self.readme_bytes()
        self.log(log_text("mp_start"))
        with tempfile.TemporaryDirectory(prefix="pacman_mp_") as tmp:
            argpath = Path(tmp) / "flasher_args.json"
            argpath.write_text(json.dumps(args, ensure_ascii=False, indent=2), encoding="utf-8")
            create_plain_zip(str(destination), manifest_bytes, str(argpath),
                                   [(source.name, str(source))], readme)
        self.package_completed(destination)

