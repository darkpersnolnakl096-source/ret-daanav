package com.panch.retdaanav;

import net.minecraft.core.particles.ParticleTypes;
import net.minecraft.server.level.ServerLevel;
import net.minecraft.sounds.SoundEvent;
import net.minecraft.sounds.SoundEvents;
import net.minecraft.util.Mth;
import net.minecraft.world.entity.EntitySpawnReason;
import net.minecraft.world.entity.EntityType;
import net.minecraft.world.entity.LivingEntity;
import net.minecraft.world.entity.player.Player;
import net.minecraft.world.level.Level;
import net.minecraft.world.level.levelgen.Heightmap;
import net.minecraft.world.phys.Vec3;

import java.util.List;

/**
 * The lord of the nest. Sleeps there at night, sits and preens by day, rises with a great show when
 * someone comes, and fights with dives, fire, wing storms and its own flock of vultures.
 */
public class Dragon extends Creature {
    public enum State { RETURN, LAND, PERCH, SLEEP, WAKE, TAKEOFF, RISE, DISPLAY, PATROL, DIVE, BREATHE, GUST, COMMAND, METEOR, SMASH }

    private State state = State.RETURN;
    private int time, idle = 120, stay = 1500, move;
    private double angle;
    private boolean warned, angry, struck;
    private Vec3 mark;

    public Dragon(EntityType<? extends Dragon> type, Level level, Spec spec) {
        super(type, level, spec);
    }

    public State state() {
        return this.state;
    }

    private void change(State next) {
        this.state = next;
        this.time = 0;
        this.busy = 0;
        this.struck = false;
    }

    private static boolean night(ServerLevel level) {
        long day = level.getDayTime() % 24000L;
        return day > 13000 && day < 23000;
    }

    private double ground(ServerLevel level, double x, double z) {
        return level.getHeight(Heightmap.Types.MOTION_BLOCKING_NO_LEAVES, Mth.floor(x), Mth.floor(z));
    }

    private void roar(SoundEvent sound, float volume, float pitch) {
        this.playSound(sound, volume, pitch);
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
        boolean resting = this.state == State.PERCH || this.state == State.SLEEP || this.state == State.WAKE;
        LivingEntity prey = prey(level);
        if (prey != null && prey.position().distanceTo(this.home) > 100) {
            prey = null;
        }
        if (this.state == State.SLEEP) {
            prey = null; // a sleeping dragon leaves you alone
        }
        setAttacking(prey != null && !resting);
        double nest = ground(level, this.home.x, this.home.z);
        switch (this.state) {
            case RETURN -> {
                loopAnim("glide");
                Vec3 above = new Vec3(this.home.x, nest + 12, this.home.z);
                double flat = Math.hypot(above.x - getX(), above.z - getZ());
                if (flat < 3 && getY() < nest + 20) {
                    change(State.LAND);
                    playAnim("land", 52);
                } else {
                    fly(flat < 14 ? above : new Vec3(above.x, Math.max(above.y, getY() - 1), above.z),
                            Math.min(spec.speed(), 0.15 + flat * 0.03), flat < 14 ? 14.0F : 5.0F);
                    if (flat < 3) {
                        this.setPos(getX(), getY() - 0.3, getZ());
                    }
                }
            }
            case LAND -> {
                this.setXRot(0);
                double y = Math.max(nest, getY() - 0.35);
                this.setPos(Mth.lerp(0.1, getX(), this.home.x), y, Mth.lerp(0.1, getZ(), this.home.z));
                if (this.time == 34) {
                    roar(SoundEvents.ENDER_DRAGON_FLAP, 6.0F, 0.6F);
                    level.sendParticles(ParticleTypes.POOF, getX(), nest + 0.5, getZ(), 80, 5, 0.3, 5, 0.1);
                }
                if (this.time > 52 && y <= nest) {
                    this.stay = 1200 + this.random.nextInt(900);
                    this.idle = 80;
                    this.warned = false;
                    change(State.PERCH);
                }
            }
            case PERCH -> perch(level, prey, nest);
            case SLEEP -> {
                settle(nest);
                loopAnim("sleep");
                if (this.time % 90 == 30) {
                    roar(SoundEvents.RAVAGER_AMBIENT, 1.5F, 0.4F);
                }
                if (this.time % 90 == 50) {
                    Vec3 nose = ahead(6);
                    level.sendParticles(ParticleTypes.CAMPFIRE_COSY_SMOKE, nose.x, getY() + 1.5, nose.z, 4, 0.3, 0.1, 0.3, 0.01);
                }
                boolean hurt = this.hurtTime > 0;
                if (hurt || !night(level)) {
                    this.angry = hurt;
                    change(State.WAKE);
                    playAnim("wake", 60);
                }
            }
            case WAKE -> {
                settle(nest);
                if (this.time == 40 && this.angry) {
                    roar(SoundEvents.ENDER_DRAGON_GROWL, 10.0F, 0.6F);
                }
                if (this.time > 60) {
                    if (this.angry) {
                        takeOff();
                    } else {
                        change(State.PERCH);
                    }
                }
            }
            case TAKEOFF -> {
                if (this.time == 30) {
                    roar(SoundEvents.ENDER_DRAGON_GROWL, 14.0F, 0.55F);
                    roar(SoundEvents.RAVAGER_ROAR, 8.0F, 0.6F);
                }
                if (this.time < 42) {
                    settle(nest);
                    if (prey != null) {
                        turnTo(prey.position(), 4.0F);
                    }
                } else {
                    // a leap, then a climbing spiral
                    if (this.time == 42) {
                        level.sendParticles(ParticleTypes.POOF, getX(), getY() + 0.5, getZ(), 200, 7, 0.4, 7, 0.25);
                        level.sendParticles(ParticleTypes.EXPLOSION, getX(), getY() + 1, getZ(), 8, 4, 0.5, 4, 0);
                    }
                    if (this.time % 13 == 3) {
                        roar(SoundEvents.ENDER_DRAGON_FLAP, 8.0F, 0.6F);
                    }
                    spiral(Math.min(0.75, (this.time - 40) * 0.06), 0.22);
                    if (this.time > 80) {
                        change(State.RISE);
                    }
                }
            }
            case RISE -> {
                loopAnim("fly");
                spiral(0.7, 0.35);
                if (this.time % 11 == 0) {
                    roar(SoundEvents.ENDER_DRAGON_FLAP, 8.0F, 0.7F);
                }
                if (getY() > nest + 38 || this.time > 60) {
                    change(State.DISPLAY);
                    playAnim("display", 64);
                }
            }
            case DISPLAY -> {
                this.setXRot(0);
                if (prey != null) {
                    turnTo(prey.position(), 8.0F);
                }
                this.setPos(getX(), getY() + 0.12 * Math.cos(this.time * 0.1), getZ());
                if (this.time == 19) {
                    roar(SoundEvents.ENDER_DRAGON_GROWL, 16.0F, 0.5F);
                    roar(SoundEvents.LIGHTNING_BOLT_THUNDER, 8.0F, 0.7F);
                    for (int i = 0; i < 72; i++) {
                        double a = i * Math.PI / 36;
                        level.sendParticles(ParticleTypes.FLAME, getX() + Math.cos(a) * 6, getY() + 3, getZ() + Math.sin(a) * 6,
                                0, Math.cos(a), 0, Math.sin(a), 0.6);
                    }
                }
                if (this.time > 64) {
                    change(prey != null ? State.COMMAND : State.PATROL);
                }
            }
            case PATROL -> {
                loopAnim((this.time / 110) % 2 == 0 ? "fly" : "glide");
                this.angle += spec.speed() / 36.0;
                Vec3 ring = new Vec3(this.home.x + Math.cos(this.angle) * 36, 0, this.home.z + Math.sin(this.angle) * 36);
                fly(new Vec3(ring.x, Math.max(nest, ground(level, ring.x, ring.z)) + 28, ring.z), spec.speed(), 6.0F);
                if (prey != null && this.time > 70) {
                    attack(level);
                } else if (prey == null && this.time > 500) {
                    change(State.RETURN);
                }
            }
            case DIVE -> {
                if (prey == null || this.time > 120) {
                    change(State.PATROL);
                    break;
                }
                loopAnim("dive");
                fly(prey.position().add(0, 1, 0), 1.05, 10.0F);
                if (!this.struck && this.distanceTo(prey) < 14) {
                    this.struck = true;
                    this.time = 90;
                    playAnim("strike", 24);
                    roar(SoundEvents.RAVAGER_ATTACK, 6.0F, 0.6F);
                }
                if (this.struck && this.time == 100 && this.distanceTo(prey) < spec.reach() + 4) {
                    strike(level, prey, (float) spec.damage(), 1.6, 0.9);
                }
                if (this.struck && this.time > 114) {
                    change(State.PATROL);
                }
            }
            case BREATHE -> {
                if (prey == null || this.time > 68) {
                    change(State.PATROL);
                    break;
                }
                loopAnim("breathe");
                hover(prey, 18, 9);
                if (this.time > 20 && this.time < 56 && this.distanceTo(prey) < 30) {
                    breathe(level, prey);
                }
            }
            case GUST -> {
                if (prey == null || this.time > 100) {
                    change(State.PATROL);
                    break;
                }
                loopAnim("gust");
                hover(prey, 13, 5);
                if (this.time > 20 && this.time % 20 == 0) {
                    gust(level);
                }
            }
            case COMMAND -> {
                if (this.time == 1) {
                    playAnim("roar", 60);
                }
                if (prey != null) {
                    turnTo(prey.position(), 8.0F);
                }
                this.setPos(getX(), getY() + 0.1 * Math.cos(this.time * 0.2), getZ());
                if (this.time == 20 && prey != null) {
                    command(level, prey);
                }
                if (this.time > 60) {
                    change(State.PATROL);
                }
            }
            case METEOR -> meteor(level, prey);
            case SMASH -> smash(level, prey);
        }
    }

    /** Climb high, hang a moment, then come down on the spot like a falling star. */
    private void meteor(ServerLevel level, LivingEntity prey) {
        if (this.time == 1) {
            if (prey == null) {
                change(State.PATROL);
                return;
            }
            playAnim("meteor", 66);
            this.mark = prey.position();
            roar(SoundEvents.ENDER_DRAGON_GROWL, 10.0F, 0.7F);
        }
        this.setXRot(0);
        if (this.time <= 25) {
            if (prey != null) {
                this.mark = prey.position();
                turnTo(this.mark, 12.0F);
            }
            Vec3 to = this.mark.add(0, 26, 0).subtract(this.position());
            glide(getX() + to.x * 0.1, getY() + to.y * 0.13, getZ() + to.z * 0.1);
        } else if (this.time <= 35) {
            int left = 36 - this.time;
            Vec3 to = this.mark.subtract(this.position()).scale(1.0 / left);
            glide(getX() + to.x, getY() + to.y, getZ() + to.z);
            level.sendParticles(ParticleTypes.FLAME, getX(), getY() + 4, getZ(), 60, 3, 3, 3, 0.05);
        }
        if (this.time == 36) {
            roar(SoundEvents.GENERIC_EXPLODE.value(), 10.0F, 0.6F);
            level.sendParticles(ParticleTypes.EXPLOSION_EMITTER, getX(), getY() + 1, getZ(), 3, 4, 0.5, 4, 0);
            level.sendParticles(ParticleTypes.LAVA, getX(), getY() + 1, getZ(), 120, 8, 0.5, 8, 0);
            ring(level, 5, 1.0);
            ring(level, 9, 0.6);
            shockwave(level, 15, (float) spec.damage() * 1.2F, 1.8, 1.2);
        }
        if (this.time > 66) {
            change(State.PATROL);
        }
    }

    /** Come down beside the prey and sweep the whole ground with the tail. */
    private void smash(ServerLevel level, LivingEntity prey) {
        if (!this.struck) {
            if (prey == null || this.time > 80) {
                change(State.PATROL);
                return;
            }
            loopAnim("glide");
            Vec3 floor = new Vec3(prey.getX(), ground(level, prey.getX(), prey.getZ()), prey.getZ());
            double flat = Math.hypot(floor.x - getX(), floor.z - getZ());
            if (flat < 12 && getY() - floor.y < 2) {
                this.struck = true;
                this.time = 0;
                this.mark = floor;
                playAnim("smash", 60);
            } else {
                fly(flat < 12 ? new Vec3(getX(), floor.y, getZ()) : floor.add(0, 3, 0), 0.7, 12.0F);
                if (flat < 12) {
                    glide(getX(), Math.max(floor.y, getY() - 0.6), getZ());
                }
            }
            return;
        }
        this.setXRot(0);
        if (this.time < 14 && prey != null) {
            turnTo(prey.position(), 10.0F);
        }
        if (this.time == 26) {
            roar(SoundEvents.GENERIC_EXPLODE.value(), 8.0F, 0.8F);
            ring(level, 10, 0.9);
            level.sendParticles(ParticleTypes.SWEEP_ATTACK, getX(), getY() + 1, getZ(), 60, 8, 1, 8, 0);
            shockwave(level, 17, (float) spec.damage() * 0.9F, 2.6, 0.7);
        }
        if (this.time > 60) {
            this.angle = Math.atan2(getZ() - this.home.z, getX() - this.home.x);
            change(State.RISE);
        }
    }

    private void ring(ServerLevel level, double radius, double speed) {
        for (int i = 0; i < 64; i++) {
            double a = i * Math.PI / 32;
            level.sendParticles(ParticleTypes.FLAME, getX() + Math.cos(a) * radius, getY() + 0.6, getZ() + Math.sin(a) * radius,
                    0, Math.cos(a), 0.05, Math.sin(a), speed);
        }
    }

    private void shockwave(ServerLevel level, double radius, float damage, double push, double lift) {
        for (LivingEntity e : level.getEntitiesOfClass(LivingEntity.class, this.getBoundingBox().inflate(radius),
                e -> e != this && !(e instanceof Vulture) && fair(e))) {
            e.igniteForSeconds(3.0F);
            strike(level, e, damage, push, lift);
        }
    }

    @Override
    protected void clientTick() {
        if (this.tickCount % 2 == 0) {
            mote(ParticleTypes.SMALL_FLAME, 9.0, 6.0, 0.04);
            mote(ParticleTypes.SMOKE, 9.0, 6.0, 0.05);
        }
    }

    private void perch(ServerLevel level, LivingEntity prey, double nest) {
        settle(nest);
        loopAnim("sit");
        boolean hurt = this.hurtTime > 0;
        if (hurt || prey != null && this.distanceTo(prey) < 30 && this.warned && this.busy <= 0) {
            takeOff();
            return;
        }
        if (prey != null && this.distanceTo(prey) < 48) {
            turnTo(prey.position(), 3.0F);
            if (!this.warned) {
                this.warned = true;
                playAnim("roar", 60);
                roar(SoundEvents.ENDER_DRAGON_GROWL, 8.0F, 0.8F);
            }
            return;
        }
        if (this.busy > 0) {
            return;
        }
        this.warned = false;
        if (night(level)) {
            change(State.SLEEP);
        } else if (--this.stay <= 0) {
            takeOff();
        } else if (--this.idle <= 0) {
            this.idle = 60 + this.random.nextInt(100);
            switch (this.random.nextInt(4)) {
                case 0 -> playAnim("look", 100);
                case 1 -> playAnim("preen", 80);
                case 2 -> {
                    playAnim("yawn", 60);
                    roar(SoundEvents.RAVAGER_AMBIENT, 3.0F, 0.5F);
                }
                default -> playAnim("stretch", 70);
            }
        }
    }

    private void takeOff() {
        change(State.TAKEOFF);
        playAnim("takeoff", 80);
        this.angle = Math.atan2(getZ() - this.home.z, getX() - this.home.x);
    }

    private void settle(double nest) {
        this.setXRot(0);
        this.setPos(getX(), Math.max(nest, getY() - 0.5), getZ());
    }

    private void spiral(double up, double forward) {
        float yaw = this.getYRot() + 5.0F;
        this.setYRot(yaw);
        this.yBodyRot = yaw;
        this.yHeadRot = yaw;
        this.setXRot(0);
        double r = Math.toRadians(yaw);
        glide(getX() - Math.sin(r) * forward, getY() + up, getZ() + Math.cos(r) * forward);
    }

    private void attack(ServerLevel level) {
        // never the same move twice in a row
        this.move = (this.move + 1 + this.random.nextInt(5)) % 6;
        change(switch (this.move) {
            case 0 -> State.DIVE;
            case 1 -> State.BREATHE;
            case 2 -> State.GUST;
            case 3 -> State.METEOR;
            case 4 -> State.SMASH;
            default -> State.COMMAND;
        });
    }

    private void hover(LivingEntity prey, double distance, double height) {
        Vec3 from = this.position().subtract(prey.position()).multiply(1, 0, 1);
        from = from.lengthSqr() < 0.1 ? new Vec3(1, 0, 0) : from.normalize();
        Vec3 to = prey.position().add(from.scale(distance)).add(0, height, 0).subtract(this.position());
        double step = Math.min(0.6, to.length() * 0.1);
        if (to.length() > 0.2) {
            Vec3 move = to.normalize().scale(step);
            glide(getX() + move.x, getY() + move.y, getZ() + move.z);
        }
        this.setXRot(0);
        turnTo(prey.position(), 10.0F);
    }

    private void fly(Vec3 aim, double speed, float turn) {
        Vec3 to = aim.subtract(this.position());
        if (to.length() < 0.5) {
            return;
        }
        double rise = Mth.clamp(to.y * 0.12, -speed, speed * 0.8);
        faceMotion(to.x, to.y, to.z, turn);
        double yaw = Math.toRadians(this.getYRot());
        glide(getX() - Math.sin(yaw) * speed, getY() + rise, getZ() + Math.cos(yaw) * speed);
    }

    private void breathe(ServerLevel level, LivingEntity prey) {
        if (this.time % 12 == 0) {
            roar(SoundEvents.BLAZE_SHOOT, 4.0F, 0.6F);
        }
        Vec3 mouth = ahead(9).add(0, 7.0, 0);
        Vec3 dir = prey.position().add(0, 1.0, 0).subtract(mouth).normalize();
        for (int i = 2; i < 28; i += 2) {
            Vec3 p = mouth.add(dir.scale(i));
            level.sendParticles(ParticleTypes.FLAME, p.x, p.y, p.z, 10, i * 0.06, i * 0.06, i * 0.06, 0.03);
            if (i % 6 == 0) {
                level.sendParticles(ParticleTypes.LARGE_SMOKE, p.x, p.y, p.z, 3, i * 0.08, i * 0.08, i * 0.08, 0.01);
            }
        }
        if (this.time % 10 == 0) {
            for (LivingEntity e : level.getEntitiesOfClass(LivingEntity.class, prey.getBoundingBox().inflate(3),
                    e -> e != this && !(e instanceof Vulture) && fair(e))) {
                e.igniteForSeconds(4.0F);
                e.hurtServer(level, this.damageSources().mobAttack(this), 5.0F);
            }
        }
    }

    private void gust(ServerLevel level) {
        roar(SoundEvents.ENDER_DRAGON_FLAP, 10.0F, 0.5F);
        Vec3 front = ahead(9);
        level.sendParticles(ParticleTypes.CLOUD, front.x, getY() + 2, front.z, 120, 5, 3, 5, 0.4);
        level.sendParticles(ParticleTypes.SWEEP_ATTACK, front.x, getY(), front.z, 14, 5, 2, 5, 0);
        for (LivingEntity e : level.getEntitiesOfClass(LivingEntity.class, this.getBoundingBox().inflate(20),
                e -> e != this && !(e instanceof Vulture) && fair(e))) {
            strike(level, e, 6.0F, 2.2, 0.8);
        }
    }

    /** Call the vultures down on the target; more arrive if there are too few. */
    private void command(ServerLevel level, LivingEntity prey) {
        roar(SoundEvents.PHANTOM_AMBIENT, 8.0F, 0.6F);
        List<Vulture> flock = level.getEntitiesOfClass(Vulture.class, this.getBoundingBox().inflate(80), Vulture::isAlive);
        for (int i = flock.size(); i < 5; i++) {
            Vulture v = RetDaanavMod.GIDDH.create(level, EntitySpawnReason.MOB_SUMMONED);
            if (v == null) {
                break;
            }
            double a = i * Math.PI * 0.4;
            v.setPos(getX() + Math.cos(a) * 14, getY() + 4 + i, getZ() + Math.sin(a) * 14);
            v.setHome(this.home);
            v.summoned();
            level.addFreshEntity(v);
            level.sendParticles(ParticleTypes.LARGE_SMOKE, v.getX(), v.getY(), v.getZ(), 12, 0.6, 0.6, 0.6, 0.02);
            flock.add(v);
        }
        for (Vulture v : flock) {
            v.command(prey, 360);
        }
    }

    @Override
    public boolean causeFallDamage(double distance, float multiplier, net.minecraft.world.damagesource.DamageSource source) {
        return false;
    }

    @Override
    protected boolean tryBite(ServerLevel level, LivingEntity target) {
        return !(target instanceof Player) && super.tryBite(level, target);
    }
}
