package com.panch.retdaanav.client;

import com.mojang.blaze3d.vertex.PoseStack;
import com.mojang.math.Axis;
import com.panch.retdaanav.Creature;
import com.panch.retdaanav.RetDaanavMod;
import com.panch.retdaanav.SandWorm;
import net.minecraft.client.renderer.entity.EntityRendererProvider;
import net.minecraft.client.renderer.entity.MobRenderer;
import net.minecraft.resources.Identifier;
import net.minecraft.world.entity.Mob;
import net.minecraft.world.phys.AABB;

public class CreatureRenderer<T extends Mob> extends MobRenderer<T, CreatureState, CreatureModel> {
    private final Identifier texture;
    private final float size;

    public CreatureRenderer(EntityRendererProvider.Context context, String name, CreatureModel model,
                            float size, float shadow) {
        super(context, model, shadow);
        this.texture = Identifier.fromNamespaceAndPath(RetDaanavMod.MODID, "textures/entity/" + name + ".png");
        this.size = size;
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
        }
        if (entity instanceof SandWorm worm) {
            state.phase = worm.phase();
            state.previousPhase = worm.previousPhase;
            state.phaseTime = worm.phaseTicks + partialTick;
        }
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
        pose.scale(size, size, size);
    }

    @Override
    protected AABB getBoundingBoxForCulling(T entity) {
        if (entity instanceof SandWorm worm) return worm.visualBox();
        if (entity instanceof Creature creature) return creature.visualBox();
        return super.getBoundingBoxForCulling(entity);
    }
}
