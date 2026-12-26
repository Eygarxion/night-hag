package com.nighthag;

import com.nighthag.client.HagClient;
import com.nighthag.entity.HagEntity;
import com.nighthag.network.StrugglePayload;
import com.nighthag.registry.ModContent;
import com.nighthag.world.HagCommand;
import com.nighthag.world.SleepWatcher;
import net.minecraft.resources.ResourceLocation;
import net.neoforged.api.distmarker.Dist;
import net.neoforged.bus.api.IEventBus;
import net.neoforged.fml.ModContainer;
import net.neoforged.fml.common.Mod;
import net.neoforged.fml.config.ModConfig;
import net.neoforged.neoforge.common.NeoForge;
import net.neoforged.neoforge.event.RegisterCommandsEvent;
import net.neoforged.neoforge.event.entity.EntityAttributeCreationEvent;
import net.neoforged.neoforge.network.event.RegisterPayloadHandlersEvent;

@Mod(NightHag.ID)
public final class NightHag {

    public static final String ID = "nighthag";

    public NightHag(IEventBus bus, ModContainer container, Dist side) {
        ModContent.register(bus);
        container.registerConfig(ModConfig.Type.COMMON, HagConfig.SPEC);
        bus.addListener((EntityAttributeCreationEvent e) ->
            e.put(ModContent.NIGHT_HAG.get(), HagEntity.createAttributes().build())
        );
        bus.addListener((RegisterPayloadHandlersEvent e) ->
            e.registrar("1").playToServer(StrugglePayload.TYPE, StrugglePayload.CODEC, StrugglePayload::handle)
        );
        NeoForge.EVENT_BUS.addListener((RegisterCommandsEvent e) -> HagCommand.register(e.getDispatcher()));
        SleepWatcher.init();
        if (side == Dist.CLIENT) {
            HagClient.init(bus, container);
        }
    }

    public static ResourceLocation id(String path) {
        return ResourceLocation.fromNamespaceAndPath(ID, path);
    }
}
