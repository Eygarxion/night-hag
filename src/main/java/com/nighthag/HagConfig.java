package com.nighthag;

import net.neoforged.neoforge.common.ModConfigSpec;

public final class HagConfig {

    public static final ModConfigSpec SPEC;
    public static final ModConfigSpec.DoubleValue CHANCE;
    public static final ModConfigSpec.IntValue PRESSES;
    public static final ModConfigSpec.IntValue HOLD_SECONDS;
    public static final ModConfigSpec.DoubleValue HEALTH;
    public static final ModConfigSpec.DoubleValue DAMAGE;
    public static final ModConfigSpec.BooleanValue MOVE_CAMERA;

    static {
        ModConfigSpec.Builder b = new ModConfigSpec.Builder();
        CHANCE = b
            .comment("Chance per night that she comes when you go to bed.")
            .defineInRange("chance", 0.5, 0.0, 1.0);
        PRESSES = b
            .comment("How often you have to try to get up while she covers your mouth before she throws you.")
            .defineInRange("strugglePresses", 5, 1, 50);
        HOLD_SECONDS = b
            .comment("How long she covers your mouth before she shows herself, if you keep still.")
            .defineInRange("holdSeconds", 7, 1, 60);
        HEALTH = b.comment("Her health (2 = one heart).").defineInRange("health", 75.0, 1.0, 1000.0);
        DAMAGE = b.comment("Damage per hit (2 = one heart).").defineInRange("attackDamage", 3.0, 0.0, 100.0);
        MOVE_CAMERA = b.comment("Let your head turn towards her while you lie in bed.").define("moveCamera", true);
        SPEC = b.build();
    }

    private HagConfig() {}
}
