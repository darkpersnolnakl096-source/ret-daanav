package com.panch.retdaanav.client;

import net.minecraft.client.model.EntityModel;
import net.minecraft.client.model.geom.ModelPart;

/** Plays the named animations of a model, blending from the last one into the next. */
public class CreatureModel extends EntityModel<CreatureState> {
    protected final Geo geo;
    protected final ModelPart[] parts;
    /** Lifts the whole model, in model pixels, so that its feet stand on the ground. */
    private final float raise;

    public CreatureModel(ModelPart root, Geo geo) {
        this(root, geo, 0.0F);
    }

    public CreatureModel(ModelPart root, Geo geo, float raise) {
        super(root);
        this.geo = geo;
        this.parts = geo.bind(root);
        this.raise = raise;
    }

    @Override
    public void setupAnim(CreatureState state) {
        super.setupAnim(state);
        if (parts.length > 0) {
            parts[0].y -= raise;
        }
        if (geo.animNames.isEmpty()) {
            return;
        }
        Geo.Anim now = geo.anims.get(state.anim);
        Geo.Anim before = geo.anims.get(state.previousAnim);
        if (now == null) {
            now = geo.anims.get(geo.animNames.get(0));
        }
        float blend = before == null ? 1.0F : state.blend;
        if (blend < 1.0F) {
            play(before, state.previousAnimTime, 1.0F - blend);
        }
        play(now, state.animTime, blend);
    }

    private void play(Geo.Anim anim, float seconds, float weight) {
        float progress = anim.loop() ? (seconds % anim.length()) / anim.length() : Math.min(1.0F, seconds / anim.length());
        for (Geo.Track track : anim.tracks()) {
            float[] v = sample(track.keys(), progress);
            ModelPart part = parts[track.part()];
            part.xRot += v[0] * weight;
            part.yRot += v[1] * weight;
            part.zRot += v[2] * weight;
        }
        for (Geo.Track track : anim.moves()) {
            float[] v = sample(track.keys(), progress);
            ModelPart part = parts[track.part()];
            part.x += v[0] * weight;
            part.y += v[1] * weight;
            part.z += v[2] * weight;
        }
    }

    private static float[] sample(float[][] keys, float progress) {
        int steps = keys.length - 1;
        float at = progress * steps;
        int i = Math.max(0, Math.min(steps - 1, (int) at));
        float t = at - i;
        float[] a = keys[i], b = keys[i + 1];
        return new float[]{a[0] + (b[0] - a[0]) * t, a[1] + (b[1] - a[1]) * t, a[2] + (b[2] - a[2]) * t};
    }
}
