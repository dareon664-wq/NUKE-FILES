# ☢ NUKE FILES

A nuclear-themed Windows utility for permanent deletion of explicitly selected files and folders. No Recycle Bin, no undo. This is not secure overwriting.

## Preview build (0.1.0)

- Angular dark confirmation window with a big red NUKE FILES button.
- Background size and file-count scanning; deletion never waits for the scan.
- Estimated free space on a single drive.
- PowerShell Remove-Item with literal paths, no elevation, explicit confirmation.
- Per-user Inno Setup installation and removal.

The application accepts multiple explicit paths on its command line. The initial Explorer registration deliberately permits single selection only: reliable grouped Ctrl/Shift selection needs a selection-aware shell integration, not one dialog per file. This is not yet implemented.

## Build / install

Download NukeFiles-Setup.exe directly from the [Releases page](https://github.com/dareon664-wq/NUKE-FILES/releases). No ZIP extraction is required. Run the installer. On Windows 11 look under Show more options.

For development: install Python 3.12, run pip install -r requirements.txt, then python nuke_files.py followed by one or more absolute test paths.

## Safety and limitations

Deletion is permanent and can be partial on error. Use disposable test data first. Drive roots and common system directories are blocked; top-level reparse points are refused. The implementation is not a security boundary. Disk-space estimates use logical file sizes and can differ from actual reclaimed bytes. No administrator escalation. This preview has not been manually tested on Windows.
