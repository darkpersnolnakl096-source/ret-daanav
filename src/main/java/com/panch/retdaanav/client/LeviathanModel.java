package com.panch.retdaanav.client;

import net.minecraft.client.model.geom.ModelPart;

import java.util.HashMap;
import java.util.Map;

/** Stretches the coiled sculpt out into a swimming pose with a wave running down the body. */
public class LeviathanModel extends CreatureModel {
    private final Map<String, ModelPart> named = new HashMap<>();
    private final float neckRise;

    public LeviathanModel(ModelPart root, Geo geo) {
        super(root, geo);
        float rise = 0;
        for (int i = 0; i < parts.length; i++) {
            String name = geo.parts.get(i).get("name").getAsString();
            named.put(name, parts[i]);
            if (name.equals("neck0")) {
                rise = geo.parts.get(i).getAsJsonArray("rot").get(0).getAsFloat();
            }
        }
        this.neckRise = rise * 0.4F;
    }

    @Override
    public void setupAnim(CreatureState state) {
        super.setupAnim(state);
        float t = state.ageInTicks / 20.0F * (state.attacking ? 4.0F : 2.4F);
        float rear = state.attacking ? 2.0F : 1.0F;
        named.get("root").z += 110.0F;
        for (int i = 0; i < 7; i++) {
            ModelPart neck = named.get("neck" + i);
            neck.xRot = i == 0 ? neckRise * rear : 0.0F;
            neck.yRot = (float) Math.toRadians(1.5 * Math.sin(t + i * 0.45));
        }
        named.get("head").xRot = -neckRise * rear;
        named.get("head").yRot = 0.0F;
        for (int i = 0; i < 20; i++) {
            ModelPart body = named.get("body" + i);
            body.xRot = 0.0F;
            body.yRot = (float) Math.toRadians((3.5 + i * 0.3) * Math.sin(t - i * 0.5));
        }
    }
}
