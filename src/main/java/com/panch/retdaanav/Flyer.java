package com.panch.retdaanav;

import net.minecraft.core.particles.ParticleTypes;
import net.minecraft.server.level.ServerLevel;
import net.minecraft.sounds.SoundEvents;
import net.minecraft.world.entity.EntityType;
import net.minecraft.world.entity.LivingEntity;
import net.minecraft.world.level.Level;
import net.minecraft.world.level.levelgen.Heightmap;
import net.minecraft.world.level.storage.ValueInput;
import net.minecraft.world.level.storage.ValueOutput;
import net.minecraft.world.phys.Vec3;

/** Circles its home, then swoops at prey and climbs back up. */
public class Flyer extends Creature {
    private final double radius, height;
    private final boolean breathesFire;
    private Vec3 home;
    private double angle;
    private int rest = 100, swoop;

    public Flyer(EntityType<? extends Flyer> type, Level level, Spec spec, double radius, double height, boolean breathesFire) {
        super(type, level, spec);
        this.radius = radius;
        this.height = height;
        this.breathesFire = breathesFire;
    }

    @Override
    protected void customServerAiStep(ServerLevel level) {
        if (this.home == null) {
            this.home = this.position();
        }
        if (this.cooldown > 0) {
            this.cooldown--;
        }
        LivingEntity prey = prey(level);
        if (prey != null && prey.position().distanceTo(this.home) > this.radius + spec.sight()) {
            prey = null;
        }
        if (this.swoop > 0 && prey != null) {
            this.swoop--;
            Vec3 aim = prey.position().add(0, breathesFire ? 6.0 : 1.0, 0);
            fly(aim, spec.speed() * 1.7, 9.0F);
            if (breathesFire && this.distanceTo(prey) < 24.0) {
                breathe(level, prey);
            }
            if (tryBite(level, prey) || this.swoop == 0) {
                this.swoop = 0;
                this.rest = 120;
            }
        } else {
            this.swoop = 0;
            this.angle += spec.speed() / this.radius;
            double x = this.home.x + Math.cos(this.angle) * this.radius;
            double z = this.home.z + Math.sin(this.angle) * this.radius;
            int ground = level.getHeight(Heightmap.Types.MOTION_BLOCKING, (int) Math.floor(x), (int) Math.floor(z));
            fly(new Vec3(x, Math.max(this.home.y, ground) + this.height, z), spec.speed(), 6.0F);
            if (prey != null && --this.rest <= 0) {
                this.swoop = 140;
                this.playSound(SoundEvents.ENDER_DRAGON_GROWL, breathesFire ? 8.0F : 1.0F, breathesFire ? 0.7F : 1.8F);
            }
        }
        setAttacking(this.swoop > 0 && prey != null && this.distanceTo(prey) < 28.0);
    }

    private void fly(Vec3 aim, double speed, float turn) {
        Vec3 to = aim.subtract(this.position());
        if (to.length() < 0.5) {
            return;
        }
        faceMotion(to.x, to.y, to.z, turn);
        double yaw = Math.toRadians(this.getYRot());
        double rise = Math.max(-speed, Math.min(speed * 0.8, to.y * 0.12));
        this.setPos(this.getX() - Math.sin(yaw) * speed, this.getY() + rise, this.getZ() + Math.cos(yaw) * speed);
    }

    private void breathe(ServerLevel level, LivingEntity prey) {
        Vec3 mouth = this.position().add(0, 3.0, 0);
        Vec3 dir = prey.position().add(0, 1.0, 0).subtract(mouth).normalize();
        for (int i = 4; i < 24; i += 2) {
            Vec3 p = mouth.add(dir.scale(i));
            level.sendParticles(ParticleTypes.FLAME, p.x, p.y, p.z, 8, i * 0.05, i * 0.05, i * 0.05, 0.02);
        }
        if (this.swoop % 10 == 0 && prey.position().subtract(mouth).normalize().dot(dir) > 0.9) {
            prey.igniteForSeconds(4.0F);
            prey.hurtServer(level, this.damageSources().mobAttack(this), 5.0F);
        }
    }

    @Override
    protected void addAdditionalSaveData(ValueOutput output) {
        super.addAdditionalSaveData(output);
        if (this.home != null) {
            output.store("Home", Vec3.CODEC, this.home);
        }
    }

    @Override
    protected void readAdditionalSaveData(ValueInput input) {
        super.readAdditionalSaveData(input);
        this.home = input.read("Home", Vec3.CODEC).orElse(null);
    }
}
