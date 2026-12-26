package com.nighthag.client;

import com.nighthag.entity.HagEntity;
import com.nighthag.entity.HagState;
import com.nighthag.registry.ModContent;
import java.util.function.Supplier;
import javax.annotation.Nullable;
import net.minecraft.client.Minecraft;
import net.minecraft.client.player.LocalPlayer;
import net.minecraft.client.resources.sounds.AbstractTickableSoundInstance;
import net.minecraft.client.resources.sounds.SimpleSoundInstance;
import net.minecraft.client.resources.sounds.SoundInstance;
import net.minecraft.sounds.SoundEvent;
import net.minecraft.sounds.SoundSource;
import net.minecraft.util.Mth;
import net.minecraft.util.RandomSource;

// What only the player in the bed can hear. Everything others hear too comes from HagEntity and HagAnimator
public final class BedSounds {

    private static HagState state = HagState.WAITING;
    private static int ticks;
    private static int heart;
    private static int nextWhisper;

    @Nullable
    private static Drone drone;

    @Nullable
    private static SoundInstance riser;

    private BedSounds() {}

    public static void tick(LocalPlayer player, @Nullable HagEntity hag) {
        if (hag == null) {
            stop();
            return;
        }
        if (drone == null) {
            drone = new Drone(player.getRandom());
            Minecraft.getInstance().getSoundManager().play(drone);
            state = HagState.WAITING;
            ticks = 0;
            nextWhisper = 45;
        }
        ticks++;
        if (hag.getState() != state) {
            state = hag.getState();
            ticks = 0;
            enter(player);
        }
        if (state == HagState.WAITING || state == HagState.HOLD) {
            if (--nextWhisper <= 0) {
                nextWhisper = 85 + player.getRandom().nextInt(50);
                play(state == HagState.HOLD ? ModContent.WHISPER_CLOSE : ModContent.WHISPER, 1);
            }
        }
        int beat = switch (state) {
            case REACH -> 26 - ticks / 10;
            case HOLD -> 15;
            case EMERGE -> 14 - ticks / 22;
            default -> 1000;
        };
        if (++heart >= beat && beat < 1000) {
            heart = 0;
            play(ModContent.HEARTBEAT, 0.75F);
        }
        drone.wanted = switch (state) {
            case WAITING -> 0.5F;
            case REACH -> 0.75F;
            case HOLD -> 1;
            case EMERGE -> 1;
            default -> 0;
        };
    }

    private static void enter(LocalPlayer player) {
        SoundInstance before = riser;
        riser = null;
        switch (state) {
            case REACH -> riser = play(ModContent.RISER, 1);
            case HOLD -> nextWhisper = 22;
            case EMERGE -> riser = play(ModContent.RISER_FACE, 1);
            // nothing at all for a moment, then this
            case SCREAM -> play(ModContent.SCREAM_CLOSE, 1);
            case BURST, SNATCH -> play(ModContent.BURST, 1);
            case THROW -> play(ModContent.ROAR_CLOSE, 1);
        }
        if (before != null && state != HagState.HOLD) {
            Minecraft.getInstance().getSoundManager().stop(before);
        }
        if (state.ordinal() > HagState.EMERGE.ordinal() && drone != null) {
            drone.cut();
        }
    }

    private static void stop() {
        if (riser != null) {
            Minecraft.getInstance().getSoundManager().stop(riser);
            riser = null;
        }
        if (drone != null) {
            drone.wanted = 0;
            drone.leaving = true;
            drone = null;
        }
    }

    // not from any direction, these are inside the head
    public static SoundInstance play(Supplier<SoundEvent> sound, float volume) {
        SoundInstance s = new SimpleSoundInstance(
            sound.get().getLocation(),
            SoundSource.HOSTILE,
            volume,
            1,
            SoundInstance.createUnseededRandom(),
            false,
            0,
            SoundInstance.Attenuation.NONE,
            0,
            0,
            0,
            true
        );
        Minecraft.getInstance().getSoundManager().play(s);
        return s;
    }

    private static final class Drone extends AbstractTickableSoundInstance {

        float wanted;
        boolean leaving;

        Drone(RandomSource random) {
            super(ModContent.DRONE.get(), SoundSource.HOSTILE, random);
            looping = true;
            relative = true;
            attenuation = Attenuation.NONE;
            volume = 0.001F;
        }

        void cut() {
            volume = 0.001F;
        }

        @Override
        public void tick() {
            volume = Mth.approach(volume, Math.max(wanted, 0.001F), leaving ? 0.08F : 0.012F);
            if (leaving && volume <= 0.002F) {
                stop();
            }
        }
    }
}
