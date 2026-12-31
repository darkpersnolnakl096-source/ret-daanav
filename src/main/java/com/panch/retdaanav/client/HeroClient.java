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
import net.minecraft.network.chat.Component;
import net.minecraft.resources.Identifier;
import org.lwjgl.glfw.GLFW;

import java.util.ArrayList;
import java.util.List;

/** The medieval HUD at the bottom left, the quest note, and the stat screen [K]. */
public final class HeroClient {
    private static final int INK = 0xFF17100C, GOLD = 0xFFC9A558, DARK_GOLD = 0xFF7A5F2C, WOOD = 0xE6241A14;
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

    private static void frame(GuiGraphics g, int x, int y, int w, int h) {
        g.fill(x - 1, y - 1, x + w + 1, y + h + 1, INK);
        g.fill(x, y, x + w, y + h, GOLD);
        g.fill(x + 1, y + 1, x + w - 1, y + h - 1, INK);
    }

    /** a bar with a lit upper edge and a dim lower one */
    private static void bar(GuiGraphics g, int x, int y, int w, int h, float part, int light, int colour, int shade) {
        int full = Math.round(w * Math.max(0, Math.min(1, part)));
        g.fill(x, y, x + full, y + h, colour);
        g.fill(x, y, x + full, y + 1, light);
        if (h > 3) {
            g.fill(x, y + h - 2, x + full, y + h, shade);
        }
    }

    private static void panel(GuiGraphics g, Font font, LocalPlayer player) {
        // as wide as fits beside the hotbar and the off hand slot
        int w = Math.max(72, Math.min(130, g.guiWidth() / 2 - 91 - 36));
        int x = 4, y = g.guiHeight() - 30;
        float max = player.getMaxHealth(), health = player.getHealth();
        float part = health / max;
        trail = part >= trail ? part : Math.max(part, trail - 0.006F);
        PowersClient.Flyer flyer = PowersClient.get(player.getId());
        boolean wings = flyer != null && flyer.wings();

        frame(g, x, y, w, 13);
        bar(g, x + 2, y + 2, w - 4, 9, trail, 0xFFF2D7A0, 0xFFD9A86A, 0xFFB98A50);
        bar(g, x + 2, y + 2, w - 4, 9, part, 0xFFFF7A6A, 0xFFC4232B, 0xFF7E1219);
        if (player.getAbsorptionAmount() > 0) {
            bar(g, x + 2, y + 2, w - 4, 2, player.getAbsorptionAmount() / max, 0xFFFFF0A0, 0xFFFFD23C, 0xFFB98A20);
        }
        for (int i = 1; i < 10; i++) {
            int tx = x + 2 + (w - 4) * i / 10;
            g.fill(tx, y + 8, tx + 1, y + 11, 0x66000000);
        }
        g.drawCenteredString(font, (int) Math.ceil(health * 5) + " / " + Math.round(max * 5), x + w / 2, y + 3, 0xFFFFF4E0);

        int fy = y + 16;
        frame(g, x, fy, w, 9);
        bar(g, x + 2, fy + 2, w - 4, 3, player.getFoodData().getFoodLevel() / 20.0F, 0xFFFFC465, 0xFFD9822B, 0xFF9A5516);
        bar(g, x + 2, fy + 5, w - 4, 2, player.getFoodData().getSaturationLevel() / 20.0F,
                0xFFFFF29A, 0xFFF2D43C, 0xFFF2D43C);

        int top = y - 4;
        if (wings) {
            frame(g, x, y - 8, w * 3 / 4, 5);
            bar(g, x + 1, y - 7, w * 3 / 4 - 2, 3, PowersClient.stamina / 100.0F, 0xFFB8F4FF, 0xFF4FC3D9, 0xFF2D7F94);
            top = y - 10;
        }
        if (player.getArmorValue() > 0) {
            g.drawString(font, "Armor " + player.getArmorValue(), x, top - 8, 0xFFD8D8E0, true);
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
        int w = Math.max(font.width(line), font.width("QUEST")) + 12;
        int x = g.guiWidth() - w - 4, y = 44;
        frame(g, x, y, w, 26);
        g.fill(x + 1, y + 1, x + w - 1, y + 25, WOOD);
        g.drawString(font, "QUEST", x + 6, y + 4, GOLD, true);
        g.drawString(font, line, x + 6, y + 15, done ? 0xFF9CE57A : 0xFFFFF4E0, true);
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

        @Override
        public void render(GuiGraphics g, int mouseX, int mouseY, float partial) {
            int x = left(), y = top();
            frame(g, x, y, W, H);
            g.fill(x + 1, y + 1, x + W - 1, y + H - 1, 0xFF2B1F17);
            g.fill(x + 4, y + 4, x + W - 4, y + 5, DARK_GOLD);
            g.fill(x + 4, y + H - 5, x + W - 4, y + H - 4, DARK_GOLD);
            for (int[] c : new int[][]{{x, y}, {x + W - 5, y}, {x, y + H - 5}, {x + W - 5, y + H - 5}}) {
                g.fill(c[0], c[1], c[0] + 5, c[1] + 5, GOLD);
            }
            g.drawCenteredString(this.font, "CHARACTER", x + W / 2, y + 11, GOLD);
            g.drawCenteredString(this.font, "Stat points: " + sheet.get(0), x + W / 2, y + 26, 0xFFFFF4E0);
            int[] tint = {0xFFC4232B, 0xFFD9822B, 0xFF8A4FD9, 0xFF4FC3D9};
            for (int stat = 0; stat < 4; stat++) {
                int value = sheet.get(1 + stat), ry = y + 44 + stat * 31;
                g.fill(x + 10, ry, x + W - 10, ry + 26, 0xFF1C130E);
                g.fill(x + 10, ry, x + 13, ry + 26, tint[stat]);
                g.drawString(this.font, Hero.STATS[stat] + "  " + value + "/" + Hero.CAP[stat], x + 19, ry + 4,
                        0xFFFFF4E0, true);
                String effect = switch (stat) {
                    case Hero.HEALTH -> "Max health " + (100 + value * 20);
                    case Hero.MELEE -> "Weapon damage +" + value * 4 + "%";
                    case Hero.ABILITY -> "Ability damage +" + value * 3 + "%";
                    default -> "Cooldowns -" + Math.round(value * 1.5F) + "%";
                };
                g.drawString(this.font, effect, x + 19, ry + 15, 0xFFB9A98C, false);
                buttons.get(stat * 2).active = sheet.get(0) > 0 && value < Hero.CAP[stat];
                buttons.get(stat * 2 + 1).active = sheet.get(0) > 0 && value < Hero.CAP[stat];
            }
            super.render(g, mouseX, mouseY, partial);
        }

        @Override
        public boolean isPauseScreen() {
            return false;
        }
    }
}
