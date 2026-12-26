package com.nighthag.world;

import com.mojang.brigadier.CommandDispatcher;
import com.nighthag.entity.HagEntity;
import java.util.List;
import net.minecraft.commands.CommandSourceStack;
import net.minecraft.commands.Commands;
import net.minecraft.network.chat.Component;
import net.minecraft.server.level.ServerPlayer;

public final class HagCommand {

    private HagCommand() {}

    public static void register(CommandDispatcher<CommandSourceStack> dispatcher) {
        dispatcher.register(
            Commands.literal("nighthag")
                .requires(source -> source.hasPermission(Commands.LEVEL_GAMEMASTERS))
                .then(
                    Commands.literal("next").executes(c -> {
                        SleepWatcher.force(c.getSource().getPlayerOrException());
                        c.getSource().sendSuccess(() -> Component.translatable("commands.nighthag.next"), true);
                        return 1;
                    })
                )
                .then(
                    Commands.literal("dismiss").executes(c -> {
                        ServerPlayer player = c.getSource().getPlayerOrException();
                        List<HagEntity> hags = player
                            .level()
                            .getEntitiesOfClass(HagEntity.class, player.getBoundingBox().inflate(64));
                        hags.forEach(HagEntity::leave);
                        if (hags.isEmpty()) {
                            c.getSource().sendFailure(Component.translatable("commands.nighthag.none"));
                            return 0;
                        }
                        return 1;
                    })
                )
        );
    }
}
