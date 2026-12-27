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
import net.minecraft.world.level.block.entity.RandomizableContainerBlockEntity;
import net.minecraft.world.level.block.state.BlockState;
import net.minecraft.world.level.storage.loot.BuiltInLootTables;
import net.minecraft.world.phys.Vec3;

import java.util.List;
import java.util.function.Supplier;

/** The three great beasts of Panch Pradesh each live in one place and appear when a player comes near. */
public final class BossHomes {
    public static final Vec3 DRAGON_NEST = new Vec3(2845.5, 227.0, -3212.5);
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
        nestBuilt = AttachmentRegistry.createPersistent(
                Identifier.fromNamespaceAndPath(RetDaanavMod.MODID, "nest_built"), Codec.BOOL);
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
            buildNest(level, pos);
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
        return level.getBiome(pos).is(Biomes.STONY_PEAKS);
    }

    private static AttachmentType<Boolean> nestBuilt;

    /** A flat ledge with a ring of old timber and bone, laid the first time the dragon appears. */
    private static void buildNest(ServerLevel level, BlockPos pos) {
        if (level.getAttachedOrElse(nestBuilt, false)) {
            return;
        }
        level.setAttached(nestBuilt, true);
        int y = level.getHeight(net.minecraft.world.level.levelgen.Heightmap.Types.MOTION_BLOCKING_NO_LEAVES,
                pos.getX(), pos.getZ());
        for (int dx = -13; dx <= 13; dx++) {
            for (int dz = -13; dz <= 13; dz++) {
                double r = Math.hypot(dx, dz);
                if (r > 13) {
                    continue;
                }
                BlockPos at = new BlockPos(pos.getX() + dx, y, pos.getZ() + dz);
                for (int up = 0; up < 14; up++) {
                    level.setBlock(at.above(up), Blocks.AIR.defaultBlockState(), 2);
                }
                for (int down = 1; down <= 8 && (down == 1 || level.getBlockState(at.below(down)).isAir()); down++) {
                    level.setBlock(at.below(down), Blocks.BLACKSTONE.defaultBlockState(), 2);
                }
                int noise = Math.floorMod(dx * 31 + dz * 17 + dx * dz, 11);
                if (r > 9) {
                    BlockState twig = noise < 2 ? Blocks.BONE_BLOCK.defaultBlockState()
                            : noise < 7 ? Blocks.STRIPPED_DARK_OAK_WOOD.defaultBlockState()
                            : Blocks.STRIPPED_SPRUCE_WOOD.defaultBlockState();
                    level.setBlock(at, twig, 2);
                    if (r > 10 && r < 12 && noise % 3 == 0) {
                        level.setBlock(at.above(), twig, 2);
                    }
                } else if (noise == 0) {
                    level.setBlock(at.below(), Blocks.MAGMA_BLOCK.defaultBlockState(), 2);
                }
            }
        }
        BlockPos centre = new BlockPos(pos.getX(), y, pos.getZ());
        level.setBlock(centre.offset(-8, 0, 3), Blocks.DRAGON_EGG.defaultBlockState(), 2);
        level.setBlock(centre.offset(8, 0, -2), Blocks.SKELETON_SKULL.defaultBlockState(), 2);
        level.setBlock(centre.offset(2, 0, 8), Blocks.SKELETON_SKULL.defaultBlockState(), 2);
        BlockPos hoard = centre.offset(-3, 0, -8);
        level.setBlock(hoard, Blocks.CHEST.defaultBlockState(), 2);
        if (level.getBlockEntity(hoard) instanceof RandomizableContainerBlockEntity chest) {
            chest.setLootTable(BuiltInLootTables.END_CITY_TREASURE);
        }
        level.setBlock(hoard.east(), Blocks.GOLD_BLOCK.defaultBlockState(), 2);
        level.setBlock(hoard.west(), Blocks.RAW_GOLD_BLOCK.defaultBlockState(), 2);
    }
}
