package com.nighthag.client;

import com.nighthag.HagConfig;
import com.nighthag.entity.HagEntity;
import com.nighthag.entity.HagState;
import javax.annotation.Nullable;
import net.minecraft.client.player.LocalPlayer;
import net.minecraft.util.Mth;
import net.minecraft.world.phys.Vec3;

// Turns the head of the player in the bed. The big moves are part of the clips (bone "camera"), this adds the shaking
public final class BedCamera {

    public record View(Vec3 pos, float yaw, float pitch, float roll) {}

    private static final int FLIGHT_TICKS = 22;

    private static float jolt;
    private static float prevJolt;
    private static int time;

    @Nullable
    private static HagEntity thrower;

    private static int flight;

    // where he looked from in her hands, and how far that was from the camera of the game when she let go
    @Nullable
    private static View held;

    @Nullable
    private static View slack;

    private BedCamera() {}

    public static void jolt(float strength) {
        jolt = Math.max(jolt, strength);
    }

    public static void letGo(HagEntity hag) {
        thrower = hag;
        flight = 0;
        slack = null;
    }

    public static void tick(@Nullable HagEntity hag) {
        time++;
        prevJolt = jolt;
        jolt *= 0.86F;
        if (hag != null) {
            int t = HagClient.animator(hag).ticks();
            if (hag.getState() == HagState.SCREAM && t >= 6) {
                jolt(2.2F);
            } else if (hag.getState() == HagState.THROW && t >= 8 && t < 20) {
                jolt(1.4F);
            }
        } else if (thrower != null && (++flight >= FLIGHT_TICKS || !thrower.isAlive())) {
            thrower = null;
            held = null;
        }
    }

    public static boolean active() {
        return HagClient.handOut() || thrower != null || prevJolt > 0.01F;
    }

    public static View look(LocalPlayer player, View game, float pt) {
        Vec3 pos = game.pos;
        float yaw = game.yaw;
        float pitch = game.pitch;
        float roll = game.roll;
        HagEntity hag = HagClient.haunter();
        if (hag != null && player.isSleeping() && HagConfig.MOVE_CAMERA.get()) {
            float[] r = new float[6];
            HagClient.animator(hag).camera(pt, r);
            yaw += r[0];
            pitch += r[1];
            roll += r[2];
            pos = pos.add(new Vec3(-r[3], r[4], r[5]).yRot(-yaw * Mth.DEG_TO_RAD));
            held = new View(pos, yaw, pitch, roll);
        } else if (thrower != null && held != null) {
            if (slack == null) {
                float turn = Mth.wrapDegrees(held.yaw - yaw);
                slack = new View(held.pos.subtract(pos), turn, held.pitch - pitch, held.roll - roll);
            }
            float k = (float) Math.pow(0.55, flight + pt);
            pos = pos.add(slack.pos.scale(k));
            yaw += slack.yaw * k;
            pitch += slack.pitch * k;
            roll += slack.roll * k;
        }
        float s = Mth.lerp(pt, prevJolt, jolt);
        float t = time + pt;
        yaw += s * Mth.sin(t * 2.7F) * 1.1F;
        pitch += s * Mth.sin(t * 3.4F + 1) * 0.9F;
        roll += s * Mth.sin(t * 2.2F + 2) * 1.4F;
        return new View(pos, yaw, pitch, roll);
    }

    // his eyes stay on her while he flies through the room
    public static void follow(LocalPlayer player, float pt, float ticks) {
        if (thrower == null || !HagConfig.MOVE_CAMERA.get()) {
            return;
        }
        Vec3 way = thrower.getEyePosition(pt).subtract(player.getEyePosition(pt));
        float yaw = (float) (Mth.atan2(way.z, way.x) * Mth.RAD_TO_DEG) - 90;
        float pitch = (float) -(Mth.atan2(way.y, way.horizontalDistance()) * Mth.RAD_TO_DEG);
        float pull = 0.4F * Math.min(1, (FLIGHT_TICKS - flight) / 8F);
        // turn() counts in mouse steps of 0.15 degrees
        double k = (1 - Math.pow(1 - pull, ticks)) / 0.15;
        player.turn(Mth.wrapDegrees(yaw - player.getYRot()) * k, (pitch - player.getXRot()) * k);
    }
}
