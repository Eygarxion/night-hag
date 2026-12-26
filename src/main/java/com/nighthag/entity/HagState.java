package com.nighthag.entity;

public enum HagState {
    WAITING,
    REACH,
    HOLD,
    EMERGE,
    SCREAM,
    // straight from under the bed at the player's throat
    BURST,
    // the same when she is out already
    SNATCH,
    THROW,
    FIGHT,
    VANISH,
    APPEAR;

    private static final HagState[] ALL = values();

    public static HagState of(int id) {
        return ALL[Math.floorMod(id, ALL.length)];
    }

    // the player is still lying in bed
    public boolean atBed() {
        return ordinal() <= THROW.ordinal();
    }

    // the rest of her is under the bed
    public boolean onlyArm() {
        return this == REACH || this == HOLD;
    }
}
