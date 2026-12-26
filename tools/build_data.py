#!/usr/bin/env python3
"""Everything that is plain JSON or a small picture."""

import json
import os
import re

import numpy as np
from PIL import Image

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
RES = ROOT + '/src/main/resources'
ASSETS = RES + '/assets/nighthag'

SOUNDS = {
    'whisper': 'Something whispers',
    'whisper_close': 'Something whispers in your ear',
    'breath': 'Something breathes on you',
    'heartbeat': 'Your heart pounds',
    'drone': 'Something is wrong',
    'riser': 'Something comes closer',
    'riser_face': 'Something comes out',
    'creak': 'The bed creaks',
    'scratch': 'Nails scratch under the bed',
    'taps': 'Fingers tap on you',
    'drag': 'A hand crawls over the blanket',
    'grab': 'A hand covers your mouth',
    'muffled': 'You struggle',
    'slap': 'A hand slaps onto the bed',
    'crack': 'Joints crack',
    'rattle': 'Night Hag rattles',
    'scream': 'Night Hag screams',
    'scream_close': 'Night Hag screams',
    'burst': 'Night Hag grabs you',
    'roar': 'Night Hag roars',
    'roar_close': 'Night Hag roars',
    'throw': 'Night Hag throws you',
    'thud': 'Body hits the ground',
    'gasp': 'You wake up gasping',
    'step': 'Bare feet',
    'swipe': 'Claws cut the air',
    'laugh': 'Night Hag laughs',
    'attack': 'Night Hag shrieks',
    'hurt': 'Night Hag hurts',
    'death': 'Night Hag dies',
    'vanish': 'Night Hag vanishes',
    'appear': 'Night Hag appears',
}
FAR = {'scream': 40, 'roar': 32, 'death': 32}


def put(path, obj):
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with open(path, 'w', encoding='utf-8') as f:
        json.dump(obj, f, indent=2)


def sounds(lang):
    files = sorted(f[:-4] for f in os.listdir(ASSETS + '/sounds'))
    out = {}
    for name, text in SOUNDS.items():
        found = [f for f in files if re.fullmatch(name + r'(_\d+)?', f)]
        extra = {'attenuation_distance': FAR[name]} if name in FAR else {}
        out[name] = {
            'subtitle': 'subtitles.nighthag.' + name,
            'sounds': [{'name': 'nighthag:' + f, **extra} for f in found],
        }
        lang['subtitles.nighthag.' + name] = text
    put(ASSETS + '/sounds.json', out)


def vignette():
    n = 256
    y, x = np.mgrid[0:n, 0:n] / (n - 1) * 2 - 1
    d = np.sqrt(x**2 + y**2)
    a = np.clip((d - 0.35) / 0.95, 0, 1) ** 1.4
    img = np.zeros((n, n, 4), np.uint8)
    img[..., 0] = 14 * a
    img[..., 3] = 255 * np.clip(a * 1.1, 0, 1)
    os.makedirs(ASSETS + '/textures/gui', exist_ok=True)
    Image.fromarray(img).save(ASSETS + '/textures/gui/vignette.png')


def main():
    lang = {
        'entity.nighthag.night_hag': 'Night Hag',
        'item.nighthag.night_hag_spawn_egg': 'Night Hag Spawn Egg',
        'commands.nighthag.next': 'The Night Hag comes the next time you go to bed',
        'commands.nighthag.none': 'There is no Night Hag around you',
        'nighthag.configuration.title': 'Night Hag Settings',
        'nighthag.configuration.section.nighthag.common.toml': 'Settings',
        'nighthag.configuration.section.nighthag.common.toml.title': 'Night Hag Settings',
        'nighthag.configuration.chance': 'Chance per night',
        'nighthag.configuration.strugglePresses': 'Tries before she throws you',
        'nighthag.configuration.holdSeconds': 'Seconds she covers your mouth',
        'nighthag.configuration.health': 'Health',
        'nighthag.configuration.attackDamage': 'Attack damage',
        'nighthag.configuration.moveCamera': 'Turn your head in bed',
    }
    sounds(lang)
    vignette()
    put(ASSETS + '/lang/en_us.json', lang)
    put(ASSETS + '/models/item/night_hag_spawn_egg.json', {'parent': 'minecraft:item/template_spawn_egg'})
    put(
        RES + '/pack.mcmeta',
        {'pack': {'description': 'Night Hag', 'pack_format': 34, 'supported_formats': [34, 48]}},
    )


if __name__ == '__main__':
    main()
