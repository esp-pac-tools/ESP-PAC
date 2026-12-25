"""ESP PACMAN main window: language, target selection and log."""
# Register splash cleanup before importing Tkinter.
import atexit
from pac_startup import close_splash, run_main_window

if __name__ == "__main__":
    atexit.register(close_splash)

from datetime import datetime
import tkinter as tk
from tkinter import ttk
from tkinter.scrolledtext import ScrolledText

from pac_i18n import LanguageManager
from pac_messages import log_text
from pac_common import app_popup, set_app_icon
from pac_idf import IdfSettingsWindow
from pac_arduino import ArduinoSettingsWindow
from pac_micropython import MicroPythonSettingsWindow
from pac_version import APP_TITLE


class PacmanApp:
    def __init__(self, root: tk.Tk):
        self.root = root
        self.root.title(APP_TITLE)
        set_app_icon(self.root)
        width, height = 800, 690
        x = max(0, (self.root.winfo_screenwidth() - width) // 2)
        y = max(0, (self.root.winfo_screenheight() - height) // 2)
        self.root.geometry(f"{width}x{height}+{x}+{y}")
        self.root.minsize(680, 580)

        self.i18n = LanguageManager()
        self.lang_choice = tk.StringVar(master=root, value=self.i18n.language)

        self._build_ui()
        # Independent settings windows communicate only through these callbacks.
        callbacks = (self.root, self.tr, self.log)
        self.target_windows = {
            "idf": IdfSettingsWindow(*callbacks),
            "micropython": MicroPythonSettingsWindow(*callbacks),
            "arduino": ArduinoSettingsWindow(*callbacks),
        }
        self._update_language()
        self.log(APP_TITLE)
        self.log(log_text("ready"))
        self.root.update_idletasks()
        # The root is still withdrawn while the splash is shown. Its initial
        # geometry was already centered above, so do not recenter using the
        # possibly unmapped 1x1 window size.

    def _build_ui(self):
        main_frame = ttk.Frame(self.root, padding=15)
        main_frame.pack(fill=tk.BOTH, expand=True)

        lang_frame = ttk.Frame(main_frame)
        lang_frame.pack(fill=tk.X, pady=(0, 8))
        self.lang_label = ttk.Label(lang_frame)
        self.lang_label.pack(side=tk.LEFT)
        self.lang_combo = ttk.Combobox(lang_frame, state="readonly", width=22)
        self.lang_combo.pack(side=tk.RIGHT)
        self.lang_combo.bind("<<ComboboxSelected>>", self._on_language_changed)

        self.target_frame = ttk.LabelFrame(main_frame, padding=10)
        self.target_frame.pack(fill=tk.X, pady=(0, 10))
        self.target_choice = tk.StringVar(master=self.root, value="idf")
        self.target_buttons = {}
        for key, caption in (("idf", "ESP-IDF"), ("arduino", "Arduino"), ("micropython", "MicroPython")):
            rb = ttk.Radiobutton(self.target_frame, text=caption, variable=self.target_choice,
                                 value=key, state="normal" if key in ("idf", "micropython", "arduino") else "disabled")
            rb.pack(anchor="w")
            self.target_buttons[key] = rb
        self.open_target_btn = ttk.Button(main_frame, command=self.open_target_window)
        self.open_target_btn.pack(fill=tk.X, pady=(0, 10))

        self.copy_btn = ttk.Button(main_frame, command=self.copy_log)

        # 実行状況ログ
        self.log_frame = ttk.LabelFrame(main_frame, padding=10)
        self.log_frame.pack(fill=tk.BOTH, expand=True)

        self.log_text = ScrolledText(self.log_frame, height=12, state="disabled", font=("Consolas", 9))
        self.log_text.pack(fill=tk.BOTH, expand=True)
        self.copy_btn.pack(anchor="e", pady=(6, 0))

    def open_target_window(self):
        self.target_windows[self.target_choice.get()].open()

    def tr(self, key, **kwargs):
        return self.i18n.tr(key, **kwargs)

    def _update_language(self):
        self.lang_label.configure(text=self.tr("language"))
        self.target_frame.configure(text=self.tr("target_section"))
        self.open_target_btn.configure(text=self.tr("open_target"))
        for window in self.target_windows.values():
            window.update_language()
        self.copy_btn.configure(text=self.tr("copy_log"))
        self.log_frame.configure(text=self.tr("execution_log"))
        self.lang_codes = list(self.i18n.available())
        self.lang_names = [self.i18n.name(code) for code in self.lang_codes]
        self.lang_combo.configure(values=self.lang_names)
        self.lang_combo.current(self.lang_codes.index(self.i18n.language))

    def _on_language_changed(self, _event=None):
        code = self.lang_codes[self.lang_combo.current()]
        self.i18n.set_language(code)
        for window in self.target_windows.values():
            window.on_language_changed()
        self._update_language()

    def log(self, message: str):
        timestamp = datetime.now().strftime("%H:%M:%S")
        self.log_text.configure(state="normal")
        self.log_text.insert(tk.END, f"[{timestamp}] {message}\n")
        self.log_text.see(tk.END)
        self.log_text.configure(state="disabled")
        self.root.update_idletasks()

    def copy_log(self):
        content = self.log_text.get("1.0", tk.END).strip()
        if content:
            self.root.clipboard_clear()
            self.root.clipboard_append(content)
            app_popup(self.root, self.tr("copy_done_title"), self.tr("copy_done"), kind="info")


def main():
    run_main_window(tk.Tk(), PacmanApp)


if __name__ == "__main__":
    main()
