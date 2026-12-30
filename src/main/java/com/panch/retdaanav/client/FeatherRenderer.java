package com.panch.retdaanav.client;

import com.mojang.blaze3d.vertex.PoseStack;
import com.mojang.blaze3d.vertex.VertexConsumer;
import com.mojang.math.Axis;
import com.panch.retdaanav.Feather;
import com.panch.retdaanav.RetDaanavMod;
import net.minecraft.client.renderer.SubmitNodeCollector;
import net.minecraft.client.renderer.entity.EntityRenderer;
import net.minecraft.client.renderer.entity.EntityRendererProvider;
import net.minecraft.client.renderer.entity.state.EntityRenderState;
import net.minecraft.client.renderer.rendertype.RenderTypes;
import net.minecraft.client.renderer.state.CameraRenderState;
import net.minecraft.client.renderer.texture.OverlayTexture;
import net.minecraft.resources.Identifier;

/** Two crossed planes carrying a burning feather, always at full brightness. */
public class FeatherRenderer extends EntityRenderer<Feather, FeatherRenderer.State> {
    private static final Identifier TEXTURE =
            Identifier.fromNamespaceAndPath(RetDaanavMod.MODID, "textures/entity/ember_feather.png");

    public static class State extends EntityRenderState {
        float yaw, pitch;
        boolean great, stuck;
    }

    public FeatherRenderer(EntityRendererProvider.Context context) {
        super(context);
    }

    @Override
    public State createRenderState() {
        return new State();
    }

    @Override
    public void extractRenderState(Feather feather, State state, float partial) {
        super.extractRenderState(feather, state, partial);
        state.yaw = feather.getYRot();
        state.pitch = feather.getXRot();
        state.great = feather.great();
        state.stuck = feather.stuck();
    }

    @Override
    public void submit(State state, PoseStack poses, SubmitNodeCollector collector, CameraRenderState camera) {
        poses.pushPose();
        // local +z points along the flight
        poses.mulPose(Axis.YP.rotationDegrees(state.yaw));
        poses.mulPose(Axis.XP.rotationDegrees(-state.pitch));
        float size = state.great ? 2.8F : 1.0F;
        poses.scale(size, size, size);
        if (!state.stuck) {
            poses.mulPose(Axis.ZP.rotationDegrees(state.ageInTicks * (state.great ? 30.0F : 12.0F)));
        }
        collector.submitCustomGeometry(poses, RenderTypes.entityCutoutNoCull(TEXTURE), (matrix, out) -> {
            blade(matrix, out, 0.16F, 0);
            blade(matrix, out, 0, 0.16F);
        });
        poses.popPose();
        super.submit(state, poses, collector, camera);
    }

    private static void blade(PoseStack.Pose matrix, VertexConsumer out, float x, float y) {
        float[][] c = {{-x, -y, -0.55F, 0, 0}, {x, y, -0.55F, 0, 1}, {x, y, 0.45F, 1, 1}, {-x, -y, 0.45F, 1, 0}};
        for (float[] v : c) {
            out.addVertex(matrix, v[0], v[1], v[2]).setColor(-1).setUv(v[3], v[4]).setOverlay(OverlayTexture.NO_OVERLAY)
                    .setLight(0xF000F0).setNormal(matrix, 0, 1, 0);
        }
    }
}
