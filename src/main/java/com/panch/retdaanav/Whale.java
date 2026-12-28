package com.panch.retdaanav;

import net.minecraft.core.particles.ParticleTypes;
import net.minecraft.server.level.ServerLevel;
import net.minecraft.sounds.SoundEvents;
import net.minecraft.world.entity.EntityType;
import net.minecraft.world.entity.LivingEntity;
import net.minecraft.world.level.Level;
import net.minecraft.world.phys.Vec3;

/** The gentle giant: cruises, comes up to blow, lifts its flukes and dives, sings, and now and then breaches. */
public class Whale extends Swimmer {
    private int breathIn = 300, blow;
    private boolean rising;

    public Whale(EntityType<? extends Swimmer> type, Level level, Spec spec) {
        super(type, level, spec);
    }

    @Override
    protected void clientTick() {
        if (this.tickCount % 6 == 0) {
            mote(net.minecraft.core.particles.ParticleTypes.GLOW, 12.0, 5.0, 0.02);
        }
    }

    @Override
    protected void behave(ServerLevel level, LivingEntity prey) {
        if (this.blow > 0) {
            // lying at the surface, blowing
            this.blow--;
            if (this.blow > 20 && this.blow < 48) {
                Vec3 hole = ahead(4);
                for (int i = 0; i < 10; i++) {
                    level.sendParticles(ParticleTypes.CLOUD, hole.x, getY() + 5 + i * 0.8, hole.z, 6, i * 0.12, 0.2, i * 0.12, 0.02);
                    level.sendParticles(ParticleTypes.SPLASH, hole.x, getY() + 6 + i * 0.6, hole.z, 12, i * 0.2, 0.3, i * 0.2, 0.1);
                }
            }
            if (this.blow == 0) {
                playAnim("fluke", 80);
                this.breathIn = 700 + this.random.nextInt(600);
            }
            return;
        }
        if (--this.breathIn <= 0 && !this.rising) {
            this.rising = true;
        }
        if (this.rising) {
            double top = surfaceAbove(level) - getBbHeight() * 0.8;
            Vec3 up = ahead(10);
            chase(level, new Vec3(up.x, top + 1, up.z), spec.speed());
            loopAnim("swim");
            if (getY() > top - 1.5 || this.breathIn < -300) {
                this.rising = false;
                if (this.random.nextInt(4) == 0) {
                    playAnim("breach", 60);
                    leap(ahead(10), 0.3, 0.85);
                    this.breathIn = 900;
                } else {
                    this.blow = 60;
                    playAnim("spout", 60);
                    this.playSound(SoundEvents.DOLPHIN_SPLASH, 6.0F, 0.4F);
                }
            }
            return;
        }
        wander(level, spec.speed());
        loopAnim((this.tickCount / 200) % 3 == 0 ? "rest" : "swim");
        if (this.busy <= 0 && this.random.nextInt(700) == 0) {
            playAnim("sing", 62);
            this.playSound(SoundEvents.ELDER_GUARDIAN_AMBIENT, 6.0F, 0.5F);
            this.playSound(SoundEvents.DOLPHIN_AMBIENT_WATER, 6.0F, 0.4F);
        }
    }
}
