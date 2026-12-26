package com.nighthag.client;

import com.mojang.blaze3d.vertex.PoseStack;
import com.mojang.blaze3d.vertex.VertexConsumer;
import com.mojang.math.Axis;
import com.nighthag.NightHag;
import com.nighthag.client.rig.RigAssets;
import com.nighthag.client.rig.RigModel;
import com.nighthag.entity.HagEntity;
import com.nighthag.entity.HagState;
import net.minecraft.client.renderer.LightTexture;
import net.minecraft.client.renderer.MultiBufferSource;
import net.minecraft.client.renderer.RenderType;
import net.minecraft.client.renderer.entity.EntityRenderer;
import net.minecraft.client.renderer.entity.EntityRendererProvider;
import net.minecraft.client.renderer.texture.OverlayTexture;
import net.minecraft.resources.ResourceLocation;
import net.minecraft.util.FastColor;
import net.minecraft.util.Mth;
import org.joml.Matrix4f;

public class HagRenderer extends EntityRenderer<HagEntity> {

    private static final ResourceLocation TEXTURE = NightHag.id("textures/entity/night_hag.png");
    private static final ResourceLocation GLOW = NightHag.id("textures/entity/night_hag_glow.png");
    private static final ResourceLocation FADE = NightHag.id("textures/entity/night_hag_fade.png");
    // bedrooms are pitch dark, she should still be readable
    private static final int LEAST_LIGHT = 6;
    private static final int LEAST_LIGHT_BED = 10;

    private RigModel model;
    private boolean[] eyes;
    private boolean[] body;
    private boolean[] rightArm;
    private boolean[] leftArm;

    public HagRenderer(EntityRendererProvider.Context context) {
        super(context);
    }

    @Override
    public ResourceLocation getTextureLocation(HagEntity hag) {
        return TEXTURE;
    }

    private void masks(RigModel m) {
        if (model == m) {
            return;
        }
        model = m;
        eyes = m.subtree("eye_L", "eye_R");
        rightArm = m.subtree("arm_R");
        leftArm = m.subtree("arm_L");
        body = new boolean[eyes.length];
        for (int i = 0; i < body.length; i++) {
            body[i] = !eyes[i];
        }
    }

    @Override
    public void render(HagEntity hag, float yaw, float pt, PoseStack stack, MultiBufferSource buffers, int light) {
        HagAnimator animator = HagClient.animator(hag);
        Matrix4f[] bones = animator.evaluate(pt);
        float gone = animator.gone(pt);
        if (bones == null || gone >= 1) {
            return;
        }
        masks(RigAssets.INSTANCE.model());
        HagState state = animator.state();
        boolean onlyArm = state.onlyArm();
        shadowRadius = state.atBed() ? 0 : 0.5F;
        int lit = LightTexture.pack(
            Math.max(LightTexture.block(light), state.atBed() ? LEAST_LIGHT_BED : LEAST_LIGHT),
            LightTexture.sky(light)
        );
        int overlay = OverlayTexture.pack(
            OverlayTexture.u(0),
            OverlayTexture.v(hag.hurtTime > 0 && hag.deathTime == 0)
        );
        stack.pushPose();
        stack.mulPose(Axis.YP.rotationDegrees(180 - Mth.rotLerp(pt, hag.yBodyRotO, hag.yBodyRot)));
        boolean[] parts = !onlyArm ? body : hag.mirrored() ? rightArm : leftArm;
        RenderType type = RenderType.entityCutoutNoCull(TEXTURE);
        if (gone > 0) {
            // like the dragon: first punch the holes, then draw only where something is left
            VertexConsumer holes = buffers.getBuffer(RenderType.dragonExplosionAlpha(FADE));
            int alpha = FastColor.ARGB32.color(Math.max(1, (int) (gone * 255)), -1);
            model.render(stack.last(), holes, bones, parts, lit, overlay, alpha);
            type = RenderType.entityDecal(TEXTURE);
        }
        model.render(stack.last(), buffers.getBuffer(type), bones, parts, lit, overlay, -1);
        if (!onlyArm) {
            model.render(
                stack.last(),
                buffers.getBuffer(RenderType.eyes(GLOW)),
                bones,
                eyes,
                LightTexture.FULL_BRIGHT,
                OverlayTexture.NO_OVERLAY,
                -1
            );
        }
        stack.popPose();
    }
}
