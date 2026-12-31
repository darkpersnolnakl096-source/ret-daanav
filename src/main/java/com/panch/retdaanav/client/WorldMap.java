package com.panch.retdaanav.client;

import com.mojang.blaze3d.platform.InputConstants;
import com.panch.retdaanav.Creature;
import com.panch.retdaanav.RetDaanavMod;
import com.panch.retdaanav.SandWorm;
import net.fabricmc.fabric.api.client.event.lifecycle.v1.ClientTickEvents;
import net.fabricmc.fabric.api.client.keybinding.v1.KeyBindingHelper;
import net.fabricmc.fabric.api.client.rendering.v1.hud.HudElementRegistry;
import net.minecraft.client.KeyMapping;
import net.minecraft.client.Minecraft;
import net.minecraft.client.gui.Font;
import net.minecraft.client.gui.GuiGraphics;
import net.minecraft.client.renderer.RenderPipelines;
import net.minecraft.resources.Identifier;
import net.minecraft.world.entity.Entity;
import net.minecraft.world.level.Level;
import org.lwjgl.glfw.GLFW;

import java.util.List;

/** The corner map and the full map (keys M and N) of the hand-built world. Client side only. */
public final class WorldMap {
    /** The picture covers -5000..5000 both ways, five blocks to a pixel. */
    static final int PIXELS = 2000;
    static final float BLOCKS = 5.0F;
    private static final Identifier PICTURE = Identifier.fromNamespaceAndPath(RetDaanavMod.MODID, "textures/gui/worldmap.png");
    private static final int SEA = 0xFF163A6B, SIZE = 104;

    enum Kind { VILLAGE, MINE, BOSS }

    record Mark(String name, int x, int z, Kind kind) {
    }

    static final List<Mark> MARKS = List.of(
            new Mark("Firstlight", 314, 1356, Kind.VILLAGE), new Mark("Sunhold", 120, -900, Kind.VILLAGE),
            new Mark("Frostpeak", -750, -3390, Kind.VILLAGE), new Mark("Sandreach", -3278, 400, Kind.VILLAGE),
            new Mark("Wildwood", 3396, -82, Kind.VILLAGE), new Mark("Saltport", -112, 2568, Kind.VILLAGE),
            new Mark("Deepmere", -300, 2720, Kind.VILLAGE),
            new Mark("Gufa", 384, 1468, Kind.MINE), new Mark("Gufa", 2, -728, Kind.MINE),
            new Mark("Gufa", -848, -3470, Kind.MINE), new Mark("Gufa", -3468, 404, Kind.MINE),
            new Mark("Gufa", 3462, 2, Kind.MINE), new Mark("Gufa", 58, 2632, Kind.MINE),
            new Mark("Gufa", -306, 2824, Kind.MINE),
            new Mark("Dragon", 2900, -2995, Kind.BOSS), new Mark("Leviathan", -800, 3900, Kind.BOSS),
            new Mark("Sandworm", -3000, -900, Kind.BOSS), new Mark("Hollow King", -4500, 4400, Kind.BOSS));

    /** Corner map: close, far, hidden. */
    private static int mode;
    private static KeyMapping open, zoom;

    public static void register() {
        KeyMapping.Category category = KeyMapping.Category.register(
                Identifier.fromNamespaceAndPath(RetDaanavMod.MODID, "map"));
        open = KeyBindingHelper.registerKeyBinding(new KeyMapping("key.retdaanav.map",
                InputConstants.Type.KEYSYM, GLFW.GLFW_KEY_M, category));
        zoom = KeyBindingHelper.registerKeyBinding(new KeyMapping("key.retdaanav.map_zoom",
                InputConstants.Type.KEYSYM, GLFW.GLFW_KEY_N, category));
        ClientTickEvents.END_CLIENT_TICK.register(client -> {
            while (open.consumeClick()) {
                if (client.player != null && client.screen == null) {
                    client.setScreen(new MapScreen(open));
                }
            }
            while (zoom.consumeClick()) {
                mode = (mode + 1) % 3;
            }
        });
        HudElementRegistry.addLast(Identifier.fromNamespaceAndPath(RetDaanavMod.MODID, "minimap"),
                (graphics, delta) -> corner(graphics));
    }

    private static void corner(GuiGraphics g) {
        Minecraft client = Minecraft.getInstance();
        if (mode == 2 || client.player == null || client.level == null || client.options.hideGui
                || client.screen instanceof MapScreen || client.getDebugOverlay().showDebugScreen()
                || client.level.dimension() != Level.OVERWORLD) {
            return;
        }
        double px = client.player.getX(), pz = client.player.getZ();
        float perBlock = SIZE / (mode == 0 ? 600.0F : 2400.0F);
        int x = 8, y = 8;
        float cx = x + SIZE / 2.0F, cy = y + SIZE / 2.0F;
        g.enableScissor(x, y, x + SIZE, y + SIZE);
        picture(g, cx, cy, px, pz, perBlock);
        for (Mark mark : MARKS) {
            float mx = cx + (float) (mark.x() - px) * perBlock, my = cy + (float) (mark.z() - pz) * perBlock;
            // villages and bosses that are off the edge wait on the rim, so that there is always a way to go
            if (mark.kind() != Kind.MINE) {
                mx = Math.max(x + 3, Math.min(x + SIZE - 4, mx));
                my = Math.max(y + 3, Math.min(y + SIZE - 4, my));
            }
            icon(g, mark.kind(), Math.round(mx), Math.round(my));
        }
        creatures(g, client, cx, cy, px, pz, perBlock);
        arrow(g, cx, cy, client.player.getYRot());
        g.disableScissor();
        Font font = client.font;
        Medieval.carved(g, x, y, SIZE, SIZE, 5);
        // the north mark sits in the upper beam
        g.fill((int) cx - 6, y - 7, (int) cx + 7, y + 4, Medieval.INK);
        Medieval.outline(g, (int) cx - 5, y - 6, 11, 9, Medieval.GOLD);
        g.drawCenteredString(font, "N", (int) cx + 1, y - 5, Medieval.CREAM);
        Mark near = null;
        for (Mark mark : MARKS) {
            if (mark.kind() != Kind.MINE && (near == null || away(mark, px, pz) < away(near, px, pz))) {
                near = mark;
            }
        }
        String where = (int) Math.floor(px) + " " + client.player.getBlockY() + " " + (int) Math.floor(pz);
        String next = near.name() + " " + (int) away(near, px, pz) + "m";
        Medieval.note(g, x - 5, y + SIZE + 9, SIZE + 10, 23);
        g.drawString(font, where, (int) cx - font.width(where) / 2, y + SIZE + 12, Medieval.TEXT, false);
        g.drawString(font, next, (int) cx - font.width(next) / 2, y + SIZE + 22, 0xFF8A2A14, false);
    }

    static double away(Mark mark, double x, double z) {
        return Math.hypot(mark.x() - x, mark.z() - z);
    }

    /** The world picture, placed so that block (atX, atZ) lands on (cx, cy). The caller clips it. */
    static void picture(GuiGraphics g, float cx, float cy, double atX, double atZ, float perBlock) {
        g.fill(0, 0, g.guiWidth(), g.guiHeight(), SEA);
        float scale = perBlock * BLOCKS;
        g.pose().pushMatrix();
        g.pose().translate(cx - (float) (atX + 5000) * perBlock, cy - (float) (atZ + 5000) * perBlock);
        g.pose().scale(scale, scale);
        g.blit(RenderPipelines.GUI_TEXTURED, PICTURE, 0, 0, 0.0F, 0.0F, PIXELS, PIXELS, PIXELS, PIXELS);
        g.pose().popMatrix();
    }

    static void icon(GuiGraphics g, Kind kind, int x, int y) {
        if (kind == Kind.VILLAGE) {
            g.fill(x - 3, y - 3, x + 4, y + 4, 0xFF1B1410);
            g.fill(x - 2, y - 2, x + 3, y + 3, 0xFFFFF2C8);
        } else if (kind == Kind.MINE) {
            g.fill(x - 3, y - 2, x + 4, y + 3, 0xFFE8C97A);
            g.fill(x - 1, y - 1, x + 2, y + 3, 0xFF1B1410);
        } else {
            for (int i = -4; i <= 4; i++) {
                int w = 4 - Math.abs(i);
                g.fill(x - w, y + i, x + w + 1, y + i + 1, Math.abs(i) == 4 ? 0xFF1B1410 : 0xFFE0342A);
            }
        }
    }

    /** Great beasts that are really there right now, as small red dots. */
    static void creatures(GuiGraphics g, Minecraft client, float cx, float cy, double atX, double atZ, float perBlock) {
        for (Entity e : client.level.entitiesForRendering()) {
            if (e instanceof SandWorm || e instanceof Creature && e.getBbWidth() > 3) {
                int x = Math.round(cx + (float) (e.getX() - atX) * perBlock);
                int y = Math.round(cy + (float) (e.getZ() - atZ) * perBlock);
                g.fill(x - 2, y - 2, x + 2, y + 2, 0xFFFF2020);
            }
        }
    }

    /** The player: an arrow that points where they look. North is up on the map. */
    static void arrow(GuiGraphics g, float x, float y, float yaw) {
        g.pose().pushMatrix();
        g.pose().translate(x, y);
        g.pose().rotate((float) Math.toRadians(yaw + 180.0F));
        for (int i = 0; i < 10; i++) {
            int half = i / 2 + 1;
            g.fill(-half, i - 6, half, i - 5, 0xFF1B1410);
        }
        for (int i = 1; i < 9; i++) {
            int half = i / 2;
            g.fill(-half, i - 6, half, i - 5, 0xFFFFFFFF);
        }
        g.pose().popMatrix();
    }
}
