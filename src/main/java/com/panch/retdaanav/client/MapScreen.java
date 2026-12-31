package com.panch.retdaanav.client;

import net.minecraft.client.KeyMapping;
import net.minecraft.client.gui.GuiGraphics;
import net.minecraft.client.gui.screens.Screen;
import net.minecraft.client.input.KeyEvent;
import net.minecraft.client.input.MouseButtonEvent;
import net.minecraft.network.chat.Component;

/** The whole world at once: wheel to zoom, drag to move. */
public final class MapScreen extends Screen {
    private final KeyMapping key;
    private double atX, atZ;
    private float zoom = 1.0F;

    public MapScreen(KeyMapping key) {
        super(Component.literal("Dragonreach"));
        this.key = key;
    }

    private float perBlock() {
        return (Math.min(this.width, this.height) - 56) / 10000.0F * this.zoom;
    }

    private int cx() {
        return this.width / 2;
    }

    @Override
    public void render(GuiGraphics g, int mouseX, int mouseY, float partial) {
        float per = perBlock();
        float cx = this.width / 2.0F, cy = this.height / 2.0F - 6;
        WorldMap.picture(g, cx, cy, this.atX, this.atZ, per);
        for (WorldMap.Mark mark : WorldMap.MARKS) {
            if (mark.kind() == WorldMap.Kind.MINE && this.zoom < 3) {
                continue; // too crowded from high up
            }
            int x = Math.round(cx + (float) (mark.x() - this.atX) * per);
            int y = Math.round(cy + (float) (mark.z() - this.atZ) * per);
            WorldMap.icon(g, mark.kind(), x, y);
            int colour = mark.kind() == WorldMap.Kind.BOSS ? 0xFFFF8A7A : 0xFFFFFFFF;
            if (mark.name().equals("Saltport")) {
                // Firstlight above it and Deepmere below: this one is named to the side
                g.drawString(this.font, mark.name(), x + 7, y - 4, colour, true);
            } else {
                // up close a village is named above itself, clear of its mine
                int lift = mark.kind() == WorldMap.Kind.VILLAGE && this.zoom >= 3 ? -13 : 6;
                g.drawCenteredString(this.font, mark.name(), x, y + lift, colour);
            }
        }
        WorldMap.creatures(g, this.minecraft, cx, cy, this.atX, this.atZ, per);
        var player = this.minecraft.player;
        WorldMap.arrow(g, cx + (float) (player.getX() - this.atX) * per,
                cy + (float) (player.getZ() - this.atZ) * per, player.getYRot());

        int wx = Math.round((float) (this.atX + (mouseX - cx) / per));
        int wz = Math.round((float) (this.atZ + (mouseY - cy) / per));
        // framed like an old chart: a beam all round, the name on a banner, the bearings on a scroll below
        Medieval.carved(g, 8, 8, this.width - 16, this.height - 16, 8);
        g.fill(cx() - 66, 2, cx() + 66, 25, Medieval.INK);
        Medieval.wood(g, cx() - 64, 4, 128, 19);
        Medieval.outline(g, cx() - 63, 5, 126, 17, Medieval.GOLD);
        Medieval.title(g, "title_map", cx(), 7, 230, 26);
        String text = "You " + player.getBlockX() + " " + player.getBlockZ() + "    Pointer " + wx + " " + wz
                + "    scroll: zoom, drag: move";
        int tw = this.font.width(text) + 16;
        Medieval.note(g, cx() - tw / 2, this.height - 22, tw, 14);
        g.drawString(this.font, text, cx() - this.font.width(text) / 2, this.height - 19, Medieval.TEXT, false);
        super.render(g, mouseX, mouseY, partial);
    }

    @Override
    public boolean mouseScrolled(double mouseX, double mouseY, double sideways, double amount) {
        float before = perBlock();
        double x = this.atX + (mouseX - this.width / 2.0) / before, z = this.atZ + (mouseY - this.height / 2.0 + 6) / before;
        this.zoom = Math.max(1.0F, Math.min(16.0F, this.zoom * (amount > 0 ? 1.3F : 1 / 1.3F)));
        float after = perBlock();
        // what was under the mouse stays under the mouse
        this.atX = x - (mouseX - this.width / 2.0) / after;
        this.atZ = z - (mouseY - this.height / 2.0 + 6) / after;
        return true;
    }

    @Override
    public boolean mouseDragged(MouseButtonEvent event, double dx, double dy) {
        this.atX = Math.max(-5000, Math.min(5000, this.atX - dx / perBlock()));
        this.atZ = Math.max(-5000, Math.min(5000, this.atZ - dy / perBlock()));
        return true;
    }

    @Override
    public boolean keyPressed(KeyEvent event) {
        if (this.key.matches(event)) {
            onClose();
            return true;
        }
        return super.keyPressed(event);
    }

    @Override
    public boolean isPauseScreen() {
        return false;
    }
}
