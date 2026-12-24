package com.panch.retdaanav;

import net.fabricmc.api.ModInitializer;
import net.fabricmc.fabric.api.biome.v1.BiomeModifications;
import net.fabricmc.fabric.api.biome.v1.BiomeSelectors;
import net.fabricmc.fabric.api.object.builder.v1.entity.FabricDefaultAttributeRegistry;
import net.minecraft.core.BlockPos;
import net.minecraft.core.Registry;
import net.minecraft.core.registries.BuiltInRegistries;
import net.minecraft.core.registries.Registries;
import net.minecraft.resources.Identifier;
import net.minecraft.resources.ResourceKey;
import net.minecraft.tags.BiomeTags;
import net.minecraft.tags.FluidTags;
import net.minecraft.world.entity.EntityType;
import net.minecraft.world.entity.MobCategory;
import net.minecraft.world.entity.SpawnPlacementTypes;
import net.minecraft.world.entity.SpawnPlacements;
import net.minecraft.world.level.LevelAccessor;
import net.minecraft.world.level.biome.Biomes;
import net.minecraft.world.level.levelgen.Heightmap;

import java.util.ArrayList;
import java.util.List;

public class RetDaanavMod implements ModInitializer {
    public static final String MODID = "retdaanav";
    public static EntityType<SandWorm> SAND_WORM;
    public static EntityType<Flyer> DRAGON, GIDDH;
    public static EntityType<Swimmer> LEVIATHAN, SHARK, WHALE, OCTOPUS;
    public static final List<EntityType<Swimmer>> FISH = new ArrayList<>();
    public static final String[] FISH_NAMES = {"narangi_machhli", "neeli_machhli", "pari_machhli", "gubbara_machhli", "lalten_machhli"};

    private static <T extends net.minecraft.world.entity.Entity> EntityType<T> register(
            String name, EntityType.Builder<T> builder) {
        ResourceKey<EntityType<?>> key = ResourceKey.create(Registries.ENTITY_TYPE,
                Identifier.fromNamespaceAndPath(MODID, name));
        return Registry.register(BuiltInRegistries.ENTITY_TYPE, key, builder.build(key));
    }

    private static EntityType<Swimmer> swimmer(String name, float w, float h, MobCategory category, Spec spec) {
        EntityType<Swimmer> type = register(name, EntityType.Builder
                .<Swimmer>of((t, level) -> new Swimmer(t, level, spec), category)
                .sized(w, h).clientTrackingRange(10).updateInterval(1));
        FabricDefaultAttributeRegistry.register(type, Creature.attributes(spec));
        return type;
    }

    private static EntityType<Flyer> flyer(String name, float w, float h, MobCategory category, Spec spec,
                                           double radius, double height, boolean fire) {
        EntityType.Builder<Flyer> b = EntityType.Builder
                .<Flyer>of((t, level) -> new Flyer(t, level, spec, radius, height, fire), category)
                .sized(w, h).clientTrackingRange(12).updateInterval(1);
        EntityType<Flyer> type = register(name, fire ? b.fireImmune() : b);
        FabricDefaultAttributeRegistry.register(type, Creature.attributes(spec));
        return type;
    }

    @Override
    public void onInitialize() {
        SAND_WORM = register("ret_daanav", EntityType.Builder.<SandWorm>of(SandWorm::new, MobCategory.MONSTER)
                .sized(7.0F, 9.0F).clientTrackingRange(12).updateInterval(1).fireImmune());
        FabricDefaultAttributeRegistry.register(SAND_WORM, SandWorm.createAttributes());

        DRAGON = flyer("ajgar_dragon", 8.0F, 6.0F, MobCategory.MONSTER,
                new Spec(500, 18, 0.6, Spec.Temper.HUNTS, 80, 10, true), 45, 30, true);
        GIDDH = flyer("giddh", 1.6F, 1.2F, MobCategory.AMBIENT,
                new Spec(14, 3, 0.3, Spec.Temper.RETALIATES, 32, 3, false), 14, 16, false);

        LEVIATHAN = swimmer("leviathan", 7.0F, 6.0F, MobCategory.MONSTER,
                new Spec(700, 20, 0.28, Spec.Temper.HUNTS, 64, 14, true));
        SHARK = swimmer("shark", 2.6F, 1.8F, MobCategory.WATER_CREATURE,
                new Spec(60, 9, 0.28, Spec.Temper.HUNTS, 28, 3.5, false));
        WHALE = swimmer("whale", 7.0F, 5.0F, MobCategory.WATER_CREATURE,
                new Spec(300, 0, 0.2, Spec.Temper.PEACEFUL, 16, 0, false));
        OCTOPUS = swimmer("octopus", 3.5F, 3.0F, MobCategory.WATER_CREATURE,
                new Spec(50, 7, 0.12, Spec.Temper.RETALIATES, 20, 4.5, false));
        for (String name : FISH_NAMES) {
            FISH.add(swimmer(name, 0.9F, 0.7F, MobCategory.WATER_AMBIENT,
                    new Spec(4, 0, 0.18, Spec.Temper.PEACEFUL, 16, 0, false)));
        }
        spawns();
        BossHomes.register();
        PanchCommand.register();
    }

    private static void spawns() {
        List<EntityType<Swimmer>> swimmers = new ArrayList<>(FISH);
        swimmers.add(SHARK);
        swimmers.add(WHALE);
        swimmers.add(OCTOPUS);
        for (EntityType<Swimmer> type : swimmers) {
            // fish live in any water; the bigger ones need it deep
            int need = type == SHARK ? 6 : type == WHALE || type == OCTOPUS || type == FISH.get(4) ? 15 : 2;
            SpawnPlacements.register(type, SpawnPlacementTypes.IN_WATER, Heightmap.Types.OCEAN_FLOOR,
                    (t, level, reason, pos, random) -> depth(level, pos, need) >= need);
        }
        for (int i = 0; i < 4; i++) {
            BiomeModifications.addSpawn(BiomeSelectors.foundInOverworld(), MobCategory.WATER_AMBIENT, FISH.get(i), 14, 2, 5);
        }
        BiomeModifications.addSpawn(BiomeSelectors.tag(BiomeTags.IS_OCEAN), MobCategory.WATER_AMBIENT, FISH.get(4), 12, 1, 3);
        BiomeModifications.addSpawn(BiomeSelectors.tag(BiomeTags.IS_OCEAN), MobCategory.WATER_CREATURE, SHARK, 4, 1, 1);
        BiomeModifications.addSpawn(BiomeSelectors.tag(BiomeTags.IS_OCEAN), MobCategory.WATER_CREATURE, OCTOPUS, 4, 1, 1);
        BiomeModifications.addSpawn(BiomeSelectors.tag(BiomeTags.IS_OCEAN), MobCategory.WATER_CREATURE, WHALE, 2, 1, 1);

        SpawnPlacements.register(GIDDH, SpawnPlacementTypes.ON_GROUND, Heightmap.Types.MOTION_BLOCKING_NO_LEAVES,
                (t, level, reason, pos, random) -> level.canSeeSky(pos) && random.nextInt(8) == 0);
        BiomeModifications.addSpawn(BiomeSelectors.includeByKey(Biomes.DESERT, Biomes.BADLANDS),
                MobCategory.AMBIENT, GIDDH, 4, 2, 3);
    }

    /** Height of the water column through pos, counted up to {@code need}. */
    private static int depth(LevelAccessor level, BlockPos pos, int need) {
        if (!level.getFluidState(pos).is(FluidTags.WATER)) {
            return 0;
        }
        int depth = 1;
        for (int y = 1; depth < need && level.getFluidState(pos.above(y)).is(FluidTags.WATER); y++) {
            depth++;
        }
        for (int y = 1; depth < need && level.getFluidState(pos.below(y)).is(FluidTags.WATER); y++) {
            depth++;
        }
        return depth;
    }
}
