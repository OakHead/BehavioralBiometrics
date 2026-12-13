"""Build the windowed, single-file Windows app. No local data goes into this build."""
import argparse
from pathlib import Path
import subprocess
import sys

from PIL import Image

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT/'desktop'))
from branding import APP_NAME, VERSION, LOGO


def version_info():
    version = tuple(int(n) for n in VERSION.split('.')) + (0,)
    fields = {
        'FileDescription': APP_NAME, 'FileVersion': VERSION, 'InternalName': 'BehavioralGuard',
        'OriginalFilename': APP_NAME+'.exe', 'ProductName': APP_NAME, 'ProductVersion': VERSION,
    }
    pairs = ',\n'.join(f'StringStruct({k!r}, {v!r})' for k, v in fields.items())
    return f"""VSVersionInfo(
      ffi=FixedFileInfo(filevers={version}, prodvers={version}, mask=0x3f, flags=0,
          OS=0x40004, fileType=1, subtype=0, date=(0,0)),
      kids=[StringFileInfo([StringTable('040904B0', [{pairs}])]),
            VarFileInfo([VarStruct('Translation', [1033, 1200])])])
"""


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--output', type=Path, default=ROOT/'dist')
    parser.add_argument('--build', type=Path, default=ROOT/'build'/'windows')
    args = parser.parse_args()
    if sys.platform != 'win32' or sys.version_info[:2] != (3, 12) or sys.maxsize <= 2**32:
        parser.error('Use 64-bit Python 3.12 on Windows.')
    build, output = args.build.resolve(), args.output.resolve()
    build.mkdir(exist_ok=True, parents=True)
    output.mkdir(exist_ok=True, parents=True)
    icon, info = build/'guard.ico', build/'version.txt'
    with Image.open(LOGO) as source:
        source.convert('RGBA').save(icon, sizes=[(s,s) for s in (16,20,24,32,40,48,64,96,128,256)])
    info.write_text(version_info(), encoding='utf-8')
    # app is loaded in the splash screen's background thread via importlib.
    subprocess.run([sys.executable, '-m', 'PyInstaller', '--onefile', '--windowed', '--noupx',
        '--name', APP_NAME, '--distpath', output, '--workpath', build/'cache', '--specpath', build,
        '--icon', icon, '--version-file', info, '--hidden-import', 'app',
        '--paths', ROOT/'desktop', '--add-data', str(ROOT/'assets')+':assets',
        '--exclude-module', 'pytest', '--exclude-module', 'matplotlib',
        ROOT/'desktop'/'launch.py'], check=True, cwd=ROOT)
    print('Built', output/(APP_NAME+'.exe'))


if __name__ == '__main__':
    main()
