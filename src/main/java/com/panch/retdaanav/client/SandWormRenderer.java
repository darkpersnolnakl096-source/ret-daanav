package com.panch.retdaanav.client;

import com.mojang.blaze3d.vertex.PoseStack;
import com.panch.retdaanav.RetDaanavMod;
import com.panch.retdaanav.SandWorm;
import net.minecraft.client.renderer.entity.EntityRendererProvider;
import net.minecraft.client.renderer.entity.MobRenderer;
import net.minecraft.resources.Identifier;
import net.minecraft.world.phys.AABB;

public class SandWormRenderer extends MobRenderer<SandWorm, SandWormState, SandWormModel> {
    private static final Identifier TEXTURE =
            Identifier.fromNamespaceAndPath(RetDaanavMod.MODID, "textures/entity/ret_daanav.png");
    private static final float SIZE = 2.0F;

    public SandWormRenderer(EntityRendererProvider.Context context) {
        super(context, new SandWormModel(context.bakeLayer(SandWormModel.LAYER)), 4.0F);
    }

    @Override
    public SandWormState createRenderState() {
        return new SandWormState();
    }

    @Override
    public void extractRenderState(SandWorm worm, SandWormState state, float partialTick) {
        super.extractRenderState(worm, state, partialTick);
        state.phase = worm.phase();
        state.phaseTime = worm.phaseTicks + partialTick;
    }

    @Override
    public Identifier getTextureLocation(SandWormState state) {
        return TEXTURE;
    }

    @Override
    protected void scale(SandWormState state, PoseStack pose) {
        pose.scale(SIZE, SIZE, SIZE);
        // model space points down: a positive offset sinks the worm into the sand
        float sink = 0.0F;
        if (state.phase == SandWorm.DIVE) {
            float t = Math.min(1.0F, state.phaseTime / SandWorm.DIVE_TICKS);
            sink = t * t * 11.0F;
        } else if (state.phase == SandWorm.UNDER) {
            sink = 40.0F;
        } else if (state.phase == SandWorm.ERUPT) {
            float t = Math.min(1.0F, state.phaseTime / SandWorm.ERUPT_TICKS);
            sink = (1.0F - t) * (1.0F - t) * 11.0F - (float) Math.sin(t * Math.PI) * 1.5F;
        }
        pose.translate(0.0F, sink, 0.0F);
    }

    @Override
    protected AABB getBoundingBoxForCulling(SandWorm worm) {
        return worm.visualBox();
    }
}
