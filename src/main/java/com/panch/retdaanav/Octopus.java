package com.panch.retdaanav;

import net.minecraft.core.particles.ParticleTypes;
import net.minecraft.server.level.ServerLevel;
import net.minecraft.sounds.SoundEvents;
import net.minecraft.world.effect.MobEffectInstance;
import net.minecraft.world.effect.MobEffects;
import net.minecraft.world.entity.EntityType;
import net.minecraft.world.entity.LivingEntity;
import net.minecraft.world.level.Level;
import net.minecraft.world.phys.Vec3;

/** Moves in jet bursts. Provoke it and it flares, blinds you with ink, then grabs. */
public class Octopus extends Swimmer {
    private int angry, grabbing;
    private boolean fighting;

    public Octopus(EntityType<? extends Swimmer> type, Level level, Spec spec) {
        super(type, level, spec);
    }

    @Override
    protected void clientTick() {
        if (this.tickCount % 4 == 0) {
            mote(dust(0x5A1E8C, 1.3F), 5.0, 3.0, 0.01);
        }
    }

    @Override
    protected void behave(ServerLevel level, LivingEntity prey) {
        setAttacking(prey != null);
        if (prey == null) {
            this.fighting = false;
            int cycle = this.tickCount % 90;
            if (cycle < 40) {
                loopAnim("jet");
                // push hard at the start of each stroke, then glide
                wander(level, spec.speed() * (0.4 + 2.2 * Math.max(0, Math.sin(cycle % 26 / 26.0 * Math.PI))));
            } else {
                loopAnim("swim");
                wander(level, spec.speed() * 0.4);
            }
            return;
        }
        if (!this.fighting) {
            this.fighting = true;
            this.angry = 0;
            playAnim("flare", 58);
            ink(level, prey);
        }
        this.angry++;
        if (this.grabbing > 0) {
            this.grabbing--;
            turnTo(prey.position(), 10.0F);
            if (this.grabbing < 22 && this.grabbing > 8 && this.distanceTo(prey) < 12) {
                Vec3 pull = this.position().add(0, 1, 0).subtract(prey.position()).normalize().scale(0.14);
                prey.push(pull.x, pull.y, pull.z);
                prey.hurtMarked = true;
            }
            if (this.grabbing == 10 && this.distanceTo(prey) < spec.reach() + 2) {
                strike(level, prey, (float) spec.damage(), 0.2, 0);
            }
        } else if (this.angry > 40) {
            loopAnim("jet");
            chase(level, prey.position(), spec.speed() * 2.5);
            if (this.cooldown <= 0 && this.distanceTo(prey) < spec.reach() + 3) {
                this.cooldown = 90;
                this.grabbing = 40;
                playAnim("grab", 40);
            }
            if (this.angry % 160 == 0) {
                ink(level, prey);
            }
        }
    }

    private void ink(ServerLevel level, LivingEntity at) {
        level.sendParticles(ParticleTypes.SQUID_INK, getX(), getY() + 1.5, getZ(), 220, 2.5, 1.5, 2.5, 0.06);
        this.playSound(SoundEvents.SQUID_SQUIRT, 3.0F, 0.6F);
        if (fair(at) && this.distanceTo(at) < 10) {
            at.addEffect(new MobEffectInstance(MobEffects.BLINDNESS, 50, 0, false, false));
        }
    }
}
