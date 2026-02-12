"""
SSH Folder Scanner - Find all .ssh folders and copy to work folder as .ssh-1, .ssh-2, ...
"""
import os
import shutil
import tkinter as tk
from tkinter import ttk, filedialog, messagebox, scrolledtext
from pathlib import Path

# Work folder: same location as this script; create if missing
APP_DIR = Path(__file__).resolve().parent
WORK_FOLDER_DEFAULT = APP_DIR / "work"

# Modern UI colors
BG = "#f0f2f5"
CARD_BG = "#ffffff"
ACCENT = "#0d6efd"
ACCENT_HOVER = "#0b5ed7"
TEXT = "#212529"
TEXT_MUTED = "#6c757d"
SUCCESS = "#198754"
PROGRESS_BG = "#e9ecef"
PROGRESS_FILL = "#0d6efd"
BORDER = "#dee2e6"
FONT_FAMILY = "Segoe UI"
FONT_SIZE = 10
FONT_HEADING = 11


def find_ssh_folders(root_path: Path) -> list[Path]:
    """Find all directories named .ssh under root_path (recursive)."""
    root_path = Path(root_path).resolve()
    if not root_path.is_dir():
        return []
    found = []
    for dirpath, dirnames, _ in os.walk(root_path, topdown=True):
        for d in dirnames:
            if d == ".ssh":
                found.append(Path(dirpath) / d)
    return sorted(found)


def get_next_ssh_index(work_dir: Path) -> int:
    """Return next free index: if .ssh-1, .ssh-2 exist, return 3."""
    work_dir = Path(work_dir)
    if not work_dir.is_dir():
        return 1
    indices = []
    for p in work_dir.iterdir():
        if p.is_dir() and p.name.startswith(".ssh-"):
            try:
                n = int(p.name[5:], 10)
                indices.append(n)
            except ValueError:
                pass
    return max(indices, default=0) + 1


def copy_ssh_to_work(ssh_path: Path, work_dir: Path, index: int) -> Path:
    """Copy .ssh folder to work_dir as .ssh-{index}. Does not overwrite existing."""
    dest_name = f".ssh-{index}"
    dest = work_dir / dest_name
    if dest.exists():
        raise FileExistsError(f"{dest} already exists")
    shutil.copytree(ssh_path, dest)
    return dest


class ScannerApp:
    def __init__(self):
        self.root = tk.Tk()
        self.root.title("SSH Folder Scanner")
        self.root.geometry("720x560")
        self.root.minsize(520, 460)
        self.root.configure(bg=BG)

        self.scan_root = tk.StringVar()
        self.work_folder = tk.StringVar(value=str(WORK_FOLDER_DEFAULT))
        self.ssh_folders: list[Path] = []
        self._ensure_work_folder()

        self._setup_styles()
        self._build_ui()

    def _setup_styles(self):
        self.style = ttk.Style()
        self.style.theme_use("vista" if os.name == "nt" else "default")
        self.style.configure(".", font=(FONT_FAMILY, FONT_SIZE), background=BG)
        self.style.configure("Card.TFrame", background=CARD_BG)
        self.style.configure("TLabel", background=CARD_BG, foreground=TEXT, font=(FONT_FAMILY, FONT_SIZE))
        self.style.configure("Heading.TLabel", font=(FONT_FAMILY, FONT_HEADING, "bold"), foreground=TEXT)
        self.style.configure("Muted.TLabel", foreground=TEXT_MUTED)
        self.style.configure("TEntry", font=(FONT_FAMILY, FONT_SIZE), padding=6)
        self.style.configure("TButton", font=(FONT_FAMILY, FONT_SIZE), padding=(12, 6))
        self.style.configure("Primary.TButton", background=ACCENT, foreground="white")
        self.style.map("Primary.TButton", background=[("active", ACCENT_HOVER)])
        self.style.configure("TProgressbar", thickness=8, background=PROGRESS_BG)
        self.style.configure("TProgressbar", troughcolor=PROGRESS_BG)
        self.style.configure("Horizontal.TProgressbar", background=PROGRESS_FILL, troughcolor=PROGRESS_BG, thickness=8)

    def _build_ui(self):
        main = tk.Frame(self.root, bg=BG, padx=20, pady=20)
        main.pack(fill=tk.BOTH, expand=True)

        # Header
        header = tk.Frame(main, bg=BG)
        header.pack(fill=tk.X, pady=(0, 16))
        title = tk.Label(header, text="SSH Folder Scanner", font=(FONT_FAMILY, 18, "bold"), fg=TEXT, bg=BG)
        title.pack(anchor=tk.W)
        self.status_var = tk.StringVar(value="Ready")
        status = tk.Label(header, textvariable=self.status_var, font=(FONT_FAMILY, FONT_SIZE), fg=TEXT_MUTED, bg=BG)
        status.pack(anchor=tk.W)

        # Card: paths
        card1 = tk.Frame(main, bg=CARD_BG, padx=16, pady=16, highlightbackground=BORDER, highlightthickness=1)
        card1.pack(fill=tk.X, pady=(0, 12))

        ttk.Label(card1, text="Folder to scan", style="Heading.TLabel").pack(anchor=tk.W)
        row1 = ttk.Frame(card1)
        row1.pack(fill=tk.X, pady=(6, 12))
        self.scan_entry = ttk.Entry(row1, textvariable=self.scan_root)
        self.scan_entry.pack(side=tk.LEFT, fill=tk.X, expand=True, padx=(0, 8))
        ttk.Button(row1, text="Browse…", command=self._on_select_scan).pack(side=tk.RIGHT)

        ttk.Label(card1, text="Work folder", style="Heading.TLabel").pack(anchor=tk.W)
        row2 = ttk.Frame(card1)
        row2.pack(fill=tk.X, pady=(6, 0))
        self.work_entry = ttk.Entry(row2, textvariable=self.work_folder)
        self.work_entry.pack(side=tk.LEFT, fill=tk.X, expand=True, padx=(0, 8))
        ttk.Button(row2, text="Browse…", command=self._on_select_work).pack(side=tk.RIGHT)

        # Card: actions + progress
        card2 = tk.Frame(main, bg=CARD_BG, padx=16, pady=16, highlightbackground=BORDER, highlightthickness=1)
        card2.pack(fill=tk.X, pady=(0, 12))

        btn_frame = ttk.Frame(card2)
        btn_frame.pack(fill=tk.X, pady=(0, 12))
        ttk.Button(btn_frame, text="Scan for .ssh folders", command=self._on_scan).pack(side=tk.LEFT, padx=(0, 8))
        self.copy_btn = ttk.Button(btn_frame, text="Copy to work folder", style="Primary.TButton", command=self._on_copy, state=tk.DISABLED)
        self.copy_btn.pack(side=tk.LEFT)

        self.progress_frame = tk.Frame(card2, bg=CARD_BG)
        self.progress_frame.pack(fill=tk.X)
        self.progress = ttk.Progressbar(self.progress_frame, mode="determinate", maximum=100)
        self.progress.pack(fill=tk.X, pady=(0, 4))
        self.progress_label = tk.Label(self.progress_frame, text="", font=(FONT_FAMILY, 9), fg=TEXT_MUTED, bg=CARD_BG)
        self.progress_label.pack(anchor=tk.W)
        self.progress_frame.pack_forget()  # hide until needed

        # Results
        results_label = tk.Frame(main, bg=BG)
        results_label.pack(fill=tk.X, pady=(4, 4))
        tk.Label(results_label, text="Results", font=(FONT_FAMILY, FONT_HEADING, "bold"), fg=TEXT, bg=BG).pack(anchor=tk.W)
        log_frame = tk.Frame(main, bg=CARD_BG, highlightbackground=BORDER, highlightthickness=1)
        log_frame.pack(fill=tk.BOTH, expand=True, pady=(0, 8))
        self.log = scrolledtext.ScrolledText(log_frame, height=14, wrap=tk.WORD, state=tk.DISABLED, font=(FONT_FAMILY, FONT_SIZE), bg=CARD_BG, fg=TEXT, insertbackground=TEXT, relief=tk.FLAT, padx=12, pady=12)
        self.log.pack(fill=tk.BOTH, expand=True)

    def _log(self, msg: str):
        self.log.configure(state=tk.NORMAL)
        self.log.insert(tk.END, msg + "\n")
        self.log.see(tk.END)
        self.log.configure(state=tk.DISABLED)

    def _log_clear(self):
        self.log.configure(state=tk.NORMAL)
        self.log.delete(1.0, tk.END)
        self.log.configure(state=tk.DISABLED)

    def _show_progress(self, indeterminate: bool = False, label: str = ""):
        self.progress_frame.pack(fill=tk.X)
        if indeterminate:
            self.progress.configure(mode="indeterminate", maximum=100)
            self.progress.start(8)
        else:
            self.progress.stop()
            self.progress.configure(mode="determinate", value=0)
        self.progress_label.configure(text=label)
        self.status_var.set(label or "Working…")
        self.root.update_idletasks()

    def _hide_progress(self):
        self.progress.stop()
        self.progress_frame.pack_forget()
        self.status_var.set("Ready")

    def _set_progress(self, value: float, maximum: float = 100, label: str = ""):
        self.progress.configure(mode="determinate", maximum=max(maximum, 1), value=min(value, maximum))
        if label:
            self.progress_label.configure(text=label)
        self.root.update_idletasks()

    def _ensure_work_folder(self):
        """Create work folder next to app.py if it does not exist."""
        if not WORK_FOLDER_DEFAULT.exists():
            WORK_FOLDER_DEFAULT.mkdir(parents=True)

    def _on_select_scan(self):
        path = filedialog.askdirectory(title="Select folder to scan for .ssh")
        if path:
            self.scan_root.set(path)

    def _on_select_work(self):
        path = filedialog.askdirectory(title="Select work folder (copy destination)")
        if path:
            self.work_folder.set(path)

    def _on_scan(self):
        root = self.scan_root.get().strip()
        if not root or not os.path.isdir(root):
            messagebox.showwarning("Select folder", "Please select a valid folder to scan.")
            return
        self._log_clear()
        self._show_progress(indeterminate=True, label="Scanning for .ssh folders…")
        self.root.update()
        try:
            self.ssh_folders = find_ssh_folders(Path(root))
        finally:
            self._hide_progress()
        if not self.ssh_folders:
            self._log("No .ssh folders found.")
            self.copy_btn.configure(state=tk.DISABLED)
            return
        self._log(f"Found {len(self.ssh_folders)} .ssh folder(s):\n")
        for i, p in enumerate(self.ssh_folders, 1):
            self._log(f"  {i}. {p}")
        self.copy_btn.configure(state=tk.NORMAL)
        self.status_var.set(f"Found {len(self.ssh_folders)} folder(s). Ready to copy.")

    def _on_copy(self):
        work = self.work_folder.get().strip()
        if not work:
            messagebox.showwarning("Select work folder", "Please select a work folder for copies.")
            return
        work_path = Path(work).resolve()
        if not work_path.exists():
            try:
                work_path.mkdir(parents=True)
            except OSError as e:
                messagebox.showerror("Error", f"Cannot create work folder: {e}")
                return
        if not work_path.is_dir():
            messagebox.showerror("Error", "Work path is not a directory.")
            return
        self._log_clear()
        start_index = get_next_ssh_index(work_path)
        self._log(f"Existing .ssh-N in work folder → next index: {start_index}\n")
        self._log("Copying to work folder:\n")
        total = len(self.ssh_folders)
        self._show_progress(indeterminate=False, label="Copying…")
        self.progress.configure(maximum=max(total, 1), value=0)
        for i, ssh_path in enumerate(self.ssh_folders):
            idx = start_index + i
            self._set_progress(i, maximum=total, label=f"Copying {i + 1} of {total}: {ssh_path.name}")
            self.root.update()
            try:
                dest = copy_ssh_to_work(ssh_path, work_path, idx)
                self._log(f"  {ssh_path.name} -> {dest.name}")
            except Exception as e:
                self._log(f"  ERROR: {ssh_path} -> {e}")
            self._set_progress(i + 1, maximum=total, label=f"Copied {i + 1} of {total}")
        self._hide_progress()
        self._log("\nDone.")
        self.status_var.set("Copy complete.")

    def run(self):
        self.root.mainloop()


if __name__ == "__main__":
    ScannerApp().run()
