"""ESP PACBURN: normal PACMAN ZIP RAM flashing (esptool 5.6.0 / 5.7.0).

Firmware is loaded into RAM without extracting ZIP files.
"""
# Check duplicate starts before importing the heavier dependencies or opening Tk.
import atexit
from pac_startup import acquire_single_instance, close_splash, run_main_window, set_main_geometry

if __name__ == "__main__":
    atexit.register(close_splash)
    try:
        if not acquire_single_instance():
            close_splash()
            raise SystemExit(0)
    except Exception:
        close_splash()
        raise

import json
import os
import queue
import re
import subprocess
import sys
import threading
import zipfile
from datetime import datetime
from pathlib import PurePosixPath, Path
import tkinter as tk
from tkinter import ttk, filedialog, messagebox
from tkinter.scrolledtext import ScrolledText

from serial.tools import list_ports
from esptool.cmds import connect_esp, run_stub, attach_flash, write_flash, verify_flash
import esptool
from pac_i18n import LanguageManager
from pac_version import APP_TITLE, window_title
from pac_esptool_support import SUPPORTED_ESPTOOL_VERSIONS

from pac_language_data import ENGLISH


from pac_messages import (LocalizedError, LocalizedRuntimeError, error_text,
                          error_message, log_text)


SUPPORTED_CHIPS = {"esp32", "esp32s2", "esp32s3", "esp32c3", "esp32c2", "esp32c6", "esp32h2", "esp32p4", "esp32c5", "esp32c61"}
MAX_UNCOMPRESSED = 64 * 1024 * 1024
SETTINGS_DIR = Path(os.environ.get("LOCALAPPDATA") or (Path.home() / ".pacman_writer")) / "pacman_writer"
SETTINGS_FILE = SETTINGS_DIR / "writer_settings.json"


def read_settings():
    try:
        settings = json.loads(SETTINGS_FILE.read_text(encoding="utf-8"))
        return settings if isinstance(settings, dict) else {}
    except (OSError, ValueError):
        return {}


def save_settings(port, baud):
    SETTINGS_DIR.mkdir(parents=True, exist_ok=True)
    temporary = SETTINGS_FILE.with_suffix(".tmp")
    temporary.write_text(json.dumps({"port": port, "baud": int(baud)}, indent=2), encoding="utf-8")
    os.replace(temporary, SETTINGS_FILE)



def safe_zip_name(name):
    if not isinstance(name, str) or not name or "\\" in name or "\x00" in name:
        raise LocalizedError("error_zip_name", name=name)
    p = PurePosixPath(name)
    if p.is_absolute() or any(part in ("..", ".") for part in name.split("/")) or ":" in name:
        raise LocalizedError("error_zip_unsafe", name=name)
    return name


def parse_offset(value):
    if isinstance(value, bool) or not isinstance(value, (int, str)):
        raise LocalizedError("error_offset", value=value)
    offset = int(value, 0) if isinstance(value, str) else value
    if offset < 0 or offset >= 0x10000000 or offset % 0x1000:
        raise LocalizedError("error_offset", value=value)
    return offset


def normalize_chip(s):
    return re.sub(r"[^a-z0-9]", "", str(s).lower())


def load_plain_package(path, manifest_override=None):
    with zipfile.ZipFile(path, "r") as zf:
        entries = zf.infolist()
        names = [safe_zip_name(info.filename) for info in entries if not info.is_dir()]
        if len(names) != len(set(names)):
            raise LocalizedError("error_zip_duplicate")
        if sum(i.file_size for i in entries) > MAX_UNCOMPRESSED:
            raise LocalizedError("error_zip_size")
        if "fw.dat" in names or "rsc.bin" in names:
            raise LocalizedError("error_plain_encrypted")
        if "flasher_args.json" not in names:
            raise LocalizedError("error_missing_args")
        args = json.loads(zf.read("flasher_args.json"))
        flash_files = args.get("flash_files")
        if not isinstance(flash_files, dict) or not flash_files:
            raise LocalizedError("error_missing_flash_files")
        manifest = manifest_override if manifest_override is not None else (json.loads(zf.read("manifest.json")) if "manifest.json" in names else {})
        chip = normalize_chip(manifest.get("target_chip", ""))
        if not chip:
            raise LocalizedError("error_missing_chip")
        if chip not in SUPPORTED_CHIPS:
            raise LocalizedError("error_chip", chip=chip)
        images = []
        for offset_text, name in flash_files.items():
            safe_zip_name(name)
            if not name.lower().endswith(".bin") or name not in names:
                raise LocalizedError("error_missing_bin", name=name)
            offset = parse_offset(offset_text)
            data = zf.read(name)
            if not data:
                raise LocalizedError("error_empty_bin", name=name)
            images.append((offset, name, data))
        images.sort()
        for (offset, name, data), (next_offset, _, _) in zip(images, images[1:]):
            if offset + len(data) > next_offset:
                raise LocalizedError("error_overlap", name=name)
        flash_size = args.get("flash_size") or args.get("flash_settings", {}).get("flash_size")
        if isinstance(flash_size, str):
            sizes = {"detect": None, "2mb": 2 << 20, "4mb": 4 << 20, "8mb": 8 << 20, "16mb": 16 << 20}
            limit = sizes.get(flash_size.lower())
            if limit is not None and any(o + len(d) > limit for o, _, d in images):
                raise LocalizedError("error_flash_size")
        return manifest, args, images



def load_package(path):
    """Validate the supported suffix again before writing."""
    if Path(path).suffix.lower() != ".pac":
        raise LocalizedError("error_extension")
    return load_plain_package(path), "plain"


def read_overview(path):
    """Read package metadata without loading firmware."""
    suffix = Path(path).suffix.lower()
    if suffix != ".pac":
        raise LocalizedError("error_extension")
    with zipfile.ZipFile(path) as zf:
        infos = [i for i in zf.infolist() if not i.is_dir()]
        names = [safe_zip_name(i.filename) for i in infos]
        if len(names) != len(set(names)) or sum(i.file_size for i in infos) > MAX_UNCOMPRESSED:
            raise LocalizedError("error_zip_structure")
        encrypted = "fw.dat" in names or "rsc.bin" in names
        if encrypted:
            raise LocalizedError("error_extension_mismatch")
        if "manifest.json" not in names:
            raise LocalizedError("error_missing_manifest")
        manifest = json.loads(zf.read("manifest.json"))
        if not isinstance(manifest, dict):
            raise LocalizedError("error_manifest_type")
        readme = zf.read("readme.txt").decode("utf-8-sig", errors="replace") if "readme.txt" in names else None
        return manifest, readme


def erase_ranges(images, sector=0x1000):
    """Conservative sector-aligned ranges, before any chip-specific esptool adjustments."""
    return [(offset // sector * sector, (offset + len(data) + sector - 1) // sector * sector)
            for offset, _, data in images]


def keys_fallback(key, **kwargs):
    return ENGLISH.get("burn_" + key, key).format(**kwargs)


def package_family(manifest):
    """Identify PACMAN's framework marker; unknown packages retain ESP-IDF behavior."""
    marker = str(manifest.get("idf_version", "")).lower()
    if "micropython" in marker:
        return "micropython"
    if "arduino" in marker:
        return "arduino"
    return "idf"


def flash_options(package, override=False, mode="dio", freq="40m"):
    manifest, args, _ = package
    settings = args.get("flash_settings") or {}
    if not isinstance(settings, dict):
        settings = {}
    opts = {}
    for key in ("flash_mode", "flash_freq", "flash_size"):
        value = args.get(key) or settings.get(key)
        if isinstance(value, str) and value:
            opts[key] = value
    if package_family(manifest) in ("micropython", "arduino"):
        opts.update(flash_mode="dio", flash_freq="40m")
    if override:
        if mode not in ("dio", "qio", "dout", "qout"):
            raise LocalizedError("error_flash_mode")
        if freq not in ("40m", "80m", "26m", "20m"):
            raise LocalizedError("error_flash_freq")
        opts.update(flash_mode=mode, flash_freq=freq)
    return opts


def format_details(package, port, erase, tr=None, override=False, mode="dio", freq="40m", restart=False):
    tr = tr or (lambda key, **kw: keys_fallback(key, **kw))
    manifest, args, images = package
    rows = [tr("details_target", chip=manifest['target_chip'], port=port),
            tr("details_erase", state=tr("details_on") if erase else tr("details_off")),
            tr("details_flash", settings=flash_options(package, override, mode, freq)),
            tr("restart", ) + ": " + ("ON" if restart else "OFF"), "", tr("details_images")]
    for offset, name, data in images:
        rows.append(f"{name}\n  0x{offset:06X} ～ 0x{offset+len(data)-1:06X}   {len(data):,} bytes")
    rows.append("\n" + tr("details_ranges"))
    for lo, hi in erase_ranges(images):
        rows.append(f"  0x{lo:06X} ～ 0x{hi-1:06X}")
    rows.append("\n" + tr("details_note"))
    return "\n".join(rows)


def format_manifest_date(value, unknown="Unknown"):
    """Display ISO 8601 dates in a readable form, preserving the source timezone."""
    if not isinstance(value, str) or not value.strip():
        return unknown
    try:
        dt = datetime.fromisoformat(value.strip().replace("Z", "+00:00"))
        result = dt.strftime("%Y/%m/%d %H:%M:%S")
        if dt.utcoffset() is not None:
            result += " " + dt.strftime("%z")
        return result
    except ValueError:
        return value


def esptool_command(*args):
    return [sys.executable, "-m", "esptool", *map(str, args)]


def run_command(cmd, emit):
    proc = subprocess.Popen(cmd, stdout=subprocess.PIPE, stderr=subprocess.STDOUT,
                            text=True, encoding="utf-8", errors="replace", bufsize=1,
                            creationflags=subprocess.CREATE_NO_WINDOW if os.name == "nt" else 0)
    output = []
    try:
        for line in proc.stdout:
            line = line.rstrip()
            output.append(line)
            emit(line)
        code = proc.wait()
    finally:
        if proc.stdout:
            proc.stdout.close()
    if code:
        raise LocalizedRuntimeError("error_esptool_exit", code=code)
    return "\n".join(output)


def identify_chip(port, baud, emit):
    # esptool v5's flash-id output contains a 'Chip type:' line.
    output = run_command(esptool_command("--chip", "auto", "--port", port,
                                         "--baud", baud, "flash-id"), emit)
    match = re.search(r"(?im)^\s*Chip type:\s*(ESP32(?:[- ]?(?:S2|S3|C2|C3|C5|C6|C61|H2|P4))?)\b", output)
    if not match:
        raise LocalizedRuntimeError("error_identify_chip")
    return normalize_chip(match.group(1))



def install_ram_progress(esp, images, progress_emit):
    """Observe successful esptool transfer blocks, without changing flash data.

    esptool v5.6.0 uses flash_defl_begin/flash_defl_block for compressed
    transfers and flash_begin/flash_block for uncompressed transfers.
    Progress is based on transmitted bytes per image (an estimate of flash
    completion), weighted by original image size.
    """
    total = sum(len(data) for _, _, data in images)
    sizes = {offset: len(data) for offset, _, data in images}
    state = {"offset": None, "expected": 0, "sent": 0, "completed": 0,
             "image_size": 0, "last": 5.0}

    def update():
        if total <= 0:
            return
        current = 0
        if state["expected"] > 0:
            current = state["image_size"] * min(1.0, state["sent"] / state["expected"])
        percent = min(94.9, 5.0 + 90.0 * (state["completed"] + current) / total)
        if percent >= state["last"] + 0.1:
            state["last"] = percent
            progress_emit(percent)

    def begin_transfer(offset, expected):
        if offset not in sizes:
            return
        if state["offset"] != offset:
            if state["offset"] is not None:
                state["completed"] += state["image_size"]
            state["offset"] = offset
            state["image_size"] = sizes[offset]
        state["expected"] = max(1, int(expected))
        state["sent"] = 0
        update()

    for method_name, compressed in (("flash_defl_begin", True), ("flash_begin", False)):
        original = getattr(esp, method_name, None)
        if not callable(original):
            continue

        def make_begin(original_method, is_compressed):
            def wrapped(*a, **kw):
                result = original_method(*a, **kw)
                # compressed: (uncompressed_size, compressed_size, offset)
                # plain: (uncompressed_size, offset)
                try:
                    offset = int(a[2] if is_compressed else a[1])
                    expected = int(a[1] if is_compressed else a[0])
                    begin_transfer(offset, expected)
                except (IndexError, TypeError, ValueError):
                    pass
                return result
            return wrapped

        setattr(esp, method_name, make_begin(original, compressed))

    for method_name in ("flash_defl_block", "flash_block"):
        original = getattr(esp, method_name, None)
        if not callable(original):
            continue

        def make_block(original_method):
            def wrapped(*a, **kw):
                result = original_method(*a, **kw)
                data = a[0] if a else kw.get("data", b"")
                state["sent"] += len(data)
                update()
                return result
            return wrapped

        setattr(esp, method_name, make_block(original))


def app_icon_path():
    """Resolve the icon both from source and a PyInstaller bundle."""
    base = Path(getattr(sys, "_MEIPASS", Path(__file__).resolve().parent))
    return base / "esp_pacburn.ico"


def set_app_icon(root):
    path = app_icon_path()
    if path.is_file():
        try:
            root.iconbitmap(str(path))
        except tk.TclError:
            pass



def centered_popup(parent, title, message, question=False, tr=keys_fallback, diagnostics=False):
    """Application-owned modal dialog centered over the main window."""
    dlg = tk.Toplevel(parent)
    dlg.withdraw()
    dlg.title(title)
    dlg.transient(parent)
    set_app_icon(dlg)
    dlg.resizable(False, False)
    body = ttk.Frame(dlg, padding=20)
    body.pack(fill="both", expand=True)
    if diagnostics:
        view = ScrolledText(body, width=66, height=12, wrap="word")
        view.pack(pady=(0, 18))
        view.insert("1.0", str(message))
        view.configure(state="disabled")
    else:
        ttk.Label(body, text=str(message), wraplength=470, justify="left").pack(anchor="w", pady=(0, 18))
    details = getattr(message, "details", "")
    if details and not question:
        label = tr("technical_details")
        def show_details():
            centered_popup(dlg, label, details, tr=tr, diagnostics=True)
            dlg.grab_set()
        ttk.Button(body, text=label, command=show_details).pack(anchor="w")
    answer = tk.BooleanVar(master=dlg, value=False)
    row = ttk.Frame(body)
    row.pack(anchor="e")
    def finish(value):
        answer.set(value)
        dlg.destroy()
    if question:
        ttk.Button(row, text=tr("no"), command=lambda: finish(False)).pack(side="right", padx=4)
        ttk.Button(row, text=tr("yes"), command=lambda: finish(True)).pack(side="right", padx=4)
    else:
        ttk.Button(row, text="OK", command=lambda: finish(True)).pack(side="right")
    dlg.protocol("WM_DELETE_WINDOW", lambda: finish(False))
    dlg.update_idletasks()
    x = parent.winfo_rootx() + (parent.winfo_width() - dlg.winfo_reqwidth()) // 2
    y = parent.winfo_rooty() + (parent.winfo_height() - dlg.winfo_reqheight()) // 2
    dlg.geometry(f"+{max(0,x)}+{max(0,y)}")
    dlg.deiconify()
    dlg.grab_set()
    parent.wait_window(dlg)
    return answer.get()

class WriterApp:
    def __init__(self, root):
        self.root = root
        self.i18n = LanguageManager()
        root.title(window_title(self.t("window")))
        set_app_icon(root)
        set_main_geometry(root)
        settings = read_settings()
        self.zip_path = tk.StringVar(master=root)
        self.port = tk.StringVar(master=root, value=str(settings.get("port", "")))
        stored_baud = str(settings.get("baud", "460800"))
        self.baud = tk.StringVar(master=root, value=stored_baud if stored_baud in ("115200", "230400", "460800", "921600") else "460800")
        self.erase = tk.BooleanVar(master=root, value=False)
        self.restart = tk.BooleanVar(master=root, value=False)
        self.flash_override = tk.BooleanVar(master=root, value=False)
        self.flash_mode = tk.StringVar(master=root, value="dio")
        self.flash_freq = tk.StringVar(master=root, value="40m")
        self.messages = queue.Queue()
        self.busy = False
        self.package = None
        self.progress_value = tk.DoubleVar(master=root, value=0)
        self.progress_label = tk.StringVar(master=root, value="0.0%")
        self.last_overview = None
        self.build_ui()
        self.log(APP_TITLE)
        self.log(log_text("esptool_version_log", version=getattr(esptool, "__version__", log_text("unknown"))))
        self.refresh_ports_for_ui()
        root.after(80, self.poll_messages)

    def t(self, key, **kwargs):
        return self.i18n.tr("burn_" + key, **kwargs)

    def change_language(self, _event=None):
        if self.busy:
            return
        code = self.language_codes.get(self.language_choice.get())
        if not code or code == self.i18n.language:
            return
        self.i18n.set_language(code)
        old_log = self.log_widget.get("1.0", "end")
        self.main_frame.destroy()
        self.root.title(window_title(self.t("window")))
        self.build_ui()
        self.log_widget.configure(state="normal")
        self.log_widget.insert("1.0", old_log.rstrip("\n"))
        self.log_widget.configure(state="disabled")
        if self.last_overview:
            self.show_overview(*self.last_overview)
            self.status.config(text=self.t("ready"))

    def show_overview(self, manifest, readme):
        overview = (f"{self.t('format')}: {self.t('normal')}\n"
                    f"{self.t('project')}: {manifest.get('project_name') or self.t('unknown')}\n"
                    f"{self.t('chip')}: {manifest.get('target_chip') or self.t('unknown')}\n"
                    f"{self.t('build_date')}: {format_manifest_date(manifest.get('build_date'), self.t('unknown'))}\n"
                    f"{self.t('package_date')}: {format_manifest_date(manifest.get('package_date'), self.t('unknown'))}")
        self.overview_label.config(text=overview)
        self.readme_widget.configure(state="normal")
        self.readme_widget.delete("1.0", "end")
        self.readme_widget.insert("1.0", self.t("readme_missing") if readme is None else readme)
        self.readme_widget.configure(state="disabled")

    def build_ui(self):
        frame = ttk.Frame(self.root, padding=12)
        self.main_frame = frame
        frame.pack(fill="both", expand=True)
        language_row = ttk.Frame(frame)
        language_row.pack(fill="x")
        ttk.Label(language_row, text=self.t("language")).pack(side="right", padx=(4, 0))
        self.language_codes = {self.i18n.name(c): c for c in self.i18n.available()}
        self.language_choice = tk.StringVar(master=self.root, value=self.i18n.name(self.i18n.language))
        language_box = ttk.Combobox(language_row, textvariable=self.language_choice,
                                    values=list(self.language_codes), state="readonly", width=15)
        language_box.pack(side="right")
        language_box.bind("<<ComboboxSelected>>", self.change_language)
        f = ttk.LabelFrame(frame, text=self.t("package_section"), padding=8)
        f.pack(fill="x", pady=4)
        ttk.Entry(f, textvariable=self.zip_path, state="readonly").pack(side="left", fill="x", expand=True)
        ttk.Button(f, text=self.t("choose"), command=self.choose_zip).pack(side="left", padx=6)
        overview = ttk.LabelFrame(frame, text=self.t("overview"), padding=8)
        overview.pack(fill="x", pady=4)
        self.overview_label = ttk.Label(overview, text=self.t("not_selected"), justify="left")
        self.overview_label.pack(anchor="w")
        ttk.Label(overview, text="README").pack(anchor="w", pady=(5, 0))
        self.readme_widget = ScrolledText(overview, height=5, wrap="word", font=("Meiryo", 9))
        self.readme_widget.pack(fill="x")
        self.readme_widget.configure(state="disabled")
        f = ttk.LabelFrame(frame, text=self.t("connection"), padding=8)
        f.pack(fill="x", pady=4)
        ttk.Label(f, text=self.t("port")).pack(side="left")
        self.port_box = ttk.Combobox(f, textvariable=self.port, state="readonly", width=14)
        self.port_box.pack(side="left", padx=5)
        ttk.Button(f, text=self.t("refresh"), command=self.refresh_ports_for_ui).pack(side="left")
        ttk.Label(f, text=self.t("baud")).pack(side="left", padx=(18, 3))
        ttk.Combobox(f, textvariable=self.baud, values=["115200", "230400", "460800", "921600"],
                     width=10, state="readonly").pack(side="left")
        f = ttk.Frame(frame)
        f.pack(fill="x", pady=8)
        self.erase_checkbox = ttk.Checkbutton(f, text=self.t("erase"), variable=self.erase)
        self.erase_checkbox.pack(side="left")
        options = ttk.Frame(frame)
        options.pack(fill="x", pady=(0, 6))
        self.restart_checkbox = ttk.Checkbutton(options, text=self.t("restart"), variable=self.restart)
        self.restart_checkbox.pack(anchor="w")
        self.override_checkbox = ttk.Checkbutton(options, text=self.t("flash_override"), variable=self.flash_override,
                                                 command=self.update_flash_controls)
        self.override_checkbox.pack(anchor="w")
        self.flash_row = ttk.Frame(options)
        self.flash_row.pack(anchor="w", padx=22, pady=2)
        ttk.Label(self.flash_row, text=self.t("flash_mode")).pack(side="left")
        self.mode_box = ttk.Combobox(self.flash_row, textvariable=self.flash_mode,
                                    values=("dio", "qio", "dout", "qout"), width=8, state="readonly")
        self.mode_box.pack(side="left", padx=(5, 20))
        ttk.Label(self.flash_row, text=self.t("flash_freq")).pack(side="left")
        self.freq_box = ttk.Combobox(self.flash_row, textvariable=self.flash_freq,
                                    values=("40m", "80m", "26m", "20m"), width=8, state="readonly")
        self.freq_box.pack(side="left", padx=5)
        self.update_flash_controls()
        self.start_button = ttk.Button(f, text=self.t("confirm"), command=self.start)
        self.start_button.pack(side="right")
        ttk.Button(f, text=self.t("copy"), command=self.copy_log).pack(side="right", padx=8)
        progress_frame = ttk.Frame(frame)
        progress_frame.pack(fill="x", pady=5)
        ttk.Label(progress_frame, text=self.t("progress")).pack(side="left")
        ttk.Label(progress_frame, textvariable=self.progress_label).pack(side="right")
        self.progress = ttk.Progressbar(frame, mode="determinate", maximum=100, variable=self.progress_value)
        self.progress.pack(fill="x", pady=5)
        self.status = ttk.Label(frame, text=self.t("select_hint"))
        self.status.pack(anchor="w")
        self.log_widget = ScrolledText(frame, height=18, state="disabled", font=("Consolas", 9))
        self.log_widget.pack(fill="both", expand=True, pady=8)

    def update_flash_controls(self):
        state = "readonly" if self.flash_override.get() and not self.busy else "disabled"
        self.mode_box.configure(state=state)
        self.freq_box.configure(state=state)

    def log(self, message):
        self.log_widget.configure(state="normal")
        self.log_widget.insert("end", f"[{datetime.now():%H:%M:%S}] {message}\n")
        self.log_widget.see("end")
        self.log_widget.configure(state="disabled")

    def copy_log(self):
        self.root.clipboard_clear()
        self.root.clipboard_append(self.log_widget.get("1.0", "end").strip())

    def refresh_ports(self, auto_select=True):
        ports = [p.device for p in list_ports.comports()]
        self.port_box["values"] = ports
        if auto_select and not self.port.get() and len(ports) == 1:
            self.port.set(ports[0])
        elif self.port.get() and self.port.get() not in ports:
            self.log(log_text("port_missing", port=self.port.get()))
        self.log(log_text("ports", ports=", ".join(ports) or log_text("none")))
        return ports

    def refresh_ports_for_ui(self):
        try:
            self.refresh_ports()
        except Exception as exc:
            self.port_box["values"] = []
            message = error_text(self.t, exc, "port_scan_error")
            self.log(message)
            centered_popup(self.root, self.t("port_check_title"), message, tr=self.t)

    def check_write_port(self, port):
        """Refresh immediately before writing; never auto-select a replacement."""
        try:
            ports = self.refresh_ports(auto_select=False)
        except Exception as exc:
            self.port_box["values"] = []
            message = error_text(self.t, exc, "port_scan_error")
        else:
            if not port:
                message = error_message("port_unselected")
            elif port not in ports:
                message = error_message("port_unavailable", port=port)
            else:
                return True
        self.log(message)
        centered_popup(self.root, self.t("port_check_title"), message, tr=self.t)
        return False

    def choose_zip(self):
        path = filedialog.askopenfilename(parent=self.root, title=self.t("file_dialog"),
                filetypes=[(self.t("package_filter"), "*.pac")])
        if not path:
            return
        try:
            manifest, readme = read_overview(path)
            self.package = None  # Load firmware only for write confirmation.
            self.zip_path.set(path)
            self.last_overview = (manifest, readme)
            self.show_overview(manifest, readme)
            self.log(log_text("overview_ok", name=Path(path).name))
            self.status.config(text=self.t("ready"))
        except Exception as exc:
            self.package = None
            self.last_overview = None
            self.zip_path.set("")
            self.overview_label.config(text=self.t("not_selected"))
            message = error_text(self.t, exc, "package_read_failed")
            self.log(log_text("overview_error", error=message))
            centered_popup(self.root, self.t("read_error"), message, tr=self.t)

    def confirm_details(self, package):
        dlg = tk.Toplevel(self.root)
        dlg.title(self.t("confirm_title"))
        set_app_icon(dlg)
        dlg.transient(self.root)
        dlg.geometry("700x540")
        dlg.update_idletasks()
        x = self.root.winfo_rootx() + (self.root.winfo_width() - dlg.winfo_width()) // 2
        y = self.root.winfo_rooty() + (self.root.winfo_height() - dlg.winfo_height()) // 2
        dlg.geometry(f"+{max(0,x)}+{max(0,y)}")
        frame = ttk.Frame(dlg, padding=12)
        frame.pack(fill="both", expand=True)
        ttk.Label(frame, text=self.t("confirm_note"), wraplength=650).pack(anchor="w")
        view = ScrolledText(frame, font=("Consolas", 10), wrap="none")
        view.pack(fill="both", expand=True, pady=8)
        view.insert("1.0", format_details(package, self.port.get(), self.erase.get(), self.t, self.flash_override.get(), self.flash_mode.get(), self.flash_freq.get(), self.restart.get()))
        view.configure(state="disabled")
        accepted = tk.BooleanVar(master=dlg, value=False)
        buttons = ttk.Frame(frame)
        buttons.pack(fill="x")
        def approve():
            accepted.set(True)
            dlg.destroy()
        ttk.Button(buttons, text=self.t("back"), command=dlg.destroy).pack(side="left")
        ttk.Button(buttons, text=self.t("execute"), command=approve).pack(side="right")
        dlg.protocol("WM_DELETE_WINDOW", dlg.destroy)
        dlg.grab_set()
        self.root.wait_window(dlg)
        return accepted.get()

    def start(self):
        if self.busy:
            return
        if not self.zip_path.get():
            centered_popup(self.root, self.t("check_title"), error_message("missing"))
            return
        port = self.port.get()
        if not self.check_write_port(port):
            return
        try:
            package, mode = load_package(self.zip_path.get())
            self.log(log_text("auth_ok", mode=log_text("mode_plain")))
        except Exception as exc:
            message = error_text(self.t, exc, "package_check_failed")
            self.log(log_text("auth_error", error=message))
            centered_popup(self.root, self.t("blocked"), message, tr=self.t)
            return
        if not self.confirm_details(package):
            return
        if self.erase.get() and not centered_popup(self.root, self.t("erase_title"), self.t("erase_warning"), question=True, tr=self.t):
            return
        # A board may have been disconnected while the confirmation was open.
        if not self.check_write_port(port):
            return
        self.package = package
        try:
            save_settings(port, self.baud.get())
        except (OSError, ValueError) as exc:
            self.log(error_text(self.t, exc, "settings_save_warning"))
        self.busy = True
        self.start_button.configure(state="disabled")
        # Language changes are ignored while a write is in progress.
        self.erase_checkbox.configure(state="disabled")
        self.restart_checkbox.configure(state="disabled")
        self.override_checkbox.configure(state="disabled")
        self.update_flash_controls()
        self.progress_value.set(0)
        self.progress_label.set("0.0%")
        self.status.config(text=self.t("writing"))
        threading.Thread(target=self.worker, args=(port, self.baud.get(), self.erase.get(), self.package, self.t("worker_done"),
                                                   self.flash_override.get(), self.flash_mode.get(), self.flash_freq.get(), self.restart.get()), daemon=True).start()

    def worker(self, port, baud, erase, package, done_message, override, mode, freq, restart):
        def emit(s):
            self.messages.put(("log", s))
        try:
            manifest, args, images = package
            expected = normalize_chip(manifest["target_chip"])
            if expected not in SUPPORTED_CHIPS:
                raise LocalizedRuntimeError("error_chip", chip=expected)
            emit(log_text("log_target_chip", chip=expected))
            emit(log_text("log_single_connection"))
            # esptool --chip <expected> は実機と指定チップの一致を接続時に検査します。
            # 別途 flash-id を起動すると、リセット線のないカスタムボードで再接続に失敗します。
            if getattr(esptool, "__version__", "") not in SUPPORTED_ESPTOOL_VERSIONS:
                raise LocalizedRuntimeError("esptool_version", version=getattr(esptool, "__version__", log_text("unknown")))
            emit(log_text("log_ram_write"))
            emit(log_text("log_connect"))
            self.messages.put(("progress", 1.0))
            # connect_espのchip指定により対象チップの一致を確認。
            # 自動リセット非対応の基板は、先に手動でダウンロードモードにしてください。
            with connect_esp(port=port, chip=expected, before="default-reset") as esp:
                esp = run_stub(esp)
                if int(baud) != 115200:
                    esp.change_baud(int(baud))
                attach_flash(esp)
                if erase:
                    emit(log_text("log_erase_start"))
                    # 接続済みのESP32に対して消去。失敗時は例外となり書き込みへ進まない。
                    esp.erase_flash()
                    emit(log_text("log_erase_done"))
                else:
                    emit(log_text("log_no_erase"))
                self.messages.put(("progress", 5.0))
                install_ram_progress(esp, images, lambda pct: self.messages.put(("progress", pct)))
                addr_data = [(offset, data) for offset, _, data in images]
                opts = flash_options(package, override, mode, freq)
                emit(log_text("log_flash_settings", family=package_family(manifest), settings=opts))
                if override:
                    emit(log_text("log_header_warning"))
                emit(log_text("log_write_start", count=len(images), size=sum(len(d) for _, d in addr_data)))
                # esptool公開APIは bytes / file-like オブジェクトを直接受け取れます。
                # 内部で書き込み後のMD5検証も行われます。
                write_flash(esp, addr_data, **opts)
                self.messages.put(("progress", 95.0))
                emit(log_text("log_verify_start"))
                # ヘッダパラメータ変更時も元データと整合するよう同じ設定で検証。
                verify_flash(esp, addr_data, **opts)
                self.messages.put(("progress", 99.9))
                emit(log_text("log_verify_done"))
                if restart:
                    emit(log_text("log_restart_request"))
                    try:
                        esp.hard_reset()
                        emit(log_text("log_restart_sent"))
                    except Exception as reset_exc:
                        emit(error_text(self.t, reset_exc, "log_restart_failed"))
                else:
                    emit(log_text("log_no_restart"))
            self.messages.put(("done", done_message))
        except Exception as exc:
            self.messages.put(("error", error_text(self.t, exc, "flash_failed")))

    def poll_messages(self):
        try:
            while True:
                kind, value = self.messages.get_nowait()
                if kind == "log":
                    self.log(value)
                elif kind == "progress":
                    self.progress_value.set(value)
                    self.progress_label.set(f"{value:.1f}%")
                else:
                    self.busy = False
                    if kind == "done":
                        self.progress_value.set(100)
                        self.progress_label.set("100.0%")
                    self.start_button.configure(state="normal")
                    self.erase_checkbox.configure(state="normal")
                    self.restart_checkbox.configure(state="normal")
                    self.override_checkbox.configure(state="normal")
                    self.update_flash_controls()
                    self.status.config(text=value)
                    self.log(log_text("done_prefix") + log_text("log_write_done")
                             if kind == "done" else log_text("error_prefix") + str(value))
                    if kind == "done":
                        centered_popup(self.root, self.t("done_title"), value)
                    else:
                        centered_popup(self.root, self.t("failed_title"), value, tr=self.t)
        except queue.Empty:
            pass
        self.root.after(80, self.poll_messages)


if __name__ == "__main__":
    run_main_window(tk.Tk(), WriterApp)
