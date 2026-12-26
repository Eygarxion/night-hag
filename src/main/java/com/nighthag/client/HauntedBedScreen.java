package com.nighthag.client;

import com.mojang.blaze3d.platform.InputConstants;
import com.nighthag.network.StrugglePayload;
import net.minecraft.client.gui.GuiGraphics;
import net.minecraft.client.gui.components.Button;
import net.minecraft.client.gui.narration.NarrationElementOutput;
import net.minecraft.client.gui.screens.Screen;
import net.minecraft.network.chat.Component;
import net.neoforged.neoforge.network.PacketDistributor;

// Takes the place of the normal bed screen. The leave button is there, it just does not work
public class HauntedBedScreen extends Screen {

    private Button leave;
    private int heldKey;

    public HauntedBedScreen() {
        super(Component.translatable("entity.nighthag.night_hag"));
    }

    @Override
    protected void init() {
        leave = Button.builder(Component.translatable("multiplayer.stopSleeping"), b -> struggle())
            .bounds(width / 2 - 100, height - 40, 200, 20)
            .build();
        leave.visible = !HagClient.handOut();
        addRenderableWidget(leave);
    }

    private void struggle() {
        PacketDistributor.sendToServer(new StrugglePayload());
    }

    @Override
    public void tick() {
        leave.visible = !HagClient.handOut();
        if (!minecraft.player.isSleeping()) {
            minecraft.setScreen(null);
        }
    }

    @Override
    public void render(GuiGraphics graphics, int mouseX, int mouseY, float pt) {
        leave.render(graphics, mouseX, mouseY, pt);
    }

    @Override
    public boolean keyPressed(int key, int scan, int modifiers) {
        boolean sneak = minecraft.options.keyShift.matches(key, scan);
        boolean out = sneak || key == InputConstants.KEY_ESCAPE || minecraft.options.keyJump.matches(key, scan);
        // holding the key down counts once
        if (out && key != heldKey) {
            heldKey = key;
            struggle();
        }
        return true;
    }

    @Override
    public boolean keyReleased(int key, int scan, int modifiers) {
        heldKey = 0;
        return true;
    }

    @Override
    public void onClose() {
        struggle();
    }

    @Override
    public boolean isPauseScreen() {
        return false;
    }

    @Override
    protected void updateNarratedWidget(NarrationElementOutput output) {}
}
