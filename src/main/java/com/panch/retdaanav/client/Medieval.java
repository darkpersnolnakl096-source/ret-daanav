package com.panch.retdaanav.client;

import com.panch.retdaanav.RetDaanavMod;
import net.minecraft.client.gui.GuiGraphics;
import net.minecraft.client.renderer.RenderPipelines;
import net.minecraft.resources.Identifier;

/** The shared pieces of the old look: wood, gilded iron, parchment and wax. Painted by tools/gui/paint.py. */
final class Medieval {
    static final int INK = 0xFF1A110A, GOLD = 0xFFC49C44, GOLD_LIGHT = 0xFFF4D680, GOLD_DARK = 0xFF78561E;
    static final int TEXT = 0xFF3B2414, FADED = 0xFF75552F, CREAM = 0xFFFFF0D0;

    static Identifier art(String name) {
        return Identifier.fromNamespaceAndPath(RetDaanavMod.MODID, "textures/gui/medieval/" + name + ".png");
    }

    private static final Identifier PAPER = art("paper"), WOOD = art("wood");

    static void image(GuiGraphics g, String name, int x, int y, int w, int h) {
        g.blit(RenderPipelines.GUI_TEXTURED, art(name), x, y, 0.0F, 0.0F, w, h, w, h);
    }

    /** a heading painted at twice its size, drawn centred on cx */
    static void title(GuiGraphics g, String name, int cx, int y, int w, int h) {
        g.blit(RenderPipelines.GUI_TEXTURED, art(name), cx - w / 4, y, 0.0F, 0.0F, w / 2, h / 2, w, h, w, h);
    }

    static void wood(GuiGraphics g, int x, int y, int w, int h) {
        g.blit(RenderPipelines.GUI_TEXTURED, WOOD, x, y, 0.0F, 0.0F, w, h, 512, 320);
    }

    static void paper(GuiGraphics g, int x, int y, int w, int h) {
        g.blit(RenderPipelines.GUI_TEXTURED, PAPER, x, y, 0.0F, 0.0F, w, h, 512, 320);
    }

    static void outline(GuiGraphics g, int x, int y, int w, int h, int colour) {
        g.fill(x, y, x + w, y + 1, colour);
        g.fill(x, y + h - 1, x + w, y + h, colour);
        g.fill(x, y + 1, x + 1, y + h - 1, colour);
        g.fill(x + w - 1, y + 1, x + w, y + h - 1, colour);
    }

    static void rivet(GuiGraphics g, int x, int y) {
        g.fill(x, y, x + 3, y + 3, INK);
        g.fill(x + 1, y, x + 2, y + 2, GOLD);
        g.fill(x, y + 1, x + 2, y + 2, GOLD);
        g.fill(x + 1, y + 1, x + 2, y + 2, GOLD_LIGHT);
    }

    /** a wooden border of the given thickness around the inside x, y, w, h */
    static void carved(GuiGraphics g, int x, int y, int w, int h, int t) {
        int ox = x - t, oy = y - t, ow = w + t * 2, oh = h + t * 2;
        wood(g, ox, oy, ow, t);
        wood(g, ox, y + h, ow, t);
        wood(g, ox, y, t, h);
        wood(g, x + w, y, t, h);
        outline(g, ox - 1, oy - 1, ow + 2, oh + 2, INK);
        outline(g, ox, oy, ow, oh, GOLD_DARK);
        outline(g, x - 1, y - 1, w + 2, h + 2, GOLD);
        rivet(g, ox, oy);
        rivet(g, ox + ow - 3, oy);
        rivet(g, ox, oy + oh - 3);
        rivet(g, ox + ow - 3, oy + oh - 3);
    }

    /** a scrap of parchment with a dark edge */
    static void note(GuiGraphics g, int x, int y, int w, int h) {
        outline(g, x - 1, y - 1, w + 2, h + 2, INK);
        paper(g, x, y, w, h);
        outline(g, x, y, w, h, 0x66583818);
    }
}
