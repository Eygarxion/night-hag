<p align="center"><img src="docs/logo.png" width="256" alt="Night Hag logo"></p>

# Night Hag

*Some nights morning does not come.*

A horror mod about sleep paralysis for Minecraft 1.21.1 on NeoForge. You go to bed and cannot get up again. Something lies under your bed, and its hand is already on the blanket.

[Changelog](CHANGELOG.md)

## In-game Screenshots

<table>
  <tr>
    <td width="50%"><img src="docs/screenshots/hand.jpg" alt="A hand on the blanket"><br>A hand on the blanket</td>
    <td width="50%"><img src="docs/screenshots/bedside.jpg" alt="She leans over you"><br>She leans over you</td>
  </tr>
  <tr>
    <td width="50%"><img src="docs/screenshots/face.jpg" alt="Face to face"><br>Face to face</td>
    <td width="50%"><img src="docs/screenshots/grab.jpg" alt="You did not lie still"><br>You did not lie still</td>
  </tr>
  <tr>
    <td width="50%"><img src="docs/screenshots/fight.jpg" alt="The fight"><br>The fight</td>
    <td width="50%"><img src="docs/screenshots/disc.jpg" alt="What she leaves behind"><br>What she leaves behind</td>
  </tr>
</table>

## Features

- She comes on about every second night, and only to somebody who goes to bed. Until she is done with you the leave button of the bed does not work.
- Lie still and you will see her, but you will wake up in the morning.
- Keep trying to get up and she pulls you out of bed and throws you across the room. After that it is a fight.
- She has 75 health and long arms, and she steps out of the dark behind you when you hide from her. At sunrise she is gone.
- Kill her and one time out of four she leaves a music disc behind: "Lie Still", an old lullaby.
- Everything is seen through your own eyes. Your head turns with what happens to you, her hair and clothes swing along.
- Whispers, breath, creaking wood, screams and the song were all made for this mod.
- On a server everybody has a night of their own.

## Requirements

| | Version |
|---|---|
| Minecraft | 1.21.1 |
| NeoForge | 21.1.x (built against 21.1.268) |
| Java | 21 |

No other mods are needed. It has to be installed on the server and on the clients.

## Installation

1. Install NeoForge 21.1.x for Minecraft 1.21.1.
2. Put the jar into the `mods` folder.
3. Go to bed.

## Settings

In game: *Mods* > *Night Hag* > *Config*, or `config/nighthag-common.toml`. You can change how often she comes, how long she covers your mouth, how often you can try to get up before she throws you, her health and her damage. If the turning head makes you feel sick, switch it off there.

## Commands

Operators (permission level 2):

- `/nighthag next` makes her come the next time you go to bed.
- `/nighthag dismiss` sends every Night Hag near you away.

## Building

```
./gradlew build
```

ModDevGradle downloads Minecraft and NeoForge. The jar is written to `build/libs/`. Java 21 is required.

## Reporting bugs

Open an issue here and attach `logs/latest.log`, please.

## Credits

Made with support from AI.

The spoken and sung lines were made with [Kokoro](https://huggingface.co/hexgrad/Kokoro-82M) (Apache 2.0) and [Pocket TTS](https://github.com/kyutai-labs/pocket-tts) by Kyutai (CC BY 4.0).

## License

All rights reserved, see [LICENSE](LICENSE).
