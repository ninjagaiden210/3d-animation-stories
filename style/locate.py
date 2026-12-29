"""Where Blender and FFmpeg are: first what the installer downloaded (programs/), then what the computer already has."""
import glob, os, re, shutil
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
def _version(p): m = re.findall(r'(\d+)\.(\d+)', p); return tuple(map(int, m[-1])) if m else (0, 0)
def blender():
    if os.environ.get('BLENDER'): return os.environ['BLENDER']
    L = glob.glob(f'{ROOT}/programs/blender*/blender.exe') + glob.glob(f'{ROOT}/programs/blender/*/blender.exe')
    L += sorted((p for p in glob.glob(os.path.join(os.environ.get('ProgramFiles', 'C:/Program Files'), 'Blender Foundation', 'Blender *', 'blender.exe')) if _version(p) >= (5, 0)), key=_version, reverse=True)
    b = L[0] if L else shutil.which('blender')
    if not b: raise SystemExit('Blender 5 not found. Run INSTALL.bat again.')
    return b
def prepare():  # only changes this program, nothing in Windows
    """puts the installer's FFmpeg and Blender within reach of the engine"""
    d = [os.path.dirname(p) for p in glob.glob(f'{ROOT}/programs/ffmpeg*/**/ffmpeg.exe', recursive=True)]
    if d: os.environ['PATH'] = d[0] + os.pathsep + os.environ['PATH']
    os.environ['BLENDER'] = blender(); os.environ['PYTHONIOENCODING'] = 'utf-8'; os.environ['PYTHONUTF8'] = '1'
