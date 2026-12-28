package com.panch.retdaanav.client;

import net.minecraft.client.model.geom.ModelPart;

/** The king's animations, plus the crown of shards behind his head that never stops turning. */
public class KingModel extends CreatureModel {
    private ModelPart halo;

    public KingModel(ModelPart root, Geo geo) {
        super(root, geo);
        for (int i = 0; i < parts.length; i++) {
            if ("halo".equals(geo.parts.get(i).get("name").getAsString())) {
                this.halo = parts[i];
            }
        }
    }

    @Override
    public void setupAnim(CreatureState state) {
        super.setupAnim(state);
        if (this.halo != null) {
            boolean nova = "nova".equals(state.anim);
            this.halo.zRot += state.ageInTicks * 0.035F + (nova ? state.animTime * state.animTime * 0.9F : 0.0F);
        }
    }
}
