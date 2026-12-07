"""Report what this machine has for photo-edit; never installs anything.

Usage: python3 -I doctor.py
Prints Python and Pillow versions, the OS and package manager, and for each optional tool whether it is present.
For a missing tool it prints what the tool adds and the one install command for this system (the table in
references/tools.md). Ask the owner before running any of them.
If PHOTO_EDIT_PYTHON names an interpreter (a venv's python3), it is also checked for cv2 and numpy, which heal.py needs.
"""
import os, sys, shutil, platform, subprocess, importlib.util

VENV_PY = 'python3 -m venv ~/.venvs/photo && ~/.venvs/photo/bin/pip install opencv-python-headless numpy'
NIX_PY = ("nix build --impure --expr 'let pkgs = import (builtins.getFlake \"nixpkgs\") {}; in pkgs.python3.withPackages "
          "(p: [p.opencv4 p.pillow p.numpy])' -o ~/.local/share/pro-photo-edit/python")

TOOLS = [
    ('gmic', 'bin', 'film looks, LUTs (.cube), denoise, dehaze',
     {'nix': 'nix shell nixpkgs#gmic', 'brew': 'brew install gmic', 'apt': 'sudo apt install gmic', 'winget': 'download the installer from gmic.eu'}),
    ('darktable-cli', 'bin', 'one hand-made grade applied to a whole set; RAW files',
     {'nix': 'nix shell nixpkgs#darktable', 'brew': 'brew install --cask darktable', 'apt': 'sudo apt install darktable', 'winget': 'winget install darktable.darktable'}),
    ('cv2', 'py', 'automatic line and face finding, inpainting (the fix for objects patch cannot hide)',
     {'nix': NIX_PY, 'any': VENV_PY}),
    ('realesrgan-ncnn-vulkan', 'bin', 'AI upscaling',
     {'nix': 'nix shell nixpkgs#realesrgan-ncnn-vulkan', 'any': 'release binary from github.com/xinntao/Real-ESRGAN-ncnn-vulkan'}),
    ('exiftool', 'bin', 'copy dates and camera data between files',
     {'nix': 'nix shell nixpkgs#exiftool', 'brew': 'brew install exiftool', 'apt': 'sudo apt install libimage-exiftool-perl', 'winget': 'winget install OliverBetz.ExifTool'}),
]

def manager():
    if sys.platform == 'win32': return 'winget', 'Windows'
    if sys.platform == 'darwin': return 'brew', 'macOS'
    if shutil.which('nix') and (shutil.which('nixos-version') or shutil.which('nix-env')): return 'nix', 'Linux (nix)'
    if shutil.which('apt'): return 'apt', 'Linux (apt)'
    return 'any', 'Linux'

def check_interpreter(mgr):
    py = os.environ.get('PHOTO_EDIT_PYTHON')
    if not py: return
    if not (os.path.isfile(py) and os.access(py, os.X_OK)):
        print(f'PHOTO_EDIT_PYTHON={py}: not found or not executable')
        return
    env = {k: v for k, v in os.environ.items() if k != 'LD_LIBRARY_PATH'}
    missing = []
    for mod in ('cv2', 'numpy'):
        r = subprocess.run([py, '-I', '-c', f'import {mod}'], capture_output=True, text=True, env=env)
        print(f'PHOTO_EDIT_PYTHON {mod}: ' + ('present' if r.returncode == 0 else 'missing'))
        if r.returncode: missing.append(mod)
    if missing:
        print('    install: ' + (NIX_PY if mgr == 'nix' else VENV_PY))
        if mgr == 'nix': print('    run with: env -u LD_LIBRARY_PATH ~/.local/share/pro-photo-edit/python/bin/python3 (a stray LD_LIBRARY_PATH can break the cv2 import)')

def main():
    mgr, osname = manager()
    print(f'Python {platform.python_version()}  ({sys.executable})')
    try:
        import PIL; print(f'Pillow {PIL.__version__}  ok')
    except ImportError:
        print('Pillow missing: the scripts need it (pip install pillow, in a venv)')
    print(f'System {osname}, package manager: {mgr}')
    for name, kind, adds, cmds in TOOLS:
        ok = importlib.util.find_spec(name) is not None if kind == 'py' else shutil.which(name) is not None
        if ok: print(f'{name}: present'); continue
        cmd = cmds.get(mgr) or cmds.get('any') or next(iter(cmds.values()))
        print(f'{name}: missing. Adds: {adds}.\n    install: {cmd}')
    check_interpreter(mgr)
    print('Nothing was installed. The base scripts need only Python and Pillow.')

main()
