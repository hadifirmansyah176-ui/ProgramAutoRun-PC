import ctypes
import json
import os
import sys
import tkinter as tk
from tkinter import filedialog, messagebox, ttk
import winreg

HKCU_RUN_PATH = r"Software\Microsoft\Windows\CurrentVersion\Run"
HKLM_RUN_PATH = r"SOFTWARE\Microsoft\Windows\CurrentVersion\Run"
PREFIX = "AutoRunMgr_"

if getattr(sys, "frozen", False):
    APP_DIR = os.path.dirname(sys.executable)
else:
    APP_DIR = os.path.dirname(os.path.abspath(__file__))

CONFIG_FILE = os.path.join(APP_DIR, "autorun_config.json")


def is_admin() -> bool:
    try:
        return bool(ctypes.windll.shell32.IsUserAnAdmin())
    except Exception:
        return False


class ProgramAutoRunApp:
    def __init__(self, root: tk.Tk):
        self.root = root
        admin_tag = " [ADMIN]" if is_admin() else ""
        self.root.title(f"PROGRAM AUTO RUN v3.6{admin_tag}")
        self.root.geometry("720x520")
        self.root.resizable(False, False)
        self.root.configure(bg="#f4f5f7")

        self.entries = []          # Daftar program dikelola oleh aplikasi ini (prefix AutoRunMgr_)
        self.entry_vars = []       # Referensi BooleanVar enabled Tab 1
        self.entry_del_vars = []   # Referensi BooleanVar hapus Tab 1
        self.entry_rows = []       # Referensi widget baris Tab 1
        self.sys_entries = []  # Daftar entri HKCU & HKLM Run
        self.sys_vars = []     # Referensi BooleanVar Tab 2
        self.sys_rows = []     # Referensi widget baris Tab 2
        self.selected_index = None
        self.sys_selected_index = None

        self._build_ui()
        self._load_config()
        self._render_rows()
        self._load_system_startup()
        self._render_sys_rows()

    def _build_ui(self):
        header_frame = tk.Frame(self.root, bg="#f4f5f7")
        header_frame.pack(fill="x", padx=18, pady=(12, 6))

        tk.Label(
            header_frame,
            text="PROGRAM AUTO RUN",
            font=("Segoe UI", 16, "bold"),
            bg="#f4f5f7",
            fg="#1f2937",
            anchor="w",
        ).pack(side="left")

        admin_status = "Administrator" if is_admin() else "Standard User"
        admin_color = "#15803d" if is_admin() else "#b45309"
        tk.Label(
            header_frame,
            text=f"Mode: {admin_status}",
            font=("Segoe UI", 9, "bold"),
            bg="#f4f5f7",
            fg=admin_color,
        ).pack(side="right", pady=(4, 0))

        self.notebook = ttk.Notebook(self.root)
        self.notebook.pack(fill="both", expand=True, padx=18, pady=(0, 14))

        # ==================== TAB 1: AUTO RUN SAYA ====================
        tab_my = tk.Frame(self.notebook, bg="#f4f5f7")
        self.notebook.add(tab_my, text="  Daftar Auto Run  ")

        main_frame = tk.Frame(tab_my, bg="#f4f5f7")
        main_frame.pack(fill="both", expand=True, padx=10, pady=10)

        list_container = tk.Frame(main_frame, bd=1, relief="sunken", bg="white")
        list_container.pack(side="left", fill="both", expand=True, padx=(0, 14))

        self.canvas = tk.Canvas(list_container, bg="white", highlightthickness=0)
        scrollbar = ttk.Scrollbar(list_container, orient="vertical", command=self.canvas.yview)
        self.rows_frame = tk.Frame(self.canvas, bg="white")

        self.rows_frame.bind(
            "<Configure>",
            lambda e: self.canvas.configure(scrollregion=self.canvas.bbox("all")),
        )
        self.canvas.create_window((0, 0), window=self.rows_frame, anchor="nw")
        self.canvas.configure(yscrollcommand=scrollbar.set)

        self.canvas.pack(side="left", fill="both", expand=True)
        scrollbar.pack(side="right", fill="y")

        btn_frame = tk.Frame(main_frame, width=165, bg="#f4f5f7")
        btn_frame.pack(side="right", fill="y")

        btn_opts = {
            "width": 17,
            "height": 2,
            "font": ("Segoe UI", 10, "bold"),
            "cursor": "hand2",
        }

        tk.Button(
            btn_frame,
            text="+ Add",
            bg="#ffe4e6",
            activebackground="#fecdd3",
            command=self.on_add,
            **btn_opts,
        ).pack(pady=(0, 10))

        tk.Button(
            btn_frame,
            text="Apply",
            bg="#fef3c7",
            activebackground="#fde68a",
            command=self.on_apply,
            **btn_opts,
        ).pack(pady=(0, 10))

        tk.Button(
            btn_frame,
            text="Delete",
            bg="#fee2e2",
            activebackground="#fecaca",
            command=self.on_delete,
            **btn_opts,
        ).pack(pady=(0, 10))

        tk.Button(
            btn_frame,
            text="Close",
            bg="#e5e7eb",
            activebackground="#d1d5db",
            command=self.root.destroy,
            **btn_opts,
        ).pack(side="bottom", pady=(0, 0))

        tk.Button(
            btn_frame,
            text="About",
            bg="#dbeafe",
            activebackground="#bfdbfe",
            command=self.on_about,
            **btn_opts,
        ).pack(side="bottom", pady=(0, 8))

        # ==================== TAB 2: STARTUP WINDOWS (HKCU + HKLM) ====================
        tab_sys = tk.Frame(self.notebook, bg="#f4f5f7")
        self.notebook.add(tab_sys, text="  Startup Windows (HKCU + HKLM)  ")

        sys_info = tk.Label(
            tab_sys,
            text=(
                "Menampilkan seluruh entri startup dari HKCU\\...\\Run dan HKLM\\...\\Run.\n"
                "Centang yang ingin dihapus lalu klik 'Delete Checked'. (Hapus HKLM butuh Run as Administrator.)"
            ),
            font=("Segoe UI", 8),
            bg="#f4f5f7",
            fg="#4b5563",
            justify="left",
            anchor="w",
        )
        sys_info.pack(fill="x", padx=12, pady=(10, 4))

        sys_main = tk.Frame(tab_sys, bg="#f4f5f7")
        sys_main.pack(fill="both", expand=True, padx=10, pady=(4, 10))

        sys_list_container = tk.Frame(sys_main, bd=1, relief="sunken", bg="white")
        sys_list_container.pack(side="left", fill="both", expand=True, padx=(0, 14))

        self.sys_canvas = tk.Canvas(sys_list_container, bg="white", highlightthickness=0)
        sys_scrollbar = ttk.Scrollbar(sys_list_container, orient="vertical", command=self.sys_canvas.yview)
        self.sys_rows_frame = tk.Frame(self.sys_canvas, bg="white")

        self.sys_rows_frame.bind(
            "<Configure>",
            lambda e: self.sys_canvas.configure(scrollregion=self.sys_canvas.bbox("all")),
        )
        self.sys_canvas.create_window((0, 0), window=self.sys_rows_frame, anchor="nw")
        self.sys_canvas.configure(yscrollcommand=sys_scrollbar.set)

        self.sys_canvas.pack(side="left", fill="both", expand=True)
        sys_scrollbar.pack(side="right", fill="y")

        sys_btn_frame = tk.Frame(sys_main, width=165, bg="#f4f5f7")
        sys_btn_frame.pack(side="right", fill="y")

        tk.Button(
            sys_btn_frame,
            text="Refresh",
            bg="#e0f2fe",
            activebackground="#bae6fd",
            command=self.on_refresh_sys,
            **btn_opts,
        ).pack(pady=(0, 10))

        tk.Button(
            sys_btn_frame,
            text="Select All",
            bg="#f1f5f9",
            activebackground="#e2e8f0",
            command=self.on_select_all_sys,
            **btn_opts,
        ).pack(pady=(0, 10))

        tk.Button(
            sys_btn_frame,
            text="Delete Checked",
            bg="#fee2e2",
            activebackground="#fecaca",
            command=self.on_delete_checked_sys,
            **btn_opts,
        ).pack(pady=(0, 10))

        tk.Button(
            sys_btn_frame,
            text="Close",
            bg="#e5e7eb",
            activebackground="#d1d5db",
            command=self.root.destroy,
            **btn_opts,
        ).pack(side="bottom", pady=(0, 0))

        tk.Button(
            sys_btn_frame,
            text="About",
            bg="#dbeafe",
            activebackground="#bfdbfe",
            command=self.on_about,
            **btn_opts,
        ).pack(side="bottom", pady=(0, 8))

    def on_about(self):
        about_win = tk.Toplevel(self.root)
        about_win.title("About - PROGRAM AUTO RUN")
        w, h = 430, 245
        about_win.resizable(False, False)
        about_win.configure(bg="#f8fafc")
        about_win.transient(self.root)
        about_win.grab_set()

        self.root.update_idletasks()
        root_x = self.root.winfo_x()
        root_y = self.root.winfo_y()
        root_w = self.root.winfo_width()
        root_h = self.root.winfo_height()
        pos_x = root_x + (root_w - w) // 2
        pos_y = root_y + (root_h - h) // 2
        about_win.geometry(f"{w}x{h}+{pos_x}+{pos_y}")

        tk.Label(
            about_win,
            text="PROGRAM AUTO RUN",
            font=("Segoe UI", 14, "bold"),
            bg="#f8fafc",
            fg="#0f172a",
        ).pack(pady=(16, 4))

        tk.Label(
            about_win,
            text="Versi 3.6 - Windows Auto-Start Manager",
            font=("Segoe UI", 9),
            bg="#f8fafc",
            fg="#475569",
        ).pack()

        info_box = tk.Frame(about_win, bg="white", bd=1, relief="solid")
        info_box.pack(fill="x", padx=20, pady=12)

        lines = [
            "Developer : by.Anonim (12/2026) / Abang R",
            r"Metode    : HKCU & HKLM \...\CurrentVersion\Run",
            "Fitur Baru: Sinkronisasi hapus dua arah Tab 1 <-> Tab 2",
        ]
        for line in lines:
            tk.Label(
                info_box,
                text=line,
                font=("Segoe UI", 9),
                bg="white",
                fg="#1e293b",
                anchor="w",
            ).pack(fill="x", padx=10, pady=3)

        tk.Button(
            about_win,
            text="Tutup",
            width=12,
            font=("Segoe UI", 9, "bold"),
            command=about_win.destroy,
        ).pack(pady=(0, 10))

    # ==================== LOGIKA TAB 1 ====================
    def _load_config(self):
        target = None
        for cfg_path in self._config_paths():
            if os.path.exists(cfg_path):
                target = cfg_path
                break
        if not target:
            return
        try:
            with open(target, "r", encoding="utf-8") as f:
                data = json.load(f)
            if isinstance(data, list):
                self.entries = [
                    {
                        "name": str(item.get("name", "")),
                        "path": str(item.get("path", "")),
                        "enabled": bool(item.get("enabled", True)),
                    }
                    for item in data
                    if item.get("path")
                ]
        except Exception as exc:
            messagebox.showwarning("Peringatan", f"Gagal memuat konfigurasi: {exc}")

    def _config_paths(self):
        paths = [CONFIG_FILE]
        fallback_dir = os.path.join(
            os.environ.get("LOCALAPPDATA", os.path.expanduser("~")),
            "ProgramAutoRun",
        )
        fallback_file = os.path.join(fallback_dir, "autorun_config.json")
        if os.path.normcase(fallback_file) != os.path.normcase(CONFIG_FILE):
            paths.append(fallback_file)
        return paths

    def _save_config(self):
        last_err = None
        for cfg_path in self._config_paths():
            try:
                os.makedirs(os.path.dirname(cfg_path), exist_ok=True)
                with open(cfg_path, "w", encoding="utf-8") as f:
                    json.dump(self.entries, f, indent=2, ensure_ascii=False)
                return
            except Exception as exc:
                last_err = exc
        if last_err:
            raise last_err

    def _update_row_colors(self):
        for i, widgets in enumerate(self.entry_rows):
            bg = "#dbeafe" if i == self.selected_index else "white"
            for w in widgets:
                try:
                    if isinstance(w, tk.Checkbutton):
                        w.configure(bg=bg, activebackground=bg)
                    else:
                        w.configure(bg=bg)
                except tk.TclError:
                    pass

    def _render_rows(self):
        for widget in self.rows_frame.winfo_children():
            widget.destroy()
        self.entry_vars = []
        self.entry_del_vars = []
        self.entry_rows = []

        if not self.entries:
            tk.Label(
                self.rows_frame,
                text="Belum ada program.\nKlik '+ Add' untuk memilih file.",
                bg="white",
                fg="#6b7280",
                font=("Segoe UI", 9, "italic"),
                justify="left",
            ).pack(anchor="w", padx=12, pady=14)
            return

        for idx, item in enumerate(self.entries):
            is_selected = idx == self.selected_index
            row_bg = "#dbeafe" if is_selected else "white"

            row = tk.Frame(self.rows_frame, bg=row_bg, pady=5)
            row.pack(fill="x", padx=4, pady=2)

            var = tk.BooleanVar(value=bool(item.get("enabled", True)))
            del_var = tk.BooleanVar(value=False)
            self.entry_vars.append(var)
            self.entry_del_vars.append(del_var)

            chk = tk.Checkbutton(
                row,
                variable=var,
                bg=row_bg,
                activebackground=row_bg,
                command=lambda i=idx, v=var: self._toggle_item(i, v.get()),
            )
            chk.pack(side="left", padx=(6, 2))

            chk_del = tk.Checkbutton(
                row,
                text="Hapus",
                variable=del_var,
                bg=row_bg,
                activebackground=row_bg,
                fg="#b91c1c",
                font=("Segoe UI", 8, "bold"),
                command=lambda i=idx: self._select_row(i),
            )
            chk_del.pack(side="left", padx=(0, 6))

            title = item["name"] or os.path.basename(item["path"])
            text_frame = tk.Frame(row, bg=row_bg)
            text_frame.pack(side="left", fill="x", expand=True, padx=(0, 8))

            lbl_name = tk.Label(
                text_frame,
                text=title,
                bg=row_bg,
                fg="#111827",
                font=("Segoe UI", 10, "bold"),
                anchor="w",
            )
            lbl_name.pack(fill="x")

            lbl_path = tk.Label(
                text_frame,
                text=item["path"],
                bg=row_bg,
                fg="#4b5563",
                font=("Segoe UI", 8),
                anchor="w",
            )
            lbl_path.pack(fill="x")

            self.entry_rows.append((row, chk, chk_del, text_frame, lbl_name, lbl_path))
            for w in (row, text_frame, lbl_name, lbl_path):
                w.bind("<Button-1>", lambda e, i=idx: self._select_row(i))

    def _select_row(self, idx: int):
        self.selected_index = idx
        self._update_row_colors()

    def _toggle_item(self, idx: int, enabled: bool):
        self.entries[idx]["enabled"] = bool(enabled)
        self.selected_index = idx
        self._update_row_colors()

    def _reg_value_name(self, idx: int, path: str) -> str:
        base = os.path.splitext(os.path.basename(path))[0]
        clean = "".join(ch if ch.isalnum() or ch in ("_", "-") else "_" for ch in base)
        return f"{PREFIX}{idx}_{clean}"

    def _sync_registry(self):
        with winreg.CreateKey(winreg.HKEY_CURRENT_USER, HKCU_RUN_PATH) as key:
            to_delete = []
            count = winreg.QueryInfoKey(key)[1]
            for i in range(count):
                name, _, _ = winreg.EnumValue(key, i)
                if name.startswith(PREFIX):
                    to_delete.append(name)
            for name in to_delete:
                winreg.DeleteValue(key, name)

            for idx, item in enumerate(self.entries):
                if item["enabled"] and os.path.exists(item["path"]):
                    val_name = self._reg_value_name(idx, item["path"])
                    command = f'"{item["path"]}"'
                    winreg.SetValueEx(key, val_name, 0, winreg.REG_SZ, command)

    def on_add(self):
        file_path = filedialog.askopenfilename(
            title="Pilih Program",
            filetypes=[
                ("Executable / Script / Shortcut", "*.exe;*.bat;*.cmd;*.lnk"),
                ("Semua File", "*.*"),
            ],
        )
        if not file_path:
            return

        norm_path = os.path.normpath(file_path)
        name = os.path.splitext(os.path.basename(norm_path))[0]
        self.entries.append({"name": name, "path": norm_path, "enabled": True})
        self.selected_index = len(self.entries) - 1
        self._render_rows()

    def on_apply(self):
        try:
            for i, var in enumerate(self.entry_vars):
                self.entries[i]["enabled"] = bool(var.get())
            self._save_config()
            self._sync_registry()
            self._load_system_startup()
            self._render_sys_rows()
            messagebox.showinfo(
                "Berhasil",
                "Daftar disimpan. Program yang dicentang akan otomatis berjalan saat reboot.",
            )
        except Exception as exc:
            messagebox.showerror("Error", f"Gagal menerapkan auto-run: {exc}")

    def on_delete(self):
        # Sinkronkan status enabled dari checkbox kiri
        for i, var in enumerate(self.entry_vars):
            if i < len(self.entries):
                self.entries[i]["enabled"] = bool(var.get())

        del_indices = [i for i, v in enumerate(self.entry_del_vars) if bool(v.get())]
        if del_indices:
            targets = [self.entries[i] for i in del_indices if i < len(self.entries)]
            daftar = "\n".join(f"- {t['name']}" for t in targets[:10])
            if len(targets) > 10:
                daftar += f"\n...dan {len(targets) - 10} lainnya"
            if not messagebox.askyesno("Konfirmasi Hapus", f"Hapus {len(targets)} program yang dicentang Hapus?\n\n{daftar}"):
                return
            del_set = set(del_indices)
            self.entries = [item for i, item in enumerate(self.entries) if i not in del_set]
            self.selected_index = None
            label = f"{len(targets)} program"
        elif self.selected_index is not None and 0 <= self.selected_index < len(self.entries):
            removed = self.entries[self.selected_index]
            if not messagebox.askyesno("Konfirmasi Hapus", f"Hapus '{removed['name']}' dari Daftar Auto Run dan Registry?"):
                return
            self.entries.pop(self.selected_index)
            self.selected_index = None
            label = f"'{removed['name']}'"
        else:
            messagebox.showwarning("Pilih Item", "Klik baris program atau centang 'Hapus' terlebih dahulu.")
            return

        try:
            self._save_config()
            self._sync_registry()
            self._render_rows()
            self._load_system_startup()
            self._render_sys_rows()
            messagebox.showinfo("Dihapus", f"{label} berhasil dihapus dari daftar dan Registry.")
        except Exception as exc:
            messagebox.showerror("Error", f"Gagal menghapus: {exc}")

    # ==================== LOGIKA TAB 2 (STARTUP HKCU + HKLM) ====================
    def _load_system_startup(self):
        prev_checked = {
            (item["hive_name"], item["name"]): item.get("checked", False)
            for item in self.sys_entries
        }
        self.sys_entries = []
        seen = set()

        sources = [
            (winreg.HKEY_CURRENT_USER, "HKCU", HKCU_RUN_PATH),
            (winreg.HKEY_LOCAL_MACHINE, "HKLM", HKLM_RUN_PATH),
        ]

        for hive, hive_name, subkey in sources:
            for flag in (winreg.KEY_WOW64_64KEY, winreg.KEY_WOW64_32KEY):
                try:
                    with winreg.OpenKey(hive, subkey, 0, winreg.KEY_READ | flag) as key:
                        count = winreg.QueryInfoKey(key)[1]
                        for i in range(count):
                            try:
                                name, value, _ = winreg.EnumValue(key, i)
                            except OSError:
                                continue
                            uid = (hive_name, name)
                            if uid in seen:
                                continue
                            seen.add(uid)
                            tag = f"[{hive_name}]"
                            if name.startswith(PREFIX):
                                tag = f"[{hive_name} - AutoRun]"
                            self.sys_entries.append({
                                "hive": hive,
                                "hive_name": hive_name,
                                "subkey": subkey,
                                "name": name,
                                "label": f"{name}  {tag}",
                                "cmd": str(value),
                                "flag": flag,
                                "checked": prev_checked.get(uid, False),
                            })
                except (FileNotFoundError, PermissionError):
                    continue
                except Exception as exc:
                    messagebox.showwarning(
                        "Peringatan",
                        f"Gagal membaca {hive_name}\\...\\Run: {exc}",
                    )

    def _update_sys_row_colors(self):
        for i, widgets in enumerate(self.sys_rows):
            is_checked = bool(self.sys_entries[i].get("checked", False))
            is_selected = i == self.sys_selected_index
            bg = "#fee2e2" if (is_checked or is_selected) else "white"
            for w in widgets:
                try:
                    if isinstance(w, tk.Checkbutton):
                        w.configure(bg=bg, activebackground=bg)
                    else:
                        w.configure(bg=bg)
                except tk.TclError:
                    pass

    def _render_sys_rows(self):
        for widget in self.sys_rows_frame.winfo_children():
            widget.destroy()
        self.sys_vars = []
        self.sys_rows = []

        if not self.sys_entries:
            tk.Label(
                self.sys_rows_frame,
                text="Tidak ada entri startup di HKCU maupun HKLM Run.",
                bg="white",
                fg="#6b7280",
                font=("Segoe UI", 9, "italic"),
                justify="left",
            ).pack(anchor="w", padx=12, pady=14)
            return

        for idx, item in enumerate(self.sys_entries):
            is_checked = bool(item.get("checked", False))
            is_selected = idx == self.sys_selected_index
            row_bg = "#fee2e2" if (is_checked or is_selected) else "white"

            row = tk.Frame(self.sys_rows_frame, bg=row_bg, pady=5)
            row.pack(fill="x", padx=4, pady=2)

            var = tk.BooleanVar(value=is_checked)
            self.sys_vars.append(var)

            chk = tk.Checkbutton(
                row,
                variable=var,
                bg=row_bg,
                activebackground=row_bg,
                command=lambda i=idx, v=var: self._toggle_sys_item(i, v.get()),
            )
            chk.pack(side="left", padx=(6, 4))

            text_frame = tk.Frame(row, bg=row_bg)
            text_frame.pack(side="left", fill="x", expand=True, padx=(0, 8))

            lbl_color = "#1e3a8a" if item["hive_name"] == "HKLM" else "#111827"
            lbl_name = tk.Label(
                text_frame,
                text=item.get("label", item["name"]),
                bg=row_bg,
                fg=lbl_color,
                font=("Segoe UI", 10, "bold"),
                anchor="w",
            )
            lbl_name.pack(fill="x")

            lbl_cmd = tk.Label(
                text_frame,
                text=item["cmd"],
                bg=row_bg,
                fg="#4b5563",
                font=("Segoe UI", 8),
                anchor="w",
            )
            lbl_cmd.pack(fill="x")

            self.sys_rows.append((row, chk, text_frame, lbl_name, lbl_cmd))
            for w in (row, text_frame, lbl_name, lbl_cmd):
                w.bind("<Button-1>", lambda e, i=idx: self._select_sys_row(i))

    def _select_sys_row(self, idx: int):
        self.sys_selected_index = idx
        self._update_sys_row_colors()

    def _toggle_sys_item(self, idx: int, checked: bool):
        self.sys_entries[idx]["checked"] = bool(checked)
        self.sys_selected_index = idx
        self._update_sys_row_colors()

    def on_select_all_sys(self):
        if not self.sys_entries:
            return
        all_checked = all(bool(v.get()) for v in self.sys_vars) if self.sys_vars else False
        new_state = not all_checked
        for i, item in enumerate(self.sys_entries):
            item["checked"] = new_state
            if i < len(self.sys_vars):
                self.sys_vars[i].set(new_state)
        self._update_sys_row_colors()

    def on_refresh_sys(self):
        # Sinkronisasi hapus dua arah: jika entri dihapus di Tab 2, hapus juga yang cocok di Tab 1
        if deleted_names:
            deleted_cmds = {
                os.path.normcase(os.path.normpath(t["cmd"].strip().strip('"')))
                for t in targets
                if any(dn.endswith(t["name"]) and dn.startswith(f"[{t['hive_name']}]") for dn in deleted_names)
            }
            deleted_raw_names = {
                t["name"]
                for t in targets
                if any(dn.endswith(t["name"]) and dn.startswith(f"[{t['hive_name']}]") for dn in deleted_names)
            }
            new_entries = []
            for idx, item in enumerate(self.entries):
                item_path_norm = os.path.normcase(os.path.normpath(item["path"].strip().strip('"')))
                val_name = self._reg_value_name(idx, item["path"])
                if item_path_norm in deleted_cmds or val_name in deleted_raw_names:
                    continue
                new_entries.append(item)
            if len(new_entries) != len(self.entries):
                self.entries = new_entries
                self.selected_index = None
                try:
                    self._save_config()
                    self._sync_registry()
                except Exception:
                    pass
                self._render_rows()

        self.sys_selected_index = None
        self._load_system_startup()
        self._render_sys_rows()

    def on_delete_checked_sys(self):
        # Sinkronkan langsung dari BooleanVar agar tidak perlu uncheck/recheck
        for i, var in enumerate(self.sys_vars):
            self.sys_entries[i]["checked"] = bool(var.get())

        targets = [item for item in self.sys_entries if item.get("checked", False)]
        if not targets:
            messagebox.showwarning(
                "Belum Dicentang",
                "Centang minimal satu entri HKCU/HKLM yang ingin dihapus.",
            )
            return

        daftar_nama = "\n".join(f"- [{t['hive_name']}] {t['name']}" for t in targets[:10])
        if len(targets) > 10:
            daftar_nama += f"\n...dan {len(targets) - 10} lainnya"

        confirm = messagebox.askyesno(
            "Konfirmasi Hapus Massal",
            f"Hapus {len(targets)} entri startup berikut dari Registry?\n\n{daftar_nama}",
        )
        if not confirm:
            return

        deleted_names = []
        failed_items = []

        for target in targets:
            deleted = False
            last_err = None
            for flag in (target.get("flag", winreg.KEY_WOW64_64KEY), winreg.KEY_WOW64_32KEY):
                try:
                    with winreg.OpenKey(
                        target["hive"],
                        target["subkey"],
                        0,
                        winreg.KEY_SET_VALUE | flag,
                    ) as key:
                        winreg.DeleteValue(key, target["name"])
                        deleted = True
                        break
                except PermissionError:
                    last_err = "Butuh Run as Administrator untuk menghapus HKLM"
                    break
                except FileNotFoundError:
                    continue
                except Exception as exc:
                    last_err = str(exc)
            if deleted:
                deleted_names.append(f"[{target['hive_name']}] {target['name']}")
            else:
                failed_items.append(f"[{target['hive_name']}] {target['name']} ({last_err})")

        self.sys_selected_index = None
        self._load_system_startup()
        self._render_sys_rows()

        if deleted_names and not failed_items:
            messagebox.showinfo(
                "Berhasil Dihapus",
                f"{len(deleted_names)} entri berhasil dihapus dari Registry.",
            )
        elif deleted_names and failed_items:
            messagebox.showwarning(
                "Sebagian Dihapus",
                f"Berhasil: {len(deleted_names)}\nGagal:\n" + "\n".join(failed_items),
            )
        else:
            messagebox.showerror(
                "Gagal Menghapus",
                "Tidak ada entri yang berhasil dihapus:\n" + "\n".join(failed_items),
            )


if __name__ == "__main__":
    root = tk.Tk()
    app = ProgramAutoRunApp(root)
    root.mainloop()
