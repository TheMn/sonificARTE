"""
sonificARTE - painting reveal, VICTORY signal and audio files (run from the Textport)
=====================================================================================

Run it from TouchDesigner's Textport, with td/sonificarte.toe open:

    exec(open(project.folder + '/scripts/setup_painting.py').read())

It builds in /project1, next to filter1 (the 4 s filter after foyer_tracker):

    victory_raw (Constant CHOP)  1 while every lane is in its inner ring, else 0
      -> victory (Lag CHOP)      the same, smoothed: VICTORY_UP_S in, VICTORY_DOWN_S out
    painting_pale, painting_vivid (Movie File In: images/dance_pale.jpg, dance_vivid.jpg)
    mask_person1..4 (Movie File In: images/masks/mask_person1..4.png)
      -> painting (GLSL TOP, shader scripts/painting_reveal.frag in painting_shader)

The shader (kept free of comments: some GLSL compilers refuse unusual characters) takes
inputs 0 pale, 1 vivid, 2..5 masks of persons 1..4, and the uniforms uLevels = filter1
s0..s3 and uVictory.x = victory. It shows mix(pale, vivid, w) with
w = max(victory, mask_i * s_i): the formula of tools/make_painting_masks.py reveal_weight.

`painting` shows the pale 1909 version. Each dancer of the team's guide (person 1 left
... person 4 right) turns vivid as the visitor in lane i walks in (filter1 s0..s3:
fully vivid in the inner ring), and the rest of the painting (the fifth dancer, sky and
hill) turns vivid at VICTORY. The masks are greyscale PNGs that anyone can repaint;
tools/make_painting_masks.py makes them and a preview.

It also points audiofilein5 (the victory track) and window1 (the projector window, made
if missing) at them, and points audiofilein1..5 at the WAVs in audio/ when they are
there (Git LFS), else keeps a file that exists, else uses the MP3.
Running it again reuses the nodes and resets their settings.

The inner ring gives s{i} = 1.0 in foyer_tracker (plateau mode), so after filter1 a
lane is "in the inner ring" once s{i} stays above INNER_RING_LEVEL.
"""

import os

PROJECT = '/project1'
INNER_RING_LEVEL = 0.85
VICTORY_UP_S = 1.5
VICTORY_DOWN_S = 3.0
PALE_FILE = 'images/dance_pale.jpg'
VIVID_FILE = 'images/dance_vivid.jpg'
MASK_FILE = 'images/masks/mask_person%d.png'
SHADER_FILE = 'scripts/painting_reveal.frag'
AUDIO = ['person1', 'person2', 'person3', 'person4', 'victory_all']   # audiofilein1..5

VICTORY_EXPR = ("1 if min(op('filter1')['s%%d' %% i] for i in range(4)) > %s else 0"
                % INNER_RING_LEVEL)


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


def fix_audio(p):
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
        print('sonificARTE: %s plays %s' % (n.name, n.par.file.eval()))


def setup_painting():
    p = op(PROJECT)                                             # noqa: F821
    f = p.op('filter1')
    if f is None:
        print('sonificARTE: filter1 not found; add foyer_tracker and its filter first')
        return
    x, y = f.nodeX + 250, f.nodeY

    raw = _node(p, constantCHOP, 'victory_raw', x, y)           # noqa: F821
    _set(raw, name0='victory')
    raw.par.value0.expr = VICTORY_EXPR
    raw.par.value0.mode = ParMode.EXPRESSION                    # noqa: F821

    lag = _node(p, lagCHOP, 'victory', x + 200, y)              # noqa: F821
    lag.inputConnectors[0].connect(raw)
    _set(lag, lag1=VICTORY_UP_S, lag2=VICTORY_DOWN_S)

    pale = _node(p, moviefileinTOP, 'painting_pale', x, y - 250)    # noqa: F821
    vivid = _node(p, moviefileinTOP, 'painting_vivid', x, y - 400)  # noqa: F821
    _set(pale, file=PALE_FILE)
    _set(vivid, file=VIVID_FILE)
    masks = []
    for i in range(1, 5):
        m = _node(p, moviefileinTOP, 'mask_person%d' % i, x, y - 400 - 150 * i)   # noqa: F821
        _set(m, file=MASK_FILE % i)
        masks.append(m)

    old = p.op('painting')
    if old is not None and old.type != 'glsl':                  # the plain cross-fade of 10 Dec
        old.destroy()
    shader = _node(p, textDAT, 'painting_shader', x + 250, y - 1000)   # noqa: F821
    with open(_abs(SHADER_FILE)) as fh:
        shader.text = fh.read()

    g = _node(p, glslTOP, 'painting', x + 250, y - 400)         # noqa: F821
    sources = [pale, vivid] + masks
    if [n.name for n in g.inputs] != [n.name for n in sources]:
        for c in list(g.inputConnectors):
            c.disconnect()
        for src in sources:                     # each connect takes the next free input
            src.outputConnectors[0].connect(g)
    _set(g, pixeldat=shader.path, format='rgba8fixed')
    _uniform(g, 0, 'uLevels', ["op('filter1')['s%d']" % i for i in range(4)])
    _uniform(g, 1, 'uVictory', ["op('victory')['victory']", '0', '0', '0'])

    track = p.op('audiofilein5')
    if track is not None:
        track.par.volume.expr = "op('victory')['victory']"
    fix_audio(p)

    window = p.op('window1') or _node(p, windowCOMP, 'window1', x + 500, y - 400)   # noqa: F821
    _set(window, winop=g.path, borders=False)

    info = _node(p, infoDAT, 'painting_info', x + 500, y - 1000)   # noqa: F821
    info.par.op = g.path
    g.cook(force=True)
    print('sonificARTE: shader compile log:\n' + info.text.strip())

    print('sonificARTE: painting set up. victory =', lag['victory'].eval() if lag.numChans else 'n/a',
          '| painting inputs:', [n.name for n in g.inputs],
          '| painting errors:', repr(g.errors() or 'none'),
          '| warnings:', repr(g.warnings() or 'none'))


setup_painting()
