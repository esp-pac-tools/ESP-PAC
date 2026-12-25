"""ESP-IDF project selection, build verification and packaging window."""
import json
import os
from datetime import datetime
from pathlib import Path
import tkinter as tk
from tkinter import ttk, filedialog

from pac_common import PackageWindow
from pac_messages import LocalizedError, CodedFileNotFoundError, log_text
from pac_package import FORMAT_VERSION, get_next_package_filename, create_plain_zip


class IdfSettingsWindow(PackageWindow):
    idf_readme_style = True

    def __init__(self, parent, tr, log):
        super().__init__(parent, tr, log)
        self.build_ui()

    def build_ui(self):
        body = self.create_window("ESP PACMAN - ESP-IDF", "780x660", (620, 500))
        self.dir_frame = ttk.LabelFrame(body, padding=10)
        self.dir_frame.pack(fill=tk.X, pady=(0, 10))
        ttk.Entry(self.dir_frame, textvariable=self.source, state="readonly").pack(
            side=tk.LEFT, fill=tk.X, expand=True, padx=(0, 8))
        self.select_btn = ttk.Button(self.dir_frame, command=self.select_folder)
        self.select_btn.pack(side=tk.RIGHT)
        self.build_package_sections(body)

    def update_language(self):
        super().update_language()
        self.dir_frame.configure(text=self.tr("project_folder"))
        self.select_btn.configure(text=self.tr("select_folder"))

    def _read_build(self, project):
        build = Path(project) / "build"
        desc_path = build / "project_description.json"
        args_path = build / "flasher_args.json"
        if not desc_path.is_file() or not args_path.is_file():
            raise CodedFileNotFoundError("missing_build")
        desc = json.loads(desc_path.read_text(encoding="utf-8"))
        args = json.loads(args_path.read_text(encoding="utf-8"))
        name = desc.get("project_name")
        target = desc.get("target")
        if not name or not target:
            raise LocalizedError("missing_project")
        flash_files = args.get("flash_files")
        if not isinstance(flash_files, dict) or not flash_files:
            raise LocalizedError("missing_flash_files")
        entries = []
        build_real = build.resolve()
        for offset, rel_path in flash_files.items():
            if not isinstance(rel_path, str):
                raise LocalizedError("invalid_bin_path", path=rel_path)
            arcname = rel_path.replace("\\", "/")
            if (not arcname or arcname.startswith("/") or
                any(part in (".", "..", "") for part in arcname.split("/")) or
                ":" in arcname):
                raise LocalizedError("invalid_bin_path", path=rel_path)
            full = (build / Path(*arcname.split("/"))).resolve()
            if not full.is_relative_to(build_real):
                raise LocalizedError("invalid_bin_path", path=rel_path)
            if not full.is_file():
                raise CodedFileNotFoundError("missing_bin", path=rel_path)
            try:
                start = int(str(offset), 0)
            except (TypeError, ValueError):
                raise LocalizedError("invalid_offset", offset=offset)
            size = full.stat().st_size
            if size <= 0 or start < 0 or start + size > 0x100000000:
                raise LocalizedError("invalid_range", name=arcname)
            entries.append({"start": start, "end": start + size - 1, "size": size,
                            "arcname": arcname, "path": str(full)})
        entries.sort(key=lambda e: e["start"])
        for a, b in zip(entries, entries[1:]):
            if b["start"] <= a["end"]:
                raise LocalizedError("overlap", a=a["arcname"], b=b["arcname"])
        main_bin = next((e for e in entries if Path(e["arcname"]).name == name + ".bin"), None)
        if main_bin is None:
            raise CodedFileNotFoundError("missing_main_bin", name=name + ".bin")
        return {"project": str(Path(project).resolve()), "name": name, "target": target,
                "idf": desc.get("idf_version", "unknown"), "args_path": str(args_path),
                "entries": entries, "main_bin": main_bin}

    def inspect_source(self, source):
        if not source or not Path(source).is_dir():
            raise LocalizedError("invalid_folder")
        return self._read_build(source)

    def build_details(self, info):
        rows = [(e["arcname"], e["size"], e["start"], e["end"]) for e in info["entries"]]
        return info["name"], info["target"], rows, None

    def build_files(self, info):
        return [Path(info["project"]) / "build" / "project_description.json",
                info["args_path"], *(e["path"] for e in info["entries"])]

    def select_folder(self):
        folder = filedialog.askdirectory(parent=self.window, title=self.tr("folder_dialog"))
        self.select_source(folder)

    def create_package(self, info, output):
        project_name = info["name"]
        target_chip = info["target"]
        idf_version = info["idf"]
        flasher_args_path = info["args_path"]
        bin_entries = [(e["arcname"], e["path"]) for e in info["entries"]]
        main_bin_full_path = info["main_bin"]["path"]
        self.log(log_text("project_name", name=project_name))
        self.log(log_text("target", chip=target_chip, idf=idf_version))
        for e in info["entries"]:
            self.log(log_text("bin_ok", offset=f'0x{e["start"]:X}', name=e["arcname"]))

        # 3. ビルド日時（メインBINの更新日時）とパッケージ作成日時を取得
        mtime = os.path.getmtime(main_bin_full_path)
        build_date = datetime.fromtimestamp(mtime).astimezone().isoformat(timespec="seconds")
        package_date = datetime.now().astimezone().isoformat(timespec="seconds")

        # 4. 出力先フォルダ (.pacman\packages) の作成と連番ファイル名の決定
        packages_dir = str(output)
        os.makedirs(packages_dir, exist_ok=True)

        extension = ".pac"
        zip_filename = get_next_package_filename(packages_dir, project_name, extension)
        zip_output_path = os.path.join(packages_dir, zip_filename)

        # 5. manifest.json の作成
        manifest = {
            "format_version": FORMAT_VERSION,
            "project_name": project_name,
            "target_chip": target_chip,
            "idf_version": idf_version,
            "build_date": build_date,
            "package_date": package_date,
        }
        manifest_bytes = json.dumps(manifest, ensure_ascii=False, indent=2).encode("utf-8")

        readme_bytes = self.readme_bytes()
        self.log(log_text("creating_zip"))
        create_plain_zip(zip_output_path, manifest_bytes, flasher_args_path, bin_entries, readme_bytes)

        self.package_completed(zip_output_path)

