package com.panch.retdaanav.client;

import net.minecraft.client.model.geom.ModelPart;

/** A very long body: the animations shape it, and on top of that it bends along the path the head took. */
public class LeviathanModel extends CreatureModel {
    private final ModelPart[] body = new ModelPart[20];

    public LeviathanModel(ModelPart root, Geo geo) {
        super(root, geo);
        for (int i = 0; i < parts.length; i++) {
            String name = geo.parts.get(i).get("name").getAsString();
            if (name.matches("body\\d+")) {
                body[Integer.parseInt(name.substring(4))] = parts[i];
            }
        }
    }

    @Override
    public void setupAnim(CreatureState state) {
        super.setupAnim(state);
        parts[0].z += 130.0F; // the hit box sits just behind the head
        for (int i = 0; i < body.length; i++) {
            body[i].yRot += state.bend[i];
        }
    }
}
