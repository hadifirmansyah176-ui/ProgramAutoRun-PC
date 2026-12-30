import os
import shutil
import subprocess
import sys
import tkinter as tk
from tkinter import filedialog, messagebox
import ctypes

APP_NAME = "PROGRAM AUTO RUN"
APP_VERSION = "v3.6"
EXE_NAME = "ProgramAutoRun.exe"
DEFAULT_INSTALL_DIR = r"C:\Program Files (x86)\ProgramAutoRun"

def is_admin() -> bool:
    try:
        return bool(ctypes.windll.shell32.IsUserAnAdmin())
    except Exception:
        return False

def resource_path(rel_path: str) -> str:
    if hasattr(sys, "_MEIPASS"):
        return os.path.join(sys._MEIPASS, rel_path)
    return os.path.join(os.path.dirname(os.path.abspath(__file__)), rel_path)

class AnimatedInstallerApp:
    def __init__(self, root: tk.Tk):
        self.root = root
        self.root.title(f"Setup - {APP_NAME} {APP_VERSION}")
        self.root.geometry("560x380")
        self.root.resizable(False, False)
        self.root.configure(bg="#0f172a")
        self.install_dir = tk.StringVar(value=DEFAULT_INSTALL_DIR)
        self.create_desktop_shortcut = tk.BooleanVar(value=True)
        self.launch_after = tk.BooleanVar(value=True)

        self.anim_angle = 0
        self.progress_val = 0
        self.installing = False
        self.done = False

        self._build_ui()
        self._animate_header()

    def _build_ui(self):
        self.canvas = tk.Canvas(self.root, width=560, height=130, bg="#0f172a", highlightthickness=0)
        self.canvas.pack(fill="x")
        self.canvas.create_text(130, 50, text=APP_NAME, fill="#f8fafc", font=("Segoe UI", 20, "bold"), anchor="w")
        self.canvas.create_text(130, 82, text=f"Versi {APP_VERSION} • Animated Setup Wizard", fill="#7dd3fc", font=("Segoe UI", 10), anchor="w")

        self.card = tk.Frame(self.root, bg="#1e293b", bd=0)
        self.card.pack(fill="both", expand=True, padx=24, pady=(0, 20))

        self.status_lbl = tk.Label(
            self.card,
            text="Pilih folder instalasi lalu klik 'Install Sekarang'.",
            bg="#1e293b",
            fg="#e2e8f0",
            font=("Segoe UI", 9),
            anchor="w",
        )
        self.status_lbl.pack(fill="x", padx=20, pady=(18, 6))

        dir_frame = tk.Frame(self.card, bg="#1e293b")
        dir_frame.pack(fill="x", padx=20, pady=(0, 10))
        tk.Entry(dir_frame, textvariable=self.install_dir, bg="#0f172a", fg="#f8fafc", insertbackground="#f8fafc", relief="flat", font=("Segoe UI", 9)).pack(side="left", fill="x", expand=True, ipady=5, padx=(0, 8))
        tk.Button(dir_frame, text="Browse...", bg="#334155", fg="#f8fafc", relief="flat", padx=12, pady=4, command=self._browse_dir, cursor="hand2").pack(side="right")

        chk_opts = {"bg": "#1e293b", "fg": "#cbd5e1", "selectcolor": "#0f172a", "activebackground": "#1e293b", "activeforeground": "#f8fafc", "font": ("Segoe UI", 9)}
        tk.Checkbutton(self.card, text="Buat shortcut di Desktop", variable=self.create_desktop_shortcut, **chk_opts).pack(anchor="w", padx=20)
        tk.Checkbutton(self.card, text="Jalankan aplikasi setelah selesai instalasi", variable=self.launch_after, **chk_opts).pack(anchor="w", padx=20, pady=(2, 10))

        self.prog_canvas = tk.Canvas(self.card, width=472, height=16, bg="#0f172a", highlightthickness=0)
        self.prog_canvas.pack(padx=20, pady=(4, 12))
        self.prog_rect = self.prog_canvas.create_rectangle(0, 0, 0, 16, fill="#38bdf8", width=0)

        btn_row = tk.Frame(self.card, bg="#1e293b")
        btn_row.pack(fill="x", padx=20, pady=(4, 12))
        self.btn_install = tk.Button(
            btn_row,
            text="Install Sekarang",
            bg="#2563eb",
            activebackground="#1d4ed8",
            fg="white",
            font=("Segoe UI", 10, "bold"),
            relief="flat",
            padx=18,
            pady=6,
            cursor="hand2",
            command=self._start_install,
        )
        self.btn_install.pack(side="right")
        tk.Button(
            btn_row,
            text="Batal",
            bg="#334155",
            activebackground="#475569",
            fg="#e2e8f0",
            font=("Segoe UI", 9),
            relief="flat",
            padx=14,
            pady=6,
            cursor="hand2",
            command=self.root.destroy,
        ).pack(side="left")

    def _animate_header(self):
        self.canvas.delete("anim")
        cx, cy, r = 68, 65, 34
        self.canvas.create_oval(cx - r, cy - r, cx + r, cy + r, outline="#1e3a8a", width=5, tags="anim")
        self.canvas.create_arc(
            cx - r, cy - r, cx + r, cy + r,
            start=self.anim_angle, extent=100,
            outline="#38bdf8", width=5, style="arc", tags="anim"
        )
        self.canvas.create_polygon(cx - 10, cy - 14, cx - 10, cy + 14, cx + 14, cy, fill="#ffffff", tags="anim")
        self.anim_angle = (self.anim_angle + 8) % 360
        self.root.after(30, self._animate_header)

    def _browse_dir(self):
        chosen = filedialog.askdirectory(initialdir=self.install_dir.get())
        if chosen:
            self.install_dir.set(os.path.join(chosen, "ProgramAutoRun"))

    def _start_install(self):
        if self.installing:
            return
        if self.done:
            if self.launch_after.get():
                exe_path = os.path.join(self.install_dir.get(), EXE_NAME)
                if os.path.exists(exe_path):
                    subprocess.Popen([exe_path], cwd=self.install_dir.get())
            self.root.destroy()
            return

        if not is_admin() and "program files" in self.install_dir.get().lower():
            messagebox.showwarning(
                "Butuh Akses Administrator",
                "Instalasi ke C:\\Program Files (x86) memerlukan hak Administrator.\n\n"
                "Silakan klik kanan file setup ini lalu pilih 'Run as administrator'.",
            )
            return

        self.installing = True
        self.btn_install.configure(state="disabled", text="Menginstal...")
        self.progress_val = 0
        self._step_install()

    def _step_install(self):
        steps = [
            (15, "Menyiapkan folder instalasi..."),
            (45, "Menyalin ProgramAutoRun.exe..."),
            (75, "Membuat shortcut aplikasi..."),
            (95, "Finalisasi konfigurasi..."),
            (100, "Instalasi selesai!"),
        ]
        self.progress_val += 5
        w = int(472 * (min(self.progress_val, 100) / 100.0))
        self.prog_canvas.coords(self.prog_rect, 0, 0, w, 16)

        for pct, msg in steps:
            if self.progress_val <= pct:
                self.status_lbl.configure(text=f"{msg} ({min(self.progress_val, 100)}%)")
                break

        if self.progress_val == 20:
            try:
                os.makedirs(self.install_dir.get(), exist_ok=True)
            except Exception as exc:
                messagebox.showerror("Error", f"Gagal membuat folder: {exc}")
                self.installing = False
                self.btn_install.configure(state="normal", text="Install Sekarang")
                return

        if self.progress_val == 50:
            src_exe = resource_path(EXE_NAME)
            dst_exe = os.path.join(self.install_dir.get(), EXE_NAME)
            if os.path.exists(src_exe):
                try:
                    shutil.copy2(src_exe, dst_exe)
                except Exception as exc:
                    messagebox.showerror("Error", f"Gagal menyalin file: {exc}")
                    self.installing = False
                    self.btn_install.configure(state="normal", text="Install Sekarang")
                    return

        if self.progress_val == 80 and self.create_desktop_shortcut.get():
            try:
                desktop = os.path.join(os.path.expanduser("~"), "Desktop")
                lnk_path = os.path.join(desktop, f"{APP_NAME}.lnk")
                target = os.path.join(self.install_dir.get(), EXE_NAME)
                ps = f'$ws = New-Object -COM WScript.Shell; $s = $ws.CreateShortcut("{lnk_path}"); $s.TargetPath = "{target}"; $s.WorkingDirectory = "{self.install_dir.get()}"; $s.Save()'
                subprocess.run(["powershell", "-NoProfile", "-Command", ps], creationflags=0x08000000)
            except Exception:
                pass

        if self.progress_val < 100:
            self.root.after(45, self._step_install)
        else:
            self.done = True
            self.installing = False
            self.prog_canvas.itemconfig(self.prog_rect, fill="#22c55e")
            self.btn_install.configure(state="normal", bg="#16a34a", text="Selesai & Buka")

if __name__ == "__main__":
    root = tk.Tk()
    app = AnimatedInstallerApp(root)
    root.mainloop()
