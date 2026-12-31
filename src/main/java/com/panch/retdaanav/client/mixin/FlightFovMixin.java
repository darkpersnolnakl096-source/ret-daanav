package com.panch.retdaanav.client.mixin;

import com.panch.retdaanav.client.PowersClient;
import net.minecraft.client.Minecraft;
import net.minecraft.client.player.AbstractClientPlayer;
import org.spongepowered.asm.mixin.Mixin;
import org.spongepowered.asm.mixin.injection.At;
import org.spongepowered.asm.mixin.injection.Inject;
import org.spongepowered.asm.mixin.injection.callback.CallbackInfoReturnable;

/** The view widens with speed, as a dive should feel. */
@Mixin(AbstractClientPlayer.class)
public class FlightFovMixin {
    @Inject(method = "getFieldOfViewModifier", at = @At("RETURN"), cancellable = true)
    private void retdaanav$speed(boolean firstPerson, float effectScale, CallbackInfoReturnable<Float> info) {
        if ((Object) this == Minecraft.getInstance().player && PowersClient.rush > 0.01F) {
            info.setReturnValue(info.getReturnValueF() * (1 + 0.22F * PowersClient.rush * effectScale));
        }
    }
}
