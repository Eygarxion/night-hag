package com.nighthag.mixin;

import com.mojang.blaze3d.vertex.PoseStack;
import com.nighthag.client.HagClient;
import net.minecraft.client.Minecraft;
import net.minecraft.client.renderer.MultiBufferSource;
import net.minecraft.client.renderer.entity.layers.PlayerItemInHandLayer;
import net.minecraft.world.entity.HumanoidArm;
import net.minecraft.world.entity.LivingEntity;
import net.minecraft.world.item.ItemDisplayContext;
import net.minecraft.world.item.ItemStack;
import org.spongepowered.asm.mixin.Mixin;
import org.spongepowered.asm.mixin.injection.At;
import org.spongepowered.asm.mixin.injection.Inject;
import org.spongepowered.asm.mixin.injection.callback.CallbackInfo;

// The sword a sleeping player holds stands right in front of her face
@Mixin(PlayerItemInHandLayer.class)
abstract class HeldItemMixin {

    @Inject(method = "renderArmWithItem", at = @At("HEAD"), cancellable = true, require = 0)
    private void nighthag$hideItem(
        LivingEntity entity,
        ItemStack stack,
        ItemDisplayContext context,
        HumanoidArm arm,
        PoseStack poses,
        MultiBufferSource buffers,
        int light,
        CallbackInfo ci
    ) {
        if (entity == Minecraft.getInstance().player && HagClient.handOut()) {
            ci.cancel();
        }
    }
}
