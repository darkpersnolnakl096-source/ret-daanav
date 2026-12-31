package com.panch.retdaanav.client;

import com.mojang.blaze3d.platform.InputConstants;
import com.panch.retdaanav.Hero;
import com.panch.retdaanav.RetDaanavMod;
import net.fabricmc.fabric.api.client.event.lifecycle.v1.ClientTickEvents;
import net.fabricmc.fabric.api.client.keybinding.v1.KeyBindingHelper;
import net.fabricmc.fabric.api.client.networking.v1.ClientPlayNetworking;
import net.fabricmc.fabric.api.client.rendering.v1.hud.HudElementRegistry;
import net.fabricmc.fabric.api.client.rendering.v1.hud.VanillaHudElements;
import net.minecraft.client.KeyMapping;
import net.minecraft.client.Minecraft;
import net.minecraft.client.gui.Font;
import net.minecraft.client.gui.GuiGraphics;
import net.minecraft.client.gui.components.Button;
import net.minecraft.client.gui.screens.Screen;
import net.minecraft.client.player.LocalPlayer;
import net.minecraft.client.renderer.RenderPipelines;
import net.minecraft.network.chat.Component;
import net.minecraft.resources.Identifier;
import org.lwjgl.glfw.GLFW;

import java.util.ArrayList;
import java.util.List;

/** The medieval HUD at the bottom left, the quest note, and the stat screen [K]. */
public final class HeroClient {
    private static List<Integer> sheet = List.of(0, 0, 0, 0, 0, 0, 0);
    /** health as it was a moment ago, drawn pale behind the red so that a blow can be seen */
    private static float trail = 1;

    public static void register() {
        KeyMapping.Category category = KeyMapping.Category.register(
                Identifier.fromNamespaceAndPath(RetDaanavMod.MODID, "hero"));
        KeyMapping open = KeyBindingHelper.registerKeyBinding(new KeyMapping("key.retdaanav.stats",
                InputConstants.Type.KEYSYM, GLFW.GLFW_KEY_K, category));
        ClientPlayNetworking.registerGlobalReceiver(Hero.Sheet.TYPE, (payload, context) -> sheet = payload.values());
        ClientTickEvents.END_CLIENT_TICK.register(client -> {
            while (open.consumeClick()) {
                if (client.player != null && client.screen == null) {
                    client.setScreen(new Stats());
                }
            }
        });
        // the hearts, the drumsticks and the armour row give way to the panel
        for (Identifier old : new Identifier[]{VanillaHudElements.HEALTH_BAR, VanillaHudElements.FOOD_BAR,
                VanillaHudElements.ARMOR_BAR}) {
            HudElementRegistry.replaceElement(old, element -> (g, delta) -> {
            });
        }
        HudElementRegistry.attachElementBefore(VanillaHudElements.CHAT,
                Identifier.fromNamespaceAndPath(RetDaanavMod.MODID, "panel"), (g, delta) -> {
                    Minecraft client = Minecraft.getInstance();
                    if (client.player == null || client.options.hideGui) {
                        return;
                    }
                    quest(g, client.font);
                    if (client.gameMode != null && client.gameMode.canHurtPlayer()) {
                        panel(g, client.font, client.player);
                    }
                });
    }

    /** a trough bound in gilded iron, ending in a point */
    private static void trough(GuiGraphics g, int x, int y, int w, int h) {
        g.fill(x - 2, y - 2, x + w + 2, y + h + 2, Medieval.INK);
        Medieval.outline(g, x - 1, y - 1, w + 2, h + 2, Medieval.GOLD);
        g.fill(x, y + h, x + w + 1, y + h + 1, Medieval.GOLD_DARK);
        g.fill(x, y, x + w, y + h, 0xFF2A1A10);
        g.fill(x, y, x + w, y + 1, 0xFF140C07);
        // the finial
        for (int i = 0; i < (h + 4) / 2; i++) {
            g.fill(x + w + 2 + i, y - 2 + i, x + w + 3 + i, y + h + 2 - i, Medieval.INK);
            g.fill(x + w + 2 + i, y - 1 + i, x + w + 3 + i, y + h + 1 - i, i == 0 ? Medieval.GOLD_DARK : Medieval.GOLD);
        }
    }

    private static void liquid(GuiGraphics g, String name, int x, int y, int w, int h, float part) {
        int full = Math.round(w * Math.max(0, Math.min(1, part)));
        if (full > 0) {
            g.blit(RenderPipelines.GUI_TEXTURED, Medieval.art(name), x, y, 0.0F, 0.0F, full, h, 160, h);
        }
    }

    private static void panel(GuiGraphics g, Font font, LocalPlayer player) {
        // the medallion and the bars take what room there is beside the hotbar and the off hand slot
        int total = Math.max(92, Math.min(150, g.guiWidth() / 2 - 91 - 31));
        int x = 3, y = g.guiHeight() - 30;
        int bx = x + 24, w = total - 32;
        float max = player.getMaxHealth(), health = player.getHealth();
        float part = health / max;
        trail = part >= trail ? part : Math.max(part, trail - 0.006F);
        PowersClient.Flyer flyer = PowersClient.get(player.getId());
        boolean wings = flyer != null && flyer.wings();

        trough(g, bx, y, w, 9);
        liquid(g, "fill_trail", bx, y, w, 9, trail);
        liquid(g, "fill_health", bx, y, w, 9, part);
        if (player.getAbsorptionAmount() > 0) {
            g.fill(bx, y, bx + Math.min(w, Math.round(w * player.getAbsorptionAmount() / max)), y + 2, 0xFFFFD23C);
        }
        for (int i = 1; i < 10; i++) {
            int tx = bx + w * i / 10;
            g.fill(tx, y + 7, tx + 1, y + 9, 0x88000000);
        }
        g.drawCenteredString(font, (int) Math.ceil(health * 5) + " / " + Math.round(max * 5), bx + w / 2 + 1, y + 1,
                Medieval.CREAM);

        int hunger = w - 8;
        trough(g, bx, y + 14, hunger, 6);
        liquid(g, "fill_hunger", bx, y + 14, hunger, 4, player.getFoodData().getFoodLevel() / 20.0F);
        liquid(g, "fill_saturation", bx, y + 18, hunger, 2, player.getFoodData().getSaturationLevel() / 20.0F);

        Medieval.image(g, "medallion", x, y - 4, 26, 26);

        int top = y - 7;
        if (wings) {
            trough(g, bx, y - 8, hunger, 3);
            liquid(g, "fill_stamina", bx, y - 8, hunger, 3, PowersClient.stamina / 100.0F);
            top = y - 13;
        }
        if (player.getArmorValue() > 0) {
            shield(g, x + 2, top - 10);
            g.drawString(font, Integer.toString(player.getArmorValue()), x + 13, top - 9, Medieval.CREAM, true);
        }
    }

    private static void shield(GuiGraphics g, int x, int y) {
        for (int row = 0; row < 10; row++) {
            int in = row < 5 ? 0 : row - 4;
            g.fill(x + in, y + row, x + 9 - in, y + row + 1, Medieval.INK);
            if (row > 0 && 9 - in * 2 > 2) {
                g.fill(x + in + 1, y + row, x + 4, y + row + 1, 0xFFC4C8D0);
                g.fill(x + 4, y + row, x + 8 - in, y + row + 1, 0xFF80848E);
            }
        }
    }

    private static void quest(GuiGraphics g, Font font) {
        int q = sheet.get(5) - 1;
        if (q < 0 || q >= Hero.QUESTS.size()) {
            return;
        }
        Hero.Quest quest = Hero.QUESTS.get(q);
        boolean done = sheet.get(6) >= quest.need();
        String line = done ? "Return to a Quest Master" : quest.text() + "  " + sheet.get(6) + "/" + quest.need();
        int w = Math.max(font.width(line), 36) + 22;
        int x = g.guiWidth() - w - 6, y = 44;
        Medieval.note(g, x, y, w, 30);
        // the rod it hangs from
        Medieval.wood(g, x - 3, y - 3, w + 6, 4);
        Medieval.outline(g, x - 4, y - 4, w + 8, 6, Medieval.INK);
        Medieval.rivet(g, x - 3, y - 2);
        Medieval.rivet(g, x + w, y - 2);
        Medieval.title(g, "title_quest", x + w / 2, y + 4, 72, 24);
        g.drawString(font, line, x + (w - font.width(line)) / 2, y + 19, done ? 0xFF2F6B1A : Medieval.TEXT, false);
        Medieval.image(g, "seal", x + w - 8, y + 22, 14, 14);
    }

    public static class Stats extends Screen {
        private static final int W = 270, H = 176;
        private final List<Button> buttons = new ArrayList<>();

        public Stats() {
            super(Component.literal("Stats"));
        }

        private int left() {
            return (this.width - W) / 2;
        }

        private int top() {
            return (this.height - H) / 2;
        }

        @Override
        protected void init() {
            buttons.clear();
            for (int stat = 0; stat < 4; stat++) {
                int s = stat, y = top() + 44 + stat * 31;
                for (int amount : new int[]{1, 5}) {
                    Button button = Button.builder(Component.literal("+" + amount),
                                    b -> ClientPlayNetworking.send(new Hero.Spend(s, amount)))
                            .bounds(left() + W - (amount == 1 ? 72 : 40), y + 2, 30, 20).build();
                    buttons.add(this.addRenderableWidget(button));
                }
            }
        }

        /** the unrolled scroll; drawn with the background so that the buttons lie on top of it */
        @Override
        public void renderBackground(GuiGraphics g, int mouseX, int mouseY, float partial) {
            super.renderBackground(g, mouseX, mouseY, partial);
            int x = left(), y = top();
            Medieval.note(g, x, y, W, H);
            for (int ry : new int[]{y - 7, y + H - 2}) {
                Medieval.wood(g, x - 8, ry, W + 16, 9);
                Medieval.outline(g, x - 9, ry - 1, W + 18, 11, Medieval.INK);
                g.fill(x - 8, ry + 1, x + W + 8, ry + 2, 0x55FFE0A0);
                for (int end : new int[]{x - 13, x + W + 9}) {
                    g.fill(end - 1, ry - 2, end + 5, ry + 11, Medieval.INK);
                    g.fill(end, ry - 1, end + 4, ry + 10, Medieval.GOLD);
                    g.fill(end, ry - 1, end + 1, ry + 10, Medieval.GOLD_LIGHT);
                }
            }
            Medieval.title(g, "title_character", x + W / 2, y + 9, 192, 28);
            g.fill(x + 50, y + 27, x + W - 50, y + 28, Medieval.GOLD_DARK);
            String points = "Stat points to spend";
            g.drawString(this.font, points, x + (W - this.font.width(points)) / 2, y + 31, Medieval.FADED, false);
            Medieval.image(g, "seal", x + W - 36, y + 7, 30, 30);
            g.drawCenteredString(this.font, Integer.toString(sheet.get(0)), x + W - 21, y + 18, Medieval.CREAM);
        }

        @Override
        public void render(GuiGraphics g, int mouseX, int mouseY, float partial) {
            int x = left(), y = top();
            for (int stat = 0; stat < 4; stat++) {
                buttons.get(stat * 2).active = sheet.get(0) > 0 && sheet.get(1 + stat) < Hero.CAP[stat];
                buttons.get(stat * 2 + 1).active = buttons.get(stat * 2).active;
            }
            super.render(g, mouseX, mouseY, partial);
            String[] icons = {"icon_health", "icon_melee", "icon_ability", "icon_cooldown"};
            int[] tint = {0xFFB01E24, 0xFF9A5A18, 0xFF6E37A0, 0xFF2A7A72};
            for (int stat = 0; stat < 4; stat++) {
                int value = sheet.get(1 + stat), ry = y + 44 + stat * 31;
                g.fill(x + 10, ry - 1, x + W - 10, ry + 27, 0x2A5A3410);
                g.fill(x + 10, ry + 27, x + W - 10, ry + 28, 0x885A3410);
                // the icon in its gilded square
                g.fill(x + 13, ry + 3, x + 35, ry + 25, Medieval.INK);
                Medieval.outline(g, x + 14, ry + 4, 20, 20, Medieval.GOLD);
                g.blit(RenderPipelines.GUI_TEXTURED, Medieval.art(icons[stat]), x + 15, ry + 5, 0.0F, 0.0F,
                        18, 18, 9, 9, 9, 9);
                g.drawString(this.font, Hero.STATS[stat] + "  " + value + "/" + Hero.CAP[stat], x + 41, ry + 3,
                        Medieval.TEXT, false);
                String effect = switch (stat) {
                    case Hero.HEALTH -> "Max health " + (100 + value * 20);
                    case Hero.MELEE -> "Weapon damage +" + value * 4 + "%";
                    case Hero.ABILITY -> "Ability damage +" + value * 3 + "%";
                    default -> "Cooldowns -" + Math.round(value * 1.5F) + "%";
                };
                g.drawString(this.font, effect, x + 41, ry + 13, Medieval.FADED, false);
                g.fill(x + 41, ry + 23, x + 181, ry + 25, 0x66402810);
                g.fill(x + 41, ry + 23, x + 41 + 140 * value / Hero.CAP[stat], ry + 25, tint[stat]);
            }
        }

        @Override
        public boolean isPauseScreen() {
            return false;
        }
    }
}
