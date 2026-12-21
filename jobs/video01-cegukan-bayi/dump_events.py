# dump_events.py - run the scene in 'none' mode and print the SFX event times (video seconds) as JSON
import sys, os, json
_scene = os.path.abspath(sys.argv[1] if len(sys.argv) > 1 else 'hiccup_video.py'); _out = sys.argv[2] if len(sys.argv) > 2 else 'sfx_events.json'; __file__ = _scene
sys.argv = [_scene, 'none', '270', '480', '4', '/tmp/dump_events']
src = open(_scene, encoding='utf8').read().replace('\nrender_main()', '\n')
exec(src)
ev = {'HIC': HIC, 'SLOW': [SLOW0, SLOW1], 'shots': [0.0] + [st(n) for n in (2,4,5,6)] + [en(7)+0.2] + [st(n) for n in (9,11,12,13,14,15,16)]}
for k, v in list(globals().items()):
    if k.startswith('T_') and isinstance(v, float): ev[k] = v
ev['extra'] = {k: globals()[k] for k in ('WAVE0', 'BURSTS', 'BLINKS') if k in globals()}
ev['st'] = {n: st(n) for n in range(1, 17)}; ev['en'] = {n: en(n) for n in range(1, 17)}; ev['DUR'] = DUR; ev['OFFSET'] = OFFSET
json.dump(ev, open(_out, 'w'), indent=1); print('ok', len(ev))
