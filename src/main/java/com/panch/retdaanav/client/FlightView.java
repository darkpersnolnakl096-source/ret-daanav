package com.panch.retdaanav.client;

import com.panch.retdaanav.RetDaanavMod;
import net.fabricmc.fabric.api.client.rendering.v1.hud.HudElementRegistry;
import net.fabricmc.fabric.api.client.rendering.v1.hud.VanillaHudElements;
import net.minecraft.client.Minecraft;
import net.minecraft.client.gui.GuiGraphics;
import net.minecraft.client.renderer.RenderPipelines;
import net.minecraft.resources.Identifier;

/** What flying looks like from one's own eyes: the wings at the edges of the view, and the wind. */
final class FlightView {
    private static final Identifier RIGHT = Identifier.fromNamespaceAndPath(RetDaanavMod.MODID, "textures/gui/wing_right.png");
    private static final Identifier LEFT = Identifier.fromNamespaceAndPath(RetDaanavMod.MODID, "textures/gui/wing_left.png");
    private static final int PIXELS = 96;

    static void register() {
        HudElementRegistry.attachElementBefore(VanillaHudElements.MISC_OVERLAYS,
                Identifier.fromNamespaceAndPath(RetDaanavMod.MODID, "flight_view"), (g, delta) -> {
                    Minecraft client = Minecraft.getInstance();
                    if (client.player == null || client.options.hideGui || !client.options.getCameraType().isFirstPerson()) {
                        return;
                    }
                    PowersClient.Flyer f = PowersClient.get(client.player.getId());
                    if (f == null || !f.wings()) {
                        return;
                    }
                    float partial = delta.getGameTimeDeltaPartialTick(false);
                    float time = client.player.tickCount + partial;
                    wind(g, time, PowersClient.rush);
                    wings(g, f, partial, time);
                });
    }

    private static void wings(GuiGraphics g, PowersClient.Flyer f, float partial, float time) {
        float air = f.air(partial);
        if (air < 0.05F) {
            return;
        }
        // +1 wings high, -1 low
        float beat = f.flap(partial);
        float stroke = beat < 18 ? WingRig.stroke(beat / 18 * WingRig.PERIOD) * Math.min(1, (18 - beat) / 6)
                : 0.12F * (float) Math.sin(time * 0.22F);
        float size = g.guiHeight() * 0.62F / PIXELS;
        float hide = (1 - air) * PIXELS * 0.7F;
        float rise = -stroke * g.guiHeight() * 0.14F;
        for (int side = -1; side <= 1; side += 2) {
            g.pose().pushMatrix();
            // pivot: the wing's root, just outside the screen
            g.pose().translate(g.guiWidth() / 2.0F + side * (g.guiWidth() / 2.0F + 6), g.guiHeight() * 0.66F + rise * 0.4F);
            g.pose().rotate(side * stroke * 0.5F);
            g.pose().scale(size, size);
            if (side > 0) {
                g.blit(RenderPipelines.GUI_TEXTURED, RIGHT, (int) (-PIXELS * 0.82F + hide), -PIXELS * 3 / 4, 0.0F, 0.0F,
                        PIXELS, PIXELS, PIXELS, PIXELS);
            } else {
                g.blit(RenderPipelines.GUI_TEXTURED, LEFT, (int) (-PIXELS * 0.18F - hide), -PIXELS * 3 / 4, 0.0F, 0.0F,
                        PIXELS, PIXELS, PIXELS, PIXELS);
            }
            g.pose().popMatrix();
        }
    }

    /** thin lines streaming out past the eyes */
    private static void wind(GuiGraphics g, float time, float rush) {
        if (rush < 0.08F) {
            return;
        }
        float reach = (float) Math.hypot(g.guiWidth(), g.guiHeight()) / 2;
        for (int i = 0; i < 28; i++) {
            float phase = (i * 0.618F + time * (0.07F + (i % 5) * 0.012F)) % 1.0F;
            float from = reach * (0.45F + 0.6F * phase);
            int length = (int) (reach * 0.16F * rush * (0.5F + phase));
            int alpha = (int) (150 * rush * Math.min(1, phase * 3));
            g.pose().pushMatrix();
            g.pose().translate(g.guiWidth() / 2.0F, g.guiHeight() / 2.0F);
            g.pose().rotate(i * 2.39996F);
            g.fill((int) from, 0, (int) from + length, 1, alpha << 24 | 0xF2F6FF);
            g.pose().popMatrix();
        }
    }
}
