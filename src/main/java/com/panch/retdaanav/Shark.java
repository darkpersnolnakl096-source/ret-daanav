package com.panch.retdaanav;

import net.minecraft.server.level.ServerLevel;
import net.minecraft.sounds.SoundEvents;
import net.minecraft.world.entity.EntityType;
import net.minecraft.world.entity.LivingEntity;
import net.minecraft.world.level.Level;

/** Circles its prey first, then charges in with the jaws open. Sometimes leaps clean out of the water. */
public class Shark extends Swimmer {
    private int time;
    private boolean charging;

    public Shark(EntityType<? extends Swimmer> type, Level level, Spec spec) {
        super(type, level, spec);
    }

    @Override
    protected void clientTick() {
        if (attacking() && this.tickCount % 2 == 0) {
            mote(dust(0xC8141E, 1.4F), 4.0, 2.0, 0.01);
        }
    }

    @Override
    protected void behave(ServerLevel level, LivingEntity prey) {
        setAttacking(prey != null);
        if (prey == null) {
            this.time = 0;
            this.charging = false;
            wander(level, spec.speed() * 0.8);
            loopAnim("swim");
            if (this.busy <= 0 && this.random.nextInt(900) == 0 && surfaceAbove(level) - getY() < 8) {
                playAnim("leap", 36);
                leap(ahead(10), 0.45, 0.8);
            }
            return;
        }
        this.time++;
        if (!this.charging) {
            loopAnim("stalk");
            circle(level, prey.position(), 9.0, spec.speed() * 1.2);
            if (this.time > 60 + this.random.nextInt(60)) {
                this.charging = true;
                this.time = 0;
                this.playSound(SoundEvents.PHANTOM_BITE, 2.0F, 0.6F);
            }
        } else {
            loopAnim("charge");
            chase(level, prey.position(), spec.speed() * 2.4);
            if (tryBite(level, prey)) {
                playAnim("bite", 32);
                this.charging = false;
                this.time = 0;
            } else if (this.time > 60) {
                this.charging = false;
                this.time = 0;
            }
        }
    }
}
