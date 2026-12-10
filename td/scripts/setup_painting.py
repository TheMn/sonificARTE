"""
sonificARTE - painting cross-fade and the VICTORY signal (run once from the Textport)
=====================================================================================

Run it from TouchDesigner's Textport, with td/sonificarte.toe open:

    exec(open(project.folder + '/scripts/setup_painting.py').read())

It builds in /project1, next to filter1 (the 4 s filter after foyer_tracker):

    victory_raw (Constant CHOP)  1 while every lane is in its inner ring, else 0
      -> victory (Lag CHOP)      the same, smoothed: VICTORY_UP_S in, VICTORY_DOWN_S out
    painting_pale, painting_vivid (Movie File In TOPs: images/dance_pale.jpg, dance_vivid.jpg)
      -> painting (Cross TOP)    Cross = victory: 0 = pale (1909), 1 = vivid (1910)

and points audiofilein5 (the victory track) and window1 (the projector window) at them.
Running it again reuses the nodes and resets their settings.

The inner ring gives s{i} = 1.0 in foyer_tracker (plateau mode), so after filter1 a
lane is "in the inner ring" once s{i} stays above INNER_RING_LEVEL.
"""

PROJECT = '/project1'
INNER_RING_LEVEL = 0.85
VICTORY_UP_S = 1.5
VICTORY_DOWN_S = 3.0
PALE_FILE = 'images/dance_pale.jpg'
VIVID_FILE = 'images/dance_vivid.jpg'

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

    lag = _node(p, lagCHOP, 'victory', x + 200, y)              # noqa: F821
    lag.inputConnectors[0].connect(raw)
    _set(lag, lag1=VICTORY_UP_S, lag2=VICTORY_DOWN_S)

    pale = _node(p, moviefileinTOP, 'painting_pale', x, y - 250)    # noqa: F821
    vivid = _node(p, moviefileinTOP, 'painting_vivid', x, y - 450)  # noqa: F821
    _set(pale, file=PALE_FILE)
    _set(vivid, file=VIVID_FILE)

    cross = _node(p, crossTOP, 'painting', x + 250, y - 350)    # noqa: F821
    cross.inputConnectors[0].connect(pale)
    cross.inputConnectors[1].connect(vivid)
    cross.par.cross.expr = "op('victory')['victory']"

    track = p.op('audiofilein5')
    if track is not None:
        track.par.volume.expr = "op('victory')['victory']"

    window = p.op('window1')
    if window is not None:
        _set(window, winop=cross.path)
    else:
        print('sonificARTE: no window1; make a Window COMP with Operator = painting')

    print('sonificARTE: painting set up. victory =', lag['victory'].eval() if lag.numChans else 'n/a',
          '| painting errors:', repr(cross.errors() or 'none'))


setup_painting()
