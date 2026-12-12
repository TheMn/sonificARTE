"""
sonificARTE - build the whole show from the Textport: control panel, painting, audio
====================================================================================

Run it from TouchDesigner's Textport, with td/sonificarte.toe open:

    exec(open(project.folder + '/scripts/setup_show.py').read())

Running it again rebuilds everything and puts the control panel back to its defaults
(every person on the camera).

THE CONTROL PANEL: one node, /project1/control
----------------------------------------------
Click `control` and use its parameters (the "Control" page). Everything in the show
listens to it, so nothing else has to be touched during the event.

  Person 1..4 source    Camera: the lane follows foyer_tracker (filter1 s0..s3).
                        Manual: the lane follows "Person N position"; the camera is ignored.
  Person 1..4 position  Away / Outer ring / Middle ring / Inner ring (used in Manual only).
  Victory               Auto: when all 4 lanes are in their inner ring (camera or manual).
                        Force on / Force off: whatever the lanes do.
  Master volume         0..1, on audiodevout1.  0 = silence.
  All camera / All manual   set the four sources at once.
  Resync music          restarts the five tracks together (if they drift apart).
  Open / Close projector    window1, showing `painting`.

The "Levels" page holds the numbers: the manual ring levels (as measured with
foyer_tracker in the room), the inner-ring threshold for VICTORY, and the fade times.

Inside `control`:  levels (s0..s3 chosen per person) -> smooth (Lag)
                   victory_raw (the rule)             -> victory (Lag)
                   -> out (s0, s1, s2, s3, victory): what the rest of the show reads.

WHO READS control/out
---------------------
  audiofilein1..4 volume = s0..s3     audiofilein5 volume = victory
  painting (GLSL TOP): uLevels = s0..s3, uVictory = victory
  audiodevout1 volume = Master volume

THE PAINTING
------------
  painting_pale, painting_vivid (images/dance_pale.jpg, dance_vivid.jpg)
  painting_masks (images/masks/masks.png: the 4 dancer masks packed 2x2)
    -> painting (GLSL TOP, scripts/painting_reveal.frag copied into painting_shader)
Each dancer turns vivid as their lane's level rises; VICTORY turns the rest vivid.

The audio files: audiofilein1..5 play the WAVs in audio/ when they are there (Git LFS),
else keep a file that exists, else play the MP3s.
"""

import os

PROJECT = '/project1'
CAMERA = '/project1/filter1'          # foyer_tracker -> filter1 (4 s): presence, s0..s3

# Defaults of the "Levels" page.
LEVEL_OUTER = 0.45                    # measured with foyer_tracker in the room
LEVEL_MIDDLE = 0.78
LEVEL_INNER = 1.0
INNER_THRESHOLD = 0.85                # a lane is "in the inner ring" above this
SMOOTH_S = 1.0                        # fade of each lane after control
VICTORY_IN_S = 1.5
VICTORY_OUT_S = 3.0

SOURCES = [('camera', 'Camera'), ('manual', 'Manual')]
POSITIONS = [('away', 'Away (silent)'), ('outer', 'Outer ring'),
             ('middle', 'Middle ring'), ('inner', 'Inner ring')]
VICTORY_MODES = [('auto', 'Auto (all 4 in the inner ring)'), ('on', 'Force on'), ('off', 'Force off')]

PALE_FILE = 'images/dance_pale.jpg'
VIVID_FILE = 'images/dance_vivid.jpg'
MASK_FILE = 'images/masks/masks.png'      # 4 masks packed 2x2 (tools/make_painting_masks.py)
SHADER_FILE = 'scripts/painting_reveal.frag'
AUDIO = ['person1', 'person2', 'person3', 'person4', 'victory_all']   # audiofilein1..5
OUT = "op('control/out')"


# ---------------------------------------------------------------- pure (tested) part

def level_expr(lane):
    """Expression for channel s{lane} (lane 0..3) of control/levels, evaluated inside control."""
    n = lane + 1
    return ("(parent().par.Camera.eval()['s{lane}'].eval() "
            "if parent().par.Source{n}.eval() == 'camera' else "
            "[0.0, parent().par.Levelouter.eval(), parent().par.Levelmiddle.eval(), "
            "parent().par.Levelinner.eval()][parent().par.Position{n}.menuIndex])"
            ).format(lane=lane, n=n)


VICTORY_EXPR = ("(1 if parent().par.Victory.eval() == 'on' else 0 "
                "if parent().par.Victory.eval() == 'off' else "
                "int(min(op('levels')['s%d' % i].eval() for i in range(4)) "
                "> parent().par.Innerthreshold.eval()))")

PULSE_CALLBACKS = '''# sonificARTE control panel: the pulse buttons (made by scripts/setup_show.py)
# Each button catches its own errors and prints them, so a missing node never
# leaves a script error on control.


def _pulse(node, *names):
    for name in names:
        par = getattr(node.par, name, None)
        if par is not None:
            par.pulse()
            return True
    print('sonificARTE control: %s has none of %s' % (node.path, names))
    return False


def onPulse(par):
    c = par.owner
    try:
        if par.name in ('Allcamera', 'Allmanual'):
            for n in range(1, 5):
                getattr(c.par, 'Source%d' % n).val = 'camera' if par.name == 'Allcamera' else 'manual'
        elif par.name == 'Resync':
            for n in range(1, 6):
                track = op('/project1/audiofilein%d' % n)
                if track is not None:
                    _pulse(track, 'cuepulse', 'reset', 'resetpulse')
        elif par.name in ('Openwindow', 'Closewindow'):
            w = op('/project1/window1')
            if w is not None:
                _pulse(w, 'winopen' if par.name == 'Openwindow' else 'winclose')
    except Exception as e:
        print('sonificARTE control: %s failed: %r' % (par.name, e))
    return
'''


# ---------------------------------------------------------------- TouchDesigner part

def _node(parent, optype, name, x, y):
    n = parent.op(name) or parent.create(optype, name)
    n.nodeX, n.nodeY = x, y
    return n


def _set(n, **pars):
    for name, value in pars.items():
        try:
            setattr(n.par, name, value)
        except Exception as e:                                  # noqa: BLE001
            print('sonificARTE: could not set %s.%s (%s): set it by hand' % (n.name, name, e))


def _abs(path):
    return path if os.path.isabs(path) else os.path.join(project.folder, path)   # noqa: F821


def _real_file(path):
    """True for a file on disk that is not a Git LFS pointer (those are ~130 bytes)."""
    full = _abs(path)
    return bool(path) and os.path.isfile(full) and os.path.getsize(full) > 1024


def _first(group):
    """appendX() returns a ParGroup (tuple of Par) in recent TouchDesigner, a Par in older."""
    return group[0] if isinstance(group, (tuple, list)) else group


def _menu(page, name, label, items, default):
    par = _first(page.appendMenu(name, label=label))
    par.menuNames = [k for k, _ in items]
    par.menuLabels = [v for _, v in items]
    par.default = default
    par.val = default
    return par


def _float(page, name, label, value, lo, hi):
    par = _first(page.appendFloat(name, label=label))
    par.normMin, par.normMax = lo, hi
    par.default = value
    par.val = value
    return par


def build_control(p):
    c = _node(p, baseCOMP, 'control', p.op('filter1').nodeX + 250, p.op('filter1').nodeY)   # noqa: F821
    c.destroyCustomPars()
    page = c.appendCustomPage('Control')
    for n in range(1, 5):
        _menu(page, 'Source%d' % n, 'Person %d source' % n, SOURCES, 'camera')
        _menu(page, 'Position%d' % n, 'Person %d position' % n, POSITIONS, 'away')
    _menu(page, 'Victory', 'Victory', VICTORY_MODES, 'auto')
    _float(page, 'Master', 'Master volume', 1.0, 0.0, 1.0)
    for name, label in (('Allcamera', 'All camera'), ('Allmanual', 'All manual'),
                        ('Resync', 'Resync music'), ('Openwindow', 'Open projector'),
                        ('Closewindow', 'Close projector')):
        page.appendPulse(name, label=label)

    lv = c.appendCustomPage('Levels')
    _float(lv, 'Levelouter', 'Outer ring level', LEVEL_OUTER, 0.0, 1.0)
    _float(lv, 'Levelmiddle', 'Middle ring level', LEVEL_MIDDLE, 0.0, 1.0)
    _float(lv, 'Levelinner', 'Inner ring level', LEVEL_INNER, 0.0, 1.0)
    _float(lv, 'Innerthreshold', 'Inner ring threshold (victory)', INNER_THRESHOLD, 0.0, 1.0)
    _float(lv, 'Smooth', 'Lane fade (s)', SMOOTH_S, 0.0, 5.0)
    _float(lv, 'Victoryin', 'Victory fade in (s)', VICTORY_IN_S, 0.0, 10.0)
    _float(lv, 'Victoryout', 'Victory fade out (s)', VICTORY_OUT_S, 0.0, 10.0)
    cam = _first(lv.appendOP('Camera', label='Camera levels (CHOP)'))
    cam.default = CAMERA
    cam.val = CAMERA

    levels = _node(c, constantCHOP, 'levels', 0, 200)           # noqa: F821
    for lane in range(4):
        setattr(levels.par, 'name%d' % lane, 's%d' % lane)
        getattr(levels.par, 'value%d' % lane).expr = level_expr(lane)

    raw = _node(c, constantCHOP, 'victory_raw', 0, 0)           # noqa: F821
    raw.par.name0 = 'victory'
    raw.par.value0.expr = VICTORY_EXPR

    smooth = _node(c, lagCHOP, 'smooth', 200, 200)              # noqa: F821
    smooth.inputConnectors[0].connect(levels)
    vic = _node(c, lagCHOP, 'victory', 200, 0)                  # noqa: F821
    vic.inputConnectors[0].connect(raw)
    for lag, up, down in ((smooth, 'Smooth', 'Smooth'), (vic, 'Victoryin', 'Victoryout')):
        lag.par.lag1.expr = 'parent().par.%s' % up
        lag.par.lag2.expr = 'parent().par.%s' % down

    out = _node(c, constantCHOP, 'out', 400, 100)               # noqa: F821
    for i in range(4):
        setattr(out.par, 'name%d' % i, 's%d' % i)
        getattr(out.par, 'value%d' % i).expr = "op('smooth')['s%d']" % i
    out.par.name4 = 'victory'
    out.par.value4.expr = "op('victory')['victory']"

    pe = _node(c, parameterexecuteDAT, 'buttons', 0, -200)      # noqa: F821
    pe.text = PULSE_CALLBACKS
    _set(pe, op=c.path, pars='*', onpulse=True)

    _set(c, opviewer=out.path)
    c.viewer = True
    c.color = (0.9, 0.55, 0.1)
    return c


def _wire(g, sources):
    """Connect sources to g's inputs 0, 1, 2, replacing what is there.

    Some builds offer a GLSL TOP only 3 input slots, which is why the masks are one image."""
    names = [n.name for n in sources]
    if [n.name for n in g.inputs] == names:
        return True
    for i, src in enumerate(sources):
        if i >= len(g.inputConnectors):
            g.cook(force=True)
        if i >= len(g.inputConnectors):
            break
        g.inputConnectors[i].connect(src)
    for c in list(g.inputConnectors)[len(sources):]:
        c.disconnect()
    if [n.name for n in g.inputs] == names:
        return True
    print('sonificARTE: wire painting by hand, in this order: %s (now: %s)'
          % (', '.join(names), [n.name for n in g.inputs]))
    return False


def build_painting(p, x, y):
    pale = _node(p, moviefileinTOP, 'painting_pale', x, y)              # noqa: F821
    vivid = _node(p, moviefileinTOP, 'painting_vivid', x, y - 150)      # noqa: F821
    _set(pale, file=PALE_FILE)
    _set(vivid, file=VIVID_FILE)
    masks = _node(p, moviefileinTOP, 'painting_masks', x, y - 300)     # noqa: F821
    _set(masks, file=MASK_FILE)

    for i in range(1, 5):                                       # one node per mask (11 Dec)
        if p.op('mask_person%d' % i) is not None:
            p.op('mask_person%d' % i).destroy()
    old = p.op('painting')
    if old is not None and old.type != 'glsl':                  # the plain cross-fade of 10 Dec
        old.destroy()
    shader = _node(p, textDAT, 'painting_shader', x + 250, y - 750)    # noqa: F821
    with open(_abs(SHADER_FILE)) as fh:
        shader.text = fh.read()

    g = _node(p, glslTOP, 'painting', x + 250, y - 300)         # noqa: F821
    _wire(g, [pale, vivid, masks])
    _set(g, pixeldat=shader.path, format='rgba8fixed')
    _uniform(g, 0, 'uLevels', ["%s['s%d']" % (OUT, i) for i in range(4)])
    _uniform(g, 1, 'uVictory', ["%s['victory']" % OUT, '0', '0', '0'])

    info = _node(p, infoDAT, 'painting_info', x + 500, y - 750)          # noqa: F821
    info.par.op = g.path
    g.cook(force=True)
    log = info.text.strip()
    if 'ERROR' in log:
        print('sonificARTE: painting shader compile log:\n' + log)
    return g


def _uniform(g, index, name, exprs):
    """Set vector uniform `index` of a GLSL TOP: the names differ between TD versions."""
    try:
        if g.seq.vec.numBlocks < index + 1:
            g.seq.vec.numBlocks = index + 1
    except Exception:                                           # noqa: BLE001
        pass
    for par_name, par_value in (('vec%dname', 'vec%dvalue'), ('uniname%d', 'value%d')):
        if getattr(g.par, par_name % index, None) is not None:
            setattr(g.par, par_name % index, name)
            for axis, expr in zip('xyzw', exprs):
                getattr(g.par, (par_value % index) + axis).expr = expr
            return True
    print('sonificARTE: set uniform %s by hand on painting > Vectors: %s' % (name, exprs))
    return False


def build_audio(p):
    for i, stem in enumerate(AUDIO, start=1):
        n = p.op('audiofilein%d' % i)
        if n is None:
            print('sonificARTE: audiofilein%d not found' % i)
            continue
        wav, mp3 = 'audio/sonificarte_%s.wav' % stem, 'audio/sonificarte_%s.mp3' % stem
        if _real_file(wav):
            n.par.file = wav
        elif not _real_file(n.par.file.eval()):
            n.par.file = mp3
        n.par.volume.expr = "%s['%s']" % (OUT, 's%d' % (i - 1) if i <= 4 else 'victory')
        print('sonificARTE: %s plays %s' % (n.name, n.par.file.eval()))
    dev = p.op('audiodevout1')
    if dev is not None:
        dev.par.volume.expr = "op('control').par.Master"


def setup_show():
    p = op(PROJECT)                                             # noqa: F821
    if p.op('filter1') is None:
        print('sonificARTE: filter1 not found; add foyer_tracker and its 4 s filter first')
        return
    c = build_control(p)
    for old in ('victory_raw', 'victory'):                      # replaced by control (10-11 Dec)
        if p.op(old) is not None:
            p.op(old).destroy()
    g = build_painting(p, c.nodeX + 250, c.nodeY - 250)
    build_audio(p)
    window = p.op('window1') or _node(p, windowCOMP, 'window1', g.nodeX + 250, g.nodeY)   # noqa: F821
    _set(window, winop=g.path, borders=False)

    print('sonificARTE: show ready. control/out =',
          [(ch.name, round(ch.eval(), 2)) for ch in c.op('out').chans()],
          '| control errors:', repr(c.op('levels').errors() or c.op('victory_raw').errors() or 'none'),
          '| painting inputs:', [n.name for n in g.inputs],
          '| painting errors:', repr(g.errors() or 'none'))


try:
    op                                                          # noqa: F821, B018
except NameError:                                               # imported by the tests
    pass
else:
    setup_show()
