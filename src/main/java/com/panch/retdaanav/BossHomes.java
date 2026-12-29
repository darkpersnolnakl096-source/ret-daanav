package com.panch.retdaanav;

import com.mojang.serialization.Codec;
import net.fabricmc.fabric.api.attachment.v1.AttachmentRegistry;
import net.fabricmc.fabric.api.attachment.v1.AttachmentType;
import net.fabricmc.fabric.api.entity.event.v1.ServerLivingEntityEvents;
import net.fabricmc.fabric.api.event.lifecycle.v1.ServerTickEvents;
import net.minecraft.core.BlockPos;
import net.minecraft.resources.Identifier;
import net.minecraft.server.level.ServerLevel;
import net.minecraft.server.level.ServerPlayer;
import net.minecraft.tags.FluidTags;
import net.minecraft.world.entity.EntitySpawnReason;
import net.minecraft.world.entity.EntityType;
import net.minecraft.world.entity.Mob;
import net.minecraft.world.entity.player.Player;
import net.minecraft.world.level.biome.Biomes;
import net.minecraft.world.level.block.Blocks;
import net.minecraft.world.phys.Vec3;

import java.util.List;
import java.util.function.Supplier;

/** The three great beasts of Panch Pradesh each live in one place and appear when a player comes near. */
public final class BossHomes {
    public static final Vec3 DRAGON_NEST = new Vec3(2900.5, 229.0, -2994.5);
    public static final Vec3 LEVIATHAN_SEA = new Vec3(-799.5, 25.0, 3900.5);
    public static final Vec3 WORM_SANDS = new Vec3(-2999.5, 79.0, -899.5);
    private static final double NEAR = 96.0;
    private static final long RESPAWN_TICKS = 72000; // three Minecraft days

    private static final class Boss {
        final Supplier<EntityType<? extends Mob>> type;
        final Vec3 home, offset;
        final AttachmentType<Long> deadUntil;
        int waited;

        Boss(String name, Supplier<EntityType<? extends Mob>> type, Vec3 home, Vec3 offset) {
            this.type = type;
            this.home = home;
            this.offset = offset;
            this.deadUntil = AttachmentRegistry.createPersistent(
                    Identifier.fromNamespaceAndPath(RetDaanavMod.MODID, name + "_dead_until"), Codec.LONG);
        }
    }

    private static List<Boss> bosses;

    public static void register() {
        bosses = List.of(
                new Boss("dragon", () -> RetDaanavMod.DRAGON, DRAGON_NEST, Vec3.ZERO),
                new Boss("leviathan", () -> RetDaanavMod.LEVIATHAN, LEVIATHAN_SEA, Vec3.ZERO),
                new Boss("worm", () -> RetDaanavMod.SAND_WORM, WORM_SANDS, Vec3.ZERO));
        ServerTickEvents.END_SERVER_TICK.register(server -> {
            if (server.getTickCount() % 40 == 0) {
                for (Boss boss : bosses) {
                    check(server.overworld(), boss);
                }
            }
        });
        ServerLivingEntityEvents.AFTER_DEATH.register((entity, source) -> {
            if (entity.level() instanceof ServerLevel level && source.getEntity() instanceof Player) {
                for (Boss boss : bosses) {
                    if (entity.getType() == boss.type.get()) {
                        level.setAttached(boss.deadUntil, level.getGameTime() + RESPAWN_TICKS);
                    }
                }
            }
        });
    }

    private static void check(ServerLevel level, Boss boss) {
        boolean near = false;
        for (ServerPlayer player : level.players()) {
            double dx = player.getX() - boss.home.x, dz = player.getZ() - boss.home.z;
            near |= dx * dx + dz * dz < NEAR * NEAR;
        }
        BlockPos pos = BlockPos.containing(boss.home);
        if (!near || !level.isPositionEntityTicking(pos)
                || !level.getEntities(boss.type.get(), mob -> mob.isAlive()).isEmpty()
                || level.getGameTime() < level.getAttachedOrElse(boss.deadUntil, 0L)) {
            boss.waited = 0;
            return;
        }
        // wait a few checks so that a saved one has time to load
        if (++boss.waited < 4 || !rightPlace(level, boss, pos)) {
            return;
        }
        boss.waited = 0;
        Mob mob = boss.type.get().create(level, EntitySpawnReason.EVENT);
        if (mob == null) {
            return;
        }
        Vec3 at = boss.home.add(boss.offset);
        if (mob instanceof Dragon) {
            at = new Vec3(at.x, level.getHeight(net.minecraft.world.level.levelgen.Heightmap.Types.MOTION_BLOCKING_NO_LEAVES,
                    pos.getX(), pos.getZ()), at.z);
        }
        mob.setPos(at.x, at.y, at.z);
        if (mob instanceof SandWorm) {
            at = new Vec3(at.x, level.getHeight(net.minecraft.world.level.levelgen.Heightmap.Types.MOTION_BLOCKING_NO_LEAVES,
                    pos.getX(), pos.getZ()), at.z);
        }
        if (mob instanceof Creature creature) {
            creature.setHome(boss.home);
        } else if (mob instanceof SandWorm worm) {
            worm.setHome(boss.home);
        }
        level.addFreshEntity(mob);
    }

    /** Only spawn where the terrain fits, so other worlds are left alone. */
    private static boolean rightPlace(ServerLevel level, Boss boss, BlockPos pos) {
        if (boss.home == WORM_SANDS) {
            return level.getBiome(pos).is(Biomes.DESERT);
        }
        if (boss.home == LEVIATHAN_SEA) {
            return level.getFluidState(pos).is(FluidTags.WATER)
                    && level.getFluidState(pos.below(10)).is(FluidTags.WATER)
                    && level.getFluidState(pos.above(10)).is(FluidTags.WATER);
        }
        // the floor of the great nest, part of the lair that is built into the world
        return level.getBlockState(new BlockPos(2900, 227, -3000)).is(Blocks.SOUL_SOIL);
    }
}
