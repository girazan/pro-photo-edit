# Optional tools

The bundled scripts need only Python 3 and Pillow (`pip install pillow`, in a venv if the system Python is managed).
`python3 -I scripts/doctor.py` prints what this machine has, what each missing tool adds and its install command; it
never installs. Reach for these only when a task needs them, and ask the owner before installing anything.

| Tool | Adds | Install |
|---|---|---|
| G'MIC | film looks, LUTs (.cube), denoise, dehaze, 500+ filters | nix: `nix shell nixpkgs#gmic` · macOS: `brew install gmic` · Debian/Ubuntu: `sudo apt install gmic` · Windows: installer from gmic.eu |
| darktable-cli | apply one hand-made grade (a style / .xmp) to a whole set; RAW files | nix: `nix shell nixpkgs#darktable` · macOS: `brew install --cask darktable` · apt: `sudo apt install darktable` · Windows: `winget install darktable.darktable` |
| OpenCV + numpy | `heal.py` (inpainting), automatic line and face finding | see "OpenCV" below |
| Real-ESRGAN | AI upscaling | nix: `nix shell nixpkgs#realesrgan-ncnn-vulkan` · others: release binaries on GitHub (xinntao/Real-ESRGAN-ncnn-vulkan) |
| exiftool | copy dates and camera data between files | nix: `nix shell nixpkgs#exiftool` · `brew install exiftool` · `sudo apt install libimage-exiftool-perl` |

## OpenCV
`heal.py` needs `cv2` and `numpy`; no other script does. Generic (Linux, macOS, Windows), in a venv:

```
python3 -m venv ~/.venvs/photo && ~/.venvs/photo/bin/pip install opencv-python-headless numpy pillow
~/.venvs/photo/bin/python3 -I scripts/heal.py ...
```

NixOS: pip wheels fail there. Build a Python with the packages and run that one:

```
nix build --impure --expr 'let pkgs = import (builtins.getFlake "nixpkgs") {}; in pkgs.python3.withPackages (p: [p.opencv4 p.pillow p.numpy])' -o ~/.local/share/pro-photo-edit/python
env -u LD_LIBRARY_PATH ~/.local/share/pro-photo-edit/python/bin/python3 -I scripts/heal.py ...
```

A stray `LD_LIBRARY_PATH` can make `cv2` fail to import, so the run drops it. Set `PHOTO_EDIT_PYTHON` to that
interpreter and `doctor.py` checks it for `cv2` and `numpy`.

## Install rules
1. Check first with `doctor.py` (or `command -v gmic`, `python3 -c "import cv2"`). Use what is there.
2. Missing: tell the owner what the tool adds for this task and the one command for their system; wait for yes.
3. Run it yourself only if it needs no admin rights (nix shell, brew, pip in a venv). A `sudo`, admin or GUI
   installer command goes to the owner to run.
4. A tool that stays missing skips its step with a note; the base edit never depends on it.
