package com.panch.retdaanav;

import net.fabricmc.api.ModInitializer;
import net.fabricmc.fabric.api.object.builder.v1.entity.FabricDefaultAttributeRegistry;
import net.minecraft.core.Registry;
import net.minecraft.core.registries.BuiltInRegistries;
import net.minecraft.core.registries.Registries;
import net.minecraft.resources.Identifier;
import net.minecraft.resources.ResourceKey;
import net.minecraft.world.entity.EntityType;
import net.minecraft.world.entity.MobCategory;

public class RetDaanavMod implements ModInitializer {
    public static final String MODID = "retdaanav";
    public static EntityType<SandWorm> SAND_WORM;

    @Override
    public void onInitialize() {
        ResourceKey<EntityType<?>> key = ResourceKey.create(Registries.ENTITY_TYPE,
                Identifier.fromNamespaceAndPath(MODID, "ret_daanav"));
        SAND_WORM = Registry.register(BuiltInRegistries.ENTITY_TYPE, key,
                EntityType.Builder.<SandWorm>of(SandWorm::new, MobCategory.MONSTER)
                        .sized(6.0F, 7.0F).clientTrackingRange(12).updateInterval(1).fireImmune().build(key));
        FabricDefaultAttributeRegistry.register(SAND_WORM, SandWorm.createAttributes());
    }
}
