package com.panch.retdaanav.client;

import com.panch.retdaanav.RetDaanavMod;
import net.neoforged.api.distmarker.Dist;
import net.neoforged.bus.api.IEventBus;
import net.neoforged.fml.common.Mod;
import net.neoforged.neoforge.client.event.EntityRenderersEvent;

@Mod(value = RetDaanavMod.MODID, dist = Dist.CLIENT)
public class RetDaanavClient {
    public RetDaanavClient(IEventBus bus) {
        bus.addListener(EntityRenderersEvent.RegisterLayerDefinitions.class,
                e -> e.registerLayerDefinition(SandWormModel.LAYER, SandWormModel::createBodyLayer));
        bus.addListener(EntityRenderersEvent.RegisterRenderers.class,
                e -> e.registerEntityRenderer(RetDaanavMod.SAND_WORM.get(), SandWormRenderer::new));
    }
}
