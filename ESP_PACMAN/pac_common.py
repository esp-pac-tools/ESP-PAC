"""Shared GUI facilities for PACMAN's independent target settings windows."""
import json
import sys
from pathlib import Path
import tkinter as tk
from tkinter import ttk, filedialog
from tkinter.scrolledtext import ScrolledText

from pac_messages import LocalizedError, error_text, log_text

README_SETTINGS = Path.home() / ".esp_pacman" / "readme.json"


def app_icon_path():
    """Resolve the icon both from source and a PyInstaller bundle."""
    base = Path(getattr(sys, "_MEIPASS", Path(__file__).resolve().parent))
    return base / "esp_pacman.ico"


def set_app_icon(root):
    path = app_icon_path()
    if path.is_file():
        try:
            root.iconbitmap(str(path))
        except tk.TclError:
            pass


def center_on_parent(window, parent):
    """Place a Tk/Toplevel window at the center of its parent."""
    window.update_idletasks()
    parent.update_idletasks()
    w, h = window.winfo_reqwidth(), window.winfo_reqheight()
    px, py = parent.winfo_rootx(), parent.winfo_rooty()
    pw, ph = parent.winfo_width(), parent.winfo_height()
    x = max(0, px + (pw - w) // 2)
    y = max(0, py + (ph - h) // 2)
    window.geometry(f"{w}x{h}+{x}+{y}")


def app_popup(parent, title, message, kind="info", tr=None):
    """Parent-centered modal message with the same application icon."""
    win = tk.Toplevel(parent)
    win.withdraw()
    win.title(title)
    win.transient(parent)
    set_app_icon(win)
    win.resizable(False, False)
    body = ttk.Frame(win, padding=18)
    body.pack(fill="both", expand=True)
    if kind == "details":
        view = ScrolledText(body, width=66, height=12, wrap="word")
        view.pack(pady=(0, 14))
        view.insert("1.0", str(message))
        view.configure(state="disabled")
    else:
        ttk.Label(body, text=message, wraplength=370, justify="left").pack(pady=(0, 14))
    details = getattr(message, "details", "")
    if details:
        label = tr("technical_details") if tr else "Technical details"
        def show_details():
            app_popup(win, label, details, kind="details", tr=tr)
            win.grab_set()
        ttk.Button(body, text=label, command=show_details).pack(anchor="w")
    btn = ttk.Button(body, text="OK", command=win.destroy)
    btn.pack(anchor="e")
    win.bind("<Return>", lambda _event: win.destroy())
    win.bind("<Escape>", lambda _event: win.destroy())
    center_on_parent(win, parent)
    win.deiconify()
    win.grab_set()
    btn.focus_set()
    parent.wait_window(win)



class PackageWindow:
    """Common state and widgets; each subclass owns one Toplevel.

    The main window supplies callbacks for translation and logging. No settings window imports the main application.
    """

    # Subclasses set the README filename and translation key.
    readme_filename = "readme.json"
    readme_default_key = "readme_intro_idf"
    readme_warning_key = None
    idf_readme_style = False

    def __init__(self, parent, tr, log):
        self.parent = parent
        self.tr = tr
        self.log = log
        self.source = tk.StringVar(master=parent)
        self.output = tk.StringVar(master=parent, value=self.default_output())
        # RC3: always checked on launch; saved custom text is retained.
        self.readme_enabled = tk.BooleanVar(master=parent, value=True)
        self.saved_readme = None
        self.readme_source = "default"
        self._confirmed_signature = None
        self._valid_signature = None
        self._busy = False

    def create_window(self, title, geometry, minsize):
        self.window = tk.Toplevel(self.parent)
        self.window.withdraw()
        self.window.title(title)
        self.window.geometry(geometry)
        self.window.minsize(*minsize)
        self.window.transient(self.parent)
        self.window.protocol("WM_DELETE_WINDOW", self.window.withdraw)
        set_app_icon(self.window)
        body = ttk.Frame(self.window, padding=15)
        body.pack(fill=tk.BOTH, expand=True)
        return body

    def open(self, focus=True):
        self.refresh_source()
        self.window.deiconify()
        center_on_parent(self.window, self.parent)
        self.window.lift()
        if focus:
            self.window.focus_set()

    def default_output(self):
        source = self.source.get()
        return str(Path(source).resolve() / ".pacman" / "packages") if source else ""

    def reset_output(self):
        self.output.set(self.default_output())

    def choose_output(self):
        current = Path(self.output.get()).expanduser() if self.output.get().strip() else Path.home()
        path = filedialog.askdirectory(parent=self.window,
            initialdir=str(current if current.is_dir() else Path.home()))
        if path:
            self.output.set(path)

    def output_path(self):
        value = self.output.get().strip()
        if not value:
            raise LocalizedError("mp_missing_output")
        path = Path(value).expanduser().resolve()
        # A new directory is allowed, but a file cannot be a directory.
        for part in (path, *path.parents):
            if part.exists() and not part.is_dir():
                raise LocalizedError("invalid_output_folder")
        return path

    def build_package_sections(self, body):
        """Frames 2 and 3: shared by all package targets."""
        self.build_readme_section(body)
        self.build_output_section(body)
        self.source.trace_add("write", self.refresh_source)
        self.output.trace_add("write", self.update_action_buttons)
        self.update_action_buttons()

    def build_readme_section(self, body):
        # Preserve RC4's spacing and the IDF-only editor enable/disable behavior.
        idf = self.idf_readme_style
        self.readme_frame = ttk.LabelFrame(body, padding=8)
        self.readme_frame.pack(fill="x" if idf else "both", expand=not idf,
                               pady=(0, 10) if idf else (0, 8))
        self.readme_checkbox = ttk.Checkbutton(self.readme_frame, variable=self.readme_enabled,
                                               command=self.toggle_readme if idf else None)
        self.readme_checkbox.pack(anchor="w")
        self.readme_text = ScrolledText(self.readme_frame, height=7 if idf else 6, wrap="word", undo=True)
        self.readme_text.pack(fill="x" if idf else "both", expand=not idf,
                              pady=(5, 0) if idf else (5, 5))
        buttons = ttk.Frame(self.readme_frame)
        buttons.pack(fill="x", pady=(4, 2) if idf else 0)
        gap = 6 if idf else 5
        self.readme_default_btn = ttk.Button(buttons, command=self.show_default_readme)
        self.readme_default_btn.pack(side="left", padx=(0, gap))
        self.readme_saved_btn = ttk.Button(buttons, command=self.show_saved_readme)
        self.readme_saved_btn.pack(side="left", padx=(0, gap))
        self.readme_save_btn = ttk.Button(buttons, command=self.save_custom_readme)
        self.readme_save_btn.pack(side="left")
        if idf:
            self.readme_text.bind("<<Modified>>", self.on_readme_modified)
        self.load_readme_settings()
        self.show_default_readme()

    def build_output_section(self, body):
        self.output_frame = ttk.LabelFrame(body, padding=8)
        self.output_frame.pack(fill="x", pady=(0, 8))
        self.output_label = ttk.Label(self.output_frame)
        self.output_label.pack(anchor="w", pady=(0, 4))
        row = ttk.Frame(self.output_frame)
        row.pack(fill="x")
        ttk.Entry(row, textvariable=self.output).pack(side="left", fill="x", expand=True, padx=(0, 6))
        self.output_button = ttk.Button(row, command=self.choose_output)
        self.output_button.pack(side="left", padx=(0, 6))
        self.output_reset = ttk.Button(row, command=self.reset_output)
        self.output_reset.pack(side="right")
        self.review_btn = ttk.Button(self.output_frame, command=self.review_build, state="disabled")
        self.review_btn.pack(side="left", padx=(0, 8), pady=(8, 0))
        self.run_btn = ttk.Button(self.output_frame, command=self.start_packaging, state="disabled")
        self.run_btn.pack(side="left", pady=(8, 0))

    def inspect_source(self, source):
        """Target hook: inspect build files without altering any GUI state."""
        raise NotImplementedError

    def build_details(self, info):
        """Target hook: return name, chip, address rows, optional extra text."""
        raise NotImplementedError

    def build_files(self, info):
        """Target hook: paths of files used to create the package."""
        raise NotImplementedError

    def create_package(self, info, output):
        """Target hook: write a normal package."""
        raise NotImplementedError

    def inspect_build(self, source):
        info = self.inspect_source(source)
        details = self.build_details(info)
        name, chip, rows, extra = details
        files = []
        for file in self.build_files(info):
            path = Path(file).resolve()
            stat = path.stat()
            files.append((str(path), stat.st_size, stat.st_mtime_ns))
        # A change in addresses, sizes, source files or timestamps requires
        # renewed confirmation. This is a workflow check, not authentication.
        signature = (str(Path(source).resolve()), name, chip, tuple(rows), extra, tuple(files))
        return info, details, signature

    def refresh_source(self, *_):
        """Revalidate after source/address edits or when reopening a window."""
        self._valid_signature = None
        if self.source.get():
            try:
                _, _, self._valid_signature = self.inspect_build(self.source.get())
            except Exception:
                pass  # Incomplete or invalid input disables the actions.
        self.update_action_buttons()

    def update_action_buttons(self, *_):
        valid = self._valid_signature is not None and not self._busy
        if valid:
            try:
                self.output_path()
            except (OSError, ValueError, RuntimeError):
                valid = False
        self.review_btn.configure(state="normal" if valid else "disabled")
        confirmed = self._valid_signature == self._confirmed_signature
        self.run_btn.configure(state="normal" if valid and confirmed else "disabled")

    def show_error(self, title, exc):
        fallback = {"build_error": "inspection_failed", "package_error": "creation_failed"}.get(title, "unexpected_error")
        message = error_text(self.tr, exc, fallback)
        self.log(log_text("error_log", error=message))
        app_popup(self.window, self.tr(title), message, kind="error", tr=self.tr)

    def select_source(self, source):
        """Inspect and confirm before committing a newly selected source."""
        if not source:
            return
        try:
            _, details, signature = self.inspect_build(source)
        except Exception as exc:
            self.refresh_source()
            self.show_error("build_error", exc)
            return
        if not self.confirm_build(*details):
            self.refresh_source()
            return
        self._confirmed_signature = signature
        self.source.set(str(Path(source).resolve()))
        self.reset_output()
        self.refresh_source()
        self.log(log_text("project_selected", path=self.source.get()))
        name, chip, rows, _ = details
        self.log(log_text("project_name", name=name))
        self.log(log_text("table_header"))
        for filename, size, start, end in rows:
            self.log(f"{filename:<36} {size:>11,}  0x{start:08X} - 0x{end:08X}")

    def review_build(self):
        try:
            _, details, signature = self.inspect_build(self.source.get())
            self.output_path()
        except Exception as exc:
            self.refresh_source()
            self.show_error("build_error", exc)
            return
        if self.confirm_build(*details):
            self._confirmed_signature = signature
        self.refresh_source()

    def start_packaging(self):
        """Shared final validation and execution; no second confirmation dialog."""
        if self._busy:
            return
        self._busy = True
        self.update_action_buttons()
        try:
            self._valid_signature = None
            info, _, self._valid_signature = self.inspect_build(self.source.get())
            output = self.output_path()
            if self._valid_signature != self._confirmed_signature:
                raise LocalizedError("build_review_required")
            try:
                self.save_readme_settings()
            except OSError as exc:
                self.log(log_text("error_log", error=error_text(self.tr, exc, "readme_save_failed")))
            self.log(log_text("start"))
            self.create_package(info, output)
        except Exception as exc:
            self.show_error("package_error", exc)
        finally:
            self._busy = False
            self.refresh_source()

    def package_completed(self, path):
        """Uniform completion message for all package targets."""
        self.log(log_text("done_log", path=path))
        app_popup(self.window, self.tr("done_title"),
                  self.tr("done_message", filename=Path(path).name), kind="info")

    def readme_path(self):
        return README_SETTINGS.parent / self.readme_filename

    def load_readme_settings(self):
        try:
            data = json.loads(self.readme_path().read_text(encoding="utf-8"))
            if isinstance(data.get("saved_text"), str):
                self.saved_readme = data["saved_text"]
            elif self.idf_readme_style and isinstance(data.get("text"), str):
                self.saved_readme = data["text"]
        except (OSError, ValueError, TypeError, AttributeError):
            pass

    def save_readme_settings(self):
        path = self.readme_path()
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(json.dumps({"enabled": self.readme_enabled.get(),
                                    "saved_text": self.saved_readme},
                                   ensure_ascii=False, indent=2), encoding="utf-8")

    def default_readme(self):
        # README: framework-specific first line and shared flashing instructions.
        parts = [self.tr(self.readme_default_key), self.tr("readme_common")]
        if self.readme_warning_key:
            parts.append(self.tr(self.readme_warning_key))
        return "\n\n".join(parts)

    def set_readme(self, value):
        if self.idf_readme_style:
            self.readme_text.configure(state="normal")
        self.readme_text.delete("1.0", "end")
        self.readme_text.insert("1.0", value)
        if self.idf_readme_style:
            self.readme_text.edit_modified(False)
            self.toggle_readme()

    def show_default_readme(self):
        self.readme_source = "default"
        self.set_readme(self.default_readme())

    def show_saved_readme(self):
        if self.saved_readme is not None:
            self.readme_source = "saved"
            self.set_readme(self.saved_readme)

    def save_custom_readme(self):
        self.saved_readme = self.readme_text.get("1.0", "end-1c")
        self.readme_source = "saved"
        try:
            self.save_readme_settings()
        except OSError as exc:
            app_popup(self.parent if self.idf_readme_style else self.window,
                      self.tr("warning"), error_text(self.tr, exc, "readme_save_failed"), kind="warning", tr=self.tr)
            if self.idf_readme_style:
                return
        self.update_language()

    def on_readme_modified(self, _event=None):
        if self.readme_text.edit_modified():
            if self.readme_source == "default":
                self.readme_source = "edited"
            self.readme_text.edit_modified(False)

    def toggle_readme(self):
        self.readme_text.configure(state="normal" if self.readme_enabled.get() else "disabled")

    def readme_bytes(self):
        return self.readme_text.get("1.0", "end-1c").encode("utf-8") if self.readme_enabled.get() else None

    def update_language(self):
        self.readme_frame.configure(text=self.tr("readme_section"))
        self.readme_checkbox.configure(text=self.tr("readme_include"))
        self.readme_default_btn.configure(text=self.tr("readme_show_default"))
        self.readme_saved_btn.configure(text=self.tr("readme_load_saved"),
                                         state="normal" if self.saved_readme is not None else "disabled")
        self.readme_save_btn.configure(text=self.tr("readme_save_custom"))
        self.output_frame.configure(text=self.tr("package_creation_section"))
        self.output_label.configure(text=self.tr("output_folder"))
        self.output_button.configure(text=self.tr("select_folder"))
        self.output_reset.configure(text=self.tr("output_reset"))
        self.review_btn.configure(text=self.tr("review_build"))
        self.run_btn.configure(text=self.tr("create_package"))

    def on_language_changed(self):
        if self.idf_readme_style and self.readme_source == "default":
            self.set_readme(self.default_readme())

    def center_dialog(self, dialog, width, height):
        parent = self.window
        parent.update_idletasks()
        x = parent.winfo_rootx() + (parent.winfo_width() - width) // 2
        y = parent.winfo_rooty() + (parent.winfo_height() - height) // 2
        dialog.geometry(f"{width}x{height}+{max(0, x)}+{max(0, y)}")

    def confirm_build(self, name, chip, rows, extra_text=None):
        """Show the shared address/size confirmation table before packaging."""
        dialog = tk.Toplevel(self.window)
        dialog.withdraw()
        dialog.title(self.tr("confirm_title"))
        dialog.transient(self.window)
        set_app_icon(dialog)
        self.center_dialog(dialog, 790, 370)
        frame = ttk.Frame(dialog, padding=12)
        frame.pack(fill="both", expand=True)
        ttk.Label(frame, text=self.tr("confirm_project", name=name, chip=chip)).pack(
            anchor="w", pady=(0, 8))
        if extra_text is not None:
            ttk.Label(frame, text=extra_text, wraplength=740).pack(anchor="w")
        cols = ("binary", "size", "start", "end")
        tree = ttk.Treeview(frame, columns=cols, show="headings", height=9)
        for key, title, width in (("binary", self.tr("column_binary"), 340),
                                  ("size", self.tr("column_size"), 110),
                                  ("start", self.tr("column_start"), 130),
                                  ("end", self.tr("column_end"), 130)):
            tree.heading(key, text=title)
            tree.column(key, width=width, anchor="w" if key == "binary" else "e")
        tree.pack(fill="both", expand=True)
        for filename, size, start, end in rows:
            tree.insert("", "end", values=(filename, f"{size:,}", f"0x{start:08X}", f"0x{end:08X}"))
        accepted = tk.BooleanVar(master=dialog, value=False)

        def finish(value):
            accepted.set(value)
            dialog.destroy()

        buttons = ttk.Frame(frame)
        buttons.pack(fill="x", pady=(10, 0))
        ttk.Button(buttons, text=self.tr("cancel"), command=lambda: finish(False)).pack(side="right")
        ttk.Button(buttons, text=self.tr("ok"), command=lambda: finish(True)).pack(side="right", padx=(0, 8))
        dialog.protocol("WM_DELETE_WINDOW", lambda: finish(False))
        dialog.deiconify()
        dialog.grab_set()
        self.window.wait_window(dialog)
        return accepted.get()
