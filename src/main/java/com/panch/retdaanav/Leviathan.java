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
    private enum State { RULE, WARN, STALK, LUNGE, SWEEP, VORTEX, SOUND, FEAST }

    /** How far the jaws are in front of the body's centre. */
    private static final double HEAD = 9.0;
    private static final double TERRITORY = 90.0;

    private State state = State.RULE;
    private int time, hunger = 200, move;
    private Entity food;
    private boolean bit;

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
                turnTo(prey.position(), 3.0F);
                if (this.time == 16) {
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
                loopAnim("vortex");
                turnTo(prey.position(), 5.0F);
                whirl(level);
                if (this.time % 25 == 1) {
                    this.playSound(SoundEvents.BUBBLE_COLUMN_WHIRLPOOL_INSIDE, 8.0F, 0.5F);
                }
                if (this.time > 120) {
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
        this.move = (this.move + 1 + this.random.nextInt(2)) % 4;
        if (onTop && this.random.nextInt(2) == 0) {
            this.move = 3;
        }
        change(this.move == 0 ? State.LUNGE : this.move == 1 ? State.SWEEP : this.move == 2 ? State.VORTEX : State.SOUND);
    }

    private boolean near(Entity e, double range) {
        Vec3 jaws = ahead(HEAD);
        return Math.hypot(e.getX() - jaws.x, e.getZ() - jaws.z) < range && Math.abs(e.getY() - jaws.y) < range;
    }

    private void whirl(ServerLevel level) {
        Vec3 mouth = ahead(HEAD).add(0, 2, 0);
        for (Entity e : level.getEntities(this, this.getBoundingBox().inflate(32),
                e -> (e instanceof LivingEntity || e instanceof AbstractBoat) && fair(e) && e.isInWater())) {
            Vec3 pull = mouth.subtract(e.position());
            double far = pull.length();
            if (far < 36 && far > 1) {
                Vec3 in = pull.normalize();
                e.push(in.x * 0.11 - in.z * 0.07, in.y * 0.09, in.z * 0.11 + in.x * 0.07);
                e.hurtMarked = true;
            }
            if (far < 7 && this.time % 20 == 0 && e instanceof LivingEntity living) {
                strike(level, living, (float) spec.damage() * 0.5F, 0.4, 0.1);
            }
        }
        // a spiral of bubbles leading into the jaws
        for (int i = 0; i < 48; i++) {
            double r = 2 + i * 0.5, a = i * 0.55 - this.time * 0.35;
            level.sendParticles(i % 3 == 0 ? ParticleTypes.BUBBLE_COLUMN_UP : ParticleTypes.BUBBLE,
                    mouth.x + Math.cos(a) * r, mouth.y + Math.sin(a * 0.5) * 2, mouth.z + Math.sin(a) * r, 2, 0.2, 0.2, 0.2, 0.02);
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
