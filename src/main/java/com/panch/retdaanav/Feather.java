package com.panch.retdaanav;

import net.minecraft.core.particles.ParticleTypes;
import net.minecraft.network.syncher.SynchedEntityData;
import net.minecraft.network.syncher.EntityDataAccessor;
import net.minecraft.network.syncher.EntityDataSerializers;
import net.minecraft.server.level.ServerLevel;
import net.minecraft.sounds.SoundEvents;
import net.minecraft.sounds.SoundSource;
import net.minecraft.util.Mth;
import net.minecraft.world.damagesource.DamageSource;
import net.minecraft.world.entity.Entity;
import net.minecraft.world.entity.EntityType;
import net.minecraft.world.entity.LivingEntity;
import net.minecraft.world.entity.OwnableEntity;
import net.minecraft.world.entity.player.Player;
import net.minecraft.world.level.ClipContext;
import net.minecraft.world.level.Level;
import net.minecraft.world.level.storage.ValueInput;
import net.minecraft.world.level.storage.ValueOutput;
import net.minecraft.world.phys.HitResult;
import net.minecraft.world.phys.Vec3;

/**
 * A burning feather. It flies straight, hurts what it meets, sticks in the ground for a moment and then
 * bursts. The great ones, thrown last, burst at once. No blocks are ever broken.
 */
public class Feather extends Entity {
    private static final EntityDataAccessor<Boolean> GREAT = SynchedEntityData.defineId(Feather.class, EntityDataSerializers.BOOLEAN);
    private static final EntityDataAccessor<Boolean> STUCK = SynchedEntityData.defineId(Feather.class, EntityDataSerializers.BOOLEAN);
    private Player owner;
    private Vec3 motion = Vec3.ZERO;
    private int age, stuckFor;

    public Feather(EntityType<? extends Feather> type, Level level) {
        super(type, level);
        this.noPhysics = true;
    }

    public void launch(Player by, Vec3 from, Vec3 velocity, boolean great) {
        this.owner = by;
        this.motion = velocity;
        this.entityData.set(GREAT, great);
        this.setPos(from.x, from.y, from.z);
        face(velocity);
        this.yRotO = this.getYRot();
        this.xRotO = this.getXRot();
    }

    private void face(Vec3 v) {
        this.setYRot((float) (Mth.atan2(v.x, v.z) * Mth.RAD_TO_DEG));
        this.setXRot((float) (Mth.atan2(v.y, v.horizontalDistance()) * Mth.RAD_TO_DEG));
    }

    public boolean great() {
        return this.entityData.get(GREAT);
    }

    public boolean stuck() {
        return this.entityData.get(STUCK);
    }

    @Override
    protected void defineSynchedData(SynchedEntityData.Builder builder) {
        builder.define(GREAT, false);
        builder.define(STUCK, false);
    }

    @Override
    public void tick() {
        super.tick();
        if (!(this.level() instanceof ServerLevel level)) {
            // no trail right at the hands: seen from behind it piles up over the thrower's head
            if (!stuck() && this.tickCount > 3 && this.tickCount % 2 == 0) {
                Vec3 p = this.position();
                this.level().addParticle(ParticleTypes.SMALL_FLAME, p.x, p.y, p.z, 0, 0, 0);
                if (great()) {
                    for (int i = 0; i < 6; i++) {
                        this.level().addParticle(ParticleTypes.FLAME, p.x + this.random.nextGaussian() * 0.25,
                                p.y + this.random.nextGaussian() * 0.25, p.z + this.random.nextGaussian() * 0.25, 0, 0, 0);
                    }
                }
            }
            return;
        }
        if (this.owner == null || ++this.age > 70) {
            this.discard();
            return;
        }
        if (stuck()) {
            if (++this.stuckFor >= 12) {
                burst(level, this.position());
            }
            return;
        }
        Vec3 from = this.position();
        Vec3 to = from.add(this.motion);
        HitResult block = level.clip(new ClipContext(from, to, ClipContext.Block.COLLIDER, ClipContext.Fluid.NONE, this));
        if (block.getType() != HitResult.Type.MISS) {
            to = block.getLocation();
        }
        double reach = great() ? 0.9 : 0.35;
        LivingEntity hit = null;
        double nearest = Double.MAX_VALUE;
        for (Entity e : level.getEntities(this, this.getBoundingBox().expandTowards(this.motion).inflate(reach + 1.0))) {
            if (e instanceof LivingEntity living && mayHurt(living)) {
                var clip = living.getBoundingBox().inflate(reach).clip(from, to);
                if (clip.isPresent() && clip.get().distanceToSqr(from) < nearest) {
                    nearest = clip.get().distanceToSqr(from);
                    hit = living;
                }
            }
        }
        if (hit != null) {
            strike(level, hit, great() ? 12.0F : 2.0F);
            Vec3 at = hit.position().add(0, hit.getBbHeight() * 0.6, 0);
            level.sendParticles(ParticleTypes.CRIT, at.x, at.y, at.z, 8, 0.2, 0.2, 0.2, 0.35);
            level.sendParticles(ParticleTypes.FLAME, at.x, at.y, at.z, 6, 0.15, 0.15, 0.15, 0.06);
            hit.igniteForSeconds(2);
            if (great()) {
                burst(level, at);
            } else {
                level.playSound(null, at.x, at.y, at.z, SoundEvents.ARROW_HIT, SoundSource.PLAYERS, 0.5F, 1.6F);
                this.discard();
            }
            return;
        }
        this.setPos(to.x, to.y, to.z);
        if (block.getType() != HitResult.Type.MISS) {
            if (great()) {
                burst(level, to);
                return;
            }
            // a little back out of the block, so that the feather shows
            this.setPos(to.subtract(this.motion.normalize().scale(0.25)));
            this.entityData.set(STUCK, true);
            level.sendParticles(ParticleTypes.LAVA, to.x, to.y, to.z, 1, 0, 0, 0, 0);
            level.playSound(null, to.x, to.y, to.z, SoundEvents.ARROW_HIT, SoundSource.PLAYERS, 0.35F, 1.9F);
        }
    }

    private boolean mayHurt(LivingEntity e) {
        if (e == this.owner || !e.isAlive() || e.isSpectator()) {
            return false;
        }
        if (e instanceof OwnableEntity pet && pet.getOwner() == this.owner) {
            return false;
        }
        return !(e instanceof Player other) || this.owner.canHarmPlayer(other);
    }

    private void strike(ServerLevel level, LivingEntity victim, float damage) {
        victim.invulnerableTime = 0; // a barrage: every feather counts
        victim.hurtServer(level, level.damageSources().playerAttack(this.owner), damage * Hero.abilityPower(this.owner));
    }

    private void burst(ServerLevel level, Vec3 at) {
        boolean great = great();
        double radius = great ? 4.5 : 2.0;
        for (Entity e : level.getEntities(this, this.getBoundingBox().move(at.subtract(this.position())).inflate(radius))) {
            if (e instanceof LivingEntity living && mayHurt(living) && living.position().distanceTo(at) < radius + 1) {
                strike(level, living, great ? 10.0F : 2.0F);
                Vec3 push = living.position().subtract(at).normalize().scale(great ? 0.9 : 0.25);
                living.push(push.x, great ? 0.55 : 0.15, push.z);
                living.hurtMarked = true;
            }
        }
        if (great) {
            level.sendParticles(ParticleTypes.EXPLOSION_EMITTER, at.x, at.y, at.z, 1, 0, 0, 0, 0);
            level.sendParticles(ParticleTypes.LAVA, at.x, at.y, at.z, 30, 1.2, 0.4, 1.2, 0);
            for (int i = 0; i < 48; i++) {
                double a = i * Math.PI * 2 / 48;
                level.sendParticles(ParticleTypes.FLAME, at.x, at.y + 0.2, at.z, 0, Math.cos(a), 0.04, Math.sin(a), 0.55);
            }
            for (int i = 0; i < 16; i++) {
                level.sendParticles(ParticleTypes.FLAME, at.x, at.y + i * 0.3, at.z, 5, 0.3, 0.1, 0.3, 0.03);
            }
            level.playSound(null, at.x, at.y, at.z, SoundEvents.GENERIC_EXPLODE, SoundSource.PLAYERS, 2.0F, 0.8F);
        } else {
            level.sendParticles(ParticleTypes.FLAME, at.x, at.y, at.z, 14, 0.1, 0.1, 0.1, 0.14);
            level.sendParticles(ParticleTypes.EXPLOSION, at.x, at.y, at.z, 1, 0, 0, 0, 0);
            level.playSound(null, at.x, at.y, at.z, SoundEvents.GENERIC_EXPLODE, SoundSource.PLAYERS, 0.35F, 1.7F);
        }
        this.discard();
    }

    @Override
    public boolean hurtServer(ServerLevel level, DamageSource source, float amount) {
        return false;
    }

    @Override
    protected void readAdditionalSaveData(ValueInput input) {
    }

    @Override
    protected void addAdditionalSaveData(ValueOutput output) {
    }
}
