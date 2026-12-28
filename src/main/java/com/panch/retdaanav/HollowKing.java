package com.panch.retdaanav;

import net.minecraft.core.particles.ParticleOptions;
import net.minecraft.core.particles.ParticleTypes;
import net.minecraft.network.chat.Component;
import net.minecraft.server.level.ServerBossEvent;
import net.minecraft.server.level.ServerLevel;
import net.minecraft.server.level.ServerPlayer;
import net.minecraft.sounds.SoundEvent;
import net.minecraft.sounds.SoundEvents;
import net.minecraft.world.BossEvent;
import net.minecraft.world.entity.EntitySpawnReason;
import net.minecraft.world.entity.EntityType;
import net.minecraft.world.entity.LightningBolt;
import net.minecraft.world.entity.LivingEntity;
import net.minecraft.world.level.Level;
import net.minecraft.world.phys.AABB;
import net.minecraft.world.phys.Vec3;

import java.util.HashSet;
import java.util.Set;

/**
 * The final boss, with the powers of all the others: the leviathan's storm trident, the sandworm's devouring
 * jaws, the kraken's arms, and at last a nova of the void. Flies, and never passes through walls.
 */
public class HollowKing extends Creature {
    private enum State { HOVER, TRIDENT, CANNON, KRAKEN, NOVA }

    private static final int VOID = 0xBE50FF, DEEP = 0x5A14A0, STORM = 0x50FAEB, SAND = 0xC88C3C;

    private final ServerBossEvent bar = new ServerBossEvent(Component.literal("The Hollow King"),
            BossEvent.BossBarColor.PURPLE, BossEvent.BossBarOverlay.NOTCHED_10);
    private State state = State.HOVER;
    private int time, wait = 50, move;
    private Vec3 mark;

    public HollowKing(EntityType<? extends HollowKing> type, Level level, Spec spec) {
        super(type, level, spec);
        this.xpReward = 1000;
    }

    private boolean raging() {
        return getHealth() < getMaxHealth() * 0.4F;
    }

    private void change(State next) {
        this.state = next;
        this.time = 0;
        this.busy = 0;
    }

    private void sound(SoundEvent sound, float volume, float pitch) {
        this.playSound(sound, volume, pitch);
    }

    @Override
    protected void customServerAiStep(ServerLevel level) {
        if (this.home == null) {
            this.home = this.position();
        }
        this.bar.setProgress(getHealth() / getMaxHealth());
        LivingEntity prey = prey(level);
        if (prey != null && prey.position().distanceTo(this.home) > 90) {
            prey = null;
        }
        setAttacking(prey != null);
        this.time++;
        this.setXRot(0);
        switch (this.state) {
            case HOVER -> hover(level, prey);
            case TRIDENT -> trident(level, prey);
            case CANNON -> cannon(level, prey);
            case KRAKEN -> kraken(level, prey);
            case NOVA -> nova(level);
        }
    }

    private void hover(ServerLevel level, LivingEntity prey) {
        Vec3 aim;
        if (prey == null) {
            aim = this.home.add(0, Math.sin(this.tickCount * 0.05), 0);
        } else {
            Vec3 from = position().subtract(prey.position()).multiply(1, 0, 1);
            from = from.lengthSqr() < 0.1 ? new Vec3(0, 0, 1) : from.normalize();
            aim = prey.position().add(from.scale(14)).add(0, 3, 0);
            turnTo(prey.position(), 8.0F);
        }
        Vec3 to = aim.subtract(position());
        boolean moving = to.length() > 2.5;
        if (to.length() > 0.2) {
            Vec3 step = to.normalize().scale(Math.min(spec.speed(), to.length() * 0.1));
            if (prey == null && moving) {
                turnTo(aim, 6.0F);
            }
            glide(getX() + step.x, getY() + step.y, getZ() + step.z);
        }
        loopAnim(moving ? "fly" : "idle");
        if (prey != null && --this.wait <= 0) {
            attack(prey);
        }
    }

    private void attack(LivingEntity prey) {
        // never the same move twice running; the nova only once he is hurt
        int moves = getHealth() < getMaxHealth() * 0.7F ? 4 : 3;
        this.move = (this.move + 1 + this.random.nextInt(moves - 1)) % moves;
        if (this.move == 2 && distanceTo(prey) > 24) {
            this.move = 1;
        }
        switch (this.move) {
            case 0 -> {
                change(State.TRIDENT);
                playAnim("trident", 70);
            }
            case 1 -> {
                change(State.CANNON);
                playAnim("cannon", 68);
            }
            case 2 -> {
                change(State.KRAKEN);
                playAnim("kraken", 58);
            }
            default -> {
                change(State.NOVA);
                playAnim("nova", 80);
            }
        }
    }

    private void rest() {
        this.wait = raging() ? 15 : 45;
        change(State.HOVER);
    }

    private void burst(ServerLevel level, ParticleOptions what, Vec3 at, int count, double spread, double speed) {
        level.sendParticles(what, at.x, at.y, at.z, count, spread, spread, spread, speed);
    }

    private void bolt(ServerLevel level, Vec3 at) {
        LightningBolt bolt = EntityType.LIGHTNING_BOLT.create(level, EntitySpawnReason.MOB_SUMMONED);
        if (bolt != null) {
            bolt.setPos(at.x, at.y, at.z);
            bolt.setVisualOnly(true);
            level.addFreshEntity(bolt);
        }
    }

    private void blast(ServerLevel level, Vec3 centre, double radius, float damage, double push, double lift) {
        for (LivingEntity e : level.getEntitiesOfClass(LivingEntity.class, new AABB(centre, centre).inflate(radius),
                e -> e != this && fair(e))) {
            if (e.position().distanceTo(centre) <= radius) {
                strike(level, e, damage, push, lift);
            }
        }
    }

    /** Raise the trident into the storm, then bring the whole sky down. */
    private void trident(ServerLevel level, LivingEntity prey) {
        if (prey != null && this.time < 44) {
            turnTo(prey.position(), 6.0F);
            this.mark = prey.position();
        }
        Vec3 tip = ahead(1).add(1.5, 13, 0);
        if (this.time > 8 && this.time < 46) {
            burst(level, ParticleTypes.ELECTRIC_SPARK, tip, 14, 0.8, 0.3);
            burst(level, dust(STORM, 2.5F), tip, 6, 1.0, 0.05);
        }
        if (this.time == 10) {
            sound(SoundEvents.TRIDENT_THUNDER.value(), 8.0F, 0.6F);
        }
        // the ground where the bolts will fall crackles first, so that they can be dodged
        if (this.mark != null && this.time > 24 && this.time < 48 && this.time % 3 == 0) {
            for (int i = 0; i < 6; i++) {
                burst(level, ParticleTypes.ELECTRIC_SPARK, around(i, 7).add(0, 0.3, 0), 6, 0.6, 0.05);
            }
            burst(level, ParticleTypes.ELECTRIC_SPARK, this.mark.add(0, 0.3, 0), 10, 0.8, 0.05);
        }
        if (this.time == 48 && this.mark != null) {
            bolt(level, this.mark);
            blast(level, this.mark, 3.5, (float) spec.damage(), 0.8, 0.6);
            for (int i = 0; i < 6; i++) {
                Vec3 at = around(i, 7);
                bolt(level, at);
                blast(level, at, 2.5, (float) spec.damage() * 0.6F, 0.5, 0.4);
            }
            blast(level, position(), 9, (float) spec.damage() * 0.5F, 1.6, 0.5);
        }
        if (this.time > 70) {
            rest();
        }
    }

    private Vec3 around(int i, double radius) {
        double a = i * Math.PI / 3 + 0.4;
        return this.mark.add(Math.cos(a) * radius, 0, Math.sin(a) * radius);
    }

    /** The worm's maw on his arm draws in fire and sand, then spits it all at once. */
    private void cannon(ServerLevel level, LivingEntity prey) {
        if (prey != null) {
            turnTo(prey.position(), this.time < 30 ? 9.0F : 2.0F);
            this.mark = prey.position().add(0, 1, 0);
        }
        // the maw is on his left arm
        double yaw = Math.toRadians(getYRot());
        Vec3 mouth = ahead(4).add(Math.cos(yaw) * 2.0, 4.5, Math.sin(yaw) * 2.0);
        if (this.time == 14) {
            sound(SoundEvents.WARDEN_SONIC_CHARGE, 8.0F, 0.8F);
        }
        if (this.time > 14 && this.time < 30) {
            burst(level, ParticleTypes.FLAME, mouth, 12, 1.6 * (30 - this.time) / 16.0, 0.01);
            burst(level, dust(SAND, 2.0F), mouth, 10, 1.2, 0.02);
        }
        if (this.time >= 30 && this.time < 54 && this.mark != null) {
            if (this.time == 30) {
                sound(SoundEvents.ENDER_DRAGON_SHOOT, 10.0F, 0.5F);
            }
            Vec3 dir = this.mark.subtract(mouth).normalize();
            Set<Integer> hit = new HashSet<>();
            for (double d = 0; d < 34; d += 1.5) {
                Vec3 p = mouth.add(dir.scale(d));
                burst(level, ParticleTypes.FLAME, p, 5, 0.3 + d * 0.03, 0.04);
                burst(level, dust(SAND, 3.0F), p, 3, 0.4 + d * 0.04, 0.02);
                if (this.time % 6 == 0) {
                    for (LivingEntity e : level.getEntitiesOfClass(LivingEntity.class, new AABB(p, p).inflate(1.5),
                            e -> e != this && fair(e))) {
                        if (hit.add(e.getId())) {
                            e.igniteForSeconds(3.0F);
                            strike(level, e, (float) spec.damage() * 0.35F, 0.5, 0.15);
                        }
                    }
                }
            }
        }
        if (this.time > 68) {
            rest();
        }
    }

    /** Every tentacle rises, then they all come down around him. */
    private void kraken(ServerLevel level, LivingEntity prey) {
        if (prey != null && this.time < 18) {
            turnTo(prey.position(), 8.0F);
        }
        if (this.time == 4) {
            sound(SoundEvents.ELDER_GUARDIAN_CURSE, 8.0F, 0.5F);
        }
        if (this.time == 25) {
            sound(SoundEvents.GENERIC_EXPLODE.value(), 8.0F, 0.5F);
            for (int i = 0; i < 72; i++) {
                double a = i * Math.PI / 36;
                Vec3 p = position().add(Math.cos(a) * 9, 0.5, Math.sin(a) * 9);
                level.sendParticles(dust(VOID, 3.0F), p.x, p.y, p.z, 4, 0.5, 0.8, 0.5, 0.1);
                level.sendParticles(ParticleTypes.SQUID_INK, p.x, p.y, p.z, 0, Math.cos(a), 0.2, Math.sin(a), 0.5);
            }
            burst(level, ParticleTypes.EXPLOSION, position().add(0, 1, 0), 18, 5.0, 0.0);
            blast(level, position(), 13, (float) spec.damage() * 1.1F, 1.8, 1.1);
        }
        if (this.time > 58) {
            rest();
        }
    }

    /** Draw the void into his chest and let it all go. */
    private void nova(ServerLevel level) {
        Vec3 core = position().add(0, 7, 0);
        if (this.time == 6) {
            sound(SoundEvents.WARDEN_ROAR, 12.0F, 0.5F);
        }
        if (this.time > 8 && this.time < 49) {
            double reach = 12.0;
            for (int i = 0; i < 30; i++) {
                Vec3 from = new Vec3(random.nextGaussian(), random.nextGaussian(), random.nextGaussian()).normalize().scale(reach);
                Vec3 p = core.add(from);
                level.sendParticles(ParticleTypes.PORTAL, core.x, core.y, core.z, 0, from.x, from.y, from.z, 0.6);
                level.sendParticles(dust(DEEP, 2.0F), p.x, p.y, p.z, 1, 0, 0, 0, 0);
            }
            burst(level, dust(VOID, 4.0F), core, 4 + this.time / 3, 0.5, 0.0);
        }
        if (this.time == 49) {
            sound(SoundEvents.GENERIC_EXPLODE.value(), 16.0F, 0.4F);
            sound(SoundEvents.LIGHTNING_BOLT_THUNDER, 12.0F, 0.5F);
            burst(level, ParticleTypes.EXPLOSION_EMITTER, core, 4, 4.0, 0.0);
            for (int i = 0; i < 500; i++) {
                Vec3 d = new Vec3(random.nextGaussian(), random.nextGaussian() * 0.5, random.nextGaussian()).normalize();
                level.sendParticles(i % 2 == 0 ? ParticleTypes.END_ROD : ParticleTypes.WITCH,
                        core.x, core.y, core.z, 0, d.x, d.y, d.z, 1.6);
            }
            blast(level, position(), 28, (float) spec.damage() * 1.5F, 2.4, 1.2);
        }
        if (this.time > 80) {
            rest();
        }
    }

    @Override
    protected void clientTick() {
        for (int i = 0; i < 3; i++) {
            mote(dust(i == 0 ? DEEP : VOID, 1.6F), 12.0, 10.0, 0.05);
        }
        if (this.tickCount % 2 == 0) {
            mote(ParticleTypes.PORTAL, 8.0, 8.0, 0.0);
        }
        if (this.tickCount % 5 == 0) {
            mote(ParticleTypes.END_ROD, 6.0, 9.0, 0.03);
        }
    }

    @Override
    public void startSeenByPlayer(ServerPlayer player) {
        super.startSeenByPlayer(player);
        this.bar.addPlayer(player);
    }

    @Override
    public void stopSeenByPlayer(ServerPlayer player) {
        super.stopSeenByPlayer(player);
        this.bar.removePlayer(player);
    }

    /** He does not simply fall over: the void that filled him tears its way out. */
    @Override
    protected void tickDeath() {
        this.deathTime++;
        if (this.level() instanceof ServerLevel level) {
            this.bar.setProgress(0);
            Vec3 core = position().add(0, 6, 0);
            if (this.deathTime == 1) {
                playAnim("nova", 80);
                sound(SoundEvents.ENDER_DRAGON_DEATH, 16.0F, 0.6F);
            }
            burst(level, dust(VOID, 3.0F), core, 10 + this.deathTime / 3, 3.0, 0.1);
            if (this.deathTime % 8 == 0) {
                burst(level, ParticleTypes.EXPLOSION, core, 5, 4.0, 0.0);
                sound(SoundEvents.GENERIC_EXPLODE.value(), 6.0F, 0.8F);
            }
            if (this.deathTime >= 90) {
                burst(level, ParticleTypes.END_ROD, core, 600, 1.0, 0.9);
                burst(level, ParticleTypes.EXPLOSION_EMITTER, core, 6, 4.0, 0.0);
                bolt(level, position());
                this.bar.removeAllPlayers();
                this.remove(RemovalReason.KILLED);
            }
        }
    }

    @Override
    public boolean causeFallDamage(double distance, float multiplier, net.minecraft.world.damagesource.DamageSource source) {
        return false;
    }
}
