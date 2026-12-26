package com.nighthag.entity;

import com.nighthag.HagConfig;
import com.nighthag.registry.ModContent;
import com.nighthag.world.BedScene;
import com.nighthag.world.SleepWatcher;
import javax.annotation.Nullable;
import net.minecraft.core.BlockPos;
import net.minecraft.core.particles.ParticleTypes;
import net.minecraft.network.protocol.game.ClientboundSetEntityMotionPacket;
import net.minecraft.network.syncher.EntityDataAccessor;
import net.minecraft.network.syncher.EntityDataSerializers;
import net.minecraft.network.syncher.SynchedEntityData;
import net.minecraft.server.level.ServerLevel;
import net.minecraft.server.level.ServerPlayer;
import net.minecraft.sounds.SoundEvent;
import net.minecraft.tags.DamageTypeTags;
import net.minecraft.util.Mth;
import net.minecraft.world.damagesource.DamageSource;
import net.minecraft.world.entity.Entity;
import net.minecraft.world.entity.EntityType;
import net.minecraft.world.entity.LivingEntity;
import net.minecraft.world.entity.Pose;
import net.minecraft.world.entity.ai.attributes.AttributeSupplier;
import net.minecraft.world.entity.ai.attributes.Attributes;
import net.minecraft.world.entity.ai.control.BodyRotationControl;
import net.minecraft.world.entity.ai.goal.OpenDoorGoal;
import net.minecraft.world.entity.ai.navigation.GroundPathNavigation;
import net.minecraft.world.entity.monster.Monster;
import net.minecraft.world.entity.player.Player;
import net.minecraft.world.level.ClipContext;
import net.minecraft.world.level.Level;
import net.minecraft.world.level.block.state.BlockState;
import net.minecraft.world.phys.AABB;
import net.minecraft.world.phys.HitResult;
import net.minecraft.world.phys.Vec3;

public class HagEntity extends Monster {

    private static final EntityDataAccessor<Byte> STATE = SynchedEntityData.defineId(
        HagEntity.class,
        EntityDataSerializers.BYTE
    );
    private static final EntityDataAccessor<Integer> VICTIM = SynchedEntityData.defineId(
        HagEntity.class,
        EntityDataSerializers.INT
    );
    private static final EntityDataAccessor<Boolean> MIRRORED = SynchedEntityData.defineId(
        HagEntity.class,
        EntityDataSerializers.BOOLEAN
    );

    public static final byte EVENT_CLAW_RIGHT = 70;
    public static final byte EVENT_CLAW_LEFT = 71;
    public static final byte EVENT_STRUGGLE = 72;

    private static final int WAIT_TICKS = 500;
    // the clips in tools/bed_scene.py are this long
    private static final int REACH_TICKS = 100;
    private static final int EMERGE_TICKS = 88;
    private static final int OUT_OF_BED_TICK = 24;
    private static final int SCREAM_TICKS = 44;
    private static final int BURST_TICKS = 10;
    private static final int SNATCH_TICKS = 8;
    private static final int THROW_TICKS = 35;
    private static final int LET_GO_TICK = 22;
    private static final int VANISH_TICKS = 20;
    private static final int APPEAR_TICKS = 16;
    private static final int HIT_TICK = 8;
    private static final double ARMS_LENGTH = 2;
    private static final int DEATH_TICKS = 64;
    private static final int LONGEST_FIGHT = 20 * 150;

    // picked up by the animator on the next client tick
    public byte clientEvent;

    private int stateTicks;

    @Nullable
    private ServerPlayer victim;

    private float struggle;
    private int lastStruggle;
    private int fightTicks;
    private int attackCooldown = 20;
    private int hitTimer = -1;
    private int stuckTicks;
    private int stepCooldown = 160;
    private int thrownTicks = -1;
    private boolean leaving;

    public HagEntity(EntityType<? extends HagEntity> type, Level level) {
        super(type, level);
        xpReward = 20;
        noCulling = true;
        if (getNavigation() instanceof GroundPathNavigation nav) {
            nav.setCanOpenDoors(true);
            nav.setCanFloat(true);
        }
    }

    @Override
    protected void registerGoals() {
        goalSelector.addGoal(1, new OpenDoorGoal(this, false));
    }

    public static AttributeSupplier.Builder createAttributes() {
        return Monster.createMonsterAttributes()
            .add(Attributes.MAX_HEALTH, 75)
            .add(Attributes.MOVEMENT_SPEED, 0.31)
            .add(Attributes.ATTACK_DAMAGE, 3)
            .add(Attributes.FOLLOW_RANGE, 40)
            .add(Attributes.STEP_HEIGHT, 1.1)
            .add(Attributes.KNOCKBACK_RESISTANCE, 0.3);
    }

    @Override
    protected void defineSynchedData(SynchedEntityData.Builder data) {
        super.defineSynchedData(data);
        data.define(STATE, (byte) HagState.FIGHT.ordinal());
        data.define(VICTIM, 0);
        data.define(MIRRORED, false);
    }

    @Override
    public void onSyncedDataUpdated(EntityDataAccessor<?> key) {
        super.onSyncedDataUpdated(key);
        if (STATE.equals(key)) {
            stateTicks = 0;
        }
    }

    public HagState getState() {
        return HagState.of(entityData.get(STATE));
    }

    public void setState(HagState state) {
        entityData.set(STATE, (byte) state.ordinal());
        stateTicks = 0;
        boolean ghost = state != HagState.FIGHT;
        noPhysics = ghost;
        setNoGravity(ghost);
        if (ghost) {
            getNavigation().stop();
            setDeltaMovement(Vec3.ZERO);
        }
    }

    public int stateTicks() {
        return stateTicks;
    }

    public boolean mirrored() {
        return entityData.get(MIRRORED);
    }

    public boolean haunts(Entity e) {
        return entityData.get(VICTIM) == e.getId() && getState().atBed();
    }

    public void haunt(ServerPlayer player, BedScene scene) {
        victim = player;
        entityData.set(VICTIM, player.getId());
        entityData.set(MIRRORED, scene.mirrored());
        Vec3 p = scene.position();
        moveTo(p.x, p.y, p.z, scene.yaw(), 0);
        yBodyRot = yHeadRot = scene.yaw();
        setState(HagState.WAITING);
        getAttribute(Attributes.MAX_HEALTH).setBaseValue(HagConfig.HEALTH.get());
        getAttribute(Attributes.ATTACK_DAMAGE).setBaseValue(HagConfig.DAMAGE.get());
        setHealth(getMaxHealth());
        setPersistenceRequired();
    }

    public void struggle() {
        HagState s = getState();
        if (tickCount - lastStruggle < 3) {
            return;
        }
        lastStruggle = tickCount;
        if (s == HagState.WAITING) {
            if (stateTicks > 10) {
                setState(HagState.REACH);
            }
        } else if (s == HagState.HOLD || s == HagState.EMERGE) {
            level().broadcastEntityEvent(this, EVENT_STRUGGLE);
            playSound(ModContent.MUFFLED.get(), 0.9F, 0.95F + random.nextFloat() * 0.1F);
            struggle++;
            if (s == HagState.HOLD && enough()) {
                setState(HagState.BURST);
            }
        }
    }

    private boolean enough() {
        return struggle > HagConfig.PRESSES.get() - 0.5F;
    }

    // the player in the bed gets his own, closer version of these from BedSounds
    private void playForOthers(SoundEvent sound, float volume) {
        level().playSound(victim, getX(), getY() + 1, getZ(), sound, getSoundSource(), volume, 1);
    }

    @Override
    public void tick() {
        super.tick();
        stateTicks++;
        if (level() instanceof ServerLevel level && isAlive()) {
            if (getState().atBed()) {
                tickBed(level);
            } else {
                tickFight(level);
            }
            tickThrown(level);
        }
    }

    // ground friction and falling are pointless while she is a ghost next to the bed
    @Override
    public void travel(Vec3 input) {
        if (getState() == HagState.FIGHT || isDeadOrDying()) {
            super.travel(input);
        }
    }

    private void tickBed(ServerLevel level) {
        HagState s = getState();
        boolean asleep = victim != null && victim.isAlive() && victim.isSleeping() && victim.level() == level;
        if (!asleep && !(s == HagState.THROW && stateTicks >= LET_GO_TICK)) {
            leave();
            return;
        }
        switch (s) {
            case WAITING -> {
                if (stateTicks % 140 == 90) {
                    playSound(ModContent.CREAK.get(), 0.7F, 0.95F);
                }
                if (stateTicks > WAIT_TICKS) {
                    setState(HagState.REACH);
                }
            }
            case REACH -> {
                if (stateTicks >= REACH_TICKS) {
                    setState(HagState.HOLD);
                }
            }
            case HOLD -> {
                struggle = Math.max(0, struggle - 0.01F);
                if (stateTicks % 64 == 8) {
                    playSound(ModContent.BREATH.get(), 1, 1);
                }
                if (stateTicks > HagConfig.HOLD_SECONDS.get() * 20) {
                    setState(HagState.EMERGE);
                }
            }
            case EMERGE -> {
                if (stateTicks == 22) {
                    playSound(ModContent.RATTLE.get(), 1, 1);
                }
                if (enough() && stateTicks >= OUT_OF_BED_TICK) {
                    setState(HagState.SNATCH);
                } else if (stateTicks >= EMERGE_TICKS) {
                    setState(HagState.SCREAM);
                    playForOthers(ModContent.SCREAM.get(), 2.5F);
                }
            }
            case SCREAM -> {
                if (stateTicks >= SCREAM_TICKS) {
                    SleepWatcher.setSleepTimer(victim, 100);
                    smoke(level);
                    discard();
                }
            }
            case BURST, SNATCH -> {
                if (stateTicks >= (s == HagState.BURST ? BURST_TICKS : SNATCH_TICKS)) {
                    setState(HagState.THROW);
                    playForOthers(ModContent.ROAR.get(), 2);
                }
            }
            case THROW -> {
                if (stateTicks == LET_GO_TICK) {
                    letGo(level);
                } else if (stateTicks >= THROW_TICKS) {
                    standSomewhereFree(level);
                    setTarget(victim);
                    setState(HagState.FIGHT);
                }
            }
        }
    }

    private void letGo(ServerLevel level) {
        BlockPos bed = victim.getSleepingPos().orElse(victim.blockPosition());
        victim.stopSleepInBed(true, true);
        Vec3 start = victim.position();
        for (double up : new double[] { 0.65, 0.8, 0.95 }) {
            Vec3 p = Vec3.upFromBottomCenterOf(bed, up);
            if (level.noCollision(victim, standingAt(p))) {
                start = p;
            }
        }
        Vec3 away = start.subtract(position()).multiply(1, 0, 1).normalize();
        Vec3 best = away;
        double room = 0;
        double most = 0;
        for (int i = 0; i < 16; i++) {
            Vec3 d = Vec3.directionFromRotation(0, i * 22.5F);
            double free = freeWay(level, start, d);
            // the way her arms are pushing, not back over her own shoulder
            double score = free * (1 + 0.7 * d.dot(away));
            if (score > most) {
                most = score;
                room = free;
                best = d;
            }
        }
        float yaw = (float) (Mth.atan2(-away.z, -away.x) * Mth.RAD_TO_DEG) - 90;
        victim.connection.teleport(start.x, start.y, start.z, yaw, 2);
        victim.setOnGround(false);
        victim.setDeltaMovement(best.scale(0.25 + room * 0.15).add(0, 0.42, 0));
        // hurtMarked would tell him two ticks later, when he is back on the mattress
        victim.connection.send(new ClientboundSetEntityMotionPacket(victim));
        thrownTicks = 0;
        playSound(ModContent.THROW.get(), 1.8F, 1);
    }

    private AABB standingAt(Vec3 p) {
        return victim.getDimensions(Pose.STANDING).makeBoundingBox(p);
    }

    private double freeWay(ServerLevel level, Vec3 start, Vec3 way) {
        AABB box = standingAt(start.add(0, 0.2, 0));
        double free = 0;
        while (free < 5) {
            Vec3 step = way.scale(free + 0.25);
            // the game moves him along one axis after the other, the first long step must not catch a corner
            AABB next = free < 1 ? box.expandTowards(step) : box.move(step);
            if (!level.noCollision(victim, next)) {
                break;
            }
            free += 0.25;
        }
        return free;
    }

    private void tickThrown(ServerLevel level) {
        if (thrownTicks < 0 || victim == null) {
            return;
        }
        thrownTicks++;
        victim.fallDistance = 0;
        if (thrownTicks > 6 && (victim.onGround() || thrownTicks > 30)) {
            thrownTicks = -1;
            level.playSound(null, victim.blockPosition(), ModContent.THUD.get(), getSoundSource(), 1.6F, 1);
            victim.hurt(damageSources().mobAttack(this), Math.min(2, Math.max(0, victim.getHealth() - 1)));
        }
    }

    private void standSomewhereFree(ServerLevel level) {
        if (level.noCollision(this)) {
            return;
        }
        Vec3 p = findSpot(level, position(), 0, 3);
        if (p == null && victim != null) {
            p = victim.position();
        }
        if (p != null) {
            moveTo(p.x, p.y, p.z, getYRot(), 0);
        }
    }

    @Nullable
    private Vec3 findSpot(ServerLevel level, Vec3 around, double min, double max) {
        for (int i = 0; i < 40; i++) {
            double a = random.nextDouble() * Math.PI * 2;
            double d = min + random.nextDouble() * (max - min);
            for (int dy = 1; dy >= -2; dy--) {
                Vec3 p = new Vec3(around.x + Math.cos(a) * d, Math.floor(around.y) + dy, around.z + Math.sin(a) * d);
                AABB box = getDimensions(getPose()).makeBoundingBox(p);
                if (
                    level.noCollision(this, box) && !level.noCollision(this, box.move(0, -0.6, 0)) && canSee(level, p)
                ) {
                    return p;
                }
            }
        }
        return null;
    }

    private boolean canSee(ServerLevel level, Vec3 p) {
        LivingEntity t = victim != null ? victim : getTarget();
        return (
            t == null ||
            level
                .clip(
                    new ClipContext(
                        p.add(0, 1.6, 0),
                        t.getEyePosition(),
                        ClipContext.Block.COLLIDER,
                        ClipContext.Fluid.NONE,
                        this
                    )
                )
                .getType() == HitResult.Type.MISS
        );
    }

    private void tickFight(ServerLevel level) {
        switch (getState()) {
            case VANISH -> {
                if (stateTicks == 1) {
                    playSound(ModContent.VANISH.get(), 1.4F, 1);
                    smoke(level);
                }
                if (stateTicks >= VANISH_TICKS) {
                    reappear(level);
                }
                return;
            }
            case APPEAR -> {
                if (stateTicks >= APPEAR_TICKS) {
                    setState(HagState.FIGHT);
                }
                return;
            }
        }
        LivingEntity target = getTarget();
        if (target == null) {
            target = level.getNearestPlayer(getX(), getY(), getZ(), 24, e -> e instanceof Player p && canFight(p));
            setTarget(target);
        }
        if (++fightTicks > LONGEST_FIGHT || level.isDay() || target == null || !canFight(target)) {
            leave();
            return;
        }
        double dist = distanceTo(target);
        getLookControl().setLookAt(target, 40, 40);
        if (dist > ARMS_LENGTH) {
            if (tickCount % 5 == 0) {
                getNavigation().moveTo(target, 1);
            }
        } else {
            getNavigation().stop();
            // close enough to claw, any closer and she would stand inside the player
            double tooClose = ARMS_LENGTH - 0.4 - dist;
            if (tooClose > 0) {
                Vec3 back = position().subtract(target.position()).multiply(1, 0, 1).normalize();
                setDeltaMovement(getDeltaMovement().add(back.scale(0.05 + tooClose * 0.12)));
            }
        }
        strike(target, dist);
        if (random.nextInt(170) == 0) {
            playSound(ModContent.LAUGH.get(), 1.4F, 0.95F + random.nextFloat() * 0.1F);
        }
        // round the corner, up a pillar, pushed against a wall: she steps through the dark instead
        boolean stuck = (dist > 3 || dist < 1) && getDeltaMovement().horizontalDistanceSqr() < 0.0009;
        stuckTicks = stuck ? stuckTicks + 1 : Math.max(0, stuckTicks - 2);
        stepCooldown--;
        if (stuckTicks > 30 || (stepCooldown < 0 && hitTimer < 0 && random.nextInt(60) == 0)) {
            stuckTicks = 0;
            stepCooldown = 180 + random.nextInt(120);
            setState(HagState.VANISH);
        }
    }

    private boolean canFight(LivingEntity e) {
        return (
            e.isAlive() &&
            e.level() == level() &&
            e.distanceToSqr(this) < 48 * 48 &&
            !(e instanceof Player p && p.isSpectator())
        );
    }

    private void strike(LivingEntity target, double dist) {
        if (hitTimer >= 0) {
            if (--hitTimer < 0 && dist < 2.7 && hasLineOfSight(target)) {
                doHurtTarget(target);
            }
        } else if (--attackCooldown <= 0 && dist < 2.2 && hasLineOfSight(target)) {
            level().broadcastEntityEvent(this, random.nextBoolean() ? EVENT_CLAW_RIGHT : EVENT_CLAW_LEFT);
            playSound(ModContent.ATTACK.get(), 1.2F, 0.95F + random.nextFloat() * 0.1F);
            hitTimer = HIT_TICK;
            attackCooldown = 36 + random.nextInt(18);
        }
    }

    private void reappear(ServerLevel level) {
        LivingEntity target = getTarget();
        if (leaving || target == null) {
            discard();
            return;
        }
        Vec3 behind = target.position().subtract(target.getLookAngle().multiply(1, 0, 1).normalize().scale(2.5));
        Vec3 p = findSpot(level, behind, 0, 1.5);
        if (p == null) {
            p = findSpot(level, target.position(), 1.5, 5);
        }
        if (p != null) {
            double dx = target.getX() - p.x;
            double dz = target.getZ() - p.z;
            float yaw = (float) (Mth.atan2(dz, dx) * Mth.RAD_TO_DEG) - 90;
            moveTo(p.x, p.y, p.z, yaw, 0);
            yBodyRot = yHeadRot = yaw;
        }
        attackCooldown = 14;
        setState(HagState.APPEAR);
        playSound(ModContent.APPEAR.get(), 1.4F, 1);
    }

    public void leave() {
        HagState s = getState();
        if (s == HagState.WAITING || s.onlyArm()) {
            discard();
            return;
        }
        leaving = true;
        setState(HagState.VANISH);
    }

    private void smoke(ServerLevel level) {
        level.sendParticles(ParticleTypes.LARGE_SMOKE, getX(), getY() + 1, getZ(), 40, 0.35, 0.7, 0.35, 0.02);
        level.sendParticles(ParticleTypes.SQUID_INK, getX(), getY() + 1, getZ(), 25, 0.3, 0.6, 0.3, 0.03);
    }

    @Override
    public boolean isInvulnerableTo(DamageSource source) {
        boolean ghost = getState() != HagState.FIGHT && !source.is(DamageTypeTags.BYPASSES_INVULNERABILITY);
        return ghost || super.isInvulnerableTo(source);
    }

    @Override
    public boolean shouldBeSaved() {
        return getState() == HagState.FIGHT && super.shouldBeSaved();
    }

    // minimaps would show her under the bed long before the hand does
    @Override
    public boolean isInvisible() {
        return getState() == HagState.WAITING || super.isInvisible();
    }

    @Override
    public boolean isPickable() {
        return !getState().atBed() && super.isPickable();
    }

    // her head sticks out in front of the hitbox when she leans over
    @Override
    public float getPickRadius() {
        return 0.25F;
    }

    // the body always turns with the head, or the claws would miss what she looks at
    @Override
    protected BodyRotationControl createBodyControl() {
        return new BodyRotationControl(this) {
            @Override
            public void clientTick() {
                if (getState() == HagState.FIGHT) {
                    yBodyRot = Mth.approachDegrees(yBodyRot, yHeadRot, 15);
                }
            }
        };
    }

    @Override
    public boolean isPushable() {
        return getState() == HagState.FIGHT && super.isPushable();
    }

    @Override
    public boolean isInWall() {
        return false;
    }

    @Override
    public boolean causeFallDamage(float distance, float modifier, DamageSource source) {
        return false;
    }

    @Override
    public boolean isPreventingPlayerRest(Player player) {
        return !getState().atBed();
    }

    @Override
    public boolean removeWhenFarAway(double distance) {
        return false;
    }

    @Override
    public AABB getBoundingBoxForCulling() {
        return getBoundingBox().inflate(2.5);
    }

    @Override
    protected void tickDeath() {
        deathTime++;
        if (deathTime >= DEATH_TICKS && level() instanceof ServerLevel level && !isRemoved()) {
            smoke(level);
            remove(RemovalReason.KILLED);
        }
    }

    @Override
    protected SoundEvent getHurtSound(DamageSource source) {
        return ModContent.HURT.get();
    }

    @Override
    protected SoundEvent getDeathSound() {
        return ModContent.DEATH.get();
    }

    @Override
    public int getAmbientSoundInterval() {
        return Integer.MAX_VALUE;
    }

    // steps are played on the client, see HagAnimator
    @Override
    protected void playStepSound(BlockPos pos, BlockState state) {}

    @Override
    public void handleEntityEvent(byte id) {
        if (level().isClientSide() && id >= EVENT_CLAW_RIGHT && id <= EVENT_STRUGGLE) {
            clientEvent = id;
        } else {
            super.handleEntityEvent(id);
        }
    }
}
