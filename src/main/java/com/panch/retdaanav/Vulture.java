package com.panch.retdaanav;

import net.minecraft.server.level.ServerLevel;
import net.minecraft.sounds.SoundEvents;
import net.minecraft.util.Mth;
import net.minecraft.world.entity.EntityType;
import net.minecraft.world.entity.LivingEntity;
import net.minecraft.world.entity.player.Player;
import net.minecraft.world.level.Level;
import net.minecraft.world.level.levelgen.Heightmap;
import net.minecraft.world.phys.Vec3;

/** Circles, comes down to peck about, and fights as a flock for the dragon when it calls. */
public class Vulture extends Creature {
    private enum State { FLY, DESCEND, PERCH }

    private State state = State.FLY;
    private int time, climb, orders, stayFor;
    private double angle;
    private boolean summoned;
    private LivingEntity target;
    private Vec3 spot;

    public Vulture(EntityType<? extends Vulture> type, Level level, Spec spec) {
        super(type, level, spec);
        this.angle = this.random.nextDouble() * Math.PI * 2;
    }

    /** Vultures the dragon conjures leave again once the fight is over. */
    public void summoned() {
        this.summoned = true;
    }

    public void command(LivingEntity prey, int ticks) {
        this.target = prey;
        this.orders = ticks;
        this.state = State.FLY;
        this.busy = 0;
        playAnim("screech", 16);
    }

    @Override
    protected void clientTick() {
        if (this.tickCount % 3 == 0) {
            mote(dust(0x8FD03C, 1.0F), 3.0, 1.6, 0.02);
        }
    }

    @Override
    public boolean shouldBeSaved() {
        return !this.summoned && super.shouldBeSaved();
    }

    @Override
    protected void customServerAiStep(ServerLevel level) {
        if (this.home == null) {
            this.home = this.position();
        }
        if (this.cooldown > 0) {
            this.cooldown--;
        }
        this.time++;
        if (this.orders > 0 && --this.orders == 0) {
            this.target = null;
        }
        if (this.summoned && this.orders <= 0 && this.tickCount > 100) {
            level.sendParticles(net.minecraft.core.particles.ParticleTypes.LARGE_SMOKE, getX(), getY(), getZ(), 10, 0.5, 0.5, 0.5, 0.02);
            this.discard();
            return;
        }
        LivingEntity prey = this.target != null && fair(this.target) ? this.target : prey(level);
        setAttacking(prey != null);
        if (prey != null) {
            this.state = State.FLY;
            attack(level, prey);
            return;
        }
        switch (this.state) {
            case FLY -> {
                loopAnim((this.time / 90) % 2 == 0 ? "fly" : "glide");
                circleHome(level);
                if (!this.summoned && this.time > 300 && this.random.nextInt(200) == 0) {
                    double x = getX() + this.random.nextInt(17) - 8, z = getZ() + this.random.nextInt(17) - 8;
                    double y = level.getHeight(Heightmap.Types.MOTION_BLOCKING_NO_LEAVES, Mth.floor(x), Mth.floor(z));
                    if (level.getFluidState(net.minecraft.core.BlockPos.containing(x, y - 1, z)).isEmpty()) {
                        this.spot = new Vec3(x, y, z);
                        this.state = State.DESCEND;
                        this.time = 0;
                    }
                }
            }
            case DESCEND -> {
                loopAnim("glide");
                move(this.spot, 0.28, 12.0F);
                if (this.position().distanceTo(this.spot) < 1.2 || this.time > 160) {
                    this.state = State.PERCH;
                    this.stayFor = 200 + this.random.nextInt(300);
                    this.time = 0;
                }
            }
            case PERCH -> {
                this.setXRot(0);
                double ground = level.getHeight(Heightmap.Types.MOTION_BLOCKING_NO_LEAVES, getBlockX(), getBlockZ());
                this.setPos(getX(), Math.max(ground, getY() - 0.3), getZ());
                loopAnim((this.time / 80) % 2 == 0 ? "perch" : "peck");
                Player close = level.getNearestPlayer(this, 7.0);
                if (this.time > this.stayFor || this.hurtTime > 0 || close != null && !close.isSpectator()) {
                    playAnim("screech", 20);
                    this.playSound(SoundEvents.PARROT_IMITATE_PHANTOM, 1.0F, 0.6F);
                    this.state = State.FLY;
                    this.time = 0;
                }
            }
        }
    }

    private void circleHome(ServerLevel level) {
        this.angle += spec.speed() / 14.0;
        double x = this.home.x + Math.cos(this.angle) * 14, z = this.home.z + Math.sin(this.angle) * 14;
        double ground = level.getHeight(Heightmap.Types.MOTION_BLOCKING, Mth.floor(x), Mth.floor(z));
        move(new Vec3(x, Math.max(this.home.y, ground) + 14, z), spec.speed(), 9.0F);
    }

    private void attack(ServerLevel level, LivingEntity prey) {
        if (this.climb > 0) {
            this.climb--;
            loopAnim("fly");
            double a = this.getId() * 1.3 + this.tickCount * 0.04;
            move(prey.position().add(Math.cos(a) * 10, 9, Math.sin(a) * 10), 0.42, 14.0F);
            return;
        }
        loopAnim("swoop");
        move(prey.position().add(0, 1.2, 0), 0.6, 18.0F);
        if (tryBite(level, prey)) {
            this.climb = 40 + this.random.nextInt(40);
            playAnim("screech", 10);
        }
    }

    private void move(Vec3 aim, double speed, float turn) {
        Vec3 to = aim.subtract(this.position());
        if (to.length() < 0.4) {
            return;
        }
        faceMotion(to.x, to.y, to.z, turn);
        double yaw = Math.toRadians(this.getYRot());
        double rise = Mth.clamp(to.y * 0.15, -speed, speed);
        double forward = Math.min(speed, Math.hypot(to.x, to.z));
        glide(getX() - Math.sin(yaw) * forward, getY() + rise, getZ() + Math.cos(yaw) * forward);
    }
}
