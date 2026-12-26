package com.nighthag.mixin;

import com.nighthag.client.BedCamera;
import net.minecraft.client.Camera;
import net.minecraft.client.player.LocalPlayer;
import net.minecraft.world.entity.Entity;
import net.minecraft.world.level.BlockGetter;
import net.minecraft.world.phys.Vec3;
import org.spongepowered.asm.mixin.Mixin;
import org.spongepowered.asm.mixin.Shadow;
import org.spongepowered.asm.mixin.injection.At;
import org.spongepowered.asm.mixin.injection.Inject;
import org.spongepowered.asm.mixin.injection.callback.CallbackInfo;

// ComputeCameraAngles is no use here, the game overwrites its result for sleeping players
@Mixin(Camera.class)
abstract class CameraMixin {

    @Shadow
    private float yRot;

    @Shadow
    private float xRot;

    @Shadow
    private Vec3 position;

    @Shadow
    protected abstract void setRotation(float yaw, float pitch, float roll);

    @Shadow
    protected abstract void setPosition(Vec3 pos);

    @Inject(method = "setup", at = @At("TAIL"))
    private void nighthag$turnHead(
        BlockGetter level,
        Entity entity,
        boolean detached,
        boolean flipped,
        float pt,
        CallbackInfo ci
    ) {
        if (!detached && entity instanceof LocalPlayer player && BedCamera.active()) {
            BedCamera.View view = BedCamera.look(player, new BedCamera.View(position, yRot, xRot, 0), pt);
            setRotation(view.yaw(), view.pitch(), view.roll());
            setPosition(view.pos());
        }
    }
}
