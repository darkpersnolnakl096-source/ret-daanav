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
import net.minecraft.client.renderer.entity.player.AvatarRenderer;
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
                FLYERS.forEach((id, f) -> step(client, id, f));
            }
        });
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
        // our own flight is known at once; others come from the server
        boolean flying = e == client.player ? client.player.getAbilities().flying : f.flying;
        double dx = e.getX() - e.xo, dz = e.getZ() - e.zo;
        boolean falling = !e.onGround() && !flying && !e.isInWater() && e.getDeltaMovement().y < -0.5;
        float air = flying ? 1 : 0;
        float fast = flying && f.cast < 0 ? Math.min(1, (float) Math.max(0, Math.sqrt(dx * dx + dz * dz) - 0.25) * 3) : 0;
        float open = flying || f.cast >= 0 || falling ? 1 : e.onGround() ? 0 : 0.35F;
        f.open += (open - f.open) * (open > f.open ? 0.28F : 0.16F);
        f.air += (air - f.air) * 0.15F;
        f.fast += (fast - f.fast) * 0.12F;
    }
}
