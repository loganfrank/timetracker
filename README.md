# Timesheet Tracker

A small desktop app for tracking how long you spend on each timecode. It runs on
Windows, macOS and Linux, and needs only Python 3 with Tkinter.

![Main window with one timer running](screenshots/main.png)

*Screenshots are from Windows, with sample data.*

## Download

Get the file for your system from this repository's **Releases** page. These
builds include Python, so there is nothing else to install.

| System | File | First run |
|--------|------|-----------|
| Windows | `TimesheetTracker-windows.exe` | If SmartScreen appears, click **More info**, then **Run anyway** |
| macOS (Apple Silicon) | `TimesheetTracker-macos-apple-silicon.zip` | Unzip and open. If macOS blocks it, go to **System Settings > Privacy & Security** and click **Open Anyway** |
| macOS (Intel) | `TimesheetTracker-macos-intel.zip` | Same as above |
| Linux (x86-64) | `TimesheetTracker-linux.tar.gz` | `tar -xzf TimesheetTracker-linux.tar.gz`, then `./TimesheetTracker` |

The warnings appear because the builds are not code-signed.

## Run from source

| System  | Setup (once) | Start |
|---------|--------------|-------|
| Windows | Install Python from python.org (keep "tcl/tk" checked) | Double-click `timetracker.pyw` |
| macOS   | Install Python from python.org, or `brew install python-tk` | `python3 timetracker.pyw` |
| Linux   | `sudo apt install python3-tk` (Fedora: `sudo dnf install python3-tkinter`) | `python3 timetracker.pyw` |

`.pyw` is an ordinary Python script. The extension tells Windows not to open a
console window behind the app.

## Using it

### Track time

1. Type a timecode and press **Enter** (or click **Add timecode**).
2. Click **Start** next to the code you're working on. It turns green, and its
   name appears in the window title, so you can see it in the taskbar.
3. Click **Stop**, or start another code. Only one timer runs at a time.

The **✕** button removes a code and its time from the timesheet on screen.

### Fix hours

Click **Edit** next to a code.

![Edit box adding 8 hours to a timecode](screenshots/edit.png)

| Type   | Result |
|--------|--------|
| `7.5`  | Sets the total to 7.5 hours |
| `+8`   | Adds 8 hours, for a day you forgot to run the app |
| `-0.5` | Takes off half an hour, if you left a timer running |

### Start a new timesheet

Click **New timesheet** when a new period begins. The finished sheet is saved,
and the new one has the same timecodes at zero.

### Look at past timesheets

Pick one from the **Timesheet** list at the top. You can edit a past sheet, but
timers only run on the current one.

![A past timesheet with its Start buttons disabled](screenshots/history.png)

### Close the app

The window's **X** button only minimizes it, so timers keep running. Click
**Quit** to stop the running timer, save and exit. On macOS, Cmd+Q asks before
quitting.

## Good to know

- **Rounding**: hours show to the nearest 0.1, with halves rounding up. Exact
  seconds are stored, so rounding never accumulates. The total adds up the
  rounded values.
- **Sleep**: a running timer keeps counting while the computer is asleep.
- **Crash or power loss**: you lose about 10 seconds of timing at most.

## Your data

All timesheets are saved in `.timesheet_tracker.json` in your home folder. Copy
that file to back it up, or to move your history to another computer (Quit first).

## Changing the app

Everything is in `timetracker.pyw`. The settings at the top of the file control
where data is saved and how often it autosaves. Quit and reopen the app after
editing.

| To change | Look at |
|-----------|---------|
| Rounding | `tenths()` |
| What the Edit box accepts | `edited()` |
| Window layout | `Tracker.__init__` and `build_table()` |
| Start and stop behavior | `toggle()` and `stop()` |

## Making a release

GitHub Actions builds every download (see `.github/workflows/release.yml`).
Commit and push your changes, then push a new version tag:

```
git tag v1.0
git push origin v1.0
```

The release appears once all the builds finish. To try a build without releasing,
open the **Actions** tab, choose **Build and release** and click **Run workflow**.
The files are attached to that run.
