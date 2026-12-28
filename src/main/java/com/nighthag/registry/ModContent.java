package com.nighthag.registry;

import com.nighthag.NightHag;
import com.nighthag.entity.HagEntity;
import java.util.function.Supplier;
import net.minecraft.core.registries.Registries;
import net.minecraft.resources.ResourceKey;
import net.minecraft.resources.ResourceLocation;
import net.minecraft.sounds.SoundEvent;
import net.minecraft.world.entity.EntityType;
import net.minecraft.world.entity.MobCategory;
import net.minecraft.world.item.CreativeModeTab;
import net.minecraft.world.item.Item;
import net.minecraft.world.item.Rarity;
import net.neoforged.bus.api.IEventBus;
import net.neoforged.neoforge.common.DeferredSpawnEggItem;
import net.neoforged.neoforge.event.BuildCreativeModeTabContentsEvent;
import net.neoforged.neoforge.registries.DeferredRegister;

public final class ModContent {

    private static final DeferredRegister<EntityType<?>> ENTITIES = DeferredRegister.create(
        Registries.ENTITY_TYPE,
        NightHag.ID
    );
    private static final DeferredRegister<SoundEvent> SOUNDS = DeferredRegister.create(
        Registries.SOUND_EVENT,
        NightHag.ID
    );
    private static final DeferredRegister.Items ITEMS = DeferredRegister.createItems(NightHag.ID);

    private static final ResourceKey<CreativeModeTab> SPAWN_EGGS = tab("spawn_eggs");
    private static final ResourceKey<CreativeModeTab> TOOLS = tab("tools_and_utilities");

    public static final Supplier<EntityType<HagEntity>> NIGHT_HAG = ENTITIES.register("night_hag", () ->
        EntityType.Builder.of(HagEntity::new, MobCategory.MONSTER)
            .sized(0.7F, 2.0F)
            .eyeHeight(1.8F)
            .clientTrackingRange(8)
            .updateInterval(1)
            .noSave()
            .build(NightHag.ID + ":night_hag")
    );
    public static final Supplier<Item> SPAWN_EGG = ITEMS.register("night_hag_spawn_egg", () ->
        new DeferredSpawnEggItem(NIGHT_HAG, 0x9A9088, 0x17161A, new Item.Properties())
    );
    // data/nighthag/jukebox_song/lie_still.json
    public static final Supplier<Item> MUSIC_DISC = ITEMS.register("music_disc_lie_still", () ->
        new Item(
            new Item.Properties()
                .stacksTo(1)
                .rarity(Rarity.RARE)
                .jukeboxPlayable(ResourceKey.create(Registries.JUKEBOX_SONG, NightHag.id("lie_still")))
        )
    );

    public static final Supplier<SoundEvent> WHISPER = sound("whisper");
    public static final Supplier<SoundEvent> WHISPER_CLOSE = sound("whisper_close");
    public static final Supplier<SoundEvent> BREATH = sound("breath");
    public static final Supplier<SoundEvent> HEARTBEAT = sound("heartbeat");
    public static final Supplier<SoundEvent> DRONE = sound("drone");
    public static final Supplier<SoundEvent> RISER = sound("riser");
    public static final Supplier<SoundEvent> RISER_FACE = sound("riser_face");
    public static final Supplier<SoundEvent> CREAK = sound("creak");
    public static final Supplier<SoundEvent> SCRATCH = sound("scratch");
    public static final Supplier<SoundEvent> TAPS = sound("taps");
    public static final Supplier<SoundEvent> DRAG = sound("drag");
    public static final Supplier<SoundEvent> GRAB = sound("grab");
    public static final Supplier<SoundEvent> MUFFLED = sound("muffled");
    public static final Supplier<SoundEvent> SLAP = sound("slap");
    public static final Supplier<SoundEvent> CRACK = sound("crack");
    public static final Supplier<SoundEvent> RATTLE = sound("rattle");
    public static final Supplier<SoundEvent> SCREAM = sound("scream");
    public static final Supplier<SoundEvent> SCREAM_CLOSE = sound("scream_close");
    public static final Supplier<SoundEvent> BURST = sound("burst");
    public static final Supplier<SoundEvent> ROAR = sound("roar");
    public static final Supplier<SoundEvent> ROAR_CLOSE = sound("roar_close");
    public static final Supplier<SoundEvent> THROW = sound("throw");
    public static final Supplier<SoundEvent> THUD = sound("thud");
    public static final Supplier<SoundEvent> GASP = sound("gasp");
    public static final Supplier<SoundEvent> STEP = sound("step");
    public static final Supplier<SoundEvent> SWIPE = sound("swipe");
    public static final Supplier<SoundEvent> LAUGH = sound("laugh");
    public static final Supplier<SoundEvent> ATTACK = sound("attack");
    public static final Supplier<SoundEvent> HURT = sound("hurt");
    public static final Supplier<SoundEvent> DEATH = sound("death");
    public static final Supplier<SoundEvent> VANISH = sound("vanish");
    public static final Supplier<SoundEvent> APPEAR = sound("appear");
    public static final Supplier<SoundEvent> SONG = sound("music_disc.lie_still");

    private ModContent() {}

    public static void register(IEventBus bus) {
        ENTITIES.register(bus);
        SOUNDS.register(bus);
        ITEMS.register(bus);
        bus.addListener((BuildCreativeModeTabContentsEvent e) -> {
            if (e.getTabKey().equals(SPAWN_EGGS)) {
                e.accept(SPAWN_EGG.get());
            } else if (e.getTabKey().equals(TOOLS)) {
                e.accept(MUSIC_DISC.get());
            }
        });
    }

    private static ResourceKey<CreativeModeTab> tab(String name) {
        return ResourceKey.create(Registries.CREATIVE_MODE_TAB, ResourceLocation.withDefaultNamespace(name));
    }

    private static Supplier<SoundEvent> sound(String name) {
        return SOUNDS.register(name, () -> SoundEvent.createVariableRangeEvent(NightHag.id(name)));
    }
}
