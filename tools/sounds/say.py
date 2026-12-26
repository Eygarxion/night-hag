#!/usr/bin/env python3
"""Makes the whispered lines in takes/ (models: see tts.py). Every run sounds a little different.

A reader says something, all the voice is taken out of it so only the breath is left, and the second model
whispers the real line like that. Every line exists twice, because she is never alone in there.
"""

from speech import Speech
from tts import RATE, imitate, keep, read

EXAMPLE = (
    "Shh... Don't scream. Nobody can hear you. I am right here, under your bed. "
    'I have been here all night.'
)

# name, line, then reader and seed of the first and of the second whisper
LINES = (
    ('asleep', 'Are you asleep?', ('af_kore', 2), ('bf_lily', 2)),
    ('under', "I'm under your bed.", ('bf_lily', 2), ('af_kore', 2)),
    ('down', "Don't look down.", ('bf_isabella', 2), ('af_kore', 2)),
    ('heart', 'I can hear your heart.', ('bf_lily', 2), ('af_nicole', 2)),
    ('scream', "Don't scream.", ('af_nicole', 3), ('bf_isabella', 3)),
    ('move', "You can't move.", ('af_kore', 2), ('af_nicole', 2)),
    ('wake', "You won't wake up.", ('bf_isabella', 1), ('af_kore', 2)),
    ('mine', 'You belong to me.', ('bf_isabella', 4), ('af_kore', 3)),
)


def whispering(reader):
    x = Speech(read(EXAMPLE, reader, 0.85), RATE).say(pitch=0, throat=0.95, bright=2, breath=1)
    return x / abs(x).max() * 0.7


if __name__ == '__main__':
    for name, text, *takes in LINES:
        for letter, (reader, seed) in zip('ab', takes):
            keep(f'{name}_{letter}', imitate(text, whispering(reader), seed, 0.7))
        print(name, flush=True)
