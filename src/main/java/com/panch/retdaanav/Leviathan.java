package com.panch.retdaanav;

import net.minecraft.core.particles.ParticleTypes;
import net.minecraft.server.level.ServerLevel;
import net.minecraft.sounds.SoundEvents;
import net.minecraft.world.effect.MobEffectInstance;
import net.minecraft.world.effect.MobEffects;
import net.minecraft.world.entity.Entity;
import net.minecraft.world.entity.EntityType;
import net.minecraft.world.entity.LivingEntity;
import net.minecraft.world.entity.animal.squid.Squid;
import net.minecraft.world.entity.monster.Guardian;
import net.minecraft.world.entity.monster.zombie.Drowned;
import net.minecraft.world.entity.player.Player;
import net.minecraft.world.entity.vehicle.boat.AbstractBoat;
import net.minecraft.world.level.Level;
import net.minecraft.world.phys.Vec3;

import java.util.List;

/**
 * King of the sea. Warns whoever enters its waters, sizes them up, then picks one of its moves:
 * a lunge, a lash of the tail, a whirlpool or a leap out of the sea. It eats whatever else swims there.
 */
public class Leviathan extends Swimmer {
    private enum State { RULE, WARN, STALK, LUNGE, SWEEP, VORTEX, SOUND, BEAM, FEAST }

    /** How far the jaws are in front of the body's centre. */
    private static final double HEAD = 9.0;
    private static final double TERRITORY = 90.0;

    private State state = State.RULE;
    private int time, hunger = 200, move;
    private Entity food;
    private boolean bit;
    /** Centre of the coil or the maelstrom. */
    private Vec3 eye;

    // client side: where the head has been, newest first; the whole body follows it
    public final java.util.ArrayDeque<Vec3> trail = new java.util.ArrayDeque<>();
    public float swimPhase, swimPhaseOld, swimWave = 26.0F, swimWaveOld = 26.0F;

    public Leviathan(EntityType<? extends Swimmer> type, Level level, Spec spec) {
        super(type, level, spec);
    }

    private void change(State next) {
        this.state = next;
        this.time = 0;
        this.bit = false;
        this.busy = 0;
    }

    @Override
    protected boolean reachable(LivingEntity prey) {
        Vec3 centre = this.home != null ? this.home : this.position();
        return super.reachable(prey) && prey.position().distanceTo(centre) < TERRITORY;
    }

    @Override
    protected void behave(ServerLevel level, LivingEntity prey) {
        this.time++;
        setAttacking(prey != null);
        if (prey == null && this.state != State.RULE && this.state != State.FEAST) {
            change(State.RULE);
        }
        switch (this.state) {
            case RULE -> rule(level, prey);
            case WARN -> {
                // coil round on itself first, then rear up and roar at the intruder
                if (this.time < 34) {
                    if (this.time == 1) {
                        this.eye = this.position();
                    }
                    float yaw = getYRot() + 11.0F;
                    setYRot(yaw);
                    this.yBodyRot = yaw;
                    this.yHeadRot = yaw;
                    double r = Math.toRadians(yaw), nx = getX() - Math.sin(r) * 1.3, nz = getZ() + Math.cos(r) * 1.3;
                    double ny = getY() + 0.12;
                    if (water(level, nx, ny + 0.2, nz)) {
                        setPos(nx, ny, nz);
                    }
                } else {
                    turnTo(prey.position(), 9.0F);
                }
                if (this.time == 34) {
                    this.playSound(SoundEvents.WARDEN_ROAR, 12.0F, 0.5F);
                    this.playSound(SoundEvents.ELDER_GUARDIAN_CURSE, 8.0F, 0.6F);
                    dread(level, 120);
                }
                if (this.time > 64) {
                    change(State.STALK);
                }
            }
            case STALK -> {
                loopAnim("prowl");
                circle(level, prey.position(), 26.0, spec.speed() * 1.6);
                if (this.time % 40 == 0) {
                    this.playSound(SoundEvents.WARDEN_HEARTBEAT, 8.0F, 0.6F);
                }
                if (this.time > 70 + this.random.nextInt(40)) {
                    choose(level, prey);
                }
            }
            case LUNGE -> {
                loopAnim("lunge");
                if (this.busy <= 0 && !this.bit) {
                    chase(level, prey.position().subtract(0, 1.5, 0), 0.95);
                }
                smashBoats(level);
                if (!this.bit && near(prey, 7.0)) {
                    this.bit = true;
                    this.time = 0;
                    playAnim("chomp", 24);
                    this.playSound(SoundEvents.RAVAGER_ATTACK, 8.0F, 0.5F);
                    strike(level, prey, (float) spec.damage() * 1.3F, 1.8, 0.7);
                }
                if (this.bit && this.time > 24 || this.time > 100) {
                    change(State.STALK);
                }
            }
            case SWEEP -> {
                if (this.busy <= 0 && !this.bit) {
                    if (this.distanceTo(prey) > 18 && this.time < 80) {
                        loopAnim("swim");
                        chase(level, prey.position(), spec.speed() * 2.2);
                    } else {
                        this.bit = true;
                        this.time = 0;
                        playAnim("sweep", 36);
                        this.playSound(SoundEvents.PHANTOM_SWOOP, 8.0F, 0.5F);
                    }
                } else if (this.time == 21) {
                    for (LivingEntity e : level.getEntitiesOfClass(LivingEntity.class, this.getBoundingBox().inflate(20),
                            e -> e != this && fair(e))) {
                        strike(level, e, (float) spec.damage() * 0.7F, 2.6, 0.9);
                    }
                    level.sendParticles(ParticleTypes.SWEEP_ATTACK, getX(), getY() + 2, getZ(), 40, 10, 3, 10, 0);
                    level.sendParticles(ParticleTypes.BUBBLE, getX(), getY() + 2, getZ(), 500, 12, 4, 12, 0.6);
                } else if (this.time > 40) {
                    change(State.STALK);
                }
            }
            case VORTEX -> {
                // ring the prey, tighter and higher every turn, until the water itself spins
                loopAnim("vortex");
                if (this.time == 1) {
                    this.eye = prey.position();
                }
                double radius = Math.max(16.0, 32.0 - this.time * 0.11);
                double at = Math.atan2(getZ() - this.eye.z, getX() - this.eye.x) + 0.5;
                swim(level, new Vec3(this.eye.x + Math.cos(at) * radius, this.eye.y - 8 + this.time * 0.07,
                        this.eye.z + Math.sin(at) * radius), 1.0, 14.0F);
                whirl(level);
                if (this.time % 25 == 1) {
                    this.playSound(SoundEvents.BUBBLE_COLUMN_WHIRLPOOL_INSIDE, 8.0F, 0.5F);
                }
                if (this.time > 130) {
                    change(State.STALK);
                }
            }
            case BEAM -> {
                loopAnim("beam");
                turnTo(prey.position(), this.time < 29 ? 8.0F : 2.5F);
                Vec3 to = prey.position().subtract(this.position());
                this.setXRot((float) Math.max(-30, Math.min(30, -Math.toDegrees(Math.atan2(to.y, Math.hypot(to.x, to.z))))));
                beam(level, prey);
                if (this.time > 66) {
                    change(State.STALK);
                }
            }
            case SOUND -> {
                // dive under the target, then shoot up out of the sea
                loopAnim("swim");
                Vec3 under = prey.position().subtract(0, 18, 0);
                chase(level, under, 0.8);
                if (this.time > 50 || this.time > 10 && Math.hypot(under.x - getX(), under.z - getZ()) < 22) {
                    playAnim("breach", 60);
                    this.playSound(SoundEvents.WARDEN_ROAR, 10.0F, 0.6F);
                    leap(prey.position(), 0.6, 1.35);
                    change(State.STALK);
                    this.busy = 60;
                }
            }
            case FEAST -> {
                if (this.food == null || !this.food.isAlive() || !this.food.isInWater() || this.time > 200) {
                    this.food = null;
                    change(State.RULE);
                    return;
                }
                if (!this.bit) {
                    loopAnim("lunge");
                    chase(level, this.food.position().subtract(0, 1, 0), 0.7);
                    if (near(this.food, 6.0)) {
                        this.bit = true;
                        this.time = 0;
                        playAnim("chomp", 24);
                    }
                } else if (this.time == 6) {
                    devour(level, this.food);
                    this.food = null;
                    this.bit = false;
                    this.state = State.RULE;
                }
            }
        }
    }

    private void rule(ServerLevel level, LivingEntity prey) {
        if (prey != null) {
            playAnim("roar", 68);
            change(State.WARN);
            this.busy = 64;
            return;
        }
        wander(level, spec.speed());
        loopAnim((this.tickCount / 160) % 2 == 0 ? "swim" : "prowl");
        if (this.busy <= 0 && this.random.nextInt(600) == 0) {
            playAnim("roar", 68);
            this.playSound(SoundEvents.WARDEN_ROAR, 10.0F, 0.4F);
        }
        if (--this.hunger <= 0) {
            this.hunger = 160;
            List<Entity> meals = level.getEntities(this, this.getBoundingBox().inflate(36), e -> e.isInWater()
                    && (e instanceof Drowned || e instanceof Guardian || e instanceof Squid || e instanceof Shark
                    || e instanceof Octopus) && e.isAlive());
            meals.stream().min(java.util.Comparator.comparingDouble(this::distanceToSqr)).ifPresent(meal -> {
                this.food = meal;
                change(State.FEAST);
            });
        }
    }

    private void choose(ServerLevel level, LivingEntity prey) {
        boolean onTop = prey.getVehicle() instanceof AbstractBoat || !water(level, prey.getX(), prey.getY() + 6, prey.getZ());
        // never the same move twice in a row, and boats get the leap
        this.move = (this.move + 1 + this.random.nextInt(4)) % 5;
        if (onTop && this.random.nextInt(2) == 0) {
            this.move = 3;
        }
        change(switch (this.move) {
            case 0 -> State.LUNGE;
            case 1 -> State.SWEEP;
            case 2 -> State.VORTEX;
            case 3 -> State.SOUND;
            default -> State.BEAM;
        });
    }

    private boolean near(Entity e, double range) {
        Vec3 jaws = ahead(HEAD);
        return Math.hypot(e.getX() - jaws.x, e.getZ() - jaws.z) < range && Math.abs(e.getY() - jaws.y) < range;
    }

    private void whirl(ServerLevel level) {
        Vec3 centre = this.eye;
        for (Entity e : level.getEntities(this, this.getBoundingBox().inflate(48),
                e -> (e instanceof LivingEntity || e instanceof AbstractBoat) && fair(e) && e.isInWater())) {
            Vec3 pull = centre.subtract(e.position());
            double far = pull.length();
            if (far < 34 && far > 1) {
                Vec3 in = pull.normalize();
                e.push(in.x * 0.09 - in.z * 0.1, in.y * 0.07, in.z * 0.09 + in.x * 0.1);
                e.hurtMarked = true;
            }
            if (far < 8 && this.time % 20 == 0 && e instanceof LivingEntity living) {
                strike(level, living, (float) spec.damage() * 0.5F, 0.4, 0.1);
            }
        }
        // two arms of foam and light spiralling down the funnel
        for (int i = 0; i < 40; i++) {
            double r = 2 + i * 0.55, a = i * 0.32 - this.time * 0.3 + (i % 2) * Math.PI;
            level.sendParticles(i % 5 == 0 ? ParticleTypes.END_ROD : ParticleTypes.BUBBLE,
                    centre.x + Math.cos(a) * r, centre.y - 8 + r * 0.6, centre.z + Math.sin(a) * r, 2, 0.3, 0.3, 0.3, 0.01);
        }
    }

    /** Gather light at the jaws, then drag a beam of storm across the prey. */
    private void beam(ServerLevel level, LivingEntity prey) {
        Vec3 mouth = ahead(HEAD).add(0, 4, 0);
        if (this.time < 29) {
            if (this.time == 1) {
                this.playSound(SoundEvents.WARDEN_SONIC_CHARGE, 10.0F, 0.6F);
            }
            double r = 7.0 * (1 - this.time / 36.0);
            for (int i = 0; i < 24; i++) {
                Vec3 p = mouth.add(random.nextGaussian() * r * 0.4, random.nextGaussian() * r * 0.4, random.nextGaussian() * r * 0.4);
                level.sendParticles(ParticleTypes.ELECTRIC_SPARK, p.x, p.y, p.z, 1, 0, 0, 0, 0.01);
            }
            level.sendParticles(ParticleTypes.END_ROD, mouth.x, mouth.y, mouth.z, 2 + this.time / 4, 0.3, 0.3, 0.3, 0.02);
            return;
        }
        if (this.time > 59) {
            return;
        }
        if (this.time == 29) {
            this.playSound(SoundEvents.WARDEN_SONIC_BOOM, 14.0F, 0.6F);
        }
        Vec3 aim = prey.position().add(0, 1, 0).subtract(mouth).normalize();
        double swing = Math.sin((this.time - 29) / 20.0 * 2.4) * 0.3;
        Vec3 dir = new Vec3(aim.x * Math.cos(swing) - aim.z * Math.sin(swing), aim.y,
                aim.x * Math.sin(swing) + aim.z * Math.cos(swing)).normalize();
        java.util.Set<Integer> hit = new java.util.HashSet<>();
        for (double d = 1; d < 48; d += 1.0) {
            Vec3 p = mouth.add(dir.scale(d));
            level.sendParticles(ParticleTypes.END_ROD, p.x, p.y, p.z, 2, 0.25, 0.25, 0.25, 0.01);
            level.sendParticles(ParticleTypes.ELECTRIC_SPARK, p.x, p.y, p.z, 3, 0.7, 0.7, 0.7, 0.1);
            if (this.time % 6 == 0) {
                for (LivingEntity e : level.getEntitiesOfClass(LivingEntity.class,
                        new net.minecraft.world.phys.AABB(p, p).inflate(1.6), e -> e != this && fair(e))) {
                    if (hit.add(e.getId())) {
                        strike(level, e, (float) spec.damage() * 0.45F, 0.6, 0.2);
                    }
                }
            }
        }
    }

    @Override
    protected void clientTick() {
        double yaw = Math.toRadians(getYRot());
        Vec3 head = position().add(-Math.sin(yaw) * 2.0, 4.0, Math.cos(yaw) * 2.0);
        Vec3 last = this.trail.peekFirst();
        if (last == null || last.distanceToSqr(head) > 400) {
            this.trail.clear();
            for (int i = 0; i < 240; i++) {
                this.trail.addLast(head.add(Math.sin(yaw) * i * 0.6, 0, -Math.cos(yaw) * i * 0.6));
            }
        } else if (last.distanceToSqr(head) > 0.16) {
            this.trail.addFirst(head);
            while (this.trail.size() > 320) {
                this.trail.removeLast();
            }
        }
        // the swimming wave runs at its own speed for every move, without jumping when the move changes
        float wave = 26.0F, rate = 4.2F;
        switch (this.anim) {
            case "prowl" -> { wave = 22.0F; rate = 3.0F; }
            case "lunge" -> { wave = 30.0F; rate = 11.0F; }
            case "chomp" -> { wave = 20.0F; rate = 9.0F; }
            case "roar" -> { wave = 12.0F; rate = 4.0F; }
            case "beam" -> { wave = 14.0F; rate = 8.0F; }
            case "vortex" -> { wave = 10.0F; rate = 9.0F; }
            case "breach" -> { wave = 14.0F; rate = 7.0F; }
            case "sweep" -> { wave = 34.0F; rate = 10.0F; }
            default -> { }
        }
        this.swimPhaseOld = this.swimPhase;
        this.swimWaveOld = this.swimWave;
        this.swimPhase += rate / 20.0F;
        this.swimWave += (wave - this.swimWave) * 0.15F;

        // aura: motes of light and crackling sparks all along the body
        int i = 0, pick = this.random.nextInt(20);
        for (Vec3 p : this.trail) {
            if (i++ % 16 == pick % 16 && i < 200) {
                level().addParticle(this.random.nextBoolean() ? ParticleTypes.ELECTRIC_SPARK : dust(0x50FAEB, 2.0F),
                        p.x + random.nextGaussian() * 2, p.y + random.nextGaussian() * 2, p.z + random.nextGaussian() * 2, 0, 0.05, 0);
                if (isInWater()) {
                    level().addParticle(ParticleTypes.BUBBLE_COLUMN_UP, p.x + random.nextGaussian() * 2, p.y, p.z + random.nextGaussian() * 2, 0, 0.2, 0);
                }
            }
        }
    }

    private void smashBoats(ServerLevel level) {
        for (AbstractBoat boat : level.getEntitiesOfClass(AbstractBoat.class, this.getBoundingBox().inflate(HEAD + 4))) {
            if (near(boat, 8.0)) {
                level.sendParticles(ParticleTypes.EXPLOSION, boat.getX(), boat.getY() + 1, boat.getZ(), 6, 1.5, 0.5, 1.5, 0);
                this.playSound(SoundEvents.ZOMBIE_BREAK_WOODEN_DOOR, 4.0F, 0.6F);
                boat.ejectPassengers();
                boat.discard();
            }
        }
    }

    @Override
    protected void inLeap(ServerLevel level) {
        smashBoats(level);
        for (LivingEntity e : level.getEntitiesOfClass(LivingEntity.class, this.getBoundingBox().inflate(6),
                e -> e != this && e instanceof Player && fair(e))) {
            if (near(e, 10.0)) {
                strike(level, e, (float) spec.damage() * 1.5F, 1.4, 1.2);
            }
        }
    }

    private void devour(ServerLevel level, Entity meal) {
        level.sendParticles(ParticleTypes.DAMAGE_INDICATOR, meal.getX(), meal.getY() + 1, meal.getZ(), 30, 1, 1, 1, 0.3);
        level.sendParticles(ParticleTypes.SQUID_INK, meal.getX(), meal.getY() + 1, meal.getZ(), 60, 1.5, 1, 1.5, 0.05);
        this.playSound(SoundEvents.RAVAGER_ATTACK, 5.0F, 0.5F);
        this.playSound(SoundEvents.GENERIC_EAT.value(), 5.0F, 0.4F);
        meal.discard();
        this.heal(40.0F);
    }

    /** Darkness falls on everyone close by. */
    private void dread(ServerLevel level, int ticks) {
        for (Player p : level.players()) {
            if (fair(p) && p.distanceTo(this) < 70) {
                p.addEffect(new MobEffectInstance(MobEffects.DARKNESS, ticks, 0, false, false));
            }
        }
    }
}
