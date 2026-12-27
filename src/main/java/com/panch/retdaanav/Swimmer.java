package com.panch.retdaanav;

import net.minecraft.core.BlockPos;
import net.minecraft.core.particles.ParticleTypes;
import net.minecraft.server.level.ServerLevel;
import net.minecraft.sounds.SoundEvents;
import net.minecraft.tags.FluidTags;
import net.minecraft.util.Mth;
import net.minecraft.world.entity.EntityType;
import net.minecraft.world.entity.LivingEntity;
import net.minecraft.world.level.Level;
import net.minecraft.world.level.LevelReader;
import net.minecraft.world.phys.Vec3;

/** Everything that lives in the water. Subclasses give each animal its own habits in {@link #behave}. */
public class Swimmer extends Creature {
    private Vec3 goal;
    private int goalTicks;
    private boolean goDeep;
    /** While set the animal is flying through the air (or water) on its own momentum. */
    private Vec3 leap;
    private int leapTicks;
    /** The last place it had water around it, to wriggle back to if it ever ends up on land. */
    private Vec3 lastWet;
    private int dryTicks;

    public Swimmer(EntityType<? extends Swimmer> type, Level level, Spec spec) {
        super(type, level, spec);
    }

    /** The vanilla Mob rule refuses to spawn anything inside a liquid. */
    @Override
    public boolean checkSpawnObstruction(LevelReader level) {
        return level.isUnobstructed(this);
    }

    protected static boolean water(ServerLevel level, double x, double y, double z) {
        BlockPos pos = BlockPos.containing(x, y, z);
        return level.hasChunkAt(pos) && level.getFluidState(pos).is(FluidTags.WATER);
    }

    protected float turnRate() {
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
        if (this.leap != null) {
            fly(level);
            return;
        }
        if (!water(level, this.getX(), this.getY() + 0.2, this.getZ())) {
            // stranded: after a moment head back the way it came, meanwhile sink until there is ground or water
            if (++this.dryTicks > 40 && this.lastWet != null) {
                Vec3 back = this.lastWet.subtract(this.position());
                this.setPos(back.length() < 0.6 ? this.lastWet : this.position().add(back.normalize().scale(0.6)));
                return;
            }
            // (water below counts too, or a leap that ends just over the surface would hang there for good)
            BlockPos below = BlockPos.containing(this.getX(), this.getY() - 0.3, this.getZ());
            if (level.getBlockState(below).getCollisionShape(level, below).isEmpty()) {
                this.setPos(this.getX(), this.getY() - 0.3, this.getZ());
            }
            setAttacking(false);
            this.goal = null;
            return;
        }
        this.dryTicks = 0;
        // a little under where it swims, so that returning here leaves it properly in the water
        this.lastWet = water(level, this.getX(), this.getY() - 0.8, this.getZ()) ? this.position().add(0, -1, 0) : this.position();
        LivingEntity prey = prey(level);
        if (prey != null && !reachable(prey)) {
            prey = null;
        }
        behave(level, prey);
    }

    protected boolean reachable(LivingEntity prey) {
        return prey.isInWater()
                || spec.boss() && prey.getVehicle() != null && prey.getVehicle().isInWater();
    }

    /** One tick of this animal's life while it is in the water. */
    protected void behave(ServerLevel level, LivingEntity prey) {
        if (prey != null) {
            chase(level, prey.position(), spec.speed() * 1.6);
            tryBite(level, prey);
        } else {
            wander(level, spec.speed());
        }
        loopAnim("swim");
    }

    /** Roam between random points, diving and coming up by turns. */
    protected void wander(ServerLevel level, double speed) {
        double arrive = Math.max(2.5, this.getBbWidth());
        if (this.goal == null || --this.goalTicks <= 0 || this.position().distanceTo(this.goal) < arrive) {
            this.goal = pickGoal(level);
            this.goalTicks = 160;
        }
        if (this.goal == null) {
            double yaw = Math.toRadians(this.getYRot() + 20.0F);
            swim(level, this.position().add(-Math.sin(yaw) * 8, 0, Math.cos(yaw) * 8), speed, turnRate());
        } else {
            swim(level, this.goal, speed, turnRate());
        }
    }

    protected void chase(ServerLevel level, Vec3 aim, double speed) {
        this.goal = null;
        swim(level, aim, speed, turnRate() * 1.5F);
    }

    /** Circle a point at a distance, the way a hunter sizes up its meal. */
    protected void circle(ServerLevel level, Vec3 centre, double radius, double speed) {
        double angle = Math.atan2(this.getZ() - centre.z, this.getX() - centre.x) + 0.45;
        chase(level, new Vec3(centre.x + Math.cos(angle) * radius, centre.y, centre.z + Math.sin(angle) * radius), speed);
    }

    /** One step towards a point, staying in the water. */
    protected void swim(ServerLevel level, Vec3 aim, double speed, float turn) {
        Vec3 to = aim.subtract(this.position());
        double rise = Mth.clamp(to.y * 0.08, -speed * 0.7, speed * 0.7);
        double flat = Math.sqrt(to.x * to.x + to.z * to.z);
        if (flat > 0.3) {
            faceMotion(to.x / flat * speed, rise, to.z / flat * speed, turn);
        }
        double yaw = Math.toRadians(this.getYRot());
        double nx = this.getX() - Math.sin(yaw) * speed, nz = this.getZ() + Math.cos(yaw) * speed;
        boolean stuck = blocked(this.getX(), this.getY(), this.getZ());
        if (water(level, nx, this.getY() + rise + 0.2, nz) && (stuck || !blocked(nx, this.getY() + rise, nz))) {
            this.setPos(nx, this.getY() + rise, nz);
        } else if (water(level, nx, this.getY() + 0.2, nz) && (stuck || !blocked(nx, this.getY(), nz))) {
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

    /** Height of the water surface straight above. */
    protected double surfaceAbove(ServerLevel level) {
        double y = this.getY();
        while (y < this.getY() + 64 && water(level, this.getX(), y + 1, this.getZ())) {
            y++;
        }
        return Math.floor(y) + 1;
    }

    /** Throw the animal forwards and up, out of the water. */
    protected void leap(Vec3 towards, double forward, double up) {
        turnTo(towards, 180.0F);
        double yaw = Math.toRadians(this.getYRot());
        // jump shorter if the full leap would come down on land
        while (forward > 0.05 && !landsInWater(-Math.sin(yaw) * forward, up, Math.cos(yaw) * forward)) {
            forward *= 0.6;
        }
        this.leap = new Vec3(-Math.sin(yaw) * forward, up, Math.cos(yaw) * forward);
        this.leapTicks = 0;
        this.goal = null;
    }

    private boolean landsInWater(double dx, double dy, double dz) {
        ServerLevel level = (ServerLevel) this.level();
        Vec3 p = this.position();
        for (int i = 0; i < 100; i++, dy -= 0.045) {
            p = p.add(dx, dy, dz);
            if (water(level, p.x, p.y + 0.2, p.z)) {
                if (dy < -0.3) {
                    return true;
                }
            } else if (!level.getBlockState(BlockPos.containing(p)).isAir() || dy < 0 && p.y < this.getY() - 6) {
                return false;
            }
        }
        return false;
    }

    protected boolean leaping() {
        return this.leap != null;
    }

    private void fly(ServerLevel level) {
        boolean wet = water(level, this.getX(), this.getY() + 0.2, this.getZ());
        Vec3 next = this.position().add(this.leap);
        boolean nextWet = water(level, next.x, next.y + 0.2, next.z);
        if (wet != nextWet) {
            splash(level, next);
        }
        if (!nextWet && !level.getBlockState(BlockPos.containing(next)).isAir()
                || blocked(next.x, next.y, next.z) && !blocked(getX(), getY(), getZ())) {
            this.leap = null; // ran into something: stop short of it
            return;
        }
        this.setPos(next.x, next.y, next.z);
        this.setXRot((float) -Math.toDegrees(Math.atan2(this.leap.y, Math.sqrt(this.leap.x * this.leap.x + this.leap.z * this.leap.z))) * 0.7F);
        this.leap = this.leap.add(0, -0.045, 0);
        this.leapTicks++;
        inLeap(level);
        if (nextWet && this.leap.y < -0.3 || this.leapTicks > 100) {
            this.leap = null;
        }
    }

    protected void inLeap(ServerLevel level) {
    }

    protected void splash(ServerLevel level, Vec3 at) {
        double size = this.getBbWidth();
        level.sendParticles(ParticleTypes.SPLASH, at.x, at.y + 1, at.z, (int) (size * 90), size, 0.6, size, 0.5);
        level.sendParticles(ParticleTypes.CLOUD, at.x, at.y + 1, at.z, (int) (size * 8), size * 0.6, 0.5, size * 0.6, 0.15);
        this.playSound(SoundEvents.GENERIC_SPLASH, spec.boss() ? 8.0F : 2.0F, spec.boss() ? 0.5F : 0.9F);
    }

    /** A point reachable through water, or null if none was found this time. */
    private Vec3 pickGoal(ServerLevel level) {
        double range = spec.boss() ? 36.0 : 20.0;
        this.goDeep = !this.goDeep;
        boolean strayed = this.home != null && this.position().distanceTo(this.home) > 45.0;
        for (int tries = 0; tries < 16; tries++) {
            Vec3 around = strayed ? this.home : this.position();
            double x = around.x + (this.random.nextDouble() * 2 - 1) * range;
            double z = around.z + (this.random.nextDouble() * 2 - 1) * range;
            BlockPos.MutableBlockPos pos = BlockPos.containing(x, this.getY() + 0.2, z).mutable();
            if (!level.hasChunkAt(pos) || !level.getFluidState(pos).is(FluidTags.WATER)) {
                continue;
            }
            int from = pos.getY(), top = from, bottom = from;
            while (top - from < 40 && level.getFluidState(pos.atY(top + 1)).is(FluidTags.WATER)) {
                top++;
            }
            while (from - bottom < 40 && level.getFluidState(pos.atY(bottom - 1)).is(FluidTags.WATER)) {
                bottom--;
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
