package com.panch.retdaanav;

import net.minecraft.core.BlockPos;
import net.minecraft.server.level.ServerLevel;
import net.minecraft.tags.FluidTags;
import net.minecraft.world.entity.EntityType;
import net.minecraft.world.entity.LivingEntity;
import net.minecraft.world.level.Level;
import net.minecraft.world.phys.Vec3;

public class Swimmer extends Creature {
    private Vec3 goal;
    private int goalTicks;

    public Swimmer(EntityType<? extends Swimmer> type, Level level, Spec spec) {
        super(type, level, spec);
    }

    private boolean water(ServerLevel level, double x, double y, double z) {
        BlockPos pos = BlockPos.containing(x, y, z);
        return level.hasChunkAt(pos) && level.getFluidState(pos).is(FluidTags.WATER);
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
            return;
        }
        LivingEntity prey = prey(level);
        if (prey != null && !prey.isInWater()) {
            prey = null;
        }
        double speed = spec.speed();
        if (prey != null) {
            this.goal = prey.position();
            speed *= 1.8;
            tryBite(level, prey);
        } else if (this.goal == null || --this.goalTicks <= 0 || this.position().distanceTo(this.goal) < 2.0) {
            this.goal = this.position().add((this.random.nextDouble() - 0.5) * 40.0,
                    (this.random.nextDouble() - 0.5) * 10.0, (this.random.nextDouble() - 0.5) * 40.0);
            this.goalTicks = 200;
        }
        setAttacking(prey != null && this.distanceTo(prey) < spec.reach() + 6.0);
        Vec3 to = this.goal.subtract(this.position());
        if (to.length() < 1.0) {
            return;
        }
        faceMotion(to.x, to.y, to.z, prey != null ? 8.0F : 3.0F);
        double yaw = Math.toRadians(this.getYRot());
        double rise = Math.max(-0.5, Math.min(0.5, to.y / to.length())) * speed;
        double nx = this.getX() - Math.sin(yaw) * speed, nz = this.getZ() + Math.cos(yaw) * speed;
        double ny = this.getY() + rise;
        if (water(level, nx, ny + 0.2, nz)) {
            this.setPos(nx, ny, nz);
        } else {
            this.goalTicks = 0;
            this.goal = null;
        }
    }
}
