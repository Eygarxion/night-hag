#!/usr/bin/env python3
"""Regenerates the texture, animations and game files (numpy, scipy, pillow, a C compiler).

hag_model.py makes the rough body, everything finer is sculpted in blockbench/night_hag.bbmodel and read from there.
"""

import json
import os

import numpy as np
from PIL import Image

import bed_scene
import hag_anims
import hag_model
from kit import anim, kit, paint, project, strands

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
PROJECT = os.path.join(ROOT, 'blockbench/night_hag.bbmodel')
RES = os.path.join(ROOT, 'src/main/resources/assets/nighthag')


def dump(path, obj):
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with open(path, 'w', encoding='utf-8') as f:
        json.dump(obj, f, separators=(',', ':'))


def build():
    m = hag_model.build()
    m.name_cubes()
    if os.path.exists(PROJECT):
        project.adopt(m, PROJECT)
    kit.apart(m)
    paint.hidden_faces(m)
    m.pack(128, 128)
    img, glow, ctx = paint.paint(m, hook=hag_model.details)
    return m, img, glow, fade(img, ctx), hag_anims.bake(anim.Rig(m))


def swing(m, clips):
    """In the order the game plays them, so the hair is where the clip before left it."""
    bed = [[*c, *h, *turn] for c, h, turn in ((c, h, (t[0, 0], -t[0, 2])) for c, h, t in bed_scene.BLOCKS)]
    by = {c.name: c for c in clips}
    for row in (('reach', 'hold', 'emerge', 'scream'), ('burst', 'throw'), ('snatch',)):
        sim = None
        for name in row:
            sim = strands.record(m, by[name], bed, sim)
    # under the bed nobody sees it
    by['reach'].swinging = by['hold'].swinging = {}
    for name in ('idle', 'run', 'vanish', 'appear', 'death'):
        strands.record(m, by[name])


def fade(img, ctx):
    """The alpha says in which order the pixels go when the dark takes her: in patches with ragged edges."""
    t = ctx['T']
    p = t['pb']
    v = paint.fbm(p * 0.30 + 5.0, 2) + 0.16 * paint.noise(p * 2.6) - 0.006 * p[:, 1]
    order = np.empty(len(v))
    order[np.argsort(v)] = np.linspace(4, 255, len(v))
    out = np.zeros_like(img)
    out[t['py'], t['px'], 3] = order
    out[img[..., 3] == 0] = 0
    return out


def loose(m):
    """What Strands.java needs to swing hair and cloth: the chains, what they slide over, and the bed."""
    r = lambda v: [round(float(x), 4) for x in v]
    return {
        'strands': [
            {
                'bones': s.bones,
                'root': r(s.root),
                'out': r(s.out),
                'start': r(s.start),
                'length': s.length,
                'radius': s.radius,
                'bend': s.bend,
                'fold': round(s.fold, 2),
            }
            for s in m.strands
        ],
        'body': [{'bone': b, 'from': r(p), 'to': r(q), 'radius': k} for b, p, q, k in m.bodies],
        'bed': [{'center': r(c), 'half': r(h)} for c, h, _ in bed_scene.BLOCKS],
        'bedTurn': round(bed_scene.FACING, 4),
    }


def main():
    m, img, glow, gone, clips = build()
    swing(m, clips)
    os.makedirs(RES + '/textures/entity', exist_ok=True)
    Image.fromarray(img).save(RES + '/textures/entity/night_hag.png')
    Image.fromarray(glow).save(RES + '/textures/entity/night_hag_glow.png')
    Image.fromarray(gone).save(RES + '/textures/entity/night_hag_fade.png')
    dump(RES + '/rig/night_hag.geo.json', m.geo('geometry.night_hag'))
    dump(RES + '/rig/night_hag.loose.json', loose(m))
    dump(
        RES + '/rig/night_hag.animation.json',
        {
            'format_version': '1.8.0',
            'animations': {'animation.night_hag.' + c.name: c.bedrock() for c in clips},
        },
    )
    dump(
        PROJECT,
        m.bbmodel('geometry.night_hag', [('night_hag.png', Image.fromarray(img))], clips),
    )
    print(len(m.cubes), 'cubes,', sum(len(q.faces) for q in m.cubes), 'faces,', len(clips), 'animations')


if __name__ == '__main__':
    main()
