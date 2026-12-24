package com.panch.retdaanav.client;

import net.minecraft.client.renderer.entity.state.LivingEntityRenderState;

public class CreatureState extends LivingEntityRenderState {
    public boolean attacking;
    public float pitch;
    public int phase, previousPhase;
    public float phaseTime;
}
