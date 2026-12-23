#!/usr/bin/env python3
"""Timesheet Tracker: start and stop a timer for each timecode.

Run with:  python3 timetracker.pyw     (on Windows you can double-click it)
Needs only Python 3 with Tkinter. No other packages.
"""
import json
import math
import socket
import sys
import time
import tkinter as tk
from datetime import date
from pathlib import Path
from tkinter import font, messagebox, simpledialog, ttk

# Things you might want to change
DATA_FILE = Path.home() / ".timesheet_tracker.json"  # where your time is saved
AUTOSAVE_SECONDS = 10  # how often a running timer is written to disk
LOCK_PORT = 47391      # only used to stop a second copy from opening
TITLE = "Timesheet Tracker"


def tenths(seconds):
    """Seconds -> hours to the nearest tenth, halves rounding up (0.1 h = 360 s)."""
    return int(seconds / 360 + 0.5) / 10


def clock(seconds):
    """Seconds -> h:mm:ss."""
    minutes, secs = divmod(int(seconds), 60)
    hours, minutes = divmod(minutes, 60)
    return f"{hours}:{minutes:02}:{secs:02}"


def edited(seconds, text):
    """Apply what was typed in the Edit box: "7.5" sets hours, "+8" or "-0.5" adjusts."""
    text = text.strip()
    hours = float(text)  # raises ValueError if it isn't a number
    if not math.isfinite(hours):
        raise ValueError(text)
    if text.startswith(("+", "-")):
        return max(0, seconds + hours * 3600)
    return hours * 3600


def new_sheet(codes):
    return {"started": date.today().isoformat(), "ended": None,
            "seconds": dict.fromkeys(codes, 0)}


def load():
    """Return the list of timesheets, oldest first. The last one is the current one."""
    if not DATA_FILE.exists():
        return [new_sheet([])]
    data = json.loads(DATA_FILE.read_text(encoding="utf-8"))
    if isinstance(data.get("sheets"), list):
        return data["sheets"]
    # Data saved by the first version, which had no history
    return [{**new_sheet([]), "seconds": data}]


class Tracker:
    def __init__(self, root):
        self.root = root
        self.sheets = load()  # each sheet's "seconds" maps timecode -> seconds
        self.view = len(self.sheets) - 1  # which sheet is on screen
        self.running = None  # timecode being timed (always on the current sheet)
        self.started = 0.0   # when the current run began
        self.last_save = 0.0

        root.title(TITLE)
        root.resizable(False, False)
        self.bold = font.nametofont("TkDefaultFont").copy()
        self.bold.configure(weight="bold")
        ttk.Style().configure("Running.TLabel", font=self.bold, foreground="#1a7f37")

        main = ttk.Frame(root, padding=12)
        main.grid()

        history_bar = ttk.Frame(main)
        history_bar.grid(sticky="ew", pady=(0, 8))
        ttk.Label(history_bar, text="Timesheet:").pack(side="left")
        self.picker = ttk.Combobox(history_bar, state="readonly")
        self.picker.pack(side="left", fill="x", expand=True, padx=(6, 0))
        self.picker.bind("<<ComboboxSelected>>", lambda event: self.show_picked())

        add_bar = ttk.Frame(main)
        add_bar.grid(sticky="ew")
        self.entry = ttk.Entry(add_bar, width=30)
        self.entry.pack(side="left", fill="x", expand=True)
        self.entry.bind("<Return>", lambda event: self.add())
        self.entry.focus()
        ttk.Button(add_bar, text="Add timecode", command=self.add).pack(side="left", padx=(6, 0))

        self.table = ttk.Frame(main)
        self.table.grid(sticky="ew", pady=10)

        bottom = ttk.Frame(main)
        bottom.grid(sticky="ew")
        ttk.Button(bottom, text="New timesheet", command=self.start_new_sheet).pack(side="left")
        ttk.Button(bottom, text="Quit", command=self.quit).pack(side="right")
        ttk.Label(main, text="Closing the window only minimizes it. Use Quit to exit.",
                  foreground="gray").grid(pady=(8, 0))

        # The window's X button minimizes instead of closing
        root.protocol("WM_DELETE_WINDOW", root.iconify)
        if root.tk.call("tk", "windowingsystem") == "aqua":  # macOS
            root.createcommand("tk::mac::Quit", self.confirm_quit)  # Cmd+Q
            root.createcommand("tk::mac::ReopenApplication", root.deiconify)  # Dock click

        self.build_picker()
        self.build_table()
        self.tick()

    # --- timing and saving ---

    def seconds(self, sheet, code):
        total = sheet["seconds"][code]
        if sheet is self.sheets[-1] and code == self.running:
            total += max(0, time.time() - self.started)
        return total

    def save(self):
        sheets = [{**sheet, "seconds": {c: self.seconds(sheet, c) for c in sheet["seconds"]}}
                  for sheet in self.sheets]
        # Write to a temp file first so a crash can't leave a half-written data file
        temp = DATA_FILE.with_suffix(".tmp")
        temp.write_text(json.dumps({"sheets": sheets}, indent=2), encoding="utf-8")
        temp.replace(DATA_FILE)
        self.last_save = time.time()

    def stop(self):
        if self.running:
            current = self.sheets[-1]
            current["seconds"][self.running] = self.seconds(current, self.running)
            self.running = None

    # --- buttons ---

    def toggle(self, code):
        was_running = code == self.running
        self.stop()  # only one timer runs at a time
        if not was_running:
            self.running, self.started = code, time.time()
        self.save()
        self.refresh()

    def add(self):
        code = self.entry.get().strip()
        codes = self.sheets[self.view]["seconds"]
        if code and code not in codes:
            codes[code] = 0
            self.save()
            self.build_table()
        self.entry.delete(0, "end")

    def edit(self, code):
        sheet = self.sheets[self.view]
        text = simpledialog.askstring(
            TITLE,
            f"{code} is at {tenths(self.seconds(sheet, code)):.1f} h.\n\n"
            "Type a new total (7.5), or add or subtract (+8, -0.5):",
            parent=self.root)
        if text is None:  # cancelled
            return
        try:
            sheet["seconds"][code] = edited(self.seconds(sheet, code), text)
        except ValueError:
            messagebox.showerror(TITLE, f"'{text}' is not a number of hours.")
            return
        if sheet is self.sheets[-1] and code == self.running:
            self.started = time.time()  # keep timing from the new value
        self.save()
        self.refresh()

    def remove(self, code):
        if messagebox.askyesno(TITLE, f"Remove {code} and its time from this timesheet?"):
            if self.view == len(self.sheets) - 1 and code == self.running:
                self.running = None
            del self.sheets[self.view]["seconds"][code]
            self.save()
            self.build_table()

    def start_new_sheet(self):
        if messagebox.askyesno(TITLE, "Finish the current timesheet and start a new one?\n\n"
                                      "The finished one stays in the Timesheet list."):
            self.stop()
            self.sheets[-1]["ended"] = date.today().isoformat()
            self.sheets.append(new_sheet(self.sheets[-1]["seconds"]))  # same timecodes
            self.view = len(self.sheets) - 1
            self.save()
            self.build_picker()
            self.build_table()

    def quit(self):
        self.stop()
        self.save()
        self.root.destroy()

    def confirm_quit(self):
        if messagebox.askyesno(TITLE, "Quit Timesheet Tracker?"):
            self.quit()

    # --- display ---

    def build_picker(self):
        """Fill the Timesheet list, newest first."""
        self.picker["values"] = [
            f"{s['started']} to {s['ended']}" if s["ended"] else f"Current (since {s['started']})"
            for s in reversed(self.sheets)]
        self.picker.current(len(self.sheets) - 1 - self.view)

    def show_picked(self):
        self.view = len(self.sheets) - 1 - self.picker.current()
        self.build_table()

    def build_table(self):
        """Recreate the rows. Called when the list of rows changes."""
        for widget in self.table.winfo_children():
            widget.destroy()
        self.table.columnconfigure(0, weight=1)
        self.rows = {}
        codes = self.sheets[self.view]["seconds"]
        for row, code in enumerate(codes):
            name = ttk.Label(self.table, text=code)
            hours = ttk.Label(self.table, width=7, anchor="e")
            elapsed = ttk.Label(self.table, width=9, anchor="e", foreground="gray")
            button = ttk.Button(self.table, width=6, command=lambda c=code: self.toggle(c))
            edit = ttk.Button(self.table, width=5, text="Edit", command=lambda c=code: self.edit(c))
            delete = ttk.Button(self.table, width=2, text="✕", command=lambda c=code: self.remove(c))
            name.grid(row=row, column=0, sticky="w", padx=(0, 12))
            hours.grid(row=row, column=1)
            elapsed.grid(row=row, column=2, padx=(0, 8))
            button.grid(row=row, column=3, pady=2)
            edit.grid(row=row, column=4, padx=(4, 0))
            delete.grid(row=row, column=5, padx=(4, 0))
            self.rows[code] = (name, hours, elapsed, button)
        ttk.Separator(self.table).grid(row=len(codes), columnspan=6, sticky="ew", pady=4)
        ttk.Label(self.table, text="Total").grid(row=len(codes) + 1, column=0, sticky="w")
        self.total = ttk.Label(self.table, width=7, anchor="e")
        self.total.grid(row=len(codes) + 1, column=1)
        self.refresh()

    def refresh(self):
        sheet = self.sheets[self.view]
        is_current = sheet is self.sheets[-1]
        total = 0
        for code, (name, hours, elapsed, button) in self.rows.items():
            seconds = self.seconds(sheet, code)
            total += tenths(seconds)  # sum the rounded values, like your timesheet will
            running = is_current and code == self.running
            name.config(style="Running.TLabel" if running else "TLabel")
            hours.config(text=f"{tenths(seconds):.1f} h")
            elapsed.config(text=clock(seconds))
            button.config(text="Stop" if running else "Start")
            button.state(["!disabled" if is_current else "disabled"])  # no timing the past
        self.total.config(text=f"{total:.1f} h")
        # Shows the running timecode in the taskbar while minimized
        self.root.title(f"▶ {self.running} - {TITLE}" if self.running else TITLE)

    def tick(self):
        self.root.after(500, self.tick)
        if self.running:
            self.refresh()
            if time.time() - self.last_save >= AUTOSAVE_SECONDS:
                self.save()


def main():
    root = tk.Tk()
    # Two copies would overwrite each other's saved time, so allow only one
    lock = socket.socket()
    try:
        lock.bind(("127.0.0.1", LOCK_PORT))
    except OSError:
        root.withdraw()
        messagebox.showinfo(TITLE, "Already running. Check your taskbar or Dock.")
        sys.exit()
    Tracker(root)
    root.mainloop()


if __name__ == "__main__":
    main()
