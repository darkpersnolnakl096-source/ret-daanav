package com.panch.retdaanav.client;

import net.minecraft.client.renderer.entity.state.LivingEntityRenderState;

public class CreatureState extends LivingEntityRenderState {
    public boolean attacking;
    public float pitch;
    public int phase, previousPhase;
    public float phaseTime;
    public String anim = "", previousAnim = "";
    public float animTime, previousAnimTime, blend = 1.0F;
    /** How much each body segment is bent from the one before it, to follow the head's path. */
    public final float[] bend = new float[20];
    /** Leviathan only: for each body joint, three points (here, behind, ahead) in model pixels. */
    public float[] path;
    public float swimPhase, swimWave;
}
