<p align="center"><img src="docs/banner.svg" alt="NUKE FILES — Right-click. Confirm. Obliterate." width="100%"></p>

<p align="center">
  <a href="https://github.com/dareon664-wq/NUKE-FILES/releases/latest/download/NukeFiles-Setup.exe"><img alt="Download Windows EXE" src="https://img.shields.io/badge/DOWNLOAD-WINDOWS%20EXE-e33140?style=for-the-badge&amp;logo=windows&amp;logoColor=white"></a>
  <a href="https://github.com/dareon664-wq/NUKE-FILES/releases"><img alt="Version 0.1.0 preview" src="https://img.shields.io/badge/VERSION-0.1.0%20PREVIEW-41414a?style=for-the-badge"></a>
</p>

**NUKE FILES** is a small Windows utility that adds permanent deletion to your File Explorer right-click menu. Choose a target, review the warning and hit the big red button. No Recycle Bin. No typing a confirmation phrase.

> [!CAUTION]
> Deletion is permanent. Try the app on disposable test files first. This is not secure overwriting and does not guarantee data cannot be recovered.

## Download & install

**[Download NukeFiles-Setup.exe](https://github.com/dareon664-wq/NUKE-FILES/releases/latest/download/NukeFiles-Setup.exe)** from GitHub Releases. Run the EXE and follow the installation wizard. No ZIP extraction or separate Python installation is needed.

![Illustration of the installer](docs/install.svg)

## See it in action

### 1. Select a target in File Explorer

Right-click a file or folder and choose **Nuke Files**. On Windows 11, you may need to select **Show more options** first.

![Illustration of the Nuke Files context menu](docs/context-menu.svg)

### 2. Review the target and press the big red button

The confirmation window displays the full path, target size, file count, available drive space and estimated free space after deletion. Folder statistics are computed on a background thread; you do not have to wait for the scan.

![Illustration of the NUKE FILES confirmation window with example statistics](docs/confirmation.svg)

Select **Cancel** to exit without deleting, or **NUKE FILES** to start permanent deletion. The app reports success or failure afterward.

*The images are original illustrative mockups based on the current implementation, not captured Windows screenshots. Values shown are examples.*

## Features

| Feature | Status |
| --- | --- |
| Right-click a file or folder | Available |
| Angular dark UI and large red confirmation button | Available |
| Permanent PowerShell deletion using literal paths | Available |
| Background size and file-count calculation | Available |
| Single-drive free-space estimate | Available |
| Per-user installation and uninstallation | Available |
| Grouped Ctrl/Shift multi-selection in Explorer | Planned |

The app already accepts multiple explicit paths on the command line. The Explorer menu currently supports single selection only; grouped selection requires additional shell integration.

## How it works

The installer registers a per-user Explorer command. Windows passes the selected path to the packaged PySide6 application. After explicit confirmation, the app invokes PowerShell without elevation using literal paths, with recursive removal for folders. Size scanning stops when deletion starts.

Drive roots and common system locations are blocked, and top-level reparse points are refused. These checks are not a security boundary. Deletion can be partial on error. Logical file size may differ from actual reclaimed disk space.

## Build from source

Requires Windows and Python 3.12.

```powershell
pip install -r requirements.txt
python -m unittest discover -s tests
python nuke_files.py "C:\Path\To\DisposableTestFolder"
```

The [Windows build workflow](.github/workflows/windows.yml) packages the app with PyInstaller and Inno Setup and publishes the standalone installer to [Releases](https://github.com/dareon664-wq/NUKE-FILES/releases).

## Uninstall

Use Windows Settings → Apps → Installed apps → NUKE FILES → Uninstall. The installer removes its Explorer registration.

**Preview status:** the Windows automated build has succeeded; manual Windows testing has not yet been verified.
