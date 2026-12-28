package com.panch.retdaanav;

import net.minecraft.server.level.ServerLevel;
import net.minecraft.world.entity.EntityType;
import net.minecraft.world.entity.LivingEntity;
import net.minecraft.world.entity.player.Player;
import net.minecraft.world.level.Level;
import net.minecraft.world.phys.Vec3;

import java.util.Comparator;

/** Small fish swim in shoals and scatter from danger. The balloon fish puffs itself up instead. */
public class Fish extends Swimmer {
    private Fish leader;
    private Vec3 threat;

    public Fish(EntityType<? extends Swimmer> type, Level level, Spec spec) {
        super(type, level, spec);
    }

    @Override
    protected void clientTick() {
        if (this.tickCount % 4 == 0) {
            int kind = Math.max(0, RetDaanavMod.FISH.indexOf(this.getType()));
            int[] glow = {0xFFBE3C, 0x5ADCFA, 0xF064C8, 0xFFBE3C, 0xD7FF78};
            mote(dust(glow[kind], 0.5F), 0.6, 0.6, 0.0);
        }
    }

    private boolean puffs() {
        return this.getType() == RetDaanavMod.FISH.get(3);
    }

    @Override
    protected void behave(ServerLevel level, LivingEntity prey) {
        if (this.tickCount % 5 == 0) {
            this.threat = null;
            Player player = level.getNearestPlayer(this, 5.0);
            if (player != null && !player.isSpectator()) {
                this.threat = player.position();
            }
            level.getEntitiesOfClass(Swimmer.class, this.getBoundingBox().inflate(14),
                    e -> e instanceof Shark || e instanceof Leviathan).stream().findFirst()
                    .ifPresent(e -> this.threat = e.position());
        }
        if (this.tickCount % 40 == 1) {
            // follow the oldest fish of the same kind nearby
            this.leader = level.getEntitiesOfClass(Fish.class, this.getBoundingBox().inflate(10),
                            e -> e != this && e.getType() == this.getType() && e.getId() < this.getId()).stream()
                    .min(Comparator.comparingInt(Fish::getId)).orElse(null);
        }
        if (this.threat != null && puffs()) {
            if (this.busy <= 0) {
                playAnim("puff", 80);
            }
            return; // stays put, spines out
        }
        if (this.threat != null) {
            loopAnim("dart");
            Vec3 away = this.position().subtract(this.threat).multiply(1, 0.4, 1).normalize();
            chase(level, this.position().add(away.scale(8)), spec.speed() * 2.6);
            return;
        }
        if (this.leader != null && this.leader.isAlive() && this.distanceTo(this.leader) > 2.0) {
            // each keeps its own place in the shoal
            Vec3 place = this.leader.position().add(Math.sin(this.getId()) * 2, Math.sin(this.getId() * 1.7), Math.cos(this.getId()) * 2);
            loopAnim("swim");
            chase(level, place, spec.speed() * (this.distanceTo(this.leader) > 5 ? 1.6 : 1.0));
        } else if ((this.tickCount + this.getId() * 37) % 200 < 50) {
            loopAnim("idle");
            wander(level, spec.speed() * 0.2);
        } else {
            loopAnim("swim");
            wander(level, spec.speed());
        }
    }
}
