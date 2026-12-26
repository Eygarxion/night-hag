package com.nighthag.world;

import net.minecraft.core.BlockPos;
import net.minecraft.core.Direction;
import net.minecraft.util.Mth;
import net.minecraft.world.level.Level;
import net.minecraft.world.phys.Vec3;

// Where she stands next to the bed. SIDE and FOOT (blocks from the pillow) must match tools/bed_scene.py
public record BedScene(BlockPos pillow, Direction foot, boolean mirrored) {
    public static final double SIDE = 1.05;
    public static final double FOOT = 0.95;

    // facing: the way the bed block faces, from foot to pillow
    public static BedScene choose(Level level, BlockPos pillow, Direction facing) {
        Direction foot = facing.getOpposite();
        int right = room(level, pillow, foot, foot.getClockWise());
        int left = room(level, pillow, foot, foot.getCounterClockWise());
        return new BedScene(pillow, foot, left > right || (left == right && level.random.nextBoolean()));
    }

    // next to the legs she needs the space, next to the pillow it is only her arm
    private static int room(Level level, BlockPos pillow, Direction foot, Direction side) {
        return (
            (free(level, pillow.relative(foot).relative(side)) ? 2 : 0) + (free(level, pillow.relative(side)) ? 1 : 0)
        );
    }

    private static boolean free(Level level, BlockPos p) {
        for (int i = 0; i < 2; i++) {
            if (!level.getBlockState(p.above(i)).getCollisionShape(level, p.above(i)).isEmpty()) {
                return false;
            }
        }
        return true;
    }

    private Vec3 out() {
        Direction side = mirrored ? foot.getCounterClockWise() : foot.getClockWise();
        return Vec3.atLowerCornerOf(side.getNormal())
            .scale(SIDE)
            .add(Vec3.atLowerCornerOf(foot.getNormal()).scale(FOOT));
    }

    public Vec3 position() {
        return Vec3.atBottomCenterOf(pillow).add(out());
    }

    public float yaw() {
        Vec3 d = out().reverse();
        return (float) (Mth.atan2(d.z, d.x) * Mth.RAD_TO_DEG) - 90;
    }
}
