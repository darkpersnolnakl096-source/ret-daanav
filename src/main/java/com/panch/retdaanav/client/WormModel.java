package com.panch.retdaanav.client;

import com.panch.retdaanav.SandWorm;
import net.minecraft.client.model.geom.ModelPart;

/**
 * The worm's segments all hang off the root. Each pose is a curve, and every segment sits on that curve
 * at its own distance behind the head, so when the head goes into the sand the body follows the same way.
 * Curve coordinates are in model pixels: u is forward, h is height above the resting body line.
 */
public class WormModel extends CreatureModel {
    private static final float DEG = (float) (Math.PI / 180.0);
    private static final int SEGMENTS = 16;
    private static final float START = 28.0F, SPACING = 30.0F;
    private static final float BODY = START + SEGMENTS * SPACING + 50.0F;

    private int head = -1, tail = -1;
    private final int[] segments = new int[SEGMENTS];
    private final int[] jaws = new int[4];

    /** Dive path: distance along it, u, h and slope angle. */
    private static final int STEP = 4, COUNT = 320;
    private static final float[] DIVE_U = new float[COUNT], DIVE_H = new float[COUNT], DIVE_A = new float[COUNT];

    static {
        float u = 0, h = 0;
        for (int i = 0; i < COUNT; i++) {
            float s = i * STEP;
            // rear up a little, then plunge straight down
            float angle = s < 130 ? 32.0F * smooth(s / 130.0F) : s < 470 ? 32.0F - 122.0F * smooth((s - 130.0F) / 340.0F) : -90.0F;
            DIVE_U[i] = u;
            DIVE_H[i] = h;
            DIVE_A[i] = angle * DEG;
            u += STEP * (float) Math.cos(angle * DEG);
            h += STEP * (float) Math.sin(angle * DEG);
        }
    }

    public WormModel(ModelPart root, Geo geo) {
        super(root, geo);
        for (int i = 0; i < parts.length; i++) {
            String name = geo.parts.get(i).get("name").getAsString();
            if (name.equals("head")) head = i;
            if (name.equals("tail")) tail = i;
            if (name.startsWith("segment_")) segments[Integer.parseInt(name.substring(8)) - 1] = i;
            if (name.matches("jaw_[0-3]")) jaws[name.charAt(4) - '0'] = i;
        }
    }

    private static float smooth(float t) {
        t = Math.max(0.0F, Math.min(1.0F, t));
        return t * t * (3.0F - 2.0F * t);
    }

    /** Result of a curve lookup. */
    private record Point(float u, float h, float angle) {
        Point mix(Point o, float t) {
            return new Point(u + (o.u - u) * t, h + (o.h - h) * t, angle + (o.angle - angle) * t);
        }
    }

    private static Point dive(float s) {
        if (s <= 0) return new Point(s, 0, 0);
        float at = Math.min(COUNT - 1.001F, s / STEP);
        int i = (int) at;
        float t = at - i;
        return new Point(DIVE_U[i] + (DIVE_U[i + 1] - DIVE_U[i]) * t, DIVE_H[i] + (DIVE_H[i + 1] - DIVE_H[i]) * t,
                DIVE_A[i] + (DIVE_A[i + 1] - DIVE_A[i]) * t);
    }

    /** Crawling (rear 0) or reared up to strike (rear 1); b is the distance behind the head. */
    private static Point ground(float b, float rear) {
        float length = 280.0F, top = 170.0F * rear;
        if (b >= length) return new Point(-b, 0, 0);
        float x = (float) Math.PI * Math.max(0.0F, b) / length;
        float h = top * 0.5F * (1.0F + (float) Math.cos(x));
        float slope = top * 0.5F * (float) (Math.PI / length * Math.sin(x));
        // pull the body in a bit so the raised neck does not stretch
        float squeeze = 0.25F * rear * (length - b);
        return new Point(-b - squeeze * 0.4F, h, (float) Math.atan(slope));
    }

    /** Coming out of the sand: straight up from below, then arching over towards the front. */
    private static Point erupt(float travelled, float b) {
        float s = travelled - b;          // position along the path, 0 = ground level
        if (s <= 0) return new Point(-110.0F, s, 90.0F * DEG);
        float radius = 180.0F, arc = radius * (float) Math.PI / 2.0F;
        if (s < arc) {
            float a = s / radius;
            return new Point(-110.0F + radius * (1.0F - (float) Math.cos(a)), radius * (float) Math.sin(a), 90.0F * DEG - a);
        }
        return new Point(-110.0F + radius + (s - arc), radius, 0);
    }

    private Point pose(CreatureState state, float b) {
        float t = state.phaseTime;
        switch (state.phase) {
            case SandWorm.DIVE -> {
                float travel = (BODY + 650.0F) * Math.min(1.0F, t / SandWorm.DIVE_TICKS);
                Point p = dive(travel - b);
                float from = state.previousPhase == SandWorm.ATTACK || state.previousPhase == SandWorm.ERUPT ? 1.0F : 0.0F;
                return ground(b, from).mix(p, smooth(t / 10.0F));
            }
            case SandWorm.ERUPT -> {
                float travel = 420.0F * smooth(t / (SandWorm.ERUPT_TICKS * 0.8F));
                Point p = erupt(travel, b);
                return p.mix(ground(b, 1.0F), smooth((t - SandWorm.ERUPT_TICKS * 0.6F) / (SandWorm.ERUPT_TICKS * 0.4F)));
            }
            case SandWorm.ATTACK -> {
                float rear = state.previousPhase == SandWorm.ERUPT || state.previousPhase == SandWorm.ROAR ? 1.0F : smooth(t / 20.0F);
                // every bite: pull back, then slam the head down and forward
                float at = t % 25.0F;
                float back = smooth((at - 2.0F) / 6.0F) * (1.0F - smooth((at - 9.0F) / 3.0F));
                float slam = smooth((at - 9.0F) / 4.0F) * (1.0F - smooth((at - 15.0F) / 8.0F));
                Point p = ground(b, rear * (1.0F + 0.18F * back - 0.75F * slam));
                float reach = Math.max(0.0F, 1.0F - b / 220.0F);
                return new Point(p.u() + (55.0F * slam - 20.0F * back) * reach, p.h(), p.angle() - 0.25F * slam * reach);
            }
            case SandWorm.ROAR -> {
                float up = smooth(t / 16.0F);
                Point p = ground(b, up * 1.12F + 0.12F * (1.0F - up));
                // shudder along the neck while screaming
                float shake = up * Math.max(0.0F, 1.0F - b / 200.0F) * (float) Math.sin(t * 2.4F + b * 0.05F);
                return new Point(p.u() + 5.0F * shake, p.h() + 3.0F * shake, p.angle() + 0.06F * shake);
            }
            case SandWorm.SLAM -> {
                // up, hang, then down like a falling tree
                float up = smooth(t / 20.0F);
                float fall = smooth((t - (SandWorm.SLAM_HIT - 6.0F)) / 6.0F);
                float rise = smooth((t - 46.0F) / 14.0F);
                Point p = ground(b, (0.12F + 1.23F * up) * (1.0F - fall) + 0.12F * rise * fall);
                float reach = Math.max(0.0F, 1.0F - b / 300.0F);
                float thud = t > SandWorm.SLAM_HIT ? (float) Math.sin((t - SandWorm.SLAM_HIT) * 1.6F - b * 0.03F)
                        * Math.max(0.0F, 1.0F - (t - SandWorm.SLAM_HIT) / 14.0F) : 0.0F;
                return new Point(p.u() + 80.0F * fall * (1.0F - rise) * reach, p.h() + 9.0F * Math.abs(thud), p.angle());
            }
            case SandWorm.SPIT -> {
                float up = smooth(t / 18.0F) * (1.0F - smooth((t - 44.0F) / 12.0F));
                float pull = smooth((t - 6.0F) / 12.0F) * (1.0F - smooth((t - 20.0F) / 3.0F));
                float blow = smooth((t - 20.0F) / 3.0F) * (1.0F - smooth((t - 40.0F) / 8.0F));
                Point p = ground(b, 0.12F + 0.75F * up);
                float reach = Math.max(0.0F, 1.0F - b / 240.0F);
                float shake = blow * reach * (float) Math.sin(t * 3.1F + b * 0.08F);
                return new Point(p.u() + (45.0F * blow - 45.0F * pull) * reach + 4.0F * shake, p.h() + 3.0F * shake,
                        p.angle() - 0.2F * blow * reach + 0.3F * pull * reach);
            }
            case SandWorm.SUCK -> {
                float in = smooth(t / 14.0F) * (1.0F - smooth((t - 70.0F) / 10.0F));
                Point p = ground(b, 0.12F + 0.22F * in);
                float reach = Math.max(0.0F, 1.0F - b / 260.0F);
                float gulp = in * (float) Math.sin(t * 0.9F - b * 0.04F);
                return new Point(p.u() + 30.0F * in * reach, p.h() + 7.0F * gulp * Math.min(1.0F, b / 90.0F), p.angle() - 0.12F * in * reach);
            }
            default -> {
                float down = state.previousPhase == SandWorm.ATTACK || state.previousPhase == SandWorm.ERUPT
                        ? 1.0F - smooth(t / 20.0F) : 0.0F;
                return ground(b, down * 0.9F + 0.12F);
            }
        }
    }

    private void place(CreatureState state, int index, float restZ, float middle) {
        ModelPart part = parts[index];
        float b = restZ + middle;
        Point p = pose(state, b);
        // step from the middle of the piece back to its front, which is where its pivot is
        // death: wild coiling, then the whole body slumps under the sand
        float dying = state.deathTime;
        if (dying > 0) {
            float thrash = smooth(dying / 6.0F) * (1.0F - smooth((dying - 24.0F) / 18.0F));
            float sink = smooth((dying - 30.0F - b * 0.04F) / 24.0F);
            float wild = (float) Math.sin(dying * 0.55F - b * 0.025F);
            part.x += 55.0F * thrash * (float) Math.cos(dying * 0.45F - b * 0.02F) * Math.min(1.0F, b / 60.0F + 0.4F);
            p = new Point(p.u(), p.h() + 75.0F * thrash * Math.max(0.0F, wild) - 120.0F * sink, p.angle() + 0.35F * thrash * wild);
        }
        float u = p.u() + middle * (float) Math.cos(p.angle());
        float h = p.h() + middle * (float) Math.sin(p.angle());
        float wave = state.ageInTicks * 0.12F - b * 0.022F;
        float calm = state.phase == SandWorm.DIVE || state.phase == SandWorm.ERUPT ? 0.3F : 1.0F;
        float side = 12.0F * calm * Math.min(1.0F, b / 120.0F);
        part.x += side * (float) Math.sin(wave);
        part.y -= h + 3.0F * calm * (float) Math.sin(wave * 1.3F);
        part.z += -u - restZ;
        part.xRot -= p.angle();
        part.yRot -= (float) Math.atan(side * 0.022F * Math.cos(wave));
    }

    @Override
    public void setupAnim(CreatureState state) {
        super.setupAnim(state);
        this.root.visible = state.phase != SandWorm.UNDER;
        place(state, head, 0.0F, 0.0F);
        for (int i = 0; i < SEGMENTS; i++) {
            place(state, segments[i], START + i * SPACING, SPACING * 0.5F);
        }
        place(state, tail, START + SEGMENTS * SPACING, 12.0F);
        float speed = state.phase == SandWorm.ATTACK ? 0.25F : state.phase == SandWorm.ERUPT ? 0.15F : 0.07F;
        float open = 0.5F - 0.5F * (float) Math.cos(state.ageInTicks * speed * (float) Math.PI);
        if (state.phase == SandWorm.SUCK) open = 1.7F + 0.15F * (float) Math.sin(state.ageInTicks * 1.3F);
        if (state.phase == SandWorm.SPIT) open = 0.2F + 1.5F * smooth((state.phaseTime - 18.0F) / 4.0F);
        if (state.phase == SandWorm.SLAM) open = 1.5F * smooth(state.phaseTime / 16.0F) * (1.0F - smooth((state.phaseTime - 30.0F) / 3.0F));
        if (state.deathTime > 0) open = 1.6F * (1.0F - smooth((state.deathTime - 35.0F) / 20.0F));
        if (state.phase == SandWorm.DIVE) open = 1.0F - smooth(state.phaseTime / 20.0F) * 0.7F;
        if (state.phase == SandWorm.ROAR) open = 1.6F * smooth((state.phaseTime - 6.0F) / 8.0F);
        for (int jaw : jaws) {
            parts[jaw].xRot += 32.0F * open * DEG;
        }
    }
}
