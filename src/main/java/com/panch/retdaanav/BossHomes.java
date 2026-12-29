package com.panch.retdaanav;

import com.mojang.serialization.Codec;
import net.fabricmc.fabric.api.attachment.v1.AttachmentRegistry;
import net.fabricmc.fabric.api.attachment.v1.AttachmentType;
import net.fabricmc.fabric.api.entity.event.v1.ServerLivingEntityEvents;
import net.fabricmc.fabric.api.event.lifecycle.v1.ServerTickEvents;
import net.minecraft.core.BlockPos;
import net.minecraft.network.chat.Component;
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
import net.minecraft.world.level.levelgen.Heightmap;
import net.minecraft.world.phys.Vec3;

import java.util.List;
import java.util.Locale;
import java.util.function.Supplier;

/** The three great beasts of Panch Pradesh each live in one place and appear when a player comes near. */
public final class BossHomes {
    public static final Vec3 DRAGON_NEST = new Vec3(2900.5, 229.0, -2994.5);
    public static final Vec3 LEVIATHAN_SEA = new Vec3(-799.5, 25.0, 3900.5);
    public static final Vec3 WORM_SANDS = new Vec3(-2999.5, 79.0, -899.5);
    private static final double NEAR = 96.0;
    private static final long RESPAWN_TICKS = 72000; // three Minecraft days

    private static final class Boss {
        final String name;
        final Supplier<EntityType<? extends Mob>> type;
        final Vec3 home, offset;
        final AttachmentType<Long> deadUntil;
        int waited;

        Boss(String name, Supplier<EntityType<? extends Mob>> type, Vec3 home, Vec3 offset) {
            this.name = name;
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
        BlockPos pos = BlockPos.containing(boss.home);
        if (!playerNear(level, boss) || !level.isPositionEntityTicking(pos)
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
        spawn(level, boss);
        if (boss.home == DRAGON_NEST && !lairBuilt(level)) {
            for (ServerPlayer player : level.players()) {
                player.displayClientMessage(Component.literal(
                        "Is world me Dragon ka lair nahi hai (purana world). Naya world download karo."), false);
            }
        }
    }

    private static boolean playerNear(ServerLevel level, Boss boss) {
        for (ServerPlayer player : level.players()) {
            double dx = player.getX() - boss.home.x, dz = player.getZ() - boss.home.z;
            if (dx * dx + dz * dz < NEAR * NEAR) {
                return true;
            }
        }
        return false;
    }

    private static boolean spawn(ServerLevel level, Boss boss) {
        BlockPos pos = BlockPos.containing(boss.home);
        Mob mob = boss.type.get().create(level, EntitySpawnReason.EVENT);
        if (mob == null) {
            return false;
        }
        Vec3 at = boss.home.add(boss.offset);
        if (mob instanceof Dragon || mob instanceof SandWorm) {
            // loading the chunk first, or the height would read as the bottom of the world
            level.getChunk(pos.getX() >> 4, pos.getZ() >> 4);
            at = new Vec3(at.x, level.getHeight(Heightmap.Types.MOTION_BLOCKING_NO_LEAVES, pos.getX(), pos.getZ()), at.z);
        }
        mob.setPos(at.x, at.y, at.z);
        if (mob instanceof Creature creature) {
            creature.setHome(boss.home);
        } else if (mob instanceof SandWorm worm) {
            worm.setHome(boss.home);
        }
        return level.addFreshEntity(mob);
    }

    /** For /panch check: what is stopping this beast from being at home. */
    public static String status(ServerLevel level, String name) {
        Boss boss = byName(name);
        var alive = level.getEntities(boss.type.get(), mob -> mob.isAlive());
        if (!alive.isEmpty()) {
            BlockPos at = alive.get(0).blockPosition();
            return name + " zinda hai: " + at.getX() + " " + at.getY() + " " + at.getZ();
        }
        long left = level.getAttachedOrElse(boss.deadUntil, 0L) - level.getGameTime();
        if (left > 0) {
            return name + " maara gaya tha, " + (left / 1200 + 1) + " minute me wapas aayega";
        }
        if (!playerNear(level, boss)) {
            return name + " ke ghar ke paas jao: /panch locate " + name;
        }
        if (!level.isPositionEntityTicking(BlockPos.containing(boss.home))) {
            return "Ghar thoda door hai, aur paas jao (ya simulation distance badhao)";
        }
        if (!rightPlace(level, boss, BlockPos.containing(boss.home))) {
            return "Is world me " + name + " ka ghar nahi mila. Naya world lagao, ya /panch bulao " + name;
        }
        return name + " kuch second me aa jayega";
    }

    /** For /panch bulao: bring the beast home now, whatever the world looks like. */
    public static String summon(ServerLevel level, String name) {
        Boss boss = byName(name);
        if (!level.getEntities(boss.type.get(), mob -> mob.isAlive()).isEmpty()) {
            return status(level, name);
        }
        level.setAttached(boss.deadUntil, 0L);
        return spawn(level, boss) ? name + " ko uske ghar bula liya" : name + " nahi aa paya";
    }

    private static Boss byName(String name) {
        return bosses.stream().filter(boss -> boss.name.equals(name)).findFirst().orElseThrow();
    }

    /** The floor of the great nest, part of the lair that is built into the world. */
    private static boolean lairBuilt(ServerLevel level) {
        return level.getBlockState(new BlockPos(2900, 227, -3000)).is(Blocks.SOUL_SOIL);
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
        // an older copy of our own world has no lair yet, but the dragon should still be there
        String world = level.getServer().getWorldData().getLevelName().toLowerCase(Locale.ROOT);
        return lairBuilt(level) || world.contains("panch") || world.contains("dragonreach");
    }
}
