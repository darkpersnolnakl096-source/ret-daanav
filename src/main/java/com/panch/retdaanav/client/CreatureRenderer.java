package com.panch.retdaanav.client;

import com.mojang.blaze3d.vertex.PoseStack;
import com.mojang.math.Axis;
import com.panch.retdaanav.Creature;
import com.panch.retdaanav.Leviathan;
import com.panch.retdaanav.RetDaanavMod;
import com.panch.retdaanav.SandWorm;
import net.minecraft.client.renderer.entity.EntityRendererProvider;
import net.minecraft.client.renderer.entity.MobRenderer;
import net.minecraft.client.renderer.entity.layers.EyesLayer;
import net.minecraft.client.renderer.rendertype.RenderType;
import net.minecraft.client.renderer.rendertype.RenderTypes;
import net.minecraft.resources.Identifier;
import net.minecraft.util.Mth;
import net.minecraft.world.entity.Mob;
import net.minecraft.world.phys.AABB;
import net.minecraft.world.phys.Vec3;

import java.util.ArrayList;
import java.util.List;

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
        Identifier glow = Identifier.fromNamespaceAndPath(RetDaanavMod.MODID, "textures/entity/" + name + "_glow.png");
        if (CreatureRenderer.class.getResource("/assets/retdaanav/textures/entity/" + name + "_glow.png") != null) {
            addLayer(new EyesLayer<CreatureState, CreatureModel>(this) {
                @Override
                public RenderType renderType() {
                    return RenderTypes.eyes(glow);
                }
            });
        }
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
        if (entity instanceof Leviathan serpent) {
            state.pitch = 0.0F; // every joint tilts along the path by itself
            state.swimPhase = Mth.lerp(partialTick, serpent.swimPhaseOld, serpent.swimPhase);
            state.swimWave = Mth.lerp(partialTick, serpent.swimWaveOld, serpent.swimWave);
            state.path = follow(serpent, state, partialTick);
        }
        if (entity instanceof SandWorm worm) {
            state.phase = worm.phase();
            state.previousPhase = worm.previousPhase;
            state.phaseTime = worm.phaseTicks + partialTick;
        }
    }

    /** Lay the body joints along the path the head has swum, in the model's own coordinates. */
    private float[] follow(Leviathan serpent, CreatureState state, float partialTick) {
        Vec3 base = serpent.getPosition(partialTick);
        double yaw = Math.toRadians(state.bodyRot);
        Vec3 head = base.add(-Math.sin(yaw) * 2.0, 4.0, Math.cos(yaw) * 2.0);
        List<Vec3> way = new ArrayList<>(serpent.trail.size() + 1);
        way.add(head);
        for (Vec3 p : serpent.trail) {
            if (p.distanceToSqr(head) > 0.04) {
                way.add(p);
            }
        }
        if (way.size() < 2) {
            way.add(head.add(Math.sin(yaw), 0, -Math.cos(yaw)));
        }
        double[] length = new double[way.size()];
        for (int i = 1; i < way.size(); i++) {
            length[i] = length[i - 1] + way.get(i).distanceTo(way.get(i - 1));
        }
        float[] out = new float[LeviathanModel.DIST.length * 9];
        double turn = Math.toRadians(180.0 - state.bodyRot), cos = Math.cos(turn), sin = Math.sin(turn);
        // the wave makes the line longer than the path, so measure along the waved line itself,
        // or the joints drift apart and the body shows gaps
        int from = -12, step = 4;
        int count = ((int) LeviathanModel.DIST[LeviathanModel.DIST.length - 1] + 24 - from) / step + 1;
        Vec3[] line = new Vec3[count];
        double[] run = new double[count];
        for (int i = 0; i < count; i++) {
            float u = from + i * step;
            Vec3 p = along(way, length, u * size / 16.0);
            // sideways swimming wave, stronger towards the tail
            Vec3 fwd = along(way, length, (u - 8.0) * size / 16.0).subtract(along(way, length, (u + 8.0) * size / 16.0));
            Vec3 side = new Vec3(fwd.z, 0, -fwd.x);
            side = side.lengthSqr() < 1.0E-6 ? Vec3.ZERO : side.normalize();
            double amp = state.swimWave * (0.12 + 0.88 * Math.min(1.0, Math.max(0.0, u) / 380.0)) * size / 16.0;
            line[i] = p.add(side.scale(amp * Math.sin(u * 0.019 - state.swimPhase)));
            if (i > 0) {
                run[i] = run[i - 1] + line[i].distanceTo(line[i - 1]) * 16.0 / size;
            }
        }
        double atHead = run[-from / step];
        for (int i = 0; i < count; i++) {
            run[i] -= atHead;
        }
        for (int joint = 0; joint < LeviathanModel.DIST.length; joint++) {
            float d = LeviathanModel.DIST[joint];
            float[] at = {d, d + 9.0F, d - 9.0F};
            for (int k = 0; k < 3; k++) {
                int i = 1;
                while (i < count - 1 && run[i] < at[k]) {
                    i++;
                }
                Vec3 p = line[i - 1].lerp(line[i], (at[k] - run[i - 1]) / Math.max(1.0E-6, run[i] - run[i - 1]));
                Vec3 w = p.subtract(base);
                double x = w.x * cos - w.z * sin, z = w.x * sin + w.z * cos;
                int o = joint * 9 + k * 3;
                out[o] = (float) (-x / size * 16.0);
                out[o + 1] = (float) ((-w.y / size + 1.501) * 16.0);
                out[o + 2] = (float) (z / size * 16.0);
            }
        }
        return out;
    }

    /** The point so many blocks behind the head; ahead of it (negative) carries on straight. */
    private static Vec3 along(List<Vec3> way, double[] length, double s) {
        int n = way.size();
        if (s <= 0) {
            Vec3 on = way.get(0).subtract(way.get(Math.min(n - 1, 6))).normalize();
            return way.get(0).add(on.scale(-s));
        }
        if (s >= length[n - 1]) {
            Vec3 on = way.get(n - 1).subtract(way.get(Math.max(0, n - 7))).normalize();
            return way.get(n - 1).add(on.scale(s - length[n - 1]));
        }
        int lo = 0, hi = n - 1;
        while (hi - lo > 1) {
            int mid = (lo + hi) >>> 1;
            if (length[mid] <= s) {
                lo = mid;
            } else {
                hi = mid;
            }
        }
        double t = (s - length[lo]) / Math.max(1.0E-6, length[hi] - length[lo]);
        return way.get(lo).lerp(way.get(hi), t);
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
