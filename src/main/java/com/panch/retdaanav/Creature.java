package com.panch.retdaanav;

import net.minecraft.network.syncher.EntityDataAccessor;
import net.minecraft.network.syncher.EntityDataSerializers;
import net.minecraft.network.syncher.SynchedEntityData;
import net.minecraft.server.level.ServerLevel;
import net.minecraft.world.entity.EntitySelector;
import net.minecraft.world.entity.EntityType;
import net.minecraft.world.entity.LivingEntity;
import net.minecraft.world.entity.Mob;
import net.minecraft.world.entity.ai.attributes.AttributeSupplier;
import net.minecraft.world.entity.ai.attributes.Attributes;
import net.minecraft.world.entity.player.Player;
import net.minecraft.world.level.Level;
import net.minecraft.world.level.storage.ValueInput;
import net.minecraft.world.level.storage.ValueOutput;
import net.minecraft.world.phys.AABB;
import net.minecraft.world.phys.Vec3;

/** Shared base for the swimmers and flyers: moves itself, no vanilla path finding. */
public abstract class Creature extends Mob {
    private static final EntityDataAccessor<Boolean> ATTACKING =
            SynchedEntityData.defineId(Creature.class, EntityDataSerializers.BOOLEAN);
    private static final EntityDataAccessor<String> ANIM =
            SynchedEntityData.defineId(Creature.class, EntityDataSerializers.STRING);
    protected final Spec spec;
    private int animSerial;
    /** Ticks left of a one-off animation that must not be cut short. */
    protected int busy;

    // client side: what is playing now and what played before, for blending
    public String anim = "", previousAnim = "";
    public int animStart, previousAnimStart;
    /** Recent headings, newest at tickCount % length; lets long bodies follow the head. */
    public final float[] yawTrail = new float[256];
    protected int cooldown;
    /** The place this creature lives around, or null. */
    protected Vec3 home;

    protected Creature(EntityType<? extends Creature> type, Level level, Spec spec) {
        super(type, level);
        this.spec = spec;
        this.noPhysics = true;
        this.setNoGravity(true);
        if (spec.boss()) {
            this.setPersistenceRequired();
            this.xpReward = 300;
        }
    }

    public static AttributeSupplier.Builder attributes(Spec spec) {
        return Mob.createMobAttributes()
                .add(Attributes.MAX_HEALTH, spec.health())
                .add(Attributes.ATTACK_DAMAGE, spec.damage())
                .add(Attributes.KNOCKBACK_RESISTANCE, spec.boss() ? 1.0 : 0.2)
                .add(Attributes.FOLLOW_RANGE, spec.sight());
    }

    @Override
    protected void defineSynchedData(SynchedEntityData.Builder builder) {
        super.defineSynchedData(builder);
        builder.define(ATTACKING, false);
        builder.define(ANIM, "");
    }

    /** Switch to a looping animation, unless a one-off one is still running. */
    public void loopAnim(String name) {
        if (this.busy <= 0 && !this.entityData.get(ANIM).equals(name)) {
            this.entityData.set(ANIM, name);
        }
    }

    /** Play an animation once from its start. */
    public void playAnim(String name, int ticks) {
        this.entityData.set(ANIM, name + "#" + (++this.animSerial));
        this.busy = ticks;
    }

    public String animName() {
        String value = this.entityData.get(ANIM);
        int hash = value.indexOf('#');
        return hash < 0 ? value : value.substring(0, hash);
    }

    @Override
    public void onSyncedDataUpdated(EntityDataAccessor<?> key) {
        super.onSyncedDataUpdated(key);
        if (ANIM.equals(key) && this.level().isClientSide()) {
            this.previousAnim = this.anim;
            this.previousAnimStart = this.animStart;
            this.anim = animName();
            this.animStart = this.tickCount;
        }
    }

    @Override
    public void tick() {
        super.tick();
        if (this.level().isClientSide()) {
            if (this.tickCount <= 1) {
                java.util.Arrays.fill(this.yawTrail, this.getYRot());
            }
            this.yawTrail[this.tickCount & 255] = this.getYRot();
            clientTick();
        } else {
            if (this.busy > 0) {
                this.busy--;
            }
        }
    }

    /** Client side, once a tick: each creature's own aura. */
    protected void clientTick() {
    }

    /** A mote of aura somewhere in a box around the body (client side). */
    protected void mote(net.minecraft.core.particles.ParticleOptions what, double wide, double tall, double rise) {
        this.level().addParticle(what,
                this.getX() + (this.random.nextDouble() - 0.5) * wide,
                this.getY() + this.random.nextDouble() * tall,
                this.getZ() + (this.random.nextDouble() - 0.5) * wide, 0, rise, 0);
    }

    protected static net.minecraft.core.particles.DustParticleOptions dust(int rgb, float size) {
        return new net.minecraft.core.particles.DustParticleOptions(rgb, size);
    }

    public void setHome(Vec3 home) {
        this.home = home;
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

    public boolean attacking() {
        return this.entityData.get(ATTACKING);
    }

    protected void setAttacking(boolean value) {
        this.entityData.set(ATTACKING, value);
    }

    @Override
    public void travel(Vec3 input) {
        this.setDeltaMovement(Vec3.ZERO);
    }

    @Override
    public boolean removeWhenFarAway(double distance) {
        return !spec.boss();
    }

    @Override
    public boolean isPushable() {
        return !spec.boss();
    }

    /** Who this creature wants to attack right now, or null. */
    protected LivingEntity prey(ServerLevel level) {
        LivingEntity hurtBy = this.getLastHurtByMob();
        if (spec.temper() == Spec.Temper.PEACEFUL) {
            return null;
        }
        if (hurtBy != null && hurtBy.isAlive() && this.distanceTo(hurtBy) < spec.sight()
                && !(hurtBy instanceof Player p && (p.isCreative() || p.isSpectator()))) {
            return hurtBy;
        }
        if (spec.temper() != Spec.Temper.HUNTS) {
            return null;
        }
        return level.getNearestPlayer(this.getX(), this.getY(), this.getZ(), spec.sight(),
                EntitySelector.NO_CREATIVE_OR_SPECTATOR);
    }

    /** True if the body (or the head in front of it) would be inside solid blocks at this spot. */
    protected boolean blocked(double x, double y, double z) {
        float w = this.getBbWidth(), h = this.getBbHeight();
        double trim = Math.min(0.4, w * 0.1);
        AABB box = this.getBoundingBox().move(x - this.getX(), y - this.getY(), z - this.getZ()).deflate(trim);
        if (this.level().getBlockCollisions(this, box).iterator().hasNext()) {
            return true;
        }
        double yaw = Math.toRadians(this.getYRot()), reach = w * 0.75;
        net.minecraft.core.BlockPos head = net.minecraft.core.BlockPos.containing(
                x - Math.sin(yaw) * reach, y + h * 0.5, z + Math.cos(yaw) * reach);
        return !this.level().getBlockState(head).getCollisionShape(this.level(), head).isEmpty();
    }

    /** Move without passing through blocks: go round, or over, whatever is in the way. */
    protected void glide(double x, double y, double z) {
        // one that is already inside something (spawned or built over) must be able to get out
        if (!blocked(x, y, z) || blocked(this.getX(), this.getY(), this.getZ())) {
            this.setPos(x, y, z);
        } else if (!blocked(this.getX(), this.getY() + 0.4, this.getZ())) {
            this.setPos(this.getX(), this.getY() + 0.4, this.getZ());
        } else if (!blocked(x, this.getY(), this.getZ())) {
            this.setPos(x, this.getY(), this.getZ());
        } else if (!blocked(this.getX(), this.getY(), z)) {
            this.setPos(this.getX(), this.getY(), z);
        } else {
            float turned = this.getYRot() + 20.0F;
            this.setYRot(turned);
            this.yBodyRot = turned;
            this.yHeadRot = turned;
        }
    }

    /** Turn the body without moving. */
    protected void turnTo(Vec3 at, float turn) {
        Vec3 to = at.subtract(this.position());
        double flat = Math.sqrt(to.x * to.x + to.z * to.z);
        if (flat > 0.3) {
            faceMotion(to.x / flat, 0, to.z / flat, turn);
        }
    }

    /** A point some blocks in front of the body, where the head of a long creature is. */
    public Vec3 ahead(double distance) {
        double yaw = Math.toRadians(this.getYRot());
        return this.position().add(-Math.sin(yaw) * distance, 0, Math.cos(yaw) * distance);
    }

    /** Hurt and throw something back. */
    protected boolean strike(ServerLevel level, net.minecraft.world.entity.Entity target, float damage, double push, double lift) {
        Vec3 away = target.position().subtract(this.position()).multiply(1, 0, 1).normalize();
        boolean hurt = target.hurtServer(level, this.damageSources().mobAttack(this), damage);
        if (hurt) {
            target.push(away.x * push, lift, away.z * push);
            target.hurtMarked = true;
        }
        return hurt;
    }

    protected static boolean fair(net.minecraft.world.entity.Entity e) {
        return e.isAlive() && !(e instanceof Player p && (p.isCreative() || p.isSpectator()));
    }

    protected boolean tryBite(ServerLevel level, LivingEntity target) {
        if (this.cooldown > 0 || this.distanceTo(target) > spec.reach()) {
            return false;
        }
        this.cooldown = 30;
        if (target.hurtServer(level, this.damageSources().mobAttack(this), (float) spec.damage())) {
            Vec3 away = target.position().subtract(this.position()).normalize();
            target.push(away.x * 0.8, 0.4, away.z * 0.8);
            target.hurtMarked = true;
        }
        return true;
    }

    /** Turn smoothly towards a direction and tilt up or down with it. */
    protected void faceMotion(double dx, double dy, double dz, float turn) {
        float yaw = (float) (Math.toDegrees(Math.atan2(dz, dx)) - 90.0);
        float next = this.getYRot() + Math.max(-turn, Math.min(turn, net.minecraft.util.Mth.wrapDegrees(yaw - this.getYRot())));
        this.setYRot(next);
        this.yBodyRot = next;
        this.yHeadRot = next;
        float pitch = (float) -Math.toDegrees(Math.atan2(dy, Math.sqrt(dx * dx + dz * dz)));
        this.setXRot(Math.max(-45.0F, Math.min(45.0F, pitch)));
    }

    public AABB visualBox() {
        return this.getBoundingBox().inflate(spec.boss() ? 130.0 : 25.0);
    }
}
