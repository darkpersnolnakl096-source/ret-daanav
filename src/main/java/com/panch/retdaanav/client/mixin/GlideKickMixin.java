package com.panch.retdaanav.client.mixin;

import com.panch.retdaanav.Powers;
import net.minecraft.server.level.ServerPlayer;
import net.minecraft.server.network.ServerGamePacketListenerImpl;
import org.spongepowered.asm.mixin.Mixin;
import org.spongepowered.asm.mixin.Shadow;
import org.spongepowered.asm.mixin.injection.At;
import org.spongepowered.asm.mixin.injection.Inject;
import org.spongepowered.asm.mixin.injection.callback.CallbackInfo;

/** A player carried by the Dragon Wings is not "floating" and must not be thrown off a server for it. */
@Mixin(ServerGamePacketListenerImpl.class)
public class GlideKickMixin {
    @Shadow
    public ServerPlayer player;
    @Shadow
    private int aboveGroundTickCount;

    @Inject(method = "tick", at = @At("HEAD"))
    private void retdaanav$glide(CallbackInfo info) {
        if (Powers.aloft(this.player)) {
            this.aboveGroundTickCount = 0;
        }
    }
}
