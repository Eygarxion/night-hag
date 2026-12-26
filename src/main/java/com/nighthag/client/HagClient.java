package com.nighthag.client;

import com.mojang.blaze3d.systems.RenderSystem;
import com.nighthag.NightHag;
import com.nighthag.client.rig.RigAssets;
import com.nighthag.entity.HagEntity;
import com.nighthag.entity.HagState;
import com.nighthag.registry.ModContent;
import com.nighthag.world.SleepWatcher;
import java.util.Map;
import java.util.WeakHashMap;
import javax.annotation.Nullable;
import net.minecraft.client.DeltaTracker;
import net.minecraft.client.Minecraft;
import net.minecraft.client.gui.GuiGraphics;
import net.minecraft.client.gui.screens.InBedChatScreen;
import net.minecraft.client.player.LocalPlayer;
import net.minecraft.client.renderer.RenderType;
import net.minecraft.resources.ResourceLocation;
import net.minecraft.util.Mth;
import net.minecraft.world.entity.Entity;
import net.minecraft.world.entity.player.Player;
import net.neoforged.bus.api.EventPriority;
import net.neoforged.bus.api.IEventBus;
import net.neoforged.fml.ModContainer;
import net.neoforged.neoforge.client.event.ClientTickEvent;
import net.neoforged.neoforge.client.event.EntityRenderersEvent;
import net.neoforged.neoforge.client.event.RegisterClientReloadListenersEvent;
import net.neoforged.neoforge.client.event.RenderFrameEvent;
import net.neoforged.neoforge.client.event.RenderGuiEvent;
import net.neoforged.neoforge.client.event.RenderGuiLayerEvent;
import net.neoforged.neoforge.client.event.RenderPlayerEvent;
import net.neoforged.neoforge.client.gui.ConfigurationScreen;
import net.neoforged.neoforge.client.gui.IConfigScreenFactory;
import net.neoforged.neoforge.client.gui.VanillaGuiLayers;
import net.neoforged.neoforge.common.NeoForge;
import org.joml.Matrix4f;

public final class HagClient {

    private static final ResourceLocation VIGNETTE = NightHag.id("textures/gui/vignette.png");
    private static final int WAKE_TICKS = 70;
    private static final int BLACK_TICKS = 16;

    private static final Map<HagEntity, HagAnimator> ANIMATORS = new WeakHashMap<>();

    @Nullable
    private static HagEntity haunter;

    private static boolean screamed;
    private static int waking;
    private static int stillAsleep;
    private static float dread;
    private static float prevDread;

    private HagClient() {}

    public static void init(IEventBus bus, ModContainer container) {
        container.registerExtensionPoint(IConfigScreenFactory.class, ConfigurationScreen::new);
        bus.addListener((RegisterClientReloadListenersEvent e) -> e.registerReloadListener(RigAssets.INSTANCE));
        bus.addListener((EntityRenderersEvent.RegisterRenderers e) ->
            e.registerEntityRenderer(ModContent.NIGHT_HAG.get(), HagRenderer::new)
        );
        NeoForge.EVENT_BUS.addListener((ClientTickEvent.Post e) -> tick(Minecraft.getInstance()));
        NeoForge.EVENT_BUS.addListener((RenderFrameEvent.Pre e) -> {
            LocalPlayer player = Minecraft.getInstance().player;
            if (player != null) {
                DeltaTracker time = e.getPartialTick();
                BedCamera.follow(player, time.getGameTimeDeltaPartialTick(false), time.getGameTimeDeltaTicks());
            }
        });
        NeoForge.EVENT_BUS.addListener((RenderGuiLayerEvent.Pre e) -> {
            if (handOut() && !e.getName().equals(VanillaGuiLayers.SLEEP_OVERLAY)) {
                e.setCanceled(true);
            }
        });
        NeoForge.EVENT_BUS.addListener(EventPriority.LOWEST, (RenderPlayerEvent.Pre e) -> liftPlayer(e, false));
        NeoForge.EVENT_BUS.addListener((RenderPlayerEvent.Post e) -> liftPlayer(e, true));
        NeoForge.EVENT_BUS.addListener((RenderGuiEvent.Post e) ->
            overlay(e.getGuiGraphics(), e.getPartialTick().getGameTimeDeltaPartialTick(false))
        );
    }

    public static HagAnimator animator(HagEntity hag) {
        return ANIMATORS.computeIfAbsent(hag, HagAnimator::new);
    }

    public static boolean handOut() {
        return haunter != null && haunter.getState() != HagState.WAITING;
    }

    @Nullable
    public static HagEntity haunter() {
        return haunter;
    }

    private static void tick(Minecraft mc) {
        LocalPlayer player = mc.player;
        if (player == null || mc.level == null) {
            haunter = null;
            screamed = false;
            waking = 0;
            dread = 0;
            BedSounds.tick(player, null);
            return;
        }
        if (mc.isPaused()) {
            return;
        }
        HagEntity before = haunter;
        haunter = null;
        for (Entity e : mc.level.entitiesForRendering()) {
            if (e instanceof HagEntity hag) {
                animator(hag).tick();
                if (hag.haunts(player) && player.isSleeping()) {
                    haunter = hag;
                }
            }
        }
        BedCamera.tick(haunter);
        if (haunter == null && before != null && before.getState().ordinal() >= HagState.THROW.ordinal()) {
            BedCamera.letGo(before);
            // the game would fade in from black, but he is flying through the room
            SleepWatcher.setSleepTimer(player, 0);
        }
        BedSounds.tick(player, haunter);
        prevDread = dread;
        float want = 0;
        if (haunter != null) {
            SleepWatcher.setSleepTimer(player, Math.min(player.getSleepTimer(), handOut() ? 20 : 45));
            if (mc.screen instanceof InBedChatScreen) {
                mc.setScreen(new HauntedBedScreen());
            }
            HagState s = haunter.getState();
            screamed = s == HagState.SCREAM;
            if (s == HagState.THROW) {
                // or the flight starts with the friction of the mattress
                player.setOnGround(false);
            }
            want = switch (s) {
                case REACH -> 0.45F;
                case HOLD, EMERGE -> 0.7F;
                case SCREAM, BURST, SNATCH, THROW -> 0.5F;
                default -> 0;
            };
        } else if (mc.screen instanceof HauntedBedScreen) {
            // she left early, hand the bed back to the game
            mc.setScreen(null);
        }
        dread += (want - dread) * 0.12F;
        wakeUp(player);
    }

    // black from the moment she is gone until the player stands in the morning light
    private static void wakeUp(LocalPlayer player) {
        if (haunter == null && screamed) {
            waking = WAKE_TICKS;
            if (!player.isSleeping() || ++stillAsleep > 40) {
                screamed = false;
                stillAsleep = 0;
                BedSounds.play(ModContent.GASP, 1);
            }
        } else if (waking > 0) {
            waking--;
            if (waking % 18 == 10) {
                BedSounds.play(ModContent.HEARTBEAT, 0.2F + (0.5F * waking) / WAKE_TICKS);
            }
        }
    }

    private static void liftPlayer(RenderPlayerEvent e, boolean undo) {
        Player player = e.getEntity();
        if (!player.isSleeping()) {
            return;
        }
        for (HagEntity hag : ANIMATORS.keySet()) {
            if (hag.haunts(player)) {
                Minecraft mc = Minecraft.getInstance();
                boolean own = player == mc.getCameraEntity() && mc.options.getCameraType().isFirstPerson();
                float pt = e.getPartialTick();
                Matrix4f m = animator(hag).lift(pt, player.getPosition(pt), own);
                if (m != null) {
                    e.getPoseStack().mulPose(undo ? m.invert() : m);
                }
                return;
            }
        }
    }

    private static void overlay(GuiGraphics g, float pt) {
        float d = Mth.lerp(pt, prevDread, dread);
        if (d > 0.01F) {
            RenderSystem.enableBlend();
            RenderSystem.disableDepthTest();
            RenderSystem.setShaderColor(1, 1, 1, Math.min(1, d));
            g.blit(VIGNETTE, 0, 0, 0, 0, g.guiWidth(), g.guiHeight(), g.guiWidth(), g.guiHeight());
            RenderSystem.setShaderColor(1, 1, 1, 1);
            RenderSystem.enableDepthTest();
            RenderSystem.disableBlend();
        }
        if (waking > 0) {
            float k = Mth.clamp((waking - pt) / (WAKE_TICKS - BLACK_TICKS), 0, 1);
            g.fill(RenderType.guiOverlay(), 0, 0, g.guiWidth(), g.guiHeight(), (int) (255 * k * k) << 24);
        }
    }
}
