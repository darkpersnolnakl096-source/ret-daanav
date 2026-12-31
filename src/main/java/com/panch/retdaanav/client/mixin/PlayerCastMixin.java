package com.panch.retdaanav.client.mixin;

import com.panch.retdaanav.client.PowersClient;
import net.minecraft.client.model.HumanoidModel;
import net.minecraft.client.model.player.PlayerModel;
import net.minecraft.client.renderer.entity.state.AvatarRenderState;
import org.spongepowered.asm.mixin.Mixin;
import org.spongepowered.asm.mixin.injection.At;
import org.spongepowered.asm.mixin.injection.Inject;
import org.spongepowered.asm.mixin.injection.callback.CallbackInfo;

/** The arms of a winged player: thrusting by turns in Featherstorm, stretched ahead in fast flight. */
@Mixin(PlayerModel.class)
public class PlayerCastMixin {
    @Inject(method = "setupAnim(Lnet/minecraft/client/renderer/entity/state/AvatarRenderState;)V", at = @At("TAIL"))
    private void retdaanav$arms(AvatarRenderState state, CallbackInfo info) {
        PowersClient.Flyer f = PowersClient.get(state.id);
        if (f == null || !f.wings()) {
            return;
        }
        HumanoidModel<?> model = (HumanoidModel<?>) (Object) this;
        float partial = state.ageInTicks - (float) Math.floor(state.ageInTicks);
        float fast = f.fast(partial), cast = f.cast(partial);
        if (fast > 0.01F) {
            model.rightArm.xRot += (-2.95F - model.rightArm.xRot) * fast;
            model.leftArm.xRot += (-2.95F - model.leftArm.xRot) * fast;
            model.rightLeg.xRot *= 1 - fast;
            model.leftLeg.xRot *= 1 - fast;
        }
        float wingBeat = f.flap(partial);
        if (wingBeat < 14 && f.air(partial) > 0.05F) {
            // the arms drive down with the wings and the knees draw up
            float push = (float) Math.sin(Math.PI * wingBeat / 14);
            model.rightArm.zRot += 0.7F * push * (1 - fast);
            model.leftArm.zRot -= 0.7F * push * (1 - fast);
            model.rightLeg.xRot -= 0.6F * push;
            model.leftLeg.xRot -= 0.35F * push;
        }
        if (cast < 0) {
            return;
        }
        float aim = -(float) Math.PI / 2 + state.xRot * (float) Math.PI / 180;
        float in = Math.min(1, cast / 8), out = cast > 112 ? Math.max(0, 1 - (cast - 112) / 8) : 1;
        float right, left;
        if (cast < 10) {
            right = left = 0.5F; // drawn back, gathering
        } else if (cast < 100) {
            float beat = cast < 70 ? 3 : 4;
            float u = cast / beat;
            boolean rightTurn = ((int) u) % 2 == 0;
            float jab = 1 - (u - (int) u); // out sharply, back slowly
            right = aim + (rightTurn ? -0.12F * jab : 0.55F);
            left = aim + (rightTurn ? 0.55F : -0.12F * jab);
        } else if (cast < 108) {
            right = left = aim + 1.1F * (cast - 100) / 8; // both hands pulled back
        } else {
            right = left = aim - 0.15F;
        }
        float k = in * out;
        model.rightArm.xRot += (right - model.rightArm.xRot) * k;
        model.leftArm.xRot += (left - model.leftArm.xRot) * k;
        model.rightArm.yRot += (model.head.yRot - 0.08F - model.rightArm.yRot) * k;
        model.leftArm.yRot += (model.head.yRot + 0.08F - model.leftArm.yRot) * k;
        model.rightArm.zRot *= 1 - k;
        model.leftArm.zRot *= 1 - k;
    }
}
