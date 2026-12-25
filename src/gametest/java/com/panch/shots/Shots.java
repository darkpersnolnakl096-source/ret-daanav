package com.panch.shots;

import com.panch.retdaanav.Creature;
import com.panch.retdaanav.Dragon;
import com.panch.retdaanav.SandWorm;
import net.fabricmc.fabric.api.client.gametest.v1.FabricClientGameTest;
import net.fabricmc.fabric.api.client.gametest.v1.context.ClientGameTestContext;
import net.fabricmc.fabric.api.client.gametest.v1.context.TestSingleplayerContext;
import net.minecraft.world.entity.Entity;

import java.util.Map;
import java.util.TreeMap;

@SuppressWarnings("UnstableApiUsage")
public class Shots implements FabricClientGameTest {
    private TestSingleplayerContext world;
    private ClientGameTestContext wait;

    private void run(String command) {
        world.getServer().runCommand(command);
    }

    private void report(String label) {
        world.getServer().runOnServer(s -> {
            Map<String, Integer> others = new TreeMap<>();
            var player = s.getPlayerList().getPlayers().get(0);
            for (Entity e : s.overworld().getAllEntities()) {
                String where = String.format("%.0f,%.0f,%.0f d=%.0f", e.getX(), e.getY(), e.getZ(), e.distanceTo(player));
                if (e instanceof Dragon d) {
                    System.out.println("PROBE " + label + " dragon " + d.state() + " anim=" + d.animName() + " " + where
                            + " hp=" + player.getHealth());
                } else if (e instanceof SandWorm w) {
                    System.out.println("PROBE " + label + " worm phase=" + w.phase() + " " + where);
                } else if (e instanceof Creature c) {
                    String key = c.getType().toShortString() + ":" + c.animName();
                    if (c.getType().toShortString().equals("leviathan")) {
                        System.out.println("PROBE " + label + " " + key + " " + where);
                    } else {
                        others.merge(key, 1, Integer::sum);
                    }
                }
            }
            if (!others.isEmpty()) {
                System.out.println("PROBE " + label + " others " + others);
            }
        });
    }

    /** Turn the player towards the first creature of a type and take a picture. */
    private void shot(String name, String type) {
        wait.runOnClient(c -> {
            for (Entity e : c.level.entitiesForRendering()) {
                if (e instanceof Creature && e.getType().toShortString().equals(type)) {
                    var to = e.position().add(0, 2, 0).subtract(c.player.getEyePosition());
                    c.player.setYRot((float) Math.toDegrees(Math.atan2(-to.x, to.z)));
                    c.player.setXRot((float) -Math.toDegrees(Math.atan2(to.y, Math.hypot(to.x, to.z))));
                    break;
                }
            }
        });
        wait.waitTicks(2);
        wait.takeScreenshot(name);
    }

    @Override
    public void runTest(ClientGameTestContext context) {
        this.wait = context;
        try (TestSingleplayerContext sp = context.worldBuilder().create()) {
            this.world = sp;
            context.waitTicks(100);
            context.runOnClient(client -> {
                client.options.hideGui = true;
                client.options.renderDistance().set(12);
            });
            run("gamemode creative @p");
            run("weather clear");
            run("time set noon");

            // ---- the dragon: sits by day, sleeps by night
            run("tp @p 0 -55 34");
            context.waitTicks(60);
            run("summon retdaanav:ajgar_dragon 0 -60 0 {Rotation:[0f,0f]}");
            context.waitTicks(130);
            report("sit");
            shot("dragon_sit", "ajgar_dragon");
            run("tp @p 24 -60 4 90 0");
            context.waitTicks(40);
            context.takeScreenshot("dragon_side_sit");
            run("tp @p 0 -55 34");
            context.waitTicks(20);
            run("time set 14000");
            context.waitTicks(100);
            report("sleep");
            run("effect give @p night_vision 600 0 true");
            context.waitTicks(20);
            shot("dragon_sleep", "ajgar_dragon");
            // asleep it must leave a player alone
            run("gamemode survival @p");
            run("effect give @p resistance 600 4 true");
            run("effect give @p fire_resistance 600 0 true");
            run("tp @p 0 -60 20");
            context.waitTicks(100);
            report("sleep_near");
            run("time set noon");
            for (int i = 0; i < 0; i++) {
                context.waitTicks(20);
                report("fight" + i);
                if (i == 4 || i == 5 || i == 8 || i == 9 || i == 12 || i == 16 || i == 22 || i == 30 || i == 40 || i == 50) {
                    shot("dragon_fight" + (100 + i), "ajgar_dragon");
                }
            }
            run("gamemode creative @p");
            run("kill @e[type=!player]");

            // ---- the sea king
            run("tp @p 1000 -20 0");
            context.waitTicks(100);
            for (int y = -59; y <= -30; y += 5) {
                run("fill 960 " + y + " -40 1039 " + (y + 4) + " 39 water");
            }
            run("tp @p 1000 -42 30");
            context.waitTicks(100);
            run("summon retdaanav:leviathan 1000 -52 -15 {Rotation:[0f,0f]}");
            run("summon retdaanav:shark 980 -50 -25");
            run("summon retdaanav:octopus 1020 -50 -25");
            context.waitTicks(40);
            shot("lev_near", "leviathan");
            for (int i = 0; i < 20; i++) {
                context.waitTicks(20);
                report("feast" + i);
            }
            run("gamemode survival @p");
            run("effect give @p resistance 600 4 true");
            run("effect give @p water_breathing 600 0 true");
            for (int i = 0; i < 70; i++) {
                run("tp @p 1000 -42 20");
                context.waitTicks(20);
                report("sea" + i);
                if (i == 1 || i == 6 || i == 10 || i % 8 == 4) {
                    shot("lev_fight" + (100 + i), "leviathan");
                }
            }
            run("kill @e[type=!player]");

            // ---- the small sea folk
            for (String n : new String[]{"narangi_machhli 1000 -45 20", "narangi_machhli 1002 -45 20", "gubbara_machhli 1000 -43 22",
                    "shark 1012 -45 20", "octopus 988 -45 20", "whale 1000 -50 -10"}) {
                run("summon retdaanav:" + n);
            }
            for (int i = 0; i < 16; i++) {
                run("tp @p 1000 -42 24");
                context.waitTicks(20);
                report("small" + i);
                if (i == 0 || i == 3 || i == 8) {
                    shot("small_shark" + i, "shark");
                    shot("small_octopus" + i, "octopus");
                }
            }
            run("gamemode creative @p");
            run("kill @e[type=!player]");

            // ---- the sand worm rears up
            run("gamemode creative @p");
            run("tp @p 2000 -55 30");
            context.waitTicks(100);
            run("fill 1960 -61 -40 2039 -61 39 sand");
            run("fillbiome 1984 -60 -16 2015 -56 47 minecraft:desert");
            run("gamemode survival @p");
            run("effect give @p resistance 600 4 true");
            run("tp @p 2000 -60 28");
            run("summon retdaanav:ret_daanav 2000 -60 0");
            for (int i = 0; i < 16; i++) {
                context.waitTicks(10);
                report("worm" + i);
                if (i == 3) {
                    shot("worm_roar", "ret_daanav");
                }
            }
        }
    }
}
