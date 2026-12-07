"""Report what this machine has for photo-edit; never installs anything.

Usage: python3 -I doctor.py
Prints Python and Pillow versions, the OS and package manager, and for each optional tool whether it is present.
For a missing tool it prints what the tool adds and the one install command for this system (the table in
references/tools.md). Ask the owner before running any of them.
"""
import sys, shutil, platform, importlib.util

TOOLS = [
    ('gmic', 'bin', 'film looks, LUTs (.cube), denoise, dehaze',
     {'nix': 'nix shell nixpkgs#gmic', 'brew': 'brew install gmic', 'apt': 'sudo apt install gmic', 'winget': 'download the installer from gmic.eu'}),
    ('darktable-cli', 'bin', 'one hand-made grade applied to a whole set; RAW files',
     {'nix': 'nix shell nixpkgs#darktable', 'brew': 'brew install --cask darktable', 'apt': 'sudo apt install darktable', 'winget': 'winget install darktable.darktable'}),
    ('cv2', 'py', 'automatic line and face finding, inpainting (the fix for objects patch cannot hide)',
     {'any': 'python3 -m venv ~/.venvs/photo && ~/.venvs/photo/bin/pip install opencv-python-headless'}),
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
    print('Nothing was installed. The base scripts need only Python and Pillow.')

main()
