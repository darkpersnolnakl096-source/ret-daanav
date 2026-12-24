package com.panch.retdaanav;

/** Numbers that make one creature differ from another. */
public record Spec(double health, double damage, double speed, Temper temper, double sight, double reach, boolean boss) {
    public enum Temper { PEACEFUL, RETALIATES, HUNTS }
}
