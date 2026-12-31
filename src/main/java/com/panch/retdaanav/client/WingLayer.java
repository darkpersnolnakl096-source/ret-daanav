package com.panch.retdaanav.client;

import com.mojang.blaze3d.vertex.PoseStack;
import com.panch.retdaanav.RetDaanavMod;
import net.minecraft.client.model.player.PlayerModel;
import net.minecraft.client.renderer.SubmitNodeCollector;
import net.minecraft.client.renderer.entity.RenderLayerParent;
import net.minecraft.client.renderer.entity.layers.RenderLayer;
import net.minecraft.client.renderer.entity.state.AvatarRenderState;
import net.minecraft.client.renderer.rendertype.RenderTypes;
import net.minecraft.resources.Identifier;

public class WingLayer extends RenderLayer<AvatarRenderState, PlayerModel> {
    private static final Identifier TEXTURE =
            Identifier.fromNamespaceAndPath(RetDaanavMod.MODID, "textures/entity/dragon_wings.png");

    public WingLayer(RenderLayerParent<AvatarRenderState, PlayerModel> parent) {
        super(parent);
    }

    @Override
    public void submit(PoseStack poses, SubmitNodeCollector collector, int light, AvatarRenderState state,
                       float yRot, float xRot) {
        PowersClient.Flyer f = PowersClient.get(state.id);
        if (f == null || !f.wings() || state.isInvisible) {
            return;
        }
        float partial = state.ageInTicks - (float) Math.floor(state.ageInTicks);
        WingRig.Pose base = pose(f, state.ageInTicks / 20.0F, partial);
        // one hard beat: up high, then a long push down
        float beat = f.flap(partial);
        WingRig.Pose pose = beat < 18
                ? base.mix(WingRig.flap(beat / 18 * WingRig.PERIOD), Math.min(1, (18 - beat) / 6)) : base;
        poses.pushPose();
        this.getParentModel().body.translateAndRotate(poses);
        collector.submitCustomGeometry(poses, RenderTypes.entityCutoutNoCull(TEXTURE), (matrix, out) -> {
            WingRig.draw(matrix, out, pose, 1, light);
            WingRig.draw(matrix, out, pose, -1, light);
        });
        poses.popPose();
    }

    private static WingRig.Pose pose(PowersClient.Flyer f, float t, float partial) {
        float open = f.open(partial), air = f.air(partial), fast = f.fast(partial);
        // at rest the wings breathe
        float breathe = (float) Math.sin(t * 2.6);
        WingRig.Pose rest = WingRig.FOLD.mix(WingRig.FOLD, 0);
        rest.a2 += 2.5F * breathe;
        rest.f[0] += 1.5F * breathe;
        rest.f[2] -= breathe;
        WingRig.Pose pose = rest.mix(WingRig.SPREAD, open);
        float cast = f.cast(partial);
        if (cast >= 0) {
            WingRig.Pose ready = WingRig.SPREAD.mix(WingRig.flap(t * 1.6F), cast > 70 ? 0.3F : 0.14F);
            pose = pose.mix(ready, Math.min(1, cast / 8));
        }
        if (air > 0.01F) {
            pose = pose.mix(WingRig.flap(t), air * (cast >= 0 ? 0.5F : 1));
        }
        if (fast > 0.01F) {
            // lying forward, "up and down" for a wing is what sweeping was while upright
            WingRig.Pose glide = WingRig.SWEPT.mix(WingRig.flap(t), 0.3F);
            glide.sweep = 12 + 30 * WingRig.stroke(t * 1.25F);
            glide.roll = -13 + 5 * WingRig.stroke(t * 1.25F - 0.2F);
            glide.ripple = 0.022F * (float) Math.sin(t * 31);
            pose = pose.mix(glide, fast);
        }
        return pose;
    }
}
