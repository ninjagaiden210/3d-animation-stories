# Saves a model without Blender's interface data, which keeps the personal folder of whoever saved it. store(path) inside Blender,
# or, to clean saved models: blender -b --factory-startup --python engine/store.py -- <folder>
import bpy, os, sys
def store(path):
    path = os.path.abspath(path); new = path[:-6] + '_new.blend'
    for i in bpy.data.images:
        if i.filepath: i.filepath = os.path.normpath(bpy.path.abspath(i.filepath))
    bpy.data.libraries.write(new, set(bpy.data.objects) | set(bpy.data.collections) | set(bpy.data.actions), path_remap='RELATIVE_ALL', compress=True); os.replace(new, path)
if __name__ == '__main__' and '--' in sys.argv and 'store.py' in ' '.join(sys.argv):
    D = sys.argv[sys.argv.index('--') + 1]
    for f in sorted(os.listdir(D)):
        if f.endswith('.blend'): bpy.ops.wm.open_mainfile(filepath=os.path.join(os.path.abspath(D), f)); store(os.path.join(D, f)); print('CLEANED', f)
