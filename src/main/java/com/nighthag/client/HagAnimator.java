package com.nighthag.client;

import com.nighthag.client.rig.RigAssets;
import com.nighthag.client.rig.RigClip;
import com.nighthag.client.rig.RigModel;
import com.nighthag.client.rig.RigPose;
import com.nighthag.client.rig.Strands;
import com.nighthag.entity.HagEntity;
import com.nighthag.entity.HagState;
import com.nighthag.registry.ModContent;
import java.util.function.Supplier;
import javax.annotation.Nullable;
import net.minecraft.sounds.SoundEvent;
import net.minecraft.util.Mth;
import net.minecraft.world.phys.Vec3;
import org.joml.Matrix4f;
import org.joml.Quaternionf;
import org.joml.Vector3f;

public class HagAnimator {

    private static final float RUN_STRIDE = 34 / 16F;
    private static final int BLEND_TICKS = 5;

    private final HagEntity hag;
    private int generation = -1;
    private RigModel model;
    private RigPose pose;
    private RigPose scratch;
    private RigPose shown;
    private Matrix4f[] bones;
    private boolean[] upper;

    // her own clock: the state of the entity can change in the middle of a tick
    private HagState state;
    private int ticks;
    private boolean dying;

    // what is left of the pose before the last cut
    private RigPose rest;
    private boolean cut;
    private float cutTime = -BLEND_TICKS;

    private Strands strands;
    private float strandTime;
    private Vec3 strandPos = Vec3.ZERO;

    private float runPhase;
    private float prevRunPhase;
    private float speed;
    private float prevSpeed;

    @Nullable
    private RigClip attack;

    private int attackTicks;
    private int hurtTicks = 100;

    public HagAnimator(HagEntity hag) {
        this.hag = hag;
        state = hag.getState();
    }

    private boolean load() {
        RigAssets assets = RigAssets.INSTANCE;
        if (generation != assets.generation()) {
            generation = assets.generation();
            model = assets.model();
            if (model != null) {
                pose = new RigPose(model);
                scratch = new RigPose(model);
                shown = new RigPose(model);
                rest = new RigPose(model);
                strands = new Strands(assets.loose());
                upper = model.subtree("spine1");
                bones = new Matrix4f[model.size()];
                for (int i = 0; i < bones.length; i++) {
                    bones[i] = new Matrix4f();
                }
            }
        }
        return model != null;
    }

    public void tick() {
        if (!load()) {
            return;
        }
        ticks++;
        if (hag.getState() != state) {
            state = hag.getState();
            ticks = 0;
            // she comes out of nowhere in these two
            cut = state != HagState.REACH && state != HagState.APPEAR;
            if (!cut) {
                strands.reset();
            }
        }
        if (hag.isDeadOrDying() && !dying) {
            dying = true;
            cut = true;
        }
        walk();
        String clip = stateClip();
        if (clip != null) {
            markers(clip, ticks - 1, ticks);
        }
        if (dying) {
            markers("death", hag.deathTime - 1, hag.deathTime);
        }
        if (attack != null) {
            markers(attack.name, attackTicks - 1, attackTicks);
            if (++attackTicks > attack.length * 20) {
                attack = null;
            }
        }
        hurtTicks = hag.hurtTime == hag.hurtDuration - 1 && hag.hurtTime > 0 ? 0 : hurtTicks + 1;
        if (hag.clientEvent != 0) {
            if (hag.clientEvent == HagEntity.EVENT_STRUGGLE) {
                BedCamera.jolt(1);
            } else {
                boolean right = hag.clientEvent == HagEntity.EVENT_CLAW_RIGHT;
                attack = RigAssets.INSTANCE.clip(right ? "claw_right" : "claw_left");
                attackTicks = 0;
            }
            hag.clientEvent = 0;
        }
    }

    public HagState state() {
        return state;
    }

    public int ticks() {
        return ticks;
    }

    private void walk() {
        prevSpeed = speed;
        prevRunPhase = runPhase;
        double dx = hag.getX() - hag.xo;
        double dz = hag.getZ() - hag.zo;
        float moved = (float) Math.hypot(dx, dz);
        speed += (moved - speed) * 0.5F;
        Vec3 ahead = Vec3.directionFromRotation(0, hag.yBodyRot);
        runPhase += (dx * ahead.x + dz * ahead.z < 0 ? -moved : moved) / RUN_STRIDE;
        if (state == HagState.FIGHT && !dying && speed > 0.03F) {
            RigClip run = RigAssets.INSTANCE.clip("run");
            float from = Math.min(prevRunPhase, runPhase);
            float to = Math.max(prevRunPhase, runPhase);
            for (RigClip.Marker m : run.markers) {
                float at = Mth.floor(from) + m.time() / run.length;
                at += at <= from ? 1 : 0;
                if (at <= to) {
                    marker(m.name());
                }
            }
        }
    }

    @Nullable
    private String stateClip() {
        return switch (state) {
            case REACH -> "reach";
            case HOLD -> "hold";
            case EMERGE -> "emerge";
            case SCREAM -> "scream";
            case BURST -> "burst";
            case SNATCH -> "snatch";
            case THROW -> "throw";
            case VANISH -> "vanish";
            case APPEAR -> "appear";
            default -> null;
        };
    }

    private void markers(String clip, int from, int to) {
        for (RigClip.Marker m : RigAssets.INSTANCE.clip(clip).markers) {
            float at = m.time() * 20;
            if (at > from && at <= to) {
                marker(m.name());
            }
        }
    }

    private void marker(String name) {
        switch (name) {
            case "scratch" -> play(ModContent.SCRATCH, 1);
            case "taps" -> play(ModContent.TAPS, 1);
            case "drag" -> play(ModContent.DRAG, 1);
            case "grab" -> {
                play(ModContent.GRAB, 1.3F);
                BedCamera.jolt(1.6F);
            }
            case "creak" -> play(ModContent.CREAK, 1);
            case "crack" -> play(ModContent.CRACK, 1);
            case "slap" -> play(ModContent.SLAP, 1);
            case "swipe" -> play(ModContent.SWIPE, 0.9F);
            case "step" -> play(ModContent.STEP, 0.7F);
            case "fall" -> play(ModContent.THUD, 0.7F);
        }
    }

    private void play(Supplier<SoundEvent> sound, float volume) {
        float pitch = 0.95F + hag.getRandom().nextFloat() * 0.1F;
        double y = hag.getY() + 0.5;
        hag.level().playLocalSound(hag.getX(), y, hag.getZ(), sound.get(), hag.getSoundSource(), volume, pitch, false);
    }

    @Nullable
    public Matrix4f[] evaluate(float pt) {
        if (!load() || state == HagState.WAITING) {
            return null;
        }
        sample(pt);
        chain(pt);
        swing(pt);
        return bones;
    }

    // how much of her the dark has taken
    public float gone(float pt) {
        if (dying) {
            return Mth.clamp(((hag.deathTime + pt) / 20F - 2.3F) / 0.8F, 0, 1);
        }
        float t = (ticks + pt) / 20F;
        return switch (state) {
            case VANISH -> Mth.clamp((t - 0.3F) / 0.6F, 0, 1);
            case APPEAR -> 1 - Mth.clamp(t / 0.35F, 0, 1);
            default -> 0;
        };
    }

    // where the player in the bed looks: yaw, pitch, roll in degrees, then the way to the right, up and forward
    public void camera(float pt, float[] out) {
        if (!load() || state == HagState.WAITING || !state.atBed()) {
            return;
        }
        sample(pt);
        int i = model.bone("camera");
        Vector3f a = pose.rot[i].getEulerAnglesZYX(new Vector3f());
        out[0] = a.y * Mth.RAD_TO_DEG;
        out[1] = a.x * Mth.RAD_TO_DEG;
        out[2] = a.z * Mth.RAD_TO_DEG;
        out[3] = pose.pos[i].x;
        out[4] = pose.pos[i].y;
        out[5] = pose.pos[i].z;
    }

    // moves the body of the player she holds, starting from where it lies in the bed
    @Nullable
    public Matrix4f lift(float pt, Vec3 player, boolean ownEyes) {
        if (!load() || state != HagState.THROW) {
            return null;
        }
        sample(pt);
        Matrix4f m = new Matrix4f();
        pose.bone(model.bone(ownEyes ? "victim" : "victim_outside"), null, m);
        Vector3f way = hag.getPosition(pt).subtract(player).toVector3f();
        float turn = turn(pt);
        return new Matrix4f().translation(way).rotateY(turn).mul(m).rotateY(-turn).translate(way.negate());
    }

    private float turn(float pt) {
        return (180 - Mth.rotLerp(pt, hag.yBodyRotO, hag.yBodyRot)) * Mth.DEG_TO_RAD;
    }

    private void sample(float pt) {
        RigAssets assets = RigAssets.INSTANCE;
        String clip = stateClip();
        if (dying) {
            assets.clip("death").sample((hag.deathTime + pt) / 20F, pose);
        } else if (clip != null) {
            assets.clip(clip).sample((ticks + pt) / 20F, pose);
        } else {
            fight(pt);
        }
        if (hag.mirrored() && state.atBed()) {
            pose.mirror(scratch);
            pose.set(scratch);
        }
        // every clip starts where the last picture was and gets rid of the difference while it plays
        float time = hag.tickCount + pt;
        if (cut) {
            cut = false;
            cutTime = time;
            shown.difference(pose, rest);
        }
        float k = (time - cutTime) / BLEND_TICKS;
        if (k < 1) {
            pose.addDifference(rest, 1 - ease(k));
        }
        shown.set(pose);
    }

    private static float ease(float x) {
        x = Mth.clamp(x, 0, 1);
        return x * x * (3 - 2 * x);
    }

    private void fight(float pt) {
        RigAssets assets = RigAssets.INSTANCE;
        assets.clip("idle").sample((hag.tickCount + pt) / 20F, pose);
        RigClip run = assets.clip("run");
        run.sample(Mth.lerp(pt, prevRunPhase, runPhase) * run.length, scratch);
        float v = Mth.lerp(pt, prevSpeed, speed);
        pose.blend(scratch, ease((v - 0.02F) / 0.08F), null);
        if (attack != null) {
            float t = (attackTicks + pt) / 20F;
            attack.sample(t, scratch);
            pose.blend(scratch, ease(Math.min(t / 0.12F, (attack.length - t) / 0.2F)), upper);
        }
        RigClip hurt = assets.clip("hurt");
        float h = (hurtTicks + pt) / 20F;
        if (h < hurt.length) {
            hurt.sample(h, scratch);
            pose.add(scratch, hurt, 1);
        }
    }

    // parents come before children, so one pass is enough
    private void chain(float pt) {
        boolean look = state == HagState.FIGHT && !dying;
        float body = Mth.rotLerp(pt, hag.yBodyRotO, hag.yBodyRot);
        float yaw = look ? Mth.clamp(Mth.wrapDegrees(hag.getViewYRot(pt) - body), -50, 50) : 0;
        float pitch = look ? Mth.clamp(hag.getViewXRot(pt), -35, 35) : 0;
        Quaternionf half = new Quaternionf().rotationYXZ((-yaw / 2) * Mth.DEG_TO_RAD, (-pitch / 2) * Mth.DEG_TO_RAD, 0);
        int neck = model.bone("neck2");
        int head = model.bone("head");
        for (int i = 0; i < bones.length; i++) {
            int p = model.parent[i];
            pose.bone(i, p < 0 ? null : bones[p], bones[i]);
            if (look && (i == neck || i == head)) {
                turnInBody(i, half);
            }
        }
    }

    private void turnInBody(int i, Quaternionf q) {
        Vector3f j = bones[i].transformPosition(
            model.pivot[i * 3],
            model.pivot[i * 3 + 1],
            model.pivot[i * 3 + 2],
            new Vector3f()
        );
        bones[i].set(new Matrix4f().translation(j).rotate(q).translate(-j.x, -j.y, -j.z).mul(bones[i]));
    }

    private void swing(float pt) {
        float turn = turn(pt);
        float time = hag.tickCount + pt;
        float seconds = (time - strandTime) / 20F;
        // shaders draw everything twice
        if (seconds != 0) {
            Vec3 at = hag.getPosition(pt);
            Vec3 moved = at.subtract(strandPos);
            if (seconds < 0 || seconds > 0.5F || moved.lengthSqr() > 4) {
                strands.reset();
                moved = Vec3.ZERO;
            }
            strands.setBed(!state.atBed() ? 0 : hag.mirrored() ? -1 : 1, turn);
            strands.step(bones, turn, moved.toVector3f(), seconds);
            strandTime = time;
            strandPos = at;
        }
        strands.place(bones, turn, model);
    }
}
