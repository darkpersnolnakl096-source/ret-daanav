package com.panch.retdaanav.client;

import net.minecraft.client.model.geom.ModelPart;
import org.joml.Matrix3f;
import org.joml.Vector3f;

/**
 * A real serpent: the head swims, and every joint of the body is placed on the very path the head took,
 * with a swimming wave on top. Jaws, tongue and head movements of each move are added here too.
 */
public class LeviathanModel extends CreatureModel {
    /** Joints in order from the head, and how far behind it each one is, in model pixels. */
    private static final String[] JOINTS = new String[29];
    static final float[] DIST = new float[29];

    static {
        int n = 0;
        JOINTS[n] = "head";
        DIST[n++] = 0;
        for (int i = 6; i >= 0; i--) {
            JOINTS[n] = "neck" + i;
            DIST[n++] = 126 - 18 * i;
        }
        JOINTS[n] = "chest";
        DIST[n++] = 126;
        for (int i = 0; i < 19; i++) {
            JOINTS[n] = "body" + i;
            DIST[n++] = 126 + 16 * i;
        }
        JOINTS[n] = "body19";
        DIST[n] = 126 + 16 * 19;
    }

    private final int[] joint; // for every part, which joint it is, or -1
    private final Matrix3f[] rotation;
    private final Vector3f[] place;

    public LeviathanModel(ModelPart root, Geo geo) {
        super(root, geo);
        this.joint = new int[parts.length];
        this.rotation = new Matrix3f[parts.length];
        this.place = new Vector3f[parts.length];
        for (int i = 0; i < parts.length; i++) {
            String name = geo.parts.get(i).get("name").getAsString();
            joint[i] = -1;
            for (int j = 0; j < JOINTS.length; j++) {
                if (JOINTS[j].equals(name)) {
                    joint[i] = j;
                }
            }
            rotation[i] = new Matrix3f();
            place[i] = new Vector3f();
        }
    }

    private static float ramp(float t, float a, float b) {
        float k = Math.max(0, Math.min(1, (t - a) / (b - a)));
        return k * k * (3 - 2 * k);
    }

    @Override
    public void setupAnim(CreatureState state) {
        resetPose();
        if (state.path == null) {
            return;
        }
        float t = state.animTime, age = state.ageInTicks / 20.0F;

        // how wide the jaws are, and where the head looks, for the move being made
        float jaw = 8 + 5 * (float) Math.sin(age * 2), shake = 0, look = 0, lookUp = 0, lookSide = 0;
        switch (state.anim) {
            case "lunge" -> jaw = 14;
            case "chomp" -> jaw = 8 + 38 * ramp(t, 0.0F, 0.2F) * (1 - ramp(t, 0.3F, 0.45F));
            case "roar" -> {
                float up = ramp(t, 1.6F, 2.1F) * (1 - ramp(t, 3.0F, 3.4F));
                jaw = 8 + 34 * up;
                shake = up * (float) Math.sin(t * 46) * 3;
                look = up;
                lookUp = 0.65F;
            }
            case "beam" -> {
                float charge = ramp(t, 0.0F, 1.3F), fire = ramp(t, 1.4F, 1.55F) * (1 - ramp(t, 2.95F, 3.2F));
                jaw = 14 * charge + 34 * fire;
                look = charge;
                lookUp = -0.1F;
                lookSide = 0.35F * (float) Math.sin((t - 1.45F) * 2.4F) * fire;
            }
            case "vortex" -> jaw = 24;
            case "breach" -> jaw = 8 + 36 * ramp(t, 0.2F, 0.8F) * (1 - ramp(t, 2.0F, 2.5F));
            default -> { }
        }

        // frames along the path, head first, keeping the same way up from one joint to the next
        Matrix3f[] frame = new Matrix3f[JOINTS.length];
        Vector3f down = new Vector3f(0, 1, 0);
        for (int j = 0; j < JOINTS.length; j++) {
            int o = j * 9;
            float[] p = state.path;
            Vector3f back = new Vector3f(p[o + 3] - p[o + 6], p[o + 4] - p[o + 7], p[o + 5] - p[o + 8]);
            if (back.lengthSquared() < 1.0E-4F) {
                back.set(0, 0, 1);
            }
            back.normalize();
            if (j == 0 && look > 0) {
                Vector3f to = new Vector3f(lookSide, lookUp, 1).normalize(); // forwards is -z, up is -y
                back.mul(1 - look).add(to.x * look, to.y * look, to.z * look).normalize();
            }
            Vector3f x = new Vector3f(down).cross(back);
            if (x.lengthSquared() < 0.02F) {
                x.set(1, 0, 0);
            }
            x.normalize();
            down = new Vector3f(back).cross(x).mul(0.9F).add(0, 0.1F, 0);
            down.sub(new Vector3f(back).mul(down.dot(back))).normalize();
            x = new Vector3f(down).cross(back);
            frame[j] = new Matrix3f(x, down, back);
        }

        for (int i = 0; i < parts.length; i++) {
            int parent = geo.parts.get(i).get("parent").getAsInt();
            ModelPart part = parts[i];
            String name = geo.parts.get(i).get("name").getAsString();
            float addX = 0, addY = 0;
            switch (name) {
                case "jaw" -> addX = jaw - 18;
                case "tongue1" -> addX = -8 * (float) Math.sin(age * 8);
                case "tongue2" -> {
                    addX = -12 * (float) Math.sin(age * 10 - 1);
                    addY = -10 * (float) Math.sin(age * 7);
                }
                case "frontflip-1", "frontflip1" -> addX = -20 * (float) Math.sin(age * 4);
                case "midflip-1", "midflip1" -> addX = -20 * (float) Math.sin(age * 4 - 1.5F);
                case "head" -> {
                    addX = -shake;
                    addY = -shake;
                }
                default -> { }
            }
            int j = joint[i];
            if (j >= 0) {
                rotation[i].set(frame[j]).rotateY((float) Math.toRadians(addY)).rotateX((float) Math.toRadians(addX));
                place[i].set(state.path[j * 9], state.path[j * 9 + 1], state.path[j * 9 + 2]);
            } else {
                part.xRot += (float) Math.toRadians(addX);
                part.yRot += (float) Math.toRadians(addY);
                Matrix3f own = new Matrix3f().rotationZYX(part.zRot, part.yRot, part.xRot);
                Vector3f at = new Vector3f(part.x, part.y, part.z);
                if (parent < 0) {
                    rotation[i].set(own);
                    place[i].set(at);
                } else {
                    rotation[i].set(rotation[parent]).mul(own);
                    rotation[parent].transform(at, place[i]).add(place[parent]);
                }
                continue;
            }
            // turn the absolute frame back into one relative to the parent part
            Matrix3f local = new Matrix3f(rotation[i]);
            Vector3f at = new Vector3f(place[i]);
            if (parent >= 0) {
                Matrix3f back = new Matrix3f(rotation[parent]).transpose();
                back.mul(rotation[i], local);
                back.transform(at.sub(place[parent]));
            }
            part.x = at.x;
            part.y = at.y;
            part.z = at.z;
            // ZYX angles of the matrix (m<column><row>)
            part.yRot = (float) Math.asin(Math.max(-1, Math.min(1, -local.m02)));
            part.xRot = (float) Math.atan2(local.m12, local.m22);
            part.zRot = (float) Math.atan2(local.m01, local.m00);
        }
    }
}
