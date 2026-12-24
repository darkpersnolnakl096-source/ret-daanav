package com.panch.retdaanav.client;

import net.minecraft.client.model.EntityModel;
import net.minecraft.client.model.geom.ModelPart;

/** Plays the Blockbench animations: the first one loops, the second one is the attack. */
public class CreatureModel extends EntityModel<CreatureState> {
    protected final Geo geo;
    protected final ModelPart[] parts;

    public CreatureModel(ModelPart root, Geo geo) {
        super(root);
        this.geo = geo;
        this.parts = geo.bind(root);
    }

    @Override
    public void setupAnim(CreatureState state) {
        super.setupAnim(state);
        float seconds = state.ageInTicks / 20.0F;
        if (!geo.animNames.isEmpty()) {
            play(geo.anims.get(geo.animNames.get(0)), seconds);
        }
        if (state.attacking && geo.animNames.size() > 1) {
            play(geo.anims.get(geo.animNames.get(1)), seconds);
        }
    }

    private void play(Geo.Anim anim, float seconds) {
        for (Geo.Track track : anim.tracks()) {
            int steps = track.keys().length - 1;
            float at = (seconds % anim.length()) / anim.length() * steps;
            int i = Math.min(steps - 1, (int) at);
            float t = at - i;
            float[] a = track.keys()[i], b = track.keys()[i + 1];
            ModelPart part = parts[track.part()];
            part.xRot += a[0] + (b[0] - a[0]) * t;
            part.yRot += a[1] + (b[1] - a[1]) * t;
            part.zRot += a[2] + (b[2] - a[2]) * t;
        }
    }
}
