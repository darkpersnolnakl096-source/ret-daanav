package com.panch.retdaanav.client.mixin;

import com.panch.retdaanav.client.Atmosphere;
import net.minecraft.client.Camera;
import net.minecraft.client.DeltaTracker;
import net.minecraft.client.multiplayer.ClientLevel;
import net.minecraft.client.renderer.fog.FogData;
import net.minecraft.client.renderer.fog.environment.AtmosphericFogEnvironment;
import net.minecraft.util.Mth;
import org.spongepowered.asm.mixin.Mixin;
import org.spongepowered.asm.mixin.injection.At;
import org.spongepowered.asm.mixin.injection.Inject;
import org.spongepowered.asm.mixin.injection.callback.CallbackInfo;

/** Closes the fog in during sandstorms, blizzards and the morning mist. */
@Mixin(AtmosphericFogEnvironment.class)
public class AtmosphericFogMixin {
    @Inject(method = "setupFog", at = @At("TAIL"))
    private void retdaanav$weather(FogData fog, Camera camera, ClientLevel level, float distance,
                                   DeltaTracker delta, CallbackInfo info) {
        float partial = delta.getGameTimeDeltaPartialTick(false);
        float storm = Mth.lerp(partial, Atmosphere.stormPrevious, Atmosphere.storm);
        float mist = Mth.lerp(partial, Atmosphere.mistPrevious, Atmosphere.mist);
        if (storm > 0) {
            retdaanav$close(fog, storm, 0.0F, 48.0F);
        }
        if (mist > 0) {
            retdaanav$close(fog, mist, 4.0F, 96.0F);
        }
    }

    private static void retdaanav$close(FogData fog, float amount, float start, float end) {
        fog.environmentalStart = Mth.lerp(amount, fog.environmentalStart, Math.min(start, fog.environmentalStart));
        fog.environmentalEnd = Mth.lerp(amount, fog.environmentalEnd, Math.min(end, fog.environmentalEnd));
        fog.skyEnd = Mth.lerp(amount, fog.skyEnd, Math.min(end, fog.skyEnd));
        fog.cloudEnd = Mth.lerp(amount, fog.cloudEnd, Math.min(end, fog.cloudEnd));
    }
}
