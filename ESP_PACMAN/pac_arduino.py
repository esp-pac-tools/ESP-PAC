"""Arduino IDE 2 sketch setup and package creation window."""
import json
import hashlib
import os
import tempfile
from datetime import datetime
from pathlib import Path
from tkinter import ttk, filedialog

from pac_common import PackageWindow
from pac_package import FORMAT_VERSION, get_next_package_filename, create_plain_zip
from pac_messages import LocalizedError


# Arduino IDE 2 build inspection helpers (no Tkinter operations).
MODES = {0: "qio", 1: "qout", 2: "dio", 3: "dout"}
FREQS = {0: "40m", 1: "26m", 2: "20m", 15: "80m"}
SIZES = {0: "1MB", 1: "2MB", 2: "4MB", 3: "8MB", 4: "16MB"}


def inspect(folder, cache_base=None):
    if not str(folder).strip():
        raise LocalizedError("arduino_missing_folder")
    sketch = Path(folder).resolve()
    if not sketch.is_dir():
        raise LocalizedError("arduino_missing_folder")
    ino = sketch / (sketch.name + ".ino")
    if not ino.is_file():
        raise LocalizedError("arduino_missing_sketch", name=ino.name)

    # Arduino IDE 2 Windows: MD5 of absolute sketch path, UTF-8 encoded.
    sketch_hash = hashlib.md5(str(sketch).encode("utf-8")).hexdigest().upper()
    cache_base = (Path(cache_base) if cache_base is not None else
                  Path(os.environ["LOCALAPPDATA"]) / "arduino" / "sketches")
    root = cache_base / sketch_hash
    if not root.is_dir():
        raise LocalizedError("arduino_missing_build", path=root)
    apps = list(root.glob("*.ino.bin"))
    if len(apps) != 1 or apps[0].name != ino.name + ".bin":
        raise LocalizedError("arduino_build_mismatch", path=root)

    app = apps[0]
    prefix = app.name[:-4]
    files = [root / (prefix + ".bootloader.bin"),
             root / (prefix + ".partitions.bin"),
             root / "boot_app0.bin", app]
    if any(not f.is_file() for f in files):
        raise LocalizedError("arduino_missing_bins")

    header = files[0].read_bytes()[:4]
    if len(header) != 4 or header[0] != 0xE9:
        raise LocalizedError("arduino_invalid_header")
    mode = MODES.get(header[2])
    freq = FREQS.get(header[3] & 15)
    size = SIZES.get(header[3] >> 4)
    if not all((mode, freq, size)):
        raise LocalizedError("arduino_unsupported_header")

    entries = list(zip((0x1000, 0x8000, 0xE000, 0x10000), files))
    for i, (addr, path) in enumerate(entries):
        length = path.stat().st_size
        if not length or (i < 3 and addr + length > entries[i + 1][0]):
            raise LocalizedError("arduino_invalid_range", name=path.name)
    return dict(name=sketch.name, root=sketch, build_root=root, entries=entries,
                mode=mode, freq=freq, size=size, sketch_hash=sketch_hash)


def flash_args(info):
    return {
        "flash_files": {hex(addr): path.name for addr, path in info["entries"]},
        "flash_settings": {"flash_mode": info["mode"], "flash_freq": info["freq"],
                           "flash_size": info["size"]},
    }


class ArduinoSettingsWindow(PackageWindow):
    readme_filename = "arduino_readme.json"
    readme_default_key = "readme_intro_arduino"

    def __init__(self, parent, tr, log):
        super().__init__(parent, tr, log)
        self.build_ui()

    def build_ui(self):
        body = self.create_window("ESP PACMAN - Arduino ESP32 Dev Module", "780x660", (620, 500))
        self.intro = ttk.Label(body, wraplength=680)
        self.intro.pack(anchor="w", pady=8)
        self.folder_frame = ttk.LabelFrame(body, padding=10)
        self.folder_frame.pack(fill="x", pady=8)
        ttk.Entry(self.folder_frame, textvariable=self.source, state="readonly").pack(
            side="left", fill="x", expand=True)
        self.folder_button = ttk.Button(self.folder_frame, command=self.select_folder)
        self.folder_button.pack(side="right", padx=6)
        self.build_package_sections(body)

    def open(self):
        super().open(focus=False)

    def update_language(self):
        super().update_language()
        self.intro.configure(text=self.tr("arduino_intro"))
        self.folder_frame.configure(text=self.tr("arduino_folder"))
        self.folder_button.configure(text=self.tr("select_folder"))

    def select_folder(self):
        folder = filedialog.askdirectory(parent=self.window, title=self.tr("arduino_folder_dialog"))
        self.select_source(folder)

    def inspect_source(self, source):
        return inspect(source)

    def build_files(self, info):
        return [path for _, path in info["entries"]]

    def create_package(self, info, output):
        readme_bytes = self.readme_bytes()
        output.mkdir(parents=True, exist_ok=True)
        ext = ".pac"
        filename = get_next_package_filename(str(output), info['name'], ext)
        dest = output/filename
        app = info['entries'][-1][1]
        manifest = dict(format_version=FORMAT_VERSION,project_name=info['name'],target_chip='esp32',idf_version='Arduino',
            build_date=datetime.fromtimestamp(app.stat().st_mtime).astimezone().isoformat(timespec='seconds'),
            package_date=datetime.now().astimezone().isoformat(timespec='seconds'))
        manifest_bytes = json.dumps(manifest,ensure_ascii=False,indent=2).encode('utf-8')
        with tempfile.TemporaryDirectory(prefix='pacman_arduino_') as tmp:
            argsfile = Path(tmp)/'flasher_args.json'
            argsfile.write_text(json.dumps(flash_args(info),indent=2),encoding='utf-8')
            bins = [(f.name,str(f)) for _,f in info['entries']]
            create_plain_zip(str(dest),manifest_bytes,str(argsfile),bins,readme_bytes)
        self.package_completed(dest)

    def build_details(self, info):
        rows = []
        for addr, path in info["entries"]:
            size = path.stat().st_size
            rows.append((path.name, size, addr, addr + size - 1))
        extra = str(info["root"]) + "\n" + str(info["build_root"])
        return info["name"], "ESP32", rows, extra
