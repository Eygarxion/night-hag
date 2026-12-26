"""Reads the Blockbench project back in, so whatever was sculpted there ends up in the game."""

import json
import zlib

import numpy as np

from .kit import Cube, rot

# lighter raised parts, darker sunken ones
TONE = {
    'fold': 0.05,
    'pleat': 0.04,
    'wrinkle': 0.05,
    'skinfold': 0.04,
    'knuckle': 0.06,
    'nose': 0.04,
    'vein': -0.12,
}


def adopt(m, path):
    """Moves, removes and adds cubes until the model matches the project. New cubes are named part.material."""
    with open(path, encoding='utf-8') as f:
        data = json.load(f)
    groups = {g['uuid']: g['name'] for g in data.get('groups', [])}
    home = {}

    def walk(nodes, bone):
        for n in nodes:
            if isinstance(n, str):
                home[n] = bone
            else:
                walk(n.get('children', []), n.get('name') or groups[n['uuid']])

    walk(data['outliner'], None)
    known = {q.id: q for q in m.cubes}
    cubes = []
    for e in data['elements']:
        if e.get('type', 'cube') != 'cube':
            continue
        lo, hi = np.array(e['from'], float), np.array(e['to'], float)
        pivot = np.array(e.get('origin', (0, 0, 0)), float)
        r = rot(*e.get('rotation', (0, 0, 0)))
        center = pivot + r @ ((lo + hi) / 2 - pivot)
        q = known.get(e['uuid'])
        if q is None:
            name, mat = e['name'].rsplit('.', 1)
            seed = zlib.crc32(e['uuid'].encode()) % 9973
            part = name.rsplit('/', 1)[-1]
            q = Cube(home[e['uuid']], center, hi - lo, r, mat, seed=seed, name=e['name'], part=part)
            q.id = e['uuid']
            q.lv = TONE.get(part, 0) + (seed % 11 - 5) * 0.012
        else:
            q.bone, q.c, q.size, q.r = home[e['uuid']], center, hi - lo, r
        cubes.append(q)
    m.cubes = cubes
    m.extra = {k: data[k] for k in ('ai_used', 'ai_agents') if k in data}
