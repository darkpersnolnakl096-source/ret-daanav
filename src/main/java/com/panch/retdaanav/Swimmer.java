package com.panch.retdaanav;

import net.minecraft.core.BlockPos;
import net.minecraft.server.level.ServerLevel;
import net.minecraft.sounds.SoundEvents;
import net.minecraft.tags.FluidTags;
import net.minecraft.util.Mth;
import net.minecraft.world.entity.EntityType;
import net.minecraft.world.entity.LivingEntity;
import net.minecraft.world.level.Level;
import net.minecraft.world.level.LevelReader;
import net.minecraft.world.phys.Vec3;

/** Swims from point to point inside the water, taking turns between diving deep and coming up. */
public class Swimmer extends Creature {
    private Vec3 goal;
    private int goalTicks;
    private boolean goDeep;

    public Swimmer(EntityType<? extends Swimmer> type, Level level, Spec spec) {
        super(type, level, spec);
    }

    /** The vanilla Mob rule refuses to spawn anything inside a liquid. */
    @Override
    public boolean checkSpawnObstruction(LevelReader level) {
        return level.isUnobstructed(this);
    }

    private static boolean water(ServerLevel level, double x, double y, double z) {
        BlockPos pos = BlockPos.containing(x, y, z);
        return level.hasChunkAt(pos) && level.getFluidState(pos).is(FluidTags.WATER);
    }

    private float turnRate() {
        if (spec.health() <= 4) {
            return 14.0F;
        }
        return this.getBbWidth() > 5 ? 4.0F : 8.0F;
    }

    @Override
    protected void customServerAiStep(ServerLevel level) {
        if (this.cooldown > 0) {
            this.cooldown--;
        }
        if (!water(level, this.getX(), this.getY() + 0.2, this.getZ())) {
            // stranded: sink until there is ground or water
            if (level.getBlockState(BlockPos.containing(this.getX(), this.getY() - 0.3, this.getZ())).isAir()) {
                this.setPos(this.getX(), this.getY() - 0.3, this.getZ());
            }
            setAttacking(false);
            this.goal = null;
            return;
        }
        if (spec.boss() && this.tickCount % 240 == 0 && level.getNearestPlayer(this, 120.0) != null) {
            this.playSound(SoundEvents.WARDEN_ROAR, 8.0F, 0.5F);
        }
        LivingEntity prey = prey(level);
        if (prey != null && !prey.isInWater()
                && !(spec.boss() && prey.getVehicle() != null && prey.getVehicle().isInWater())) {
            prey = null;
        }
        if (prey != null && this.home != null && prey.position().distanceTo(this.home) > 110.0) {
            prey = null;
        }
        double speed = spec.speed();
        double arrive = Math.max(2.5, this.getBbWidth());
        if (prey != null) {
            this.goal = prey.position().add(0, prey.isInWater() ? 0 : -2.0, 0);
            this.goalTicks = 0;
            speed *= 1.6;
            tryBite(level, prey);
        } else if (this.goal == null || --this.goalTicks <= 0 || this.position().distanceTo(this.goal) < arrive) {
            this.goal = pickGoal(level);
            this.goalTicks = 160;
        }
        setAttacking(prey != null && this.distanceTo(prey) < spec.reach() + 6.0);

        double hx, hz, rise;
        if (this.goal != null) {
            Vec3 to = this.goal.subtract(this.position());
            hx = to.x;
            hz = to.z;
            rise = Mth.clamp(to.y * 0.08, -speed * 0.7, speed * 0.7);
        } else {
            // nowhere picked yet: keep circling slowly
            double yaw = Math.toRadians(this.getYRot() + 20.0F);
            hx = -Math.sin(yaw);
            hz = Math.cos(yaw);
            rise = 0;
        }
        double flat = Math.sqrt(hx * hx + hz * hz);
        if (flat > 0.3) {
            faceMotion(hx / flat * speed, rise, hz / flat * speed, turnRate());
        }
        double yaw = Math.toRadians(this.getYRot());
        double nx = this.getX() - Math.sin(yaw) * speed, nz = this.getZ() + Math.cos(yaw) * speed;
        if (water(level, nx, this.getY() + rise + 0.2, nz)) {
            this.setPos(nx, this.getY() + rise, nz);
        } else if (water(level, nx, this.getY() + 0.2, nz)) {
            this.setPos(nx, this.getY(), nz); // surface or floor in the way: swim level
        } else {
            // a wall ahead: turn away and choose somewhere else
            float turned = this.getYRot() + 30.0F;
            this.setYRot(turned);
            this.yBodyRot = turned;
            this.yHeadRot = turned;
            if (water(level, this.getX(), this.getY() + rise + 0.2, this.getZ())) {
                this.setPos(this.getX(), this.getY() + rise, this.getZ());
            }
            this.goal = null;
        }
    }

    /** A point reachable through water, or null if none was found this time. */
    private Vec3 pickGoal(ServerLevel level) {
        double range = spec.boss() ? 32.0 : 20.0;
        this.goDeep = !this.goDeep;
        boolean strayed = this.home != null && this.position().distanceTo(this.home) > 40.0;
        for (int tries = 0; tries < 16; tries++) {
            Vec3 around = strayed ? this.home : this.position();
            double x = around.x + (this.random.nextDouble() * 2 - 1) * range;
            double z = around.z + (this.random.nextDouble() * 2 - 1) * range;
            BlockPos.MutableBlockPos pos = BlockPos.containing(x, this.getY() + 0.2, z).mutable();
            if (!level.hasChunkAt(pos) || !level.getFluidState(pos).is(FluidTags.WATER)) {
                continue;
            }
            int top = pos.getY(), bottom = pos.getY();
            while (top - pos.getY() < 40 && level.getFluidState(pos.atY(top + 1)).is(FluidTags.WATER)) {
                top++;
            }
            pos.setY((int) Math.floor(this.getY() + 0.2));
            while (pos.getY() - bottom < 40 && level.getFluidState(pos.atY(bottom - 1)).is(FluidTags.WATER)) {
                bottom--;
                pos.setY((int) Math.floor(this.getY() + 0.2));
            }
            double low = bottom + 0.2;
            double high = Math.max(low, top + 1 - this.getBbHeight() * 0.9);
            double part = this.random.nextDouble() * 0.4;
            double y = this.goDeep ? low + (high - low) * part : high - (high - low) * part;
            y = Mth.clamp(y, this.getY() - 14.0, this.getY() + 14.0);
            Vec3 aim = new Vec3(x, y, z);
            if (open(level, aim)) {
                return aim;
            }
        }
        return null;
    }

    private boolean open(ServerLevel level, Vec3 aim) {
        for (int i = 1; i <= 5; i++) {
            Vec3 p = this.position().lerp(aim, i / 5.0);
            if (!water(level, p.x, p.y + 0.2, p.z)) {
                return false;
            }
        }
        return true;
    }
}
