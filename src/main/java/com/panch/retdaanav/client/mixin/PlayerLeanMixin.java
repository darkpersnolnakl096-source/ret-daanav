package com.panch.retdaanav.client.mixin;

import com.mojang.blaze3d.vertex.PoseStack;
import com.mojang.math.Axis;
import com.panch.retdaanav.client.PowersClient;
import net.minecraft.client.renderer.entity.player.AvatarRenderer;
import net.minecraft.client.renderer.entity.state.AvatarRenderState;
import org.spongepowered.asm.mixin.Mixin;
import org.spongepowered.asm.mixin.injection.At;
import org.spongepowered.asm.mixin.injection.Inject;
import org.spongepowered.asm.mixin.injection.callback.CallbackInfo;

/** A winged player flying fast lies into the wind. */
@Mixin(AvatarRenderer.class)
public class PlayerLeanMixin {
    @Inject(method = "setupRotations(Lnet/minecraft/client/renderer/entity/state/AvatarRenderState;Lcom/mojang/blaze3d/vertex/PoseStack;FF)V",
            at = @At("TAIL"))
    private void retdaanav$lean(AvatarRenderState state, PoseStack poses, float bodyRot, float scale, CallbackInfo info) {
        PowersClient.Flyer f = PowersClient.get(state.id);
        if (f == null || !f.wings()) {
            return;
        }
        float fast = f.fast(state.ageInTicks - (float) Math.floor(state.ageInTicks));
        if (fast > 0.01F) {
            poses.translate(0, 0.9F, 0);
            poses.mulPose(Axis.XP.rotationDegrees(-68 * fast));
            poses.translate(0, -0.9F, 0);
        }
    }
}
