package com.panch.retdaanav.client;

import com.panch.retdaanav.RetDaanavMod;
import net.fabricmc.api.ClientModInitializer;
import net.fabricmc.fabric.api.client.rendering.v1.EntityModelLayerRegistry;
import net.fabricmc.fabric.api.client.rendering.v1.EntityRendererRegistry;

public class RetDaanavClient implements ClientModInitializer {
    @Override
    public void onInitializeClient() {
        EntityModelLayerRegistry.registerModelLayer(SandWormModel.LAYER, SandWormModel::createBodyLayer);
        EntityRendererRegistry.register(RetDaanavMod.SAND_WORM, SandWormRenderer::new);
    }
}
