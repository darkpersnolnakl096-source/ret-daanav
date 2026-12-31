package com.panch.shots;

import net.fabricmc.fabric.api.client.gametest.v1.FabricClientGameTest;
import net.fabricmc.fabric.api.client.gametest.v1.context.ClientGameTestContext;

import java.io.IOException;
import java.io.UncheckedIOException;
import java.nio.file.Files;
import java.nio.file.Path;
import java.util.stream.Stream;

/**
 * Plays the mod in a real client and photographs the creatures, so that broken models or a crash in the
 * renderer show up before anyone else meets them. It opens the flat world the server test leaves behind.
 */
@SuppressWarnings("UnstableApiUsage")
public class Shots implements FabricClientGameTest {
    @Override
    public void runTest(ClientGameTestContext context) {
        String world = System.getenv("SHOTS_WORLD");
        if (world == null) {
            return;
        }
        context.runOnClient(client -> {
            copy(Path.of(world), client.gameDirectory.toPath().resolve("saves/Shots"));
            client.options.renderDistance().set(8);
            client.createWorldOpenFlows().openWorld("Shots", () -> System.out.println("PROBE open failed"));
        });
        for (int i = 0; i < 600; i++) {
            context.waitTicks(20);
            if (context.computeOnClient(c -> c.level != null && c.player != null && c.screen == null)) {
                break;
            }
            context.tryClickScreenButton("gui.proceed");
            context.tryClickScreenButton("selectWorld.backupJoinSkipButton");
            sleep(500);
        }
        context.runOnClient(client -> client.options.hideGui = true);
        run(context, "gamemode spectator @p");
        run(context, "time set 6000");
        run(context, "weather clear");
        run(context, "effect give @p minecraft:night_vision infinite 0 true");
        run(context, "forceload add -64 -64 63 63");
        run(context, "kill @e[type=!player]");

        // empty the pools the server test left behind
        for (int y = -60; y < -36; y += 8) {
            run(context, "fill -32 " + y + " -32 31 " + (y + 7) + " 31 air");
        }

        // ---- the Hollow King
        look(context, 0, -52, 20, 0, -54, 0);
        run(context, "summon retdaanav:hollow_king 0 -59 0 {Tags:[\"k\"]}");
        shots(context, "king_idle", 2, 25);
        dummy(context, 0, -60, 16);
        for (int i = 0; i < 24; i++) {
            run(context, "damage @e[tag=k,limit=1] 1 minecraft:mob_attack by @e[tag=dummy,limit=1]");
            run(context, "execute at @e[tag=k,limit=1] run tp @p ~-20 ~8 ~14 facing entity @e[tag=k,limit=1]");
            shots(context, "king_fight" + i, 1, 11);
            report(context);
        }
        run(context, "kill @e[type=!player]");
        sleep(8000);

        // ---- the dragon
        look(context, 40, -40, 44, 0, -54, 0);
        run(context, "summon retdaanav:ajgar_dragon 0 -59 0 {Tags:[\"d\"]}");
        shots(context, "dragon_rest", 2, 25);
        dummy(context, 14, -60, 10);
        for (int i = 0; i < 24; i++) {
            run(context, "damage @e[tag=d,limit=1] 1 minecraft:mob_attack by @e[tag=dummy,limit=1]");
            run(context, "execute at @e[tag=d,limit=1] run tp @p ~36 ~14 ~38 facing entity @e[tag=d,limit=1]");
            shots(context, "dragon_fight" + i, 1, 16);
            report(context);
        }
        run(context, "kill @e[type=!player]");
        sleep(3000);

        // ---- the small ones
        look(context, 0, -52, 16, 0, -56, 0);
        run(context, "summon retdaanav:giddh -6 -55 0 {NoAI:1b}");
        run(context, "summon retdaanav:shark -1 -56 0 {NoAI:1b}");
        run(context, "summon retdaanav:octopus 5 -56 0 {NoAI:1b}");
        run(context, "summon retdaanav:lalten_machhli 1 -55 6 {NoAI:1b}");
        shots(context, "small", 2, 20);
        run(context, "kill @e[type=!player]");

        // ---- the leviathan, in a tank big enough to swim in
        for (int y = -60; y < -36; y += 2) {
            for (int x = -60; x < 60; x += 30) {
                run(context, "fill " + x + " " + y + " -60 " + (x + 29) + " " + (y + 1) + " -1 water");
                run(context, "fill " + x + " " + y + " 0 " + (x + 29) + " " + (y + 1) + " 59 water");
            }
        }
        look(context, 0, -18, 50, 0, -52, 0);
        run(context, "summon retdaanav:leviathan 0 -52 0 {Tags:[\"l\"]}");
        shots(context, "levi_swim", 4, 60);
        dummy(context, 20, -52, 10);
        run(context, "damage @e[tag=l,limit=1] 1 minecraft:mob_attack by @e[tag=dummy,limit=1]");
        for (int i = 0; i < 14; i++) {
            run(context, "execute at @e[tag=l,limit=1] run tp @p ~10 -22 ~40 facing entity @e[tag=l,limit=1]");
            run(context, "damage @e[tag=l,limit=1] 1 minecraft:mob_attack by @e[tag=dummy,limit=1]");
            shots(context, "levi_fight" + i, 1, 30);
            report(context);
        }
        run(context, "kill @e[type=!player]");

        // ---- the dragon's wings and Featherstorm, on the player
        run(context, "gamemode creative @p");
        look(context, 200, -60, 200, 200, -59, 220);
        run(context, "kill @e[type=!player]");
        run(context, "execute as @p run panch wings");
        run(context, "summon iron_golem 200 -60 214 {NoAI:1b,PersistenceRequired:1b,Tags:[\"dummy\"]}");
        context.runOnClient(client -> client.options.setCameraType(net.minecraft.client.CameraType.THIRD_PERSON_BACK));
        context.runOnClient(client -> {
            client.player.getAbilities().flying = false;
            client.player.onUpdateAbilities();
        });
        context.waitTicks(40);
        context.takeScreenshot("wings_rest");
        turned(context, 90, "wings_rest_side");
        turned(context, 45, "wings_rest_angle");
        context.runOnClient(client -> client.options.setCameraType(net.minecraft.client.CameraType.THIRD_PERSON_FRONT));
        context.waitTicks(10);
        context.takeScreenshot("wings_rest_front");
        context.runOnClient(client -> client.options.setCameraType(net.minecraft.client.CameraType.THIRD_PERSON_BACK));
        context.runOnClient(client -> client.player.getAbilities().flying = true);
        context.runOnClient(client -> client.player.onUpdateAbilities());
        context.waitTicks(30);
        shots(context, "wings_fly", 3, 6);
        run(context, "tp @p 200 -59 200 0 8");
        context.waitTicks(10);
        run(context, "execute as @p run panch wings storm");
        for (int i = 0; i < 9; i++) {
            context.waitTicks(i == 0 ? 8 : 11);
            turned(context, 50, "storm" + i);
            System.out.println("PROBE feathers=" + context.computeOnClient(client -> {
                int n = 0;
                for (var e : client.level.entitiesForRendering()) {
                    if (e instanceof com.panch.retdaanav.Feather) {
                        n++;
                    }
                }
                return n;
            }));
        }
        context.waitTicks(40);
        run(context, "data get entity @e[tag=dummy,limit=1] Health");
        System.out.println("PROBE golem " + context.computeOnClient(client -> {
            for (var e : client.level.entitiesForRendering()) {
                if (e instanceof net.minecraft.world.entity.animal.golem.IronGolem g) {
                    return "health=" + g.getHealth();
                }
            }
            return "gone";
        }));
        // fast flight
        context.getInput().holdKey(options -> options.keyUp);
        context.getInput().holdKey(options -> options.keySprint);
        for (int i = 0; i < 3; i++) {
            context.waitTicks(12);
            turned(context, 60, "wings_dash" + i);
        }
        context.getInput().releaseKey(options -> options.keyUp);
        context.getInput().releaseKey(options -> options.keySprint);
        context.runOnClient(client -> client.options.setCameraType(net.minecraft.client.CameraType.FIRST_PERSON));
        run(context, "kill @e[type=!player]");
        run(context, "gamemode spectator @p");

        // ---- the medieval HUD, stat points, a quest, and weighted flight
        run(context, "kill @e[type=!player]");
        run(context, "gamemode survival @p");
        look(context, 300, -60, 300, 300, -59, 320);
        context.runOnClient(client -> client.options.setCameraType(net.minecraft.client.CameraType.FIRST_PERSON));
        context.runOnClient(client -> client.options.hideGui = false);
        run(context, "execute as @p run panch points");
        run(context, "execute as @p run panch quest talk");
        context.waitTicks(20);
        context.takeScreenshot("hud_survival");
        context.runOnClient(client -> {
            net.fabricmc.fabric.api.client.networking.v1.ClientPlayNetworking.send(new com.panch.retdaanav.Hero.Spend(0, 20));
            client.setScreen(new com.panch.retdaanav.client.HeroClient.Stats());
        });
        context.waitTicks(20);
        context.takeScreenshot("stats_menu");
        System.out.println("PROBE maxhealth=" + context.computeOnClient(client -> client.player.getMaxHealth()));
        context.runOnClient(client -> client.setScreen(null));
        for (net.minecraft.client.CameraType view : new net.minecraft.client.CameraType[]{
                net.minecraft.client.CameraType.FIRST_PERSON, net.minecraft.client.CameraType.THIRD_PERSON_BACK}) {
            String tag = view == net.minecraft.client.CameraType.FIRST_PERSON ? "fp" : "tp";
            run(context, "tp @p 300 -20 300 0 5");
            context.runOnClient(client -> client.options.setCameraType(view));
            context.waitTicks(6);
            context.getInput().holdKey(options -> options.keyJump);
            for (int i = 0; i < 4; i++) {
                context.waitTicks(i == 0 ? 4 : 9);
                context.takeScreenshot("glide_" + tag + i);
                System.out.println("PROBE glide " + tag + context.computeOnClient(client -> " y=" + client.player.getY()
                        + " vy=" + client.player.getDeltaMovement().y));
            }
            context.getInput().releaseKey(options -> options.keyJump);
            context.waitTicks(2);
            context.getInput().holdKey(options -> options.keyJump);
            context.waitTicks(4);
            context.takeScreenshot("beat_" + tag);
            System.out.println("PROBE beat " + tag + context.computeOnClient(client -> " y=" + client.player.getY()
                    + " vy=" + client.player.getDeltaMovement().y));
            context.getInput().releaseKey(options -> options.keyJump);
            context.waitTicks(40);
        }
        context.runOnClient(client -> client.options.setCameraType(net.minecraft.client.CameraType.FIRST_PERSON));
        context.runOnClient(client -> client.options.hideGui = true);
        run(context, "gamemode spectator @p");

        // ---- the dragon must be waiting in the real lair when a player arrives the way /panch locate sends them
        run(context, "tp @p 2900 219 -2924 facing 2900 232 -2994");
        context.waitTicks(400);
        shots(context, "nest", 3, 60);
        run(context, "panch check dragon");
        int dragons = context.computeOnClient(client -> {
            int n = 0;
            for (var e : client.level.entitiesForRendering()) {
                if (e instanceof com.panch.retdaanav.Dragon) {
                    n++;
                    System.out.println("PROBE dragon at " + e.blockPosition());
                }
            }
            return n;
        });
        System.out.println("PROBE nest dragons=" + dragons);
        // ---- the two maps
        context.runOnClient(client -> client.options.hideGui = false);
        context.waitTicks(20);
        context.takeScreenshot("map_corner");
        context.runOnClient(client -> client.setScreen(new com.panch.retdaanav.client.MapScreen(
                client.options.keyInventory)));
        context.waitTicks(20);
        context.takeScreenshot("map_full");
        context.runOnClient(client -> {
            for (int i = 0; i < 5; i++) {
                client.screen.mouseScrolled(client.screen.width / 2.0, client.screen.height / 2.0, 0, 1);
            }
        });
        context.waitTicks(20);
        context.takeScreenshot("map_zoom");
        context.runOnClient(client -> client.setScreen(null));
        // ---- every other window, to see the old look on each
        run(context, "gamemode survival @p");
        run(context, "give @p minecraft:diamond_sword");
        run(context, "give @p minecraft:bread 32");
        context.runOnClient(client -> client.setScreen(
                new net.minecraft.client.gui.screens.inventory.InventoryScreen(client.player)));
        context.waitTicks(10);
        context.takeScreenshot("gui_inventory");
        context.runOnClient(client -> client.setScreen(null));
        for (String block : new String[]{"chest", "crafting_table", "furnace", "anvil", "enchanting_table"}) {
            run(context, "execute as @p at @s run setblock ~ ~ ~2 minecraft:" + block);
            context.runOnClient(client -> {
                var at = client.player.blockPosition().offset(0, 0, 2);
                client.gameMode.useItemOn(client.player, net.minecraft.world.InteractionHand.MAIN_HAND,
                        new net.minecraft.world.phys.BlockHitResult(net.minecraft.world.phys.Vec3.atCenterOf(at),
                                net.minecraft.core.Direction.UP, at, false));
            });
            context.waitTicks(15);
            context.takeScreenshot("gui_" + block);
            context.runOnClient(client -> client.player.closeContainer());
            context.waitTicks(5);
            run(context, "execute as @p at @s run setblock ~ ~ ~2 air");
        }
        context.runOnClient(client -> client.setScreen(new net.minecraft.client.gui.screens.PauseScreen(true)));
        context.waitTicks(10);
        context.takeScreenshot("gui_pause");
        context.runOnClient(client -> client.setScreen(new net.minecraft.client.gui.screens.options.OptionsScreen(
                null, client.options)));
        context.waitTicks(10);
        context.takeScreenshot("gui_options");
        context.runOnClient(client -> client.setScreen(null));
        run(context, "gamemode creative @p");
        context.runOnClient(client -> client.setScreen(
                new net.minecraft.client.gui.screens.inventory.InventoryScreen(client.player)));
        context.waitTicks(10);
        context.takeScreenshot("gui_creative");
        context.runOnClient(client -> client.setScreen(null));
        System.out.println("PROBE done");
    }

    /** Photograph the player with the body turned away from the camera's line, to see it from the side. */
    private static void turned(ClientGameTestContext context, float degrees, String name) {
        context.runOnClient(client -> {
            var p = client.player;
            float yaw = p.getYRot() + degrees;
            p.yBodyRot = p.yBodyRotO = yaw;
            p.yHeadRot = p.yHeadRotO = yaw;
        });
        context.takeScreenshot(name);
    }

    /** Which animation each creature is playing, for the log. */
    private static void report(ClientGameTestContext context) {
        String seen = context.computeOnClient(client -> {
            StringBuilder out = new StringBuilder();
            for (var e : client.level.entitiesForRendering()) {
                if (e instanceof com.panch.retdaanav.Creature c) {
                    out.append(c.getType().toShortString()).append('=').append(c.anim).append(' ');
                }
            }
            return out.toString();
        });
        System.out.println("PROBE " + seen);
    }

    private static void dummy(ClientGameTestContext context, int x, int y, int z) {
        run(context, "summon iron_golem " + x + " " + y + " " + z + " {PersistenceRequired:1b,Tags:[\"dummy\"]}");
        run(context, "effect give @e[tag=dummy] minecraft:resistance infinite 4 true");
    }

    private static void look(ClientGameTestContext context, int x, int y, int z, int tx, int ty, int tz) {
        run(context, "tp @p " + x + " " + y + " " + z + " facing " + tx + " " + ty + " " + tz);
        context.waitTicks(40);
    }

    private static void shots(ClientGameTestContext context, String name, int count, int apart) {
        for (int i = 0; i < count; i++) {
            context.waitTicks(apart);
            context.takeScreenshot(count > 1 ? name + i : name);
        }
    }

    private static void run(ClientGameTestContext context, String command) {
        context.runOnClient(client -> {
            var server = client.getSingleplayerServer();
            server.execute(() -> server.getCommands().performPrefixedCommand(server.createCommandSourceStack(), command));
        });
        context.waitTicks(2);
    }

    private static void sleep(long ms) {
        try {
            Thread.sleep(ms);
        } catch (InterruptedException e) {
            throw new RuntimeException(e);
        }
    }

    private static void copy(Path from, Path to) {
        try (Stream<Path> files = Files.walk(from)) {
            for (Path file : files.toList()) {
                Path target = to.resolve(from.relativize(file).toString());
                if (Files.isDirectory(file)) {
                    Files.createDirectories(target);
                } else if (!file.getFileName().toString().equals("session.lock")) {
                    Files.copy(file, target);
                }
            }
        } catch (IOException e) {
            throw new UncheckedIOException(e);
        }
    }
}
