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
    public static EntityType<Dragon> DRAGON;
    public static EntityType<Vulture> GIDDH;
    public static EntityType<HollowKing> HOLLOW_KING;
    public static EntityType<Leviathan> LEVIATHAN;
    public static EntityType<Shark> SHARK;
    public static EntityType<Whale> WHALE;
    public static EntityType<Octopus> OCTOPUS;
    public static EntityType<Feather> FEATHER;
    public static final List<EntityType<Fish>> FISH = new ArrayList<>();
    public static final String[] FISH_NAMES = {"narangi_machhli", "neeli_machhli", "pari_machhli", "gubbara_machhli", "lalten_machhli"};

    private static <T extends net.minecraft.world.entity.Entity> EntityType<T> register(
            String name, EntityType.Builder<T> builder) {
        ResourceKey<EntityType<?>> key = ResourceKey.create(Registries.ENTITY_TYPE,
                Identifier.fromNamespaceAndPath(MODID, name));
        return Registry.register(BuiltInRegistries.ENTITY_TYPE, key, builder.build(key));
    }

    private static <T extends Swimmer> EntityType<T> swimmer(String name, float w, float h, MobCategory category,
                                                            Spec spec, SwimmerFactory<T> factory) {
        EntityType<T> type = register(name, EntityType.Builder
                .<T>of((t, level) -> factory.create(t, level, spec), category)
                .sized(w, h).clientTrackingRange(spec.boss() ? 16 : 10).updateInterval(1));
        FabricDefaultAttributeRegistry.register(type, Creature.attributes(spec));
        return type;
    }

    private interface SwimmerFactory<T extends Swimmer> {
        T create(EntityType<T> type, net.minecraft.world.level.Level level, Spec spec);
    }

    @Override
    public void onInitialize() {
        SAND_WORM = register("ret_daanav", EntityType.Builder.<SandWorm>of(SandWorm::new, MobCategory.MONSTER)
                .sized(7.0F, 9.0F).clientTrackingRange(12).updateInterval(1).fireImmune());
        FabricDefaultAttributeRegistry.register(SAND_WORM, SandWorm.createAttributes());

        Spec dragon = new Spec(500, 18, 0.6, Spec.Temper.HUNTS, 80, 10, true);
        DRAGON = register("ajgar_dragon", EntityType.Builder
                .<Dragon>of((type, level) -> new Dragon(type, level, dragon), MobCategory.MONSTER)
                .sized(8.0F, 6.0F).clientTrackingRange(16).updateInterval(1).fireImmune());
        FabricDefaultAttributeRegistry.register(DRAGON, Creature.attributes(dragon));
        Spec vulture = new Spec(14, 3, 0.3, Spec.Temper.RETALIATES, 32, 3, false);
        GIDDH = register("giddh", EntityType.Builder
                .<Vulture>of((type, level) -> new Vulture(type, level, vulture), MobCategory.AMBIENT)
                .sized(1.6F, 1.6F).clientTrackingRange(12).updateInterval(1));
        FabricDefaultAttributeRegistry.register(GIDDH, Creature.attributes(vulture));

        Spec king = new Spec(1000, 24, 0.5, Spec.Temper.HUNTS, 64, 10, true);
        HOLLOW_KING = register("hollow_king", EntityType.Builder
                .<HollowKing>of((type, level) -> new HollowKing(type, level, king), MobCategory.MONSTER)
                .sized(4.5F, 10.0F).clientTrackingRange(16).updateInterval(1).fireImmune());
        FabricDefaultAttributeRegistry.register(HOLLOW_KING, Creature.attributes(king));

        LEVIATHAN = swimmer("leviathan", 10.0F, 8.0F, MobCategory.MONSTER,
                new Spec(900, 22, 0.3, Spec.Temper.HUNTS, 70, 16, true), Leviathan::new);
        SHARK = swimmer("shark", 2.6F, 1.8F, MobCategory.WATER_CREATURE,
                new Spec(60, 9, 0.28, Spec.Temper.HUNTS, 28, 3.5, false), Shark::new);
        WHALE = swimmer("whale", 7.0F, 5.0F, MobCategory.WATER_CREATURE,
                new Spec(300, 0, 0.2, Spec.Temper.PEACEFUL, 16, 0, false), Whale::new);
        OCTOPUS = swimmer("octopus", 3.5F, 3.0F, MobCategory.WATER_CREATURE,
                new Spec(50, 7, 0.12, Spec.Temper.RETALIATES, 20, 4.5, false), Octopus::new);
        for (String name : FISH_NAMES) {
            FISH.add(swimmer(name, 0.9F, 0.7F, MobCategory.WATER_AMBIENT,
                    new Spec(4, 0, 0.18, Spec.Temper.PEACEFUL, 16, 0, false), Fish::new));
        }
        FEATHER = register("ember_feather", EntityType.Builder.<Feather>of(Feather::new, MobCategory.MISC)
                .sized(0.3F, 0.3F).noSave().clientTrackingRange(6).updateInterval(1));
        Powers.register();
        Hero.register();
        spawns();
        BossHomes.register();
        PanchCommand.register();
    }

    private static void spawns() {
        List<EntityType<? extends Swimmer>> swimmers = new ArrayList<>(FISH);
        swimmers.add(SHARK);
        swimmers.add(WHALE);
        swimmers.add(OCTOPUS);
        for (EntityType<? extends Swimmer> type : swimmers) {
            // fish live in any water; the bigger ones need it deep
            int need = (Object) type == SHARK ? 6
                    : (Object) type == WHALE || (Object) type == OCTOPUS || (Object) type == FISH.get(4) ? 15 : 2;
            water(type, need);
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

    private static <T extends Swimmer> void water(EntityType<T> type, int need) {
        SpawnPlacements.register(type, SpawnPlacementTypes.IN_WATER, Heightmap.Types.OCEAN_FLOOR,
                (t, level, reason, pos, random) -> depth(level, pos, need) >= need);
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
