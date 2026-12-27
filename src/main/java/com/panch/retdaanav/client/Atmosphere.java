package com.panch.retdaanav.client;

import com.panch.retdaanav.BossHomes;
import com.panch.retdaanav.RetDaanavMod;
import net.fabricmc.fabric.api.client.event.lifecycle.v1.ClientTickEvents;
import net.minecraft.client.Minecraft;
import net.minecraft.client.multiplayer.ClientLevel;
import net.minecraft.core.BlockPos;
import net.minecraft.core.Holder;
import net.minecraft.core.particles.ColorParticleOption;
import net.minecraft.core.particles.DustParticleOptions;
import net.minecraft.core.particles.ParticleOptions;
import net.minecraft.core.particles.ParticleTypes;
import net.minecraft.resources.Identifier;
import net.minecraft.resources.ResourceKey;
import net.minecraft.sounds.SoundEvent;
import net.minecraft.sounds.SoundEvents;
import net.minecraft.sounds.SoundSource;
import net.minecraft.tags.FluidTags;
import net.minecraft.util.Mth;
import net.minecraft.util.RandomSource;
import net.minecraft.world.level.Level;
import net.minecraft.world.level.biome.Biome;
import net.minecraft.world.level.biome.Biomes;
import net.minecraft.world.level.levelgen.Heightmap;
import net.minecraft.world.phys.Vec3;

/** Particles, sounds and passing weather that give every region its own feel. Client side only. */
public final class Atmosphere {
    public enum Region { DESERT, SNOW, PLAINS, CHERRY, FOREST, SWAMP, WATER, OTHER }

    private static final SoundEvent WIND_SOFT = sound("wind_soft"), WIND_STORM = sound("wind_storm"),
            BIRD = sound("bird"), CRICKETS = sound("crickets"), WAVES = sound("waves");

    /** A storm comes every five minutes and lasts a minute. */
    private static final int STORM_PERIOD = 6000, STORM_LENGTH = 1200;

    /** How strongly the storm and the dawn mist thicken the fog right now, 0..1. */
    public static float storm, stormPrevious, mist, mistPrevious;
    public static Region region = Region.OTHER;
    /** Brightness of the water around the camera: 1 near the surface, less down in the open sea. */
    public static float depthLight = 1.0F;
    /** Lets the screenshot test call up a storm. */
    public static boolean forceStorm;

    private static SoundEvent sound(String name) {
        return SoundEvent.createVariableRangeEvent(
                Identifier.fromNamespaceAndPath(RetDaanavMod.MODID, "ambient." + name));
    }

    public static void register() {
        ClientTickEvents.END_CLIENT_TICK.register(Atmosphere::tick);
    }

    private static Region regionOf(Holder<Biome> biome) {
        if (is(biome, Biomes.DESERT, Biomes.BADLANDS)) return Region.DESERT;
        if (is(biome, Biomes.SNOWY_SLOPES, Biomes.JAGGED_PEAKS, Biomes.GROVE, Biomes.FROZEN_RIVER)) return Region.SNOW;
        if (is(biome, Biomes.PLAINS, Biomes.MEADOW, Biomes.SAVANNA, Biomes.FLOWER_FOREST)) return Region.PLAINS;
        if (is(biome, Biomes.CHERRY_GROVE)) return Region.CHERRY;
        if (is(biome, Biomes.FOREST, Biomes.DARK_FOREST, Biomes.BIRCH_FOREST, Biomes.OLD_GROWTH_SPRUCE_TAIGA,
                Biomes.OLD_GROWTH_PINE_TAIGA, Biomes.TAIGA)) return Region.FOREST;
        if (is(biome, Biomes.SWAMP)) return Region.SWAMP;
        if (is(biome, Biomes.OCEAN, Biomes.DEEP_OCEAN, Biomes.LUKEWARM_OCEAN, Biomes.WARM_OCEAN,
                Biomes.DEEP_COLD_OCEAN, Biomes.RIVER, Biomes.BEACH)) return Region.WATER;
        return Region.OTHER;
    }

    @SafeVarargs
    private static boolean is(Holder<Biome> biome, ResourceKey<Biome>... keys) {
        for (ResourceKey<Biome> key : keys) {
            if (biome.is(key)) return true;
        }
        return false;
    }

    private static void tick(Minecraft client) {
        ClientLevel level = client.level;
        if (level == null || client.player == null || level.dimension() != Level.OVERWORLD) {
            storm = stormPrevious = mist = mistPrevious = 0;
            region = Region.OTHER;
            return;
        }
        if (client.isPaused()) {
            return;
        }
        Vec3 eye = client.gameRenderer.getMainCamera().position();
        BlockPos at = BlockPos.containing(eye);
        region = regionOf(level.getBiome(at));
        long time = level.getGameTime();
        long day = level.getDayTime() % 24000L;
        boolean night = day > 13000 && day < 23000;
        boolean underwater = level.getFluidState(at).is(FluidTags.WATER);

        long into = (time + (region == Region.SNOW ? STORM_PERIOD / 2 : 0)) % STORM_PERIOD;
        boolean stormy = !underwater && (region == Region.DESERT || region == Region.SNOW)
                && (forceStorm || into > STORM_PERIOD - STORM_LENGTH);
        stormPrevious = storm;
        storm = Mth.approach(storm, stormy ? 1.0F : 0.0F, 1.0F / 100);
        boolean dawn = (day > 22500 || day < 1500)
                && (region == Region.FOREST || region == Region.SWAMP || region == Region.PLAINS);
        mistPrevious = mist;
        mist = Mth.approach(mist, dawn && !underwater ? 1.0F : 0.0F, 1.0F / 200);

        Holder<Biome> here = level.getBiome(at);
        boolean openSea = here.is(Biomes.DEEP_OCEAN) || here.is(Biomes.OCEAN) || here.is(Biomes.DEEP_COLD_OCEAN);
        float light = underwater && openSea ? Mth.clamp(1.0F - (float) (60.0 - eye.y) / 40.0F, 0.3F, 1.0F) : 1.0F;
        depthLight = Mth.approach(depthLight, light, 0.02F);

        RandomSource random = level.random;
        if (underwater) {
            underwater(level, eye, random);
            return;
        }
        particles(level, eye, random, night, time);
        sounds(level, at, eye, random, night, time);
        distantRoar(level, eye, random, time);
    }

    /** A random spot around the player that is out in the open, or null if it is under a roof. */
    private static Vec3 open(ClientLevel level, Vec3 eye, RandomSource random, double range, double low, double high) {
        double x = eye.x + (random.nextDouble() * 2 - 1) * range;
        double z = eye.z + (random.nextDouble() * 2 - 1) * range;
        double y = eye.y + low + random.nextDouble() * (high - low);
        int ground = level.getHeight(Heightmap.Types.MOTION_BLOCKING, Mth.floor(x), Mth.floor(z));
        return y >= ground ? new Vec3(x, y, z) : null;
    }

    private static void spray(ClientLevel level, Vec3 eye, RandomSource random, ParticleOptions particle, float amount,
                              double range, double low, double high, double vx, double vy, double vz) {
        int count = (int) amount + (random.nextFloat() < amount - (int) amount ? 1 : 0);
        for (int i = 0; i < count; i++) {
            Vec3 p = open(level, eye, random, range, low, high);
            if (p != null) {
                level.addParticle(particle, p.x, p.y, p.z, vx, vy, vz);
            }
        }
    }

    private static void particles(ClientLevel level, Vec3 eye, RandomSource random, boolean night, long time) {
        switch (region) {
            case DESERT -> {
                // dust particles keep only a tenth of the speed they are given
                spray(level, eye, random, new DustParticleOptions(0xD9B978, 0.8F), 3, 18, -3, 5, 2.5, 0.0, 0.8);
                if (storm > 0) {
                    spray(level, eye, random, new DustParticleOptions(0xC9A060, 1.3F), storm * 110, 20, -4, 9, 9.0, 0.0, 3.0);
                    spray(level, eye, random, new DustParticleOptions(0xE4C890, 0.7F), storm * 110, 12, -3, 6, 12.0, 0.2, 4.0);
                }
            }
            case SNOW -> {
                spray(level, eye, random, ParticleTypes.SNOWFLAKE, 3, 16, -2, 8, 0.02, -0.02, 0.01);
                if (storm > 0) {
                    spray(level, eye, random, ParticleTypes.SNOWFLAKE, storm * 150, 16, -3, 9, 0.55, -0.06, 0.2);
                }
            }
            case PLAINS -> {
                if (night) {
                    spray(level, eye, random, ParticleTypes.FIREFLY, 0.5F, 20, -2, 2, 0, 0, 0);
                } else {
                    spray(level, eye, random, ParticleTypes.WHITE_ASH, 3, 16, -1, 6, 0, 0, 0);
                }
            }
            case CHERRY -> spray(level, eye, random, ParticleTypes.CHERRY_LEAVES, 2.5F, 16, 1, 9, 0, 0, 0);
            case FOREST -> {
                spray(level, eye, random, ColorParticleOption.create(ParticleTypes.TINTED_LEAVES,
                        random.nextBoolean() ? 0xFF5E8C2A : 0xFFB08A2E), 0.8F, 14, 1, 10, 0, 0, 0);
                if (night) {
                    spray(level, eye, random, ParticleTypes.FIREFLY, 1.2F, 16, -2, 3, 0, 0, 0);
                } else {
                    spray(level, eye, random, ParticleTypes.PALE_OAK_LEAVES, 0.1F, 14, 2, 10, 0, 0, 0);
                }
            }
            case SWAMP -> {
                spray(level, eye, random, ParticleTypes.SPORE_BLOSSOM_AIR, 2, 14, -3, 3, 0, 0, 0);
                spray(level, eye, random, ParticleTypes.FIREFLY, night ? 1.5F : 0.15F, 16, -2, 2, 0, 0, 0);
            }
            default -> { }
        }
    }

    private static void underwater(ClientLevel level, Vec3 eye, RandomSource random) {
        boolean deep = level.getBiome(BlockPos.containing(eye)).is(Biomes.DEEP_OCEAN)
                || level.getBiome(BlockPos.containing(eye)).is(Biomes.DEEP_COLD_OCEAN);
        for (int i = 0; i < 6; i++) {
            Vec3 p = eye.add((random.nextDouble() - 0.5) * 20, (random.nextDouble() - 0.5) * 12,
                    (random.nextDouble() - 0.5) * 20);
            if (!level.getFluidState(BlockPos.containing(p)).is(FluidTags.WATER)) {
                continue;
            }
            if (i == 0 && random.nextInt(3) == 0) {
                level.addParticle(ParticleTypes.BUBBLE_COLUMN_UP, p.x, p.y, p.z, 0, 0.05, 0);
            } else if (deep && i == 1) {
                level.addParticle(ParticleTypes.GLOW, p.x, p.y, p.z, 0, 0, 0);
            } else if (i > 3) {
                level.addParticle(ParticleTypes.UNDERWATER, p.x, p.y, p.z, 0, 0, 0);
            }
        }
    }

    private static void play(ClientLevel level, Vec3 eye, SoundEvent sound, float volume, float pitch) {
        level.playLocalSound(eye.x, eye.y, eye.z, sound, SoundSource.AMBIENT, volume, pitch, false);
    }

    private static void sounds(ClientLevel level, BlockPos at, Vec3 eye, RandomSource random, boolean night, long time) {
        // under a roof the outdoor sounds are muffled
        boolean outdoors = at.getY() >= level.getHeight(Heightmap.Types.MOTION_BLOCKING, at.getX(), at.getZ()) - 1;
        float volume = outdoors ? 1.0F : 0.25F;
        if (storm > 0.3F && time % 130 == 0) {
            play(level, eye, WIND_STORM, storm * volume, 0.9F + random.nextFloat() * 0.2F);
        } else if ((region == Region.DESERT || region == Region.SNOW) && time % 150 == 0) {
            play(level, eye, WIND_SOFT, 0.45F * volume, 0.85F + random.nextFloat() * 0.3F);
        }
        boolean green = region == Region.PLAINS || region == Region.FOREST || region == Region.CHERRY;
        if (green && !night && random.nextInt(90) == 0) {
            Vec3 perch = eye.add((random.nextDouble() - 0.5) * 24, 4, (random.nextDouble() - 0.5) * 24);
            play(level, perch, BIRD, 0.8F * volume, 0.85F + random.nextFloat() * 0.35F);
        }
        if ((green || region == Region.SWAMP) && night && time % 80 == 0) {
            play(level, eye, CRICKETS, 0.3F * volume, 0.95F + random.nextFloat() * 0.1F);
        }
        if (region == Region.SWAMP && random.nextInt(120) == 0) {
            play(level, eye.add((random.nextDouble() - 0.5) * 16, -1, (random.nextDouble() - 0.5) * 16),
                    SoundEvents.FROG_AMBIENT, 0.6F, 0.9F);
        }
        if (region == Region.WATER && at.getY() < 80 && level.getBiome(at).is(Biomes.BEACH) && time % 130 == 0) {
            play(level, eye, WAVES, 0.7F * volume, 0.9F + random.nextFloat() * 0.2F);
        }
    }

    /** Far-off calls that warn that a great beast lives somewhere near. */
    private static void distantRoar(ClientLevel level, Vec3 eye, RandomSource random, long time) {
        if (time % 900 != 0) {
            return;
        }
        roarFrom(level, eye, BossHomes.DRAGON_NEST, SoundEvents.ENDER_DRAGON_GROWL, 0.6F);
        roarFrom(level, eye, BossHomes.LEVIATHAN_SEA, SoundEvents.WARDEN_ROAR, 0.4F);
    }

    private static void roarFrom(ClientLevel level, Vec3 eye, Vec3 home, SoundEvent sound, float pitch) {
        double away = Math.hypot(home.x - eye.x, home.z - eye.z);
        if (away > 90 && away < 400) {
            Vec3 towards = eye.add(home.subtract(eye).normalize().scale(12));
            play(level, towards, sound, 0.7F, pitch);
        }
    }
}
