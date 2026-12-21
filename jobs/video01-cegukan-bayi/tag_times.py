import sys, os
_scene = os.path.abspath(sys.argv[1]); __file__ = _scene
sys.argv = [_scene, 'none', '270', '480', '4', '/tmp/tagt']
exec(open(_scene, encoding='utf8').read().replace('\nrender_main()', '\n'))
for o in sorted([o for o in bpy.data.objects if o.name.startswith(('TAG_', 'FX_med', 'FX_check')) and o.parent is None], key=lambda o: o.name):
    vis = []
    for f in range(1, LAST + 1):
        sc.frame_set(f); vis.append(o.scale[0] > 0.5)
    if any(vis):
        a = vis.index(True); b = len(vis) - 1 - vis[::-1].index(True)
        print(f'{o.name:14s} {a / FPS:6.2f} - {b / FPS:6.2f}  shown {(b - a) / FPS:4.2f} s')
