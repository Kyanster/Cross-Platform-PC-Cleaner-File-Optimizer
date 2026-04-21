import json
import os
import platform
import shutil
import tkinter as tk
from datetime import datetime
from pathlib import Path
from tkinter import messagebox, scrolledtext, ttk

try:
    from send2trash import send2trash
except ImportError:
    raise SystemExit("Please install send2trash first with: pip install send2trash")

print("App is Starting...")

SCAN_EXTENSIONS = {
    ".rar", ".zip", ".7z", ".tar", ".gz",
    ".exe", ".msi", ".pkg", ".dmg", ".bat", ".cmd",
    ".iso",
}

LOG_PATH = Path("deleted_files_log.json")

BG_MAIN = "#0f172a"
BG_CARD = "#1e293b"
BG_PANEL = "#111827"

BG_BLUE = "#2563eb"
BG_BLUE_HOVER = "#1d4ed8"
BG_GREEN = "#15803d"
BG_GREEN_HOVER = "#166534"
BG_RED = "#dc2626"
BG_RED_HOVER = "#b91c1c"
BG_GRAY = "#475569"
BG_GRAY_HOVER = "#334155"

FG_MAIN = "#f8fafc"
FG_SOFT = "#cbd5e1"
FG_DIM = "#94a3b8"

IS_MAC = platform.system() == "Darwin"
FG_BUTTON = "#111827" if IS_MAC else "#f8fafc"
FG_BUTTON_DISABLED = "#6b7280" if IS_MAC else "#cbd5e1"
BUTTON_BORDER = "#0b1220"
CARD_BORDER = "#2b3a52"
TREE_HEADER = "#243247"


def current_platform():
    system = platform.system()
    if system == "Windows":
        return "Windows"
    if system == "Darwin":
        return "macOS"
    return system


PLATFORM_NAME = current_platform()


def readable_size(size_bytes):
    size = float(size_bytes)
    for unit in ["B", "KB", "MB", "GB", "TB"]:
        if size < 1024:
            return f"{size:.2f} {unit}"
        size /= 1024
    return f"{size:.2f} PB"



def folder_size(folder_path):
    total = 0
    for root, _, files in os.walk(folder_path, topdown=True):
        for file_name in files:
            file_path = os.path.join(root, file_name)
            try:
                total += os.path.getsize(file_path)
            except Exception:
                pass
    return total



def windows_targets():
    temp = os.environ.get("TEMP", "")
    windir = os.environ.get("WINDIR", "C:\\Windows")
    possible = [temp, os.path.join(windir, "Temp")]
    return [path for path in possible if path and os.path.exists(path)]



def mac_targets():
    targets = []

    user_cache = Path.home() / "Library" / "Caches"
    if user_cache.exists():
        targets.append(str(user_cache))

    base = Path("/private/var/folders")
    if base.exists():
        try:
            for first in base.iterdir():
                if not first.is_dir():
                    continue
                for second in first.iterdir():
                    if not second.is_dir():
                        continue
                    temp_dir = second / "T"
                    cache_dir = second / "C"
                    if temp_dir.exists():
                        targets.append(str(temp_dir))
                    if cache_dir.exists():
                        targets.append(str(cache_dir))
        except Exception:
            pass

    seen = set()
    unique = []
    for path in targets:
        if path not in seen:
            unique.append(path)
            seen.add(path)
    return unique



def cleanup_targets():
    if PLATFORM_NAME == "Windows":
        return windows_targets()
    if PLATFORM_NAME == "macOS":
        return mac_targets()
    return []



def inspect_folder(folder_path):
    items = []
    total = 0

    try:
        for name in os.listdir(folder_path):
            item_path = os.path.join(folder_path, name)
            try:
                if os.path.isfile(item_path) or os.path.islink(item_path):
                    try:
                        size = os.path.getsize(item_path)
                    except Exception:
                        size = 0
                    items.append({"type": "file", "path": item_path, "size": size})
                    total += size
                elif os.path.isdir(item_path):
                    size = folder_size(item_path)
                    items.append({"type": "folder", "path": item_path, "size": size})
                    total += size
            except PermissionError:
                items.append({
                    "type": "skipped",
                    "path": item_path,
                    "size": 0,
                    "reason": "permission denied",
                })
            except Exception as exc:
                items.append({
                    "type": "skipped",
                    "path": item_path,
                    "size": 0,
                    "reason": str(exc),
                })
    except Exception as exc:
        items.append({
            "type": "error",
            "path": folder_path,
            "size": 0,
            "reason": str(exc),
        })

    return items, total



def read_log():
    if not LOG_PATH.exists():
        return []
    try:
        with open(LOG_PATH, "r", encoding="utf-8") as file:
            data = json.load(file)
        return data if isinstance(data, list) else []
    except Exception:
        return []



def write_log(entries):
    with open(LOG_PATH, "w", encoding="utf-8") as file:
        json.dump(entries, file, indent=4)



def record_deleted_file(file_name, original_path, size_bytes):
    entries = read_log()
    entries.insert(0, {
        "file_name": file_name,
        "path": original_path,
        "size_bytes": size_bytes,
        "size_readable": readable_size(size_bytes),
        "deleted_at": datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
    })
    write_log(entries)


class CleanerApp(tk.Tk):
    def __init__(self):
        super().__init__()

        self.title(f"PC cleaner - {PLATFORM_NAME}")
        self.geometry("1120x700")
        self.minsize(980, 620)
        self.configure(bg=BG_MAIN)

        style = ttk.Style()
        style.theme_use("clam")
        style.configure(
            "Treeview",
            background=BG_CARD,
            foreground=FG_MAIN,
            fieldbackground=BG_CARD,
            rowheight=30,
            bordercolor=BG_MAIN,
            borderwidth=0,
        )
        style.configure(
            "Treeview.Heading",
            background=TREE_HEADER,
            foreground=FG_MAIN,
            font=("Segoe UI", 10, "bold"),
        )
        style.map(
            "Treeview",
            background=[("selected", BG_BLUE_HOVER)],
            foreground=[("selected", "white")],
        )

        shell = tk.Frame(self, bg=BG_MAIN)
        shell.pack(fill="both", expand=True)

        self.pages = {}
        for page_class in (HomePage, CachePage, DownloadsPage, DeletedPage):
            page = page_class(shell, self)
            self.pages[page_class.__name__] = page
            page.grid(row=0, column=0, sticky="nsew")

        self.show_page("HomePage")

    def show_page(self, page_name):
        page = self.pages[page_name]
        if hasattr(page, "refresh_view"):
            page.refresh_view()
        page.tkraise()


class BasePage(tk.Frame):
    def __init__(self, parent, app):
        super().__init__(parent, bg=BG_MAIN)
        self.app = app

    def header(self, title_text):
        row = tk.Frame(self, bg=BG_MAIN)
        row.pack(fill="x", padx=20, pady=(20, 10))

        back = tk.Button(
            row,
            text="← Back",
            font=("Segoe UI", 10, "bold"),
            bg=BG_GRAY,
            fg=FG_BUTTON,
            activebackground=BG_GRAY_HOVER,
            activeforeground=FG_BUTTON,
            disabledforeground=FG_BUTTON_DISABLED,
            relief="flat",
            overrelief="flat",
            bd=0,
            highlightthickness=1,
            highlightbackground=BUTTON_BORDER,
            highlightcolor=BUTTON_BORDER,
            padx=14,
            pady=8,
            cursor="hand2",
            command=lambda: self.app.show_page("HomePage"),
        )
        back.pack(side="left")

        title = tk.Label(
            row,
            text=title_text,
            font=("Segoe UI", 21, "bold"),
            bg=BG_MAIN,
            fg=FG_MAIN,
        )
        title.pack(side="left", padx=16)

    def action_button(self, parent, text, command, bg, hover=None):
        return tk.Button(
            parent,
            text=text,
            font=("Segoe UI", 10, "bold"),
            bg=bg,
            fg=FG_BUTTON,
            activebackground=hover or bg,
            activeforeground=FG_BUTTON,
            disabledforeground=FG_BUTTON_DISABLED,
            relief="flat",
            overrelief="flat",
            bd=0,
            highlightthickness=1,
            highlightbackground=BUTTON_BORDER,
            highlightcolor=BUTTON_BORDER,
            padx=16,
            pady=9,
            cursor="hand2",
            command=command,
        )

    def stat_card(self, parent, title_text, value_text):
        card = tk.Frame(parent, bg=BG_CARD, highlightthickness=1, highlightbackground=CARD_BORDER)

        title = tk.Label(
            card,
            text=title_text,
            font=("Segoe UI", 10),
            bg=BG_CARD,
            fg=FG_DIM,
        )
        title.pack(padx=18, pady=(14, 5))

        value = tk.Label(
            card,
            text=value_text,
            font=("Segoe UI", 16, "bold"),
            bg=BG_CARD,
            fg=FG_MAIN,
        )
        value.pack(padx=18, pady=(0, 14))
        return card, value


class HomePage(BasePage):
    def __init__(self, parent, app):
        super().__init__(parent, app)

        title = tk.Label(
            self,
            text="PC cleaner",
            font=("Segoe UI", 30, "bold"),
            bg=BG_MAIN,
            fg=FG_MAIN,
        )
        title.pack(pady=(45, 10))

        subtitle = tk.Label(
            self,
            text=f"Cross-platform cleanup utility for {PLATFORM_NAME}",
            font=("Segoe UI", 12),
            bg=BG_MAIN,
            fg=FG_SOFT,
        )
        subtitle.pack(pady=(0, 30))

        cards = tk.Frame(self, bg=BG_MAIN)
        cards.pack(expand=True)

        self.menu_card(
            cards,
            "Cache Cleaner",
            f"Analyze and clean temp/cache files using {PLATFORM_NAME}-appropriate locations.",
            "Open",
            BG_GREEN,
            BG_GREEN_HOVER,
            lambda: app.show_page("CachePage"),
        ).grid(row=0, column=0, padx=18, pady=18)

        self.menu_card(
            cards,
            "Downloads Cleaner",
            "Analyze your Downloads folder for installers and archives before deleting them.",
            "Open",
            BG_BLUE,
            BG_BLUE_HOVER,
            lambda: app.show_page("DownloadsPage"),
        ).grid(row=0, column=1, padx=18, pady=18)

        self.menu_card(
            cards,
            "Recently Deleted Log",
            "Review files deleted through the app and clear the log whenever you want.",
            "Open",
            BG_GRAY,
            BG_GRAY_HOVER,
            lambda: app.show_page("DeletedPage"),
        ).grid(row=0, column=2, padx=18, pady=18)

        footer = tk.Label(
            self,
            text="Dark mode enabled",
            font=("Segoe UI", 10),
            bg=BG_MAIN,
            fg=FG_DIM,
        )
        footer.pack(pady=24)

    def menu_card(self, parent, title_text, body_text, button_text, bg, hover, command):
        card = tk.Frame(
            parent,
            bg=BG_CARD,
            width=300,
            height=245,
            highlightthickness=1,
            highlightbackground=CARD_BORDER,
        )
        card.grid_propagate(False)

        title = tk.Label(
            card,
            text=title_text,
            font=("Segoe UI", 18, "bold"),
            bg=BG_CARD,
            fg=FG_MAIN,
            wraplength=240,
            justify="center",
        )
        title.pack(pady=(28, 14))

        body = tk.Label(
            card,
            text=body_text,
            font=("Segoe UI", 10),
            bg=BG_CARD,
            fg=FG_SOFT,
            wraplength=240,
            justify="center",
        )
        body.pack(pady=(0, 22))

        button = tk.Button(
            card,
            text=button_text,
            font=("Segoe UI", 11, "bold"),
            bg=bg,
            fg=FG_BUTTON,
            activebackground=hover,
            activeforeground=FG_BUTTON,
            disabledforeground=FG_BUTTON_DISABLED,
            relief="flat",
            overrelief="flat",
            bd=0,
            highlightthickness=1,
            highlightbackground=BUTTON_BORDER,
            highlightcolor=BUTTON_BORDER,
            padx=20,
            pady=10,
            cursor="hand2",
            command=command,
        )
        button.pack()

        return card


class CachePage(BasePage):
    def __init__(self, parent, app):
        super().__init__(parent, app)
        self.header("Cache Cleaner")

        self.scan_results = []
        self.scan_total = 0

        if PLATFORM_NAME == "Windows":
            note_text = (
                "Analyze common Windows temp folders first, then choose to delete the found cache items. "
                "Some items may be skipped if they are currently in use."
            )
        elif PLATFORM_NAME == "macOS":
            note_text = (
                "Analyze safer macOS temp/cache locations like ~/Library/Caches and selected "
                "/private/var/folders temp/cache folders first, then delete what was found. "
                "Some items may be skipped if they are currently in use."
            )
        else:
            note_text = "Cache cleaning is only configured for Windows and macOS in this version."

        note = tk.Label(
            self,
            text=note_text,
            font=("Segoe UI", 11),
            bg=BG_MAIN,
            fg=FG_SOFT,
            wraplength=1000,
            justify="left",
        )
        note.pack(pady=(5, 12))

        actions = tk.Frame(self, bg=BG_MAIN)
        actions.pack(pady=(0, 14))

        self.analyze_button = self.action_button(
            actions,
            "Analyze Cache Files",
            self.analyze_cache,
            BG_GREEN,
            BG_GREEN_HOVER,
        )
        self.analyze_button.pack(side="left", padx=6)

        self.delete_button = self.action_button(
            actions,
            "Delete Analyzed Cache Files",
            self.delete_cache,
            BG_RED,
            BG_RED_HOVER,
        )
        self.delete_button.pack(side="left", padx=6)
        self.delete_button.config(state="disabled")

        if PLATFORM_NAME not in {"Windows", "macOS"}:
            self.analyze_button.config(state="disabled", bg="#94a3b8")
            self.delete_button.config(state="disabled", bg="#94a3b8")

        self.log_box = scrolledtext.ScrolledText(
            self,
            wrap=tk.WORD,
            bg=BG_PANEL,
            fg=FG_MAIN,
            insertbackground=FG_MAIN,
            relief="flat",
            font=("Consolas", 10),
            height=26,
        )
        self.log_box.pack(fill="both", expand=True, padx=20, pady=20)

    def write_log(self, text):
        self.log_box.insert(tk.END, text + "\n")
        self.log_box.see(tk.END)
        self.update_idletasks()

    def analyze_cache(self):
        if PLATFORM_NAME not in {"Windows", "macOS"}:
            messagebox.showinfo(
                "Unsupported Platform",
                "Cache cleanup is currently only supported on Windows and macOS.",
            )
            return

        targets = cleanup_targets()
        if not targets:
            messagebox.showinfo("No Targets", "No cleanup folders were found for this system.")
            return

        self.log_box.delete("1.0", tk.END)
        self.scan_results = []
        self.scan_total = 0

        self.write_log(f"Analyzing cache/temp folders for {PLATFORM_NAME}...\n")

        for folder in targets:
            self.write_log(f"Scanning: {folder}")
            found_items, folder_total = inspect_folder(folder)

            for item in found_items:
                self.scan_results.append(item)

                if item["type"] == "file":
                    self.write_log(f"[FILE]   {item['path']}  ({readable_size(item['size'])})")
                elif item["type"] == "folder":
                    self.write_log(f"[FOLDER] {item['path']}  ({readable_size(item['size'])})")
                elif item["type"] == "skipped":
                    self.write_log(f"[SKIPPED] {item['path']}  ({item['reason']})")
                elif item["type"] == "error":
                    self.write_log(f"[ERROR]  {item['path']}  ({item['reason']})")

            self.scan_total += folder_total
            self.write_log("")

        deletable = sum(1 for item in self.scan_results if item["type"] in {"file", "folder"})

        self.write_log("Analysis complete.")
        self.write_log(f"Deletable items found: {deletable}")
        self.write_log(f"Estimated removable size: {readable_size(self.scan_total)}")

        if deletable > 0:
            self.delete_button.config(state="normal")
            messagebox.showinfo(
                "Analysis Complete",
                f"Found {deletable} deletable item(s).\nEstimated removable size: {readable_size(self.scan_total)}",
            )
        else:
            self.delete_button.config(state="disabled")
            messagebox.showinfo("Analysis Complete", "No deletable cache items were found.")

    def delete_cache(self):
        deletable_items = [item for item in self.scan_results if item["type"] in {"file", "folder"}]
        if not deletable_items:
            messagebox.showinfo("Nothing Analyzed", "Analyze cache files first before deleting.")
            return

        confirmed = messagebox.askyesno(
            "Confirm Cleanup",
            f"Delete {len(deletable_items)} analyzed cache item(s)?\n\nEstimated space: {readable_size(self.scan_total)}",
        )
        if not confirmed:
            return

        self.write_log("\nStarting deletion of analyzed cache items...\n")

        deleted_count = 0
        freed_space = 0

        for item in deletable_items:
            item_path = item["path"]
            size = item["size"]
            try:
                if item["type"] == "file":
                    if os.path.exists(item_path):
                        os.remove(item_path)
                        deleted_count += 1
                        freed_space += size
                        self.write_log(f"Deleted file: {item_path}")
                elif item["type"] == "folder":
                    if os.path.exists(item_path):
                        shutil.rmtree(item_path, ignore_errors=True)
                        if not os.path.exists(item_path):
                            deleted_count += 1
                            freed_space += size
                            self.write_log(f"Deleted folder: {item_path}")
            except PermissionError:
                self.write_log(f"Skipped (permission denied): {item_path}")
            except Exception as exc:
                self.write_log(f"Skipped ({exc}): {item_path}")

        self.write_log("\nCleanup complete.")
        self.write_log(f"Items removed: {deleted_count}")
        self.write_log(f"Space freed: {readable_size(freed_space)}")

        self.delete_button.config(state="disabled")
        self.scan_results = []
        self.scan_total = 0

        messagebox.showinfo(
            "Done",
            f"Cleanup complete.\n\nItems removed: {deleted_count}\nSpace freed: {readable_size(freed_space)}",
        )


class DownloadsPage(BasePage):
    def __init__(self, parent, app):
        super().__init__(parent, app)
        self.header("Downloads Cleaner")

        self.downloads_path = Path.home() / "Downloads"
        self.matches = []

        note = tk.Label(
            self,
            text="Analyze your Downloads folder first, then choose which installer/archive files to send to the Recycle Bin.",
            font=("Segoe UI", 11),
            bg=BG_MAIN,
            fg=FG_SOFT,
        )
        note.pack(pady=(5, 10))

        stats = tk.Frame(self, bg=BG_MAIN)
        stats.pack(fill="x", padx=20, pady=(0, 12))

        files_card, self.files_value = self.stat_card(stats, "Files Found", "0")
        files_card.pack(side="left", padx=(0, 10), fill="x", expand=True)

        size_card, self.size_value = self.stat_card(stats, "Total Size", "0 B")
        size_card.pack(side="left", padx=10, fill="x", expand=True)

        status_card, self.status_value = self.stat_card(stats, "Status", "Not analyzed")
        status_card.pack(side="left", padx=(10, 0), fill="x", expand=True)

        actions = tk.Frame(self, bg=BG_MAIN)
        actions.pack(fill="x", padx=20, pady=8)

        self.action_button(actions, "Analyze Downloads", self.analyze_downloads, BG_BLUE, BG_BLUE_HOVER).pack(side="left", padx=5)
        self.action_button(actions, "Delete Selected", self.delete_selected, BG_RED, BG_RED_HOVER).pack(side="left", padx=5)
        self.action_button(actions, "Select All", self.select_all, BG_GRAY, BG_GRAY_HOVER).pack(side="left", padx=5)
        self.action_button(actions, "Clear Selection", self.clear_selection, BG_GRAY, BG_GRAY_HOVER).pack(side="left", padx=5)

        columns = ("select", "name", "ext", "size", "path")
        self.tree = ttk.Treeview(self, columns=columns, show="headings", height=18)
        self.tree.heading("select", text="Select")
        self.tree.heading("name", text="File Name")
        self.tree.heading("ext", text="Extension")
        self.tree.heading("size", text="Size")
        self.tree.heading("path", text="Path")

        self.tree.column("select", width=70, anchor="center")
        self.tree.column("name", width=220)
        self.tree.column("ext", width=90, anchor="center")
        self.tree.column("size", width=110, anchor="center")
        self.tree.column("path", width=500)

        self.tree.pack(fill="both", expand=True, padx=20, pady=10)
        self.tree.bind("<Double-1>", self.toggle_row)

        self.status_label = tk.Label(
            self,
            text="Ready.",
            font=("Segoe UI", 10),
            bg=BG_MAIN,
            fg=FG_DIM,
            anchor="w",
        )
        self.status_label.pack(fill="x", padx=20, pady=(0, 14))

    def refresh_view(self):
        pass

    def analyze_downloads(self):
        self.tree.delete(*self.tree.get_children())
        self.matches.clear()

        if not self.downloads_path.exists():
            messagebox.showerror("Error", f"Downloads folder not found:\n{self.downloads_path}")
            return

        count = 0
        total = 0

        for root, _, files in os.walk(self.downloads_path):
            for file_name in files:
                file_path = Path(root) / file_name
                ext = file_path.suffix.lower()
                if ext in SCAN_EXTENSIONS:
                    try:
                        size = file_path.stat().st_size
                    except Exception:
                        size = 0

                    self.matches.append({
                        "name": file_name,
                        "ext": ext,
                        "size": size,
                        "path": str(file_path),
                    })

                    self.tree.insert(
                        "",
                        tk.END,
                        values=("No", file_name, ext, readable_size(size), str(file_path)),
                    )
                    count += 1
                    total += size

        self.files_value.config(text=str(count))
        self.size_value.config(text=readable_size(total))
        self.status_value.config(text="Analyzed")
        self.status_label.config(
            text=f"Analysis complete. Found {count} matching files totaling {readable_size(total)}."
        )

    def toggle_row(self, event):
        row_id = self.tree.identify_row(event.y)
        if not row_id:
            return
        values = list(self.tree.item(row_id, "values"))
        values[0] = "Yes" if values[0] == "No" else "No"
        self.tree.item(row_id, values=values)

    def select_all(self):
        for row_id in self.tree.get_children():
            values = list(self.tree.item(row_id, "values"))
            values[0] = "Yes"
            self.tree.item(row_id, values=values)

    def clear_selection(self):
        for row_id in self.tree.get_children():
            values = list(self.tree.item(row_id, "values"))
            values[0] = "No"
            self.tree.item(row_id, values=values)

    def delete_selected(self):
        selected = []
        for row_id in self.tree.get_children():
            values = self.tree.item(row_id, "values")
            if values[0] == "Yes":
                selected.append({
                    "tree_id": row_id,
                    "name": values[1],
                    "ext": values[2],
                    "size_text": values[3],
                    "path": values[4],
                })

        if not selected:
            messagebox.showinfo("No Selection", "No files selected.")
            return

        total = 0
        for item in selected:
            try:
                total += Path(item["path"]).stat().st_size
            except Exception:
                pass

        confirmed = messagebox.askyesno(
            "Confirm Delete",
            f"Send {len(selected)} selected file(s) to the Recycle Bin?\n\nEstimated space: {readable_size(total)}",
        )
        if not confirmed:
            return

        deleted_count = 0
        failed_count = 0
        deleted_total = 0

        for item in selected:
            try:
                size_bytes = 0
                try:
                    size_bytes = Path(item["path"]).stat().st_size
                except Exception:
                    pass

                send2trash(item["path"])
                self.tree.delete(item["tree_id"])
                record_deleted_file(item["name"], item["path"], size_bytes)

                deleted_count += 1
                deleted_total += size_bytes
            except Exception:
                failed_count += 1

        self.status_label.config(
            text=f"Deleted {deleted_count} file(s). Failed: {failed_count}. Freed up about {readable_size(deleted_total)}."
        )
        self.status_value.config(text="Delete complete")

        messagebox.showinfo(
            "Finished",
            f"Deleted {deleted_count} file(s) to Recycle Bin.\nFailed: {failed_count}\nEstimated space removed: {readable_size(deleted_total)}",
        )


class DeletedPage(BasePage):
    def __init__(self, parent, app):
        super().__init__(parent, app)
        self.header("Recently Deleted Log")

        note = tk.Label(
            self,
            text="This log tracks files deleted through the app. Clearing the log does not restore files from the Recycle Bin.",
            font=("Segoe UI", 11),
            bg=BG_MAIN,
            fg=FG_SOFT,
        )
        note.pack(pady=(5, 10))

        actions = tk.Frame(self, bg=BG_MAIN)
        actions.pack(fill="x", padx=20, pady=(0, 10))

        self.action_button(actions, "Refresh Log", self.refresh_view, BG_BLUE, BG_BLUE_HOVER).pack(side="left", padx=5)
        self.action_button(actions, "Clear Log", self.clear_log, BG_RED, BG_RED_HOVER).pack(side="left", padx=5)

        columns = ("file_name", "size", "deleted_at", "path")
        self.tree = ttk.Treeview(self, columns=columns, show="headings", height=22)
        self.tree.heading("file_name", text="File Name")
        self.tree.heading("size", text="Size")
        self.tree.heading("deleted_at", text="Deleted At")
        self.tree.heading("path", text="Original Path")

        self.tree.column("file_name", width=220)
        self.tree.column("size", width=100, anchor="center")
        self.tree.column("deleted_at", width=170, anchor="center")
        self.tree.column("path", width=540)
        self.tree.pack(fill="both", expand=True, padx=20, pady=10)

        self.status_label = tk.Label(
            self,
            text="Ready.",
            font=("Segoe UI", 10),
            bg=BG_MAIN,
            fg=FG_DIM,
            anchor="w",
        )
        self.status_label.pack(fill="x", padx=20, pady=(0, 14))

    def refresh_view(self):
        self.tree.delete(*self.tree.get_children())
        entries = read_log()
        for entry in entries:
            self.tree.insert(
                "",
                tk.END,
                values=(
                    entry.get("file_name", ""),
                    entry.get("size_readable", ""),
                    entry.get("deleted_at", ""),
                    entry.get("path", ""),
                ),
            )
        suffix = "y" if len(entries) == 1 else "ies"
        self.status_label.config(text=f"Loaded {len(entries)} log entr{suffix}.")

    def clear_log(self):
        if not LOG_PATH.exists():
            messagebox.showinfo("No Log", "There is no log file to clear.")
            return

        confirmed = messagebox.askyesno(
            "Confirm Clear",
            "Clear the recently deleted log?\n\nThis only clears the log inside the app.",
        )
        if not confirmed:
            return

        write_log([])
        self.refresh_view()
        messagebox.showinfo("Cleared", "Deleted log cleared.")


if __name__ == "__main__":
    app = CleanerApp()
    app.mainloop()
