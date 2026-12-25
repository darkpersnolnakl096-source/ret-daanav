package com.panch.retdaanav.client.mixin;

import com.panch.retdaanav.client.Atmosphere;
import net.minecraft.client.renderer.fog.FogRenderer;
import org.joml.Vector4f;
import org.spongepowered.asm.mixin.Mixin;
import org.spongepowered.asm.mixin.injection.At;
import org.spongepowered.asm.mixin.injection.Inject;
import org.spongepowered.asm.mixin.injection.callback.CallbackInfoReturnable;

/** The sea gets darker the deeper you go. */
@Mixin(FogRenderer.class)
public class FogColorMixin {
    @Inject(method = "computeFogColor", at = @At("RETURN"))
    private void retdaanav$deep(CallbackInfoReturnable<Vector4f> info) {
        float light = Atmosphere.depthLight;
        if (light < 1.0F) {
            info.getReturnValue().mul(light, light, light, 1.0F);
        }
    }
}
