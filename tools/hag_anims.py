"""All clips of the Night Hag. The poses are in bed_scene.py and fight.py."""

import bed_scene
import fight
from kit.anim import Clip

UPPER = [
    'spine1',
    'spine2',
    'chest',
    'neck1',
    'neck2',
    'head',
    'jaw',
    'cheek',
    'tongue1',
    *(p + n for n in 'LR' for p in ('clav_', 'arm_', 'forearm_', 'hand_', 'th_')),
    'th_Lb',
    'th_Rb',
    *(f'f{i}_{n}{b}' for i in range(1, 5) for n in 'LR' for b in ('', 'b')),
]
ADD = ['spine2', 'chest', 'neck1', 'neck2', 'head', 'jaw', 'cheek']

# sounds that belong to a moment of the movement (see HagAnimator.java)
EVENTS = {
    'reach': [(0.15, 'scratch'), (1.42, 'taps'), (2.10, 'drag'), (4.56, 'grab')],
    'emerge': [
        (0.30, 'creak'),
        (0.63, 'slap'),
        (1.12, 'crack'),
        (1.84, 'crack'),
        (2.90, 'slap'),
        (3.12, 'slap'),
    ],
    'run': [(0.02, 'step'), (fight.RUN_T * 0.5 + 0.02, 'step')],
    'claw_right': [(0.33, 'swipe')],
    'claw_left': [(0.33, 'swipe')],
    'death': [(0.86, 'fall'), (1.98, 'fall')],
}


def bed(name, **more):
    return Clip(name, *bed_scene.CLIPS[name], blocks=bed_scene.BLOCKS, events=EVENTS.get(name, ()), **more)


def out(name, **more):
    return Clip(name, *fight.CLIPS[name], events=EVENTS.get(name, ()), **more)


def bake(rig):
    """In an order that lets every clip begin with the elbows where the one before left them."""
    bed_scene.RIG = rig
    hold = bed('hold', loop=True).bake(rig)
    reach = bed('reach').bake(rig, end=hold.first)
    emerge = bed('emerge').bake(rig, start=hold.first)
    scream = bed('scream').bake(rig, start=emerge.last)
    burst = bed('burst').bake(rig, start=hold.first)
    snatch = bed('snatch').bake(rig, end=burst.last)
    throw = bed('throw').bake(rig, start=burst.last)
    idle = out('idle', loop=True).bake(rig)
    run = out('run', loop=True, stride=fight.RUN_S).bake(rig)
    claws = [out('claw_' + side, bones=UPPER).bake(rig, start=idle.first) for side in ('right', 'left')]
    hurt = out('hurt', bones=ADD, additive=True).bake(rig)
    vanish = out('vanish').bake(rig, start=idle.first)
    appear = out('appear').bake(rig)
    death = out('death').bake(rig, start=idle.first)
    return [reach, hold, emerge, scream, burst, snatch, throw, idle, run, *claws, hurt, vanish, appear, death]
