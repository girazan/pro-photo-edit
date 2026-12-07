# Optional tools

The bundled scripts need only Python 3 and Pillow (`pip install pillow`, in a venv if the system Python is managed).
`python3 -I scripts/doctor.py` prints what this machine has, what each missing tool adds and its install command; it
never installs. Reach for these only when a task needs them, and ask the owner before installing anything.

| Tool | Adds | Install |
|---|---|---|
| G'MIC | film looks, LUTs (.cube), denoise, dehaze, 500+ filters | nix: `nix shell nixpkgs#gmic` · macOS: `brew install gmic` · Debian/Ubuntu: `sudo apt install gmic` · Windows: installer from gmic.eu |
| darktable-cli | apply one hand-made grade (a style / .xmp) to a whole set; RAW files | nix: `nix shell nixpkgs#darktable` · macOS: `brew install --cask darktable` · apt: `sudo apt install darktable` · Windows: `winget install darktable.darktable` |
| OpenCV | automatic line and face finding, inpainting | `pip install opencv-python-headless` (venv) |
| Real-ESRGAN | AI upscaling | nix: `nix shell nixpkgs#realesrgan-ncnn-vulkan` · others: release binaries on GitHub (xinntao/Real-ESRGAN-ncnn-vulkan) |
| exiftool | copy dates and camera data between files | nix: `nix shell nixpkgs#exiftool` · `brew install exiftool` · `sudo apt install libimage-exiftool-perl` |

## Install rules
1. Check first with `doctor.py` (or `command -v gmic`, `python3 -c "import cv2"`). Use what is there.
2. Missing: tell the owner what the tool adds for this task and the one command for their system; wait for yes.
3. Run it yourself only if it needs no admin rights (nix shell, brew, pip in a venv). A `sudo`, admin or GUI
   installer command goes to the owner to run.
4. A tool that stays missing skips its step with a note; the base edit never depends on it.
