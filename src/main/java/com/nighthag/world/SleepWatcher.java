package com.nighthag.world;

import com.nighthag.HagConfig;
import com.nighthag.entity.HagEntity;
import com.nighthag.registry.ModContent;
import java.lang.reflect.Field;
import java.util.HashMap;
import java.util.Map;
import java.util.UUID;
import javax.annotation.Nullable;
import net.minecraft.core.Direction;
import net.minecraft.server.level.ServerLevel;
import net.minecraft.server.level.ServerPlayer;
import net.minecraft.world.Difficulty;
import net.minecraft.world.entity.player.Player;
import net.neoforged.fml.util.ObfuscationReflectionHelper;
import net.neoforged.neoforge.common.NeoForge;
import net.neoforged.neoforge.event.server.ServerStoppedEvent;
import net.neoforged.neoforge.event.tick.PlayerTickEvent;

public final class SleepWatcher {

    private static final Field SLEEP_COUNTER = ObfuscationReflectionHelper.findField(Player.class, "sleepCounter");
    private static final int COMES_AFTER = 12;
    private static final Map<UUID, Night> NIGHTS = new HashMap<>();

    private static final class Night {

        boolean rolled;
        boolean forced;

        @Nullable
        HagEntity hag;
    }

    private SleepWatcher() {}

    public static void init() {
        NeoForge.EVENT_BUS.addListener((PlayerTickEvent.Post e) -> {
            if (e.getEntity() instanceof ServerPlayer player) {
                tick(player.serverLevel(), player, night(player));
            }
        });
        NeoForge.EVENT_BUS.addListener((ServerStoppedEvent e) -> NIGHTS.clear());
    }

    private static Night night(Player player) {
        return NIGHTS.computeIfAbsent(player.getUUID(), id -> new Night());
    }

    private static void tick(ServerLevel level, ServerPlayer player, Night n) {
        if (n.hag != null && n.hag.isRemoved()) {
            n.hag = null;
        }
        if (level.isDay()) {
            n.rolled = false;
            return;
        }
        if (!player.isSleeping()) {
            return;
        }
        if (n.hag != null) {
            if (n.hag.getState().atBed()) {
                setSleepTimer(player, Math.min(player.getSleepTimer(), 40));
            }
        } else if (!n.rolled && player.getSleepTimer() >= COMES_AFTER) {
            n.rolled = true;
            if (
                n.forced ||
                (level.getDifficulty() != Difficulty.PEACEFUL && level.random.nextDouble() < HagConfig.CHANCE.get())
            ) {
                n.forced = false;
                n.hag = haunt(level, player);
            }
        }
    }

    @Nullable
    private static HagEntity haunt(ServerLevel level, ServerPlayer player) {
        Direction facing = player.getBedOrientation();
        HagEntity hag = ModContent.NIGHT_HAG.get().create(level);
        if (facing == null || hag == null) {
            return null;
        }
        hag.haunt(player, BedScene.choose(level, player.getSleepingPos().orElseThrow(), facing));
        level.addFreshEntity(hag);
        return hag;
    }

    public static void force(ServerPlayer player) {
        Night n = night(player);
        n.forced = true;
        n.rolled = false;
    }

    @Nullable
    public static HagEntity hagOf(ServerPlayer player) {
        return night(player).hag;
    }

    // the game skips the night once this reaches 100
    public static void setSleepTimer(Player player, int ticks) {
        try {
            SLEEP_COUNTER.setInt(player, ticks);
        } catch (IllegalAccessException e) {
            throw new IllegalStateException(e);
        }
    }
}
