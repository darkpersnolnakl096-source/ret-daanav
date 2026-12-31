package com.panch.retdaanav.client;

import com.mojang.blaze3d.platform.InputConstants;
import com.panch.retdaanav.Powers;
import com.panch.retdaanav.RetDaanavMod;
import net.fabricmc.fabric.api.client.event.lifecycle.v1.ClientTickEvents;
import net.fabricmc.fabric.api.client.keybinding.v1.KeyBindingHelper;
import net.fabricmc.fabric.api.client.networking.v1.ClientPlayNetworking;
import net.fabricmc.fabric.api.client.rendering.v1.EntityRendererRegistry;
import net.fabricmc.fabric.api.client.rendering.v1.LivingEntityFeatureRendererRegistrationCallback;
import net.minecraft.client.KeyMapping;
import net.minecraft.client.Minecraft;
import net.minecraft.client.player.LocalPlayer;
import net.minecraft.client.renderer.entity.player.AvatarRenderer;
import net.minecraft.sounds.SoundEvents;
import net.minecraft.world.phys.Vec3;
import net.minecraft.resources.Identifier;
import net.minecraft.world.entity.Entity;
import org.lwjgl.glfw.GLFW;

import java.util.HashMap;
import java.util.Map;

/** Keys, and what this client knows about everyone's wings. */
public final class PowersClient {
    /** one player's wings as they are being animated */
    public static final class Flyer {
        boolean wings, flying;
        int cast = -1, idle;
        float open, openO, air, airO, fast, fastO;
        int flap = 100;
        boolean glide;

        /** ticks since the last hard beat */
        public float flap(float partial) {
            return flap + partial;
        }

        public float cast(float partial) {
            return cast < 0 ? -1 : cast + partial;
        }

        public float open(float partial) {
            return openO + (open - openO) * partial;
        }

        public float air(float partial) {
            return airO + (air - airO) * partial;
        }

        public float fast(float partial) {
            return fastO + (fast - fastO) * partial;
        }

        public boolean wings() {
            return wings;
        }
    }

    private static final Map<Integer, Flyer> FLYERS = new HashMap<>();

    /** the wings' strength: beating uses it, the ground gives it back */
    public static float stamina = 100;
    private static boolean jumpWas;
    private static int airTicks;

    /** how fast the glider is going, 0 to 1: drives the view and the wind */
    public static float rush;

    public static Flyer get(int entity) {
        return FLYERS.get(entity);
    }

    public static void register() {
        KeyMapping.Category category = KeyMapping.Category.register(
                Identifier.fromNamespaceAndPath(RetDaanavMod.MODID, "powers"));
        KeyMapping wings = KeyBindingHelper.registerKeyBinding(new KeyMapping("key.retdaanav.wings",
                InputConstants.Type.KEYSYM, GLFW.GLFW_KEY_V, category));
        KeyMapping storm = KeyBindingHelper.registerKeyBinding(new KeyMapping("key.retdaanav.featherstorm",
                InputConstants.Type.KEYSYM, GLFW.GLFW_KEY_G, category));
        ClientPlayNetworking.registerGlobalReceiver(Powers.Sync.TYPE, (sync, context) -> {
            Flyer f = FLYERS.computeIfAbsent(sync.entity(), id -> new Flyer());
            f.wings = sync.wings();
            f.flying = sync.flying();
            f.cast = sync.cast();
        });
        ClientTickEvents.END_CLIENT_TICK.register(client -> {
            while (wings.consumeClick()) {
                press(client, Powers.TOGGLE);
            }
            while (storm.consumeClick()) {
                press(client, Powers.STORM);
            }
            if (client.level == null) {
                FLYERS.clear();
            } else if (!client.isPaused()) {
                if (client.player != null) {
                    fly(client, client.player);
                }
                FLYERS.forEach((id, f) -> step(client, id, f));
            }
        });
        FlightView.register();
        EntityRendererRegistry.register(RetDaanavMod.FEATHER, FeatherRenderer::new);
        LivingEntityFeatureRendererRegistrationCallback.EVENT.register((type, renderer, helper, context) -> {
            if (renderer instanceof AvatarRenderer<?> player) {
                helper.register(new WingLayer(player));
            }
        });
    }

    private static void press(Minecraft client, int what) {
        if (client.player != null && client.screen == null) {
            ClientPlayNetworking.send(new Powers.Press(what));
        }
    }

    /**
     * Flight with weight: a second press of jump beats the wings, holding it glides. Looking down dives and
     * gathers speed; pulling up turns the speed back into height.
     */
    private static void fly(Minecraft client, LocalPlayer p) {
        Flyer f = FLYERS.computeIfAbsent(p.getId(), id -> new Flyer());
        boolean jump = client.options.keyJump.isDown() && client.screen == null;
        boolean ground = p.onGround();
        airTicks = ground ? 0 : airTicks + 1;
        if (ground) {
            stamina = Math.min(100, stamina + 2);
        }
        boolean can = f.wings && !ground && !p.getAbilities().flying && !p.isCreative() && !p.isSpectator()
                && !p.isInWater() && !p.isPassenger() && !p.onClimbable() && !p.isFallFlying();
        boolean glide = false;
        Vec3 v = p.getDeltaMovement();
        double yaw = Math.toRadians(p.getYRot());
        Vec3 ahead = new Vec3(-Math.sin(yaw), 0, Math.cos(yaw));
        double speed = Math.sqrt(v.x * v.x + v.z * v.z);
        if (can && jump && !jumpWas && airTicks > 3 && stamina >= 14) {
            stamina -= 14;
            f.flap = 0;
            p.setDeltaMovement(v.x + ahead.x * 0.24, Math.max(v.y, 0) * 0.3 + 0.66, v.z + ahead.z * 0.24);
            ClientPlayNetworking.send(new Powers.Press(Powers.FLAP));
            p.playSound(SoundEvents.ENDER_DRAGON_FLAP, 0.6F, 1.5F);
        } else if (can && jump && (f.glide || v.y < 0)) {
            glide = true;
            float pitch = p.getXRot();
            // while gliding, what we read back has already had a tick of gravity and drag: undo them, or the
            // glide would sink three times faster than meant
            double vy = f.glide ? v.y / 0.98 + 0.08 : v.y;
            double pace = Math.max(f.glide ? speed / 0.91 : speed, 0.18);
            if (pitch > 12) {
                double dive = (pitch - 12) / 78;
                vy += (-0.14 - 1.05 * dive - vy) * 0.12;
                pace = Math.min(1.5, pace + 0.055 * dive);
            } else {
                // with no strength left the wings sink faster
                vy += ((stamina > 0 ? -0.12 : -0.28) - vy) * 0.22;
                pace += (0.46 - pace) * 0.025;
                if (pitch < -8 && pace > 0.6) {
                    vy += 0.11;
                    pace -= 0.028;
                }
            }
            stamina = Math.max(0, stamina - 0.12F);
            // the body turns faster than its weight
            double ox = f.glide ? v.x / 0.91 : v.x, oz = f.glide ? v.z / 0.91 : v.z;
            double vx = ox + (ahead.x * pace - ox) * 0.14, vz = oz + (ahead.z * pace - oz) * 0.14;
            p.setDeltaMovement(vx, vy, vz);
            if (p.tickCount % 28 == 0) {
                p.playSound(SoundEvents.ELYTRA_FLYING, 0.12F * (float) Math.min(1, pace), 1.2F);
            }
        }
        jumpWas = jump;
        if (glide != f.glide) {
            f.glide = glide;
            ClientPlayNetworking.send(new Powers.Press(glide ? Powers.GLIDE : Powers.GLIDE_END));
        }
        float target = !ground && f.wings ? (float) Math.max(0, Math.min(1, (p.getDeltaMovement().length() - 0.4) / 0.8)) : 0;
        rush += (target - rush) * 0.12F;
        // the head dips as the wings bite the air, and comes back
        if (f.flap < 3) {
            p.setXRot(p.getXRot() + 1.2F);
        } else if (f.flap < 9) {
            p.setXRot(p.getXRot() - 0.6F);
        }
    }

    private static void step(Minecraft client, int id, Flyer f) {
        f.openO = f.open;
        f.airO = f.air;
        f.fastO = f.fast;
        Entity e = client.level.getEntity(id);
        if (e == null) {
            return;
        }
        if (f.cast >= 0 && f.cast < Powers.CAST_TICKS) {
            f.cast++;
        }
        f.flap = Math.min(100, f.flap + 1);
        // our own flight is known at once; others come from the server
        boolean flying = e == client.player
                ? client.player.getAbilities().flying || f.glide || f.flap < 16 && !e.onGround()
                : f.flying && !e.onGround();
        double dx = e.getX() - e.xo, dz = e.getZ() - e.zo;
        boolean falling = !e.onGround() && !flying && !e.isInWater() && e.getDeltaMovement().y < -0.5;
        float air = flying ? 1 : 0;
        float fast = flying && f.cast < 0 ? Math.min(1, (float) Math.max(0, Math.sqrt(dx * dx + dz * dz) - 0.25) * 2.2F) : 0;
        if (f.glide) {
            fast = Math.max(fast, 0.55F); // gliding lies on the air
        }
        float open = flying || f.cast >= 0 || falling ? 1 : e.onGround() ? 0 : 0.35F;
        f.open += (open - f.open) * (open > f.open ? 0.4F : 0.14F);
        f.air += (air - f.air) * 0.15F;
        f.fast += (fast - f.fast) * 0.12F;
    }
}
