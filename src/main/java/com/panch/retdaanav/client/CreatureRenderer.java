package com.panch.retdaanav.client;

import com.mojang.blaze3d.vertex.PoseStack;
import com.mojang.math.Axis;
import com.panch.retdaanav.Creature;
import com.panch.retdaanav.RetDaanavMod;
import com.panch.retdaanav.SandWorm;
import net.minecraft.client.renderer.entity.EntityRendererProvider;
import net.minecraft.client.renderer.entity.MobRenderer;
import net.minecraft.resources.Identifier;
import net.minecraft.util.Mth;
import net.minecraft.world.entity.Mob;
import net.minecraft.world.phys.AABB;

public class CreatureRenderer<T extends Mob> extends MobRenderer<T, CreatureState, CreatureModel> {
    private final Identifier texture;
    private final float size;
    private final String name;

    public CreatureRenderer(EntityRendererProvider.Context context, String name, CreatureModel model,
                            float size, float shadow) {
        super(context, model, shadow);
        this.texture = Identifier.fromNamespaceAndPath(RetDaanavMod.MODID, "textures/entity/" + name + ".png");
        this.size = size;
        this.name = name;
    }

    @Override
    public CreatureState createRenderState() {
        return new CreatureState();
    }

    @Override
    public void extractRenderState(T entity, CreatureState state, float partialTick) {
        super.extractRenderState(entity, state, partialTick);
        if (entity instanceof Creature creature) {
            state.attacking = creature.attacking();
            state.pitch = creature.getXRot(partialTick);
            float now = creature.tickCount + partialTick;
            state.anim = creature.anim;
            state.previousAnim = creature.previousAnim;
            state.animTime = (now - creature.animStart) / 20.0F;
            state.previousAnimTime = (now - creature.previousAnimStart) / 20.0F;
            state.blend = Math.min(1.0F, (now - creature.animStart) / 8.0F);
            // offset so that a shoal does not beat in step
            if (creature.animStart <= 1) {
                state.animTime += creature.getId() * 0.37F;
            }
            float ahead = heading(creature, now);
            for (int i = 0; i < state.bend.length; i++) {
                float here = heading(creature, now - (i + 1) * 7.0F);
                state.bend[i] = (float) Math.toRadians(Mth.clamp(Mth.wrapDegrees(here - ahead), -16.0F, 16.0F));
                ahead = here;
            }
        }
        if (entity instanceof SandWorm worm) {
            state.phase = worm.phase();
            state.previousPhase = worm.previousPhase;
            state.phaseTime = worm.phaseTicks + partialTick;
        }
    }

    /** Which way the creature faced at some moment in the recent past. */
    private static float heading(Creature creature, float tick) {
        float at = Math.max(tick, creature.tickCount - 250.0F);
        int i = Mth.floor(at);
        float a = creature.yawTrail[Math.max(0, i) & 255], b = creature.yawTrail[Math.max(0, i + 1) & 255];
        if (i + 1 > creature.tickCount) {
            b = a;
        }
        return a + Mth.wrapDegrees(b - a) * (at - i);
    }

    @Override
    protected float getFlipDegrees() {
        // the worm has its own death scene, so it must not roll onto its side
        return "ret_daanav".equals(name) ? 0.0F : super.getFlipDegrees();
    }

    @Override
    public Identifier getTextureLocation(CreatureState state) {
        return texture;
    }

    @Override
    protected void setupRotations(CreatureState state, PoseStack pose, float bodyRot, float scale) {
        super.setupRotations(state, pose, bodyRot, scale);
        pose.mulPose(Axis.XP.rotationDegrees(-state.pitch));
    }

    @Override
    protected void scale(CreatureState state, PoseStack pose) {
        float puff = "puff".equals(state.anim) ? 1.0F + 0.9F * Math.min(1.0F, state.animTime * 3.0F)
                * Math.min(1.0F, Math.max(0.0F, 4.0F - state.animTime) * 2.0F) : 1.0F;
        pose.scale(size * puff, size * puff, size * puff);
    }

    @Override
    protected AABB getBoundingBoxForCulling(T entity) {
        if (entity instanceof SandWorm worm) return worm.visualBox();
        if (entity instanceof Creature creature) return creature.visualBox();
        return super.getBoundingBoxForCulling(entity);
    }
}
