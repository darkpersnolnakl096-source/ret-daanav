package com.panch.retdaanav.client;

import com.panch.retdaanav.RetDaanavMod;
import net.fabricmc.api.ClientModInitializer;
import net.fabricmc.fabric.api.client.rendering.v1.EntityModelLayerRegistry;
import net.fabricmc.fabric.api.client.rendering.v1.EntityRendererRegistry;
import net.minecraft.client.model.geom.ModelLayerLocation;
import net.minecraft.client.model.geom.ModelPart;
import net.minecraft.resources.Identifier;
import net.minecraft.world.entity.EntityType;
import net.minecraft.world.entity.Mob;

import java.util.function.BiFunction;

public class RetDaanavClient implements ClientModInitializer {
    private static <T extends Mob> void add(EntityType<T> type, String name, float size, float shadow,
                                            BiFunction<ModelPart, Geo, CreatureModel> model) {
        Geo geo = Geo.load(name);
        ModelLayerLocation layer = new ModelLayerLocation(
                Identifier.fromNamespaceAndPath(RetDaanavMod.MODID, name), "main");
        EntityModelLayerRegistry.registerModelLayer(layer, geo::layer);
        EntityRendererRegistry.register(type, context -> new CreatureRenderer<T>(context, name,
                model.apply(context.bakeLayer(layer), geo), size, shadow));
    }

    @Override
    public void onInitializeClient() {
        Atmosphere.register();
        WorldMap.register();
        PowersClient.register();
        HeroClient.register();
        add(RetDaanavMod.SAND_WORM, "ret_daanav", 2.1F, 5.0F, WormModel::new);
        add(RetDaanavMod.DRAGON, "ajgar_dragon", 3.0F, 6.0F, (root, geo) -> new CreatureModel(root, geo, 38.0F));
        add(RetDaanavMod.GIDDH, "giddh", 1.4F, 0.6F, (root, geo) -> new CreatureModel(root, geo, 12.0F));
        add(RetDaanavMod.HOLLOW_KING, "hollow_king", 1.0F, 4.0F, KingModel::new);
        add(RetDaanavMod.LEVIATHAN, "leviathan", 3.5F, 7.0F, LeviathanModel::new);
        add(RetDaanavMod.SHARK, "shark", 1.6F, 1.5F, CreatureModel::new);
        add(RetDaanavMod.WHALE, "whale", 3.0F, 5.0F, CreatureModel::new);
        add(RetDaanavMod.OCTOPUS, "octopus", 2.0F, 2.0F, CreatureModel::new);
        for (int i = 0; i < RetDaanavMod.FISH.size(); i++) {
            add(RetDaanavMod.FISH.get(i), RetDaanavMod.FISH_NAMES[i], 0.7F, 0.3F, CreatureModel::new);
        }
    }
}
