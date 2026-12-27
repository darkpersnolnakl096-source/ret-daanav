package com.panch.retdaanav;

import net.minecraft.core.BlockPos;
import net.minecraft.core.particles.BlockParticleOption;
import net.minecraft.core.particles.ParticleTypes;
import net.minecraft.network.syncher.EntityDataAccessor;
import net.minecraft.network.syncher.EntityDataSerializers;
import net.minecraft.network.syncher.SynchedEntityData;
import net.minecraft.server.level.ServerLevel;
import net.minecraft.sounds.SoundEvents;
import net.minecraft.world.damagesource.DamageSource;
import net.minecraft.world.entity.Entity;
import net.minecraft.world.entity.EntitySelector;
import net.minecraft.world.entity.EntityType;
import net.minecraft.world.entity.LivingEntity;
import net.minecraft.world.entity.ai.attributes.AttributeSupplier;
import net.minecraft.world.entity.ai.attributes.Attributes;
import net.minecraft.world.entity.monster.Monster;
import net.minecraft.world.entity.player.Player;
import net.minecraft.world.level.Level;
import net.minecraft.world.level.biome.Biomes;
import net.minecraft.world.level.block.Blocks;
import net.minecraft.world.level.levelgen.Heightmap;
import net.minecraft.world.level.storage.ValueInput;
import net.minecraft.world.level.storage.ValueOutput;
import net.minecraft.world.phys.AABB;
import net.minecraft.world.phys.Vec3;

/** Roam on the sand, dive, travel underground, burst out next to the player. No blocks are changed. */
public class SandWorm extends Monster {
    public static final int ROAM = 0, DIVE = 1, UNDER = 2, ERUPT = 3, ATTACK = 4, ROAR = 5;
    public static final int DIVE_TICKS = 80, ERUPT_TICKS = 50, ATTACK_TICKS = 100, ROAR_TICKS = 55;
    private static final EntityDataAccessor<Integer> PHASE =
            SynchedEntityData.defineId(SandWorm.class, EntityDataSerializers.INT);

    /** Ticks spent in the current phase, counted on both sides. */
    public int phaseTicks;
    /** The phase before this one, so the client can blend between poses. */
    public int previousPhase;
    private int lastPhase;
    private float roamYaw;
    private Vec3 home;
    private int roarRest;

    public SandWorm(EntityType<? extends SandWorm> type, Level level) {
        super(type, level);
        this.noPhysics = true;
        this.setNoGravity(true);
        this.setPersistenceRequired();
        this.xpReward = 500;
    }

    public static AttributeSupplier.Builder createAttributes() {
        return Monster.createMonsterAttributes()
                .add(Attributes.MAX_HEALTH, 600.0)
                .add(Attributes.ARMOR, 10.0)
                .add(Attributes.ATTACK_DAMAGE, 16.0)
                .add(Attributes.KNOCKBACK_RESISTANCE, 1.0)
                .add(Attributes.FOLLOW_RANGE, 96.0);
    }

    @Override
    protected void defineSynchedData(SynchedEntityData.Builder builder) {
        super.defineSynchedData(builder);
        builder.define(PHASE, ROAM);
    }

    public int phase() {
        return this.entityData.get(PHASE);
    }

    public void setPhase(int phase) {
        this.entityData.set(PHASE, phase);
        this.phaseTicks = 0;
    }

    @Override
    public void onSyncedDataUpdated(EntityDataAccessor<?> key) {
        super.onSyncedDataUpdated(key);
        if (PHASE.equals(key)) {
            this.previousPhase = this.lastPhase;
            this.lastPhase = phase();
            this.phaseTicks = 0;
        }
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

    @Override
    public void tick() {
        super.tick();
        this.phaseTicks++;
    }

    @Override
    protected void registerGoals() {
        // movement is fully handled in customServerAiStep
    }

    @Override
    public void travel(Vec3 input) {
        this.setDeltaMovement(Vec3.ZERO);
    }

    @Override
    protected void customServerAiStep(ServerLevel level) {
        Player prey = level.getNearestPlayer(this.getX(), this.getY(), this.getZ(), 96.0,
                EntitySelector.NO_CREATIVE_OR_SPECTATOR);
        if (prey != null && !isDesert(level, prey.blockPosition())) {
            prey = null;
        }
        if (prey != null && this.home != null && prey.position().distanceTo(this.home) > 140.0) {
            prey = null;
        }
        if (prey == null && this.home != null && this.position().distanceTo(this.home) > 80.0) {
            this.roamYaw = yawTo(this.home.x, this.home.z);
        }
        if (this.roarRest > 0) {
            this.roarRest--;
        }
        if (phase() == ROAM && prey != null && this.roarRest <= 0) {
            this.roarRest = 900;
            setPhase(ROAR);
        }
        switch (phase()) {
            case ROAR -> {
                if (prey != null) {
                    this.roamYaw = yawTo(prey.getX(), prey.getZ());
                    face(this.roamYaw);
                }
                if (this.phaseTicks == 12) {
                    this.playSound(SoundEvents.WARDEN_ROAR, 10.0F, 0.5F);
                    this.playSound(SoundEvents.RAVAGER_ROAR, 8.0F, 0.5F);
                }
                if (this.phaseTicks > 8 && this.phaseTicks < 45) {
                    sand(level, this.getX(), this.getZ(), 60, 8.0);
                }
                if (this.phaseTicks >= ROAR_TICKS) {
                    setPhase(prey != null && distanceFlat(prey) <= 14 ? ATTACK : DIVE);
                }
            }
            case ROAM -> {
                if (this.tickCount % 80 == 0) {
                    this.roamYaw += (this.random.nextFloat() - 0.5F) * 120.0F;
                }
                if (prey != null) {
                    this.roamYaw = yawTo(prey.getX(), prey.getZ());
                }
                move(level, this.roamYaw, prey != null ? 0.32 : 0.14);
                if (this.tickCount % 3 == 0) {
                    sand(level, this.getX(), this.getZ(), 20, 3.0);
                }
                if (prey != null && this.phaseTicks > 60 && distanceFlat(prey) > 14) {
                    setPhase(DIVE);
                    this.playSound(SoundEvents.WARDEN_DIG, 6.0F, 0.6F);
                } else if (prey != null && distanceFlat(prey) <= 14) {
                    setPhase(ATTACK);
                } else if (prey == null && this.phaseTicks > 600) {
                    setPhase(DIVE);
                }
            }
            case ATTACK -> {
                if (prey != null) {
                    this.roamYaw = yawTo(prey.getX(), prey.getZ());
                    face(this.roamYaw);
                    if (this.phaseTicks % 25 == 12 && distanceFlat(prey) <= 15) {
                        this.playSound(SoundEvents.RAVAGER_ATTACK, 5.0F, 0.6F);
                        bite(level, prey, 0.9);
                    }
                }
                if (this.phaseTicks > ATTACK_TICKS) {
                    setPhase(DIVE);
                    this.playSound(SoundEvents.WARDEN_DIG, 6.0F, 0.6F);
                }
            }
            case DIVE -> {
                double rad = Math.toRadians(this.getYRot());
                double ahead = Math.min(20.0, this.phaseTicks * 0.8);
                sand(level, this.getX() - Math.sin(rad) * ahead, this.getZ() + Math.cos(rad) * ahead, 70, 4.0);
                if (this.phaseTicks >= DIVE_TICKS) {
                    setPhase(UNDER);
                }
            }
            case UNDER -> {
                if (prey != null) {
                    this.roamYaw = yawTo(prey.getX(), prey.getZ());
                }
                move(level, this.roamYaw, prey != null ? 0.55 : 0.3);
                // the moving mound of sand is the player's warning
                sand(level, this.getX(), this.getZ(), 25, 2.0);
                if (this.phaseTicks % 20 == 0) {
                    this.playSound(SoundEvents.WARDEN_HEARTBEAT, 8.0F, 0.5F);
                }
                boolean arrived = prey != null && distanceFlat(prey) < 4.0;
                if (arrived && this.phaseTicks > 40 || this.phaseTicks > 200) {
                    setPhase(ERUPT);
                    this.playSound(SoundEvents.WARDEN_EMERGE, 8.0F, 0.6F);
                    this.playSound(SoundEvents.GENERIC_EXPLODE.value(), 4.0F, 0.6F);
                    for (Player p : level.players()) {
                        if (distanceFlat(p) < 7.0 && !p.isCreative() && !p.isSpectator()) {
                            bite(level, p, 1.6);
                        }
                    }
                }
            }
            case ERUPT -> {
                if (this.phaseTicks < 35) {
                    double rad = Math.toRadians(this.getYRot());
                    sand(level, this.getX() + Math.sin(rad) * 16.0, this.getZ() - Math.cos(rad) * 16.0, 120, 5.0);
                    sand(level, this.getX(), this.getZ(), 40, 5.0);
                }
                if (this.phaseTicks >= ERUPT_TICKS) {
                    setPhase(prey != null && distanceFlat(prey) <= 16 ? ATTACK : ROAM);
                }
            }
        }
    }

    private void bite(ServerLevel level, LivingEntity target, double lift) {
        if (target.hurtServer(level, this.damageSources().mobAttack(this),
                (float) this.getAttributeValue(Attributes.ATTACK_DAMAGE))) {
            Vec3 away = target.position().subtract(this.position()).multiply(1, 0, 1).normalize();
            target.push(away.x * 1.2, lift, away.z * 1.2);
            target.hurtMarked = true;
        }
    }

    private static boolean isDesert(ServerLevel level, BlockPos pos) {
        return level.getBiome(pos).is(Biomes.DESERT) || level.getBiome(pos).is(Biomes.BADLANDS);
    }

    private double distanceFlat(Entity other) {
        double dx = other.getX() - this.getX(), dz = other.getZ() - this.getZ();
        return Math.sqrt(dx * dx + dz * dz);
    }

    private float yawTo(double x, double z) {
        return (float) (Math.toDegrees(Math.atan2(z - this.getZ(), x - this.getX())) - 90.0);
    }

    private void face(float yaw) {
        this.setYRot(yaw);
        this.yBodyRot = yaw;
        this.yHeadRot = yaw;
    }

    /** Glide over the surface, staying inside the desert. */
    private void move(ServerLevel level, float yaw, double speed) {
        double rad = Math.toRadians(yaw);
        double nx = this.getX() - Math.sin(rad) * speed, nz = this.getZ() + Math.cos(rad) * speed;
        BlockPos ahead = BlockPos.containing(nx, this.getY(), nz);
        if (!level.hasChunkAt(ahead)) {
            return;
        }
        if (isDesert(level, this.blockPosition()) && !isDesert(level, ahead)) {
            this.roamYaw = yaw + 180.0F;
            return;
        }
        // above the sand it may not push through walls, houses or cliffs; under it, anything goes
        if (phase() == ROAM) {
            double reach = this.getBbWidth() / 2 + 2.0;
            int front = level.getHeight(Heightmap.Types.MOTION_BLOCKING_NO_LEAVES,
                    (int) Math.floor(nx - Math.sin(rad) * reach), (int) Math.floor(nz + Math.cos(rad) * reach));
            if (front - this.getY() > 3.0) {
                this.roamYaw = yaw + 150.0F;
                return;
            }
        }
        int ground = level.getHeight(Heightmap.Types.MOTION_BLOCKING_NO_LEAVES, ahead.getX(), ahead.getZ());
        double y = this.getY() + Math.max(-0.5, Math.min(0.5, ground - this.getY()));
        this.setPos(nx, y, nz);
        face(yaw);
    }

    private void sand(ServerLevel level, double x, double z, int count, double spread) {
        int y = level.getHeight(Heightmap.Types.MOTION_BLOCKING_NO_LEAVES, (int) Math.floor(x), (int) Math.floor(z));
        level.sendParticles(new BlockParticleOption(ParticleTypes.BLOCK, Blocks.SAND.defaultBlockState()),
                x, y + 0.3, z, count, spread, 0.4, spread, 0.6);
        level.sendParticles(new BlockParticleOption(ParticleTypes.FALLING_DUST, Blocks.SAND.defaultBlockState()),
                x, y + 2.0, z, count / 4, spread, 1.5, spread, 0.1);
    }

    @Override
    public boolean hurtServer(ServerLevel level, DamageSource source, float amount) {
        if (phase() == UNDER && source.getEntity() != null) {
            return false;
        }
        return super.hurtServer(level, source, amount);
    }

    @Override
    public boolean isPushable() {
        return false;
    }

    @Override
    public boolean removeWhenFarAway(double distance) {
        return false;
    }

    public AABB visualBox() {
        return this.getBoundingBox().inflate(110.0, 40.0, 110.0);
    }
}
