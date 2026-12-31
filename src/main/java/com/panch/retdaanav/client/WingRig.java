package com.panch.retdaanav.client;

import com.mojang.blaze3d.vertex.PoseStack;
import com.mojang.blaze3d.vertex.VertexConsumer;
import net.minecraft.client.renderer.texture.OverlayTexture;
import org.joml.Vector3f;

import java.util.ArrayList;
import java.util.HashMap;
import java.util.List;
import java.util.Map;
import java.util.Random;

/**
 * The blocky dragon wing: square beams for bones and a skin of square pixels with stepped edges.
 * Wing space: x outwards, y backwards, z up, origin at the shoulder. The pixels ride on a net of
 * triangles stretched between the bones, so the whole skin folds and beats with them.
 */
final class WingRig {
    /** angles in degrees */
    static final class Pose {
        float a1, a2, bend, sweep, roll, cup, billow, pleat, ripple;
        final float[] f = new float[3], lag = new float[3];

        static Pose of(float a1, float a2, float f0, float f1, float f2, float bend, float sweep,
                       float cup, float billow, float pleat) {
            Pose p = new Pose();
            p.a1 = a1; p.a2 = a2; p.f[0] = f0; p.f[1] = f1; p.f[2] = f2;
            p.bend = bend; p.sweep = sweep; p.cup = cup; p.billow = billow; p.pleat = pleat;
            return p;
        }

        Pose mix(Pose o, float k) {
            Pose p = new Pose();
            p.a1 = lerp(a1, o.a1, k); p.a2 = lerp(a2, o.a2, k); p.bend = lerp(bend, o.bend, k);
            p.sweep = lerp(sweep, o.sweep, k); p.roll = lerp(roll, o.roll, k); p.cup = lerp(cup, o.cup, k);
            p.billow = lerp(billow, o.billow, k); p.pleat = lerp(pleat, o.pleat, k); p.ripple = lerp(ripple, o.ripple, k);
            for (int i = 0; i < 3; i++) {
                p.f[i] = lerp(f[i], o.f[i], k);
                p.lag[i] = lerp(lag[i], o.lag[i], k);
            }
            return p;
        }

        private static float lerp(float a, float b, float k) {
            return a + (b - a) * k;
        }
    }

    static final Pose FOLD = Pose.of(-34, 70, -80, -92, -105, -13, 27, 0.10F, 0.06F, 1.0F);
    static final Pose SPREAD = Pose.of(34, 24, 16, -15, -47, -24, 12, -0.03F, 0.11F, 0.0F);
    static final Pose SWEPT = Pose.of(8, 6, -8, -27, -45, -16, 40, 0.02F, 0.14F, 0.0F);
    static final float PERIOD = 0.92F;

    /** +1 top of the stroke, -1 bottom; the way down is quicker */
    static float stroke(float t) {
        float u = frac(t / PERIOD);
        return u < 0.42F ? (float) Math.cos(Math.PI * u / 0.42F) : -(float) Math.cos(Math.PI * (u - 0.42F) / 0.58F);
    }

    private static float wave(float u) {
        return stroke(frac(u) * PERIOD);
    }

    private static float speed(float u) {
        return (wave(u + 0.02F) - wave(u - 0.02F)) / 0.04F / 8.0F;
    }

    private static float frac(float v) {
        return v - (float) Math.floor(v);
    }

    /** one beat: the arm leads, the hand follows, the fingertips follow last */
    static Pose flap(float t) {
        float u = t / PERIOD;
        float[] top = {48, 52, 48, 20, -10, -30, 6}, bot = {-4, -18, -30, -55, -80, -14, 20};
        Pose p = new Pose();
        float up = Math.max(0, speed(u));
        p.a1 = bot[0] + (top[0] - bot[0]) * k(u, 0);
        p.a2 = bot[1] + (top[1] - bot[1]) * k(u, 0.07F) + 16 * up;
        float[] half = {-24, -12, -3};
        for (int i = 0; i < 3; i++) {
            p.f[i] = bot[2 + i] + (top[2 + i] - bot[2 + i]) * k(u, 0.13F + 0.045F * i) + half[i] * up;
            p.lag[i] = 0.09F * speed(u - 0.2F - 0.06F * i);
        }
        p.bend = -20 - 14 * speed(u - 0.12F);
        p.sweep = 13 + 9 * wave(u - 0.22F);
        p.roll = 18 * wave(u);
        p.cup = 0.15F * speed(u - 0.14F);
        p.billow = 0.11F - 0.13F * speed(u - 0.08F);
        p.pleat = 0.5F * up;
        return p;
    }

    private static float k(float u, float lag) {
        return 0.5F + 0.5F * wave(u - lag);
    }

    // ---- the shape, traced in pixels of the reference picture
    private static final float SC = 1.0F / 138.0F, CELL = 6 * SC;
    private static final String[] NAMES = {"A", "B", "W", "J1", "T1", "J2", "T2", "J3", "T3", "N12", "N23", "Nr"};
    private static final int A = 0, B = 1, W = 2, J1 = 3, T1 = 4, J2 = 5, T2 = 6, J3 = 7, T3 = 8, N12 = 9, N23 = 10, NR = 11;
    private static final float[][] REST = rest(new int[][]{{272, 218}, {286, 150}, {330, 82}, {404, 66}, {490, 92},
            {394, 116}, {450, 178}, {362, 142}, {374, 218}, {436, 118}, {398, 160}, {320, 178}});
    private static final int[][] TRI = {{W, J1, J2}, {J1, T1, N12}, {J1, N12, J2}, {J2, N12, T2}, {J2, T2, N23},
            {J2, N23, J3}, {W, J2, J3}, {J3, N23, T3}, {J3, T3, NR}, {W, J3, NR}, {W, NR, B}, {B, NR, A}};

    private static float[][] rest(int[][] px) {
        float[][] out = new float[NAMES.length][];
        for (int i = 0; i < px.length; i++) {
            out[i] = new float[]{(px[i][0] - 266) / 138.0F, (170 - px[i][1]) / 138.0F};
        }
        return out;
    }

    private record Corner(int tri, float a, float b, float c) {
    }

    private static final List<Corner> CORNERS = new ArrayList<>();
    private static final List<int[]> CELLS = new ArrayList<>(); // four corners and a colour

    static {
        Map<Long, Integer> ids = new HashMap<>();
        Random random = new Random(8);
        int[] colours = {2, 2, 3, 3, 5, 7, 4, 6, 1};
        for (int ix = -4; ix < 48; ix++) {
            for (int iz = -22; iz < 26; iz++) {
                float cx = (ix + 0.5F) * CELL, cz = (iz + 0.5F) * CELL;
                boolean inside = false;
                for (int[] t : TRI) {
                    float[] w = bary(cx, cz, t);
                    inside |= Math.min(w[0], Math.min(w[1], w[2])) >= -1.0E-5F;
                }
                if (!inside) {
                    continue;
                }
                int[] cell = new int[5];
                int[][] step = {{0, 0}, {1, 0}, {1, 1}, {0, 1}};
                for (int q = 0; q < 4; q++) {
                    int x = ix + step[q][0], z = iz + step[q][1];
                    cell[q] = ids.computeIfAbsent((long) x * 1000 + z, key -> corner(x * CELL, z * CELL));
                }
                cell[4] = colours[random.nextInt(colours.length)];
                CELLS.add(cell);
            }
        }
    }

    private static int corner(float x, float z) {
        int best = 0;
        float[] weights = null;
        float score = -Float.MAX_VALUE;
        for (int i = 0; i < TRI.length; i++) {
            float[] w = bary(x, z, TRI[i]);
            float s = Math.min(w[0], Math.min(w[1], w[2]));
            if (s > score) {
                score = s;
                best = i;
                weights = w;
            }
        }
        CORNERS.add(new Corner(best, weights[0], weights[1], weights[2]));
        return CORNERS.size() - 1;
    }

    private static float[] bary(float x, float z, int[] t) {
        float[] a = REST[t[0]], b = REST[t[1]], c = REST[t[2]];
        float bx = b[0] - a[0], bz = b[1] - a[1], cx = c[0] - a[0], cz = c[1] - a[1];
        float det = bx * cz - cx * bz;
        float u = ((x - a[0]) * cz - cx * (z - a[1])) / det;
        float v = (bx * (z - a[1]) - (x - a[0]) * bz) / det;
        return new float[]{1 - u - v, u, v};
    }

    // ---- drawing

    /** turn (x, z) in the wing's plane */
    private static Vector3f turn(float x, float z, float degrees) {
        double a = Math.toRadians(degrees);
        float c = (float) Math.cos(a), s = (float) Math.sin(a);
        return new Vector3f(x * c - z * s, 0, x * s + z * c);
    }

    private static Vector3f rest3(int i) {
        return new Vector3f(REST[i][0], 0, REST[i][1]);
    }

    private static Vector3f rotated(int from, int to, float degrees) {
        return turn(REST[to][0] - REST[from][0], REST[to][1] - REST[from][1], degrees);
    }

    private static Vector3f[] joints(Pose p) {
        Vector3f[] at = new Vector3f[NAMES.length];
        float da1 = p.a1 - SPREAD.a1, da2 = p.a2 - SPREAD.a2;
        at[A] = rest3(A);
        at[B] = rotated(A, B, da1 * 0.55F).add(at[A]);
        at[W] = rotated(B, W, da2 * 0.55F + da1 * 0.25F).add(at[B]);
        int[][] fingers = {{J1, T1}, {J2, T2}, {J3, T3}};
        float[] fan = {0.07F, -0.02F, 0.05F};
        for (int i = 0; i < 3; i++) {
            int j = fingers[i][0], t = fingers[i][1];
            float d = p.f[i] - SPREAD.f[i], bd = (p.bend - SPREAD.bend) * 0.7F;
            at[j] = rotated(W, j, d).add(at[W]);
            at[t] = rotated(j, t, d + bd).add(at[j]);
            float back = p.cup * 0.6F + p.lag[i] * 0.6F + p.pleat * fan[i];
            at[j].y += back * 0.35F;
            at[t].y += back;
        }
        // the notches between the fingers follow their two neighbours
        int[][] notches = {{N12, T1, T2}, {N23, T2, T3}, {NR, T3, A}};
        for (int[] n : notches) {
            float ax = REST[n[1]][0] - REST[n[2]][0], az = REST[n[1]][1] - REST[n[2]][1];
            float bx = at[n[1]].x - at[n[2]].x, bz = at[n[1]].z - at[n[2]].z;
            float span = (float) Math.min(1.0, Math.sqrt((bx * bx + bz * bz) / (ax * ax + az * az)));
            float spin = (float) Math.toDegrees(Math.atan2(bz, bx) - Math.atan2(az, ax));
            Vector3f off = turn(REST[n[0]][0] - (REST[n[1]][0] + REST[n[2]][0]) / 2,
                    REST[n[0]][1] - (REST[n[1]][1] + REST[n[2]][1]) / 2, spin);
            at[n[0]] = new Vector3f(at[n[1]]).add(at[n[2]]).mul(0.5F).add(off.mul(span));
            at[n[0]].y += p.billow * 0.35F;
        }
        return at;
    }

    /** wing space to the player model's: x side, y down from the neck, z backwards */
    private static Vector3f place(Vector3f v, Pose p, int side) {
        double roll = Math.toRadians(p.roll), sweep = Math.toRadians(p.sweep - 12);
        float x = (float) (v.x * Math.cos(roll) - v.z * Math.sin(roll));
        float z = (float) (v.x * Math.sin(roll) + v.z * Math.cos(roll));
        float y = v.y;
        float x2 = (float) (x * Math.cos(sweep) - y * Math.sin(sweep));
        float y2 = (float) (x * Math.sin(sweep) + y * Math.cos(sweep));
        // the root of the arm (z = -0.35) sits between the shoulder blades, 0.27 below the neck
        return new Vector3f(side * (x2 + 0.09F), -0.08F - z, 0.17F + y2);
    }

    /** side +1 or -1; the texture is 8 wide, two high: skin colours above, bone colours below */
    static void draw(PoseStack.Pose matrix, VertexConsumer out, Pose pose, int side, int light) {
        Vector3f[] at = joints(pose);
        Vector3f[] verts = new Vector3f[CORNERS.size()];
        for (int i = 0; i < verts.length; i++) {
            Corner c = CORNERS.get(i);
            int[] t = TRI[c.tri];
            Vector3f v = new Vector3f(at[t[0]]).mul(c.a).add(new Vector3f(at[t[1]]).mul(c.b)).add(new Vector3f(at[t[2]]).mul(c.c));
            v.y += (float) Math.sin(v.x * 5 + v.z * 4) * pose.ripple + 0.012F;
            verts[i] = place(v, pose, side);
        }
        for (int[] cell : CELLS) {
            quad(matrix, out, verts[cell[0]], verts[cell[1]], verts[cell[2]], verts[cell[3]], (cell[4] + 0.5F) / 8, 0.25F, light);
        }
        Box box = new Box(matrix, out, pose, side, light);
        // a joint growing out of the back, meeting its twin over the spine
        box.bone(new Vector3f(at[A]).add(-0.09F, 0, 0), new Vector3f(at[A]).add(0.03F, 0, 0), 0.12F, 0.12F, 1, 2);
        box.bone(new Vector3f(at[A]).add(0, -0.08F, 0), at[A], 0.1F, 0.1F, 1, 5);
        box.bone(at[A], at[B], 0.085F, 0.11F, 4, 1);
        box.bone(at[B], at[W], 0.108F, 0.092F, 4, 2);
        int[][] fingers = {{J1, T1}, {J2, T2}, {J3, T3}};
        for (int i = 0; i < 3; i++) {
            Vector3f j = at[fingers[i][0]], t = at[fingers[i][1]];
            box.bone(at[W], j, 0.082F, 0.064F, 4, 3 + i);
            box.bone(j, t, 0.06F, 0.042F, 4, 6 + i);
            // a hooked tip
            Vector3f d = new Vector3f(t).sub(j).normalize();
            Vector3f down = new Vector3f(d).cross(0, 1, 0).normalize();
            if (down.z > 0) {
                down.negate();
            }
            box.bone(new Vector3f(t).sub(new Vector3f(d).mul(0.01F)),
                    new Vector3f(t).add(new Vector3f(d).mul(0.06F)).add(down.mul(0.07F)), 0.036F, 0.022F, 2, 9);
            float w = i == 0 ? 0.09F : 0.085F;
            box.bone(new Vector3f(j).sub(w / 2, 0, 0), new Vector3f(j).add(w / 2, 0, 0), w, w, 1, 4);
        }
        box.bone(new Vector3f(at[W]).sub(0.06F, 0, 0), new Vector3f(at[W]).add(0.06F, 0, 0), 0.12F, 0.12F, 1, 0);
        // the thumb claw
        float a = (pose.a2 - SPREAD.a2) * 0.4F;
        Vector3f c0 = at[W], c1 = turn(-0.03F, 0.14F, a).add(c0), c2 = turn(-0.05F, 0.09F, a).add(c1),
                c3 = turn(0.05F, 0.045F, a).add(c2);
        box.bone(c0, c1, 0.06F, 0.06F, 1, 5);
        box.bone(c1, c2, 0.045F, 0.045F, 1, 6);
        box.bone(c2, c3, 0.03F, 0.03F, 1, 7);
    }

    private record Box(PoseStack.Pose matrix, VertexConsumer out, Pose pose, int side, int light) {
        /** a square beam made of blocks of slightly different shade */
        void bone(Vector3f a, Vector3f b, float w0, float w1, int pieces, int seed) {
            Vector3f along = new Vector3f(b).sub(a);
            Vector3f x = new Vector3f(along).normalize();
            Vector3f y = new Vector3f(0, 1, 0).sub(new Vector3f(x).mul(x.y)).normalize();
            Vector3f z = new Vector3f(x).cross(y);
            for (int i = 0; i < pieces; i++) {
                float w = w0 + (w1 - w0) * i / Math.max(1, pieces - 1);
                Vector3f o = new Vector3f(along).mul((float) i / pieces).add(a);
                Vector3f e = new Vector3f(along).mul(1.02F / pieces).add(o);
                Vector3f[] c = new Vector3f[8];
                for (int k = 0; k < 8; k++) {
                    c[k] = place(new Vector3f((k & 4) == 0 ? o : e)
                            .add(new Vector3f(y).mul((k & 2) == 0 ? -w / 2 : w / 2))
                            .add(new Vector3f(z).mul((k & 1) == 0 ? -w / 2 : w / 2)), pose, side);
                }
                float u = (((seed * 5 + i * 3) % 6) + 0.5F) / 8;
                int[][] faces = {{0, 1, 3, 2}, {4, 6, 7, 5}, {0, 4, 5, 1}, {2, 3, 7, 6}, {0, 2, 6, 4}, {1, 5, 7, 3}};
                for (int[] f : faces) {
                    quad(matrix, out, c[f[0]], c[f[1]], c[f[2]], c[f[3]], u, 0.75F, light);
                }
            }
        }
    }

    private static void quad(PoseStack.Pose matrix, VertexConsumer out, Vector3f a, Vector3f b, Vector3f c, Vector3f d,
                             float u, float v, int light) {
        Vector3f n = new Vector3f(c).sub(a).cross(new Vector3f(d).sub(b)).normalize();
        for (Vector3f p : new Vector3f[]{a, b, c, d}) {
            out.addVertex(matrix, p.x, p.y, p.z).setColor(-1).setUv(u, v).setOverlay(OverlayTexture.NO_OVERLAY)
                    .setLight(light).setNormal(matrix, n.x, n.y, n.z);
        }
    }
}
