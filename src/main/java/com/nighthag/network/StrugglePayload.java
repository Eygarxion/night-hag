package com.nighthag.network;

import com.nighthag.NightHag;
import com.nighthag.entity.HagEntity;
import com.nighthag.world.SleepWatcher;
import net.minecraft.network.RegistryFriendlyByteBuf;
import net.minecraft.network.codec.StreamCodec;
import net.minecraft.network.protocol.common.custom.CustomPacketPayload;
import net.minecraft.server.level.ServerPlayer;
import net.neoforged.neoforge.network.handling.IPayloadContext;

// the player tried to get up
public record StrugglePayload() implements CustomPacketPayload {
    public static final Type<StrugglePayload> TYPE = new Type<>(NightHag.id("struggle"));
    public static final StreamCodec<RegistryFriendlyByteBuf, StrugglePayload> CODEC = StreamCodec.unit(
        new StrugglePayload()
    );

    @Override
    public Type<StrugglePayload> type() {
        return TYPE;
    }

    public static void handle(StrugglePayload payload, IPayloadContext context) {
        if (context.player() instanceof ServerPlayer player) {
            HagEntity hag = SleepWatcher.hagOf(player);
            if (hag != null) {
                hag.struggle();
            }
        }
    }
}
