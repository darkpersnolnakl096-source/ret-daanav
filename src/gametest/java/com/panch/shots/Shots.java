package com.panch.shots;

import com.panch.retdaanav.Creature;
import com.panch.retdaanav.SandWorm;
import com.panch.retdaanav.RetDaanavMod;
import net.fabricmc.fabric.api.client.gametest.v1.FabricClientGameTest;
import net.fabricmc.fabric.api.client.gametest.v1.context.ClientGameTestContext;
import net.fabricmc.fabric.api.client.gametest.v1.context.TestSingleplayerContext;
import net.minecraft.core.BlockPos;
import net.minecraft.world.entity.EntitySpawnReason;
import net.minecraft.world.entity.EntityType;
import net.minecraft.world.entity.Mob;
import net.minecraft.world.entity.SpawnPlacements;

@SuppressWarnings("UnstableApiUsage")
public class Shots implements FabricClientGameTest {
    private TestSingleplayerContext world;

    private void run(String command) {
        world.getServer().runCommand(command);
    }

    private void camera(double x, double y, double z, float yaw, float pitch) {
        run("tp @p " + x + " " + y + " " + z + " " + yaw + " " + pitch);
    }

    private void report(String label) {
        world.getServer().runOnServer(s -> {
            for (var e : s.overworld().getAllEntities()) {
                if (e instanceof Creature || e instanceof SandWorm) {
                    System.out.println("PROBE " + label + " " + e.getType().toShortString() + " " + e.blockPosition().toShortString()
                            + " exact=" + String.format("%.1f,%.1f,%.1f", e.getX(), e.getY(), e.getZ()));
                }
            }
        });
    }

    private void tank(int cx, int cz, int r, int y0, int y1) {
        run("fill " + (cx - r) + " " + (y0 - 1) + " " + (cz - r) + " " + (cx + r) + " " + (y0 - 1) + " " + (cz + r) + " stone");
        for (int y = y0; y <= y1; y += 5) {
            run("fill " + (cx - r) + " " + y + " " + (cz - r) + " " + (cx + r) + " " + Math.min(y1, y + 4) + " " + (cz + r) + " water");
        }
    }

    @Override
    public void runTest(ClientGameTestContext context) {
        try (TestSingleplayerContext sp = context.worldBuilder().create()) {
            this.world = sp;
            context.waitTicks(100);
            context.runOnClient(client -> {
                client.options.hideGui = true;
                client.options.renderDistance().set(10);
            });
            run("gamemode spectator @p");
            run("time set noon");
            run("weather clear");

            // ---- each boss must appear by itself when a player arrives
            camera(-3872, 120, -612, 0, 60);
            context.waitTicks(100);
            run("fillbiome -3884 60 -624 -3860 90 -600 minecraft:desert");
            context.waitTicks(400);
            report("dragonhome");
            context.takeScreenshot("home_dragon");
            run("kill @e[type=!player]");

            camera(950, 80, 3897, 0, 60);
            context.waitTicks(100);
            tank(950, 3897, 34, 24, 52);
            context.waitTicks(400);
            report("levhome");
            // movement test in the same deep sea
            for (String n : new String[]{"narangi_machhli", "lalten_machhli", "shark", "whale", "octopus"}) {
                run("summon retdaanav:" + n + " 950 40 3897");
            }
            for (int i = 0; i < 10; i++) {
                context.waitTicks(40);
                report("swim" + i);
            }
            // the spawn rules in this sea
            sp.getServer().runOnServer(s -> {
                var level = s.overworld();
                for (EntityType<?> type : new EntityType<?>[]{RetDaanavMod.FISH.get(0), RetDaanavMod.FISH.get(4),
                        RetDaanavMod.SHARK, RetDaanavMod.OCTOPUS, RetDaanavMod.WHALE}) {
                    BlockPos pos = new BlockPos(940, 32, 3887);
                    @SuppressWarnings("unchecked")
                    var t = (EntityType<Mob>) type;
                    Mob mob = t.create(level, EntitySpawnReason.NATURAL);
                    mob.setPos(pos.getX() + 0.5, pos.getY(), pos.getZ() + 0.5);
                    System.out.println("PROBE rules " + type.toShortString() + " place="
                            + SpawnPlacements.checkSpawnRules(t, level, EntitySpawnReason.NATURAL, pos, level.random)
                            + " free=" + mob.checkSpawnObstruction(level));
                }
            });
            run("kill @e[type=!player]");

            // shallow pool: fish must still move
            tank(1100, 3897, 8, 60, 61);
            camera(1100, 75, 3897, 0, 90);
            context.waitTicks(100);
            run("summon retdaanav:neeli_machhli 1100 60 3897");
            for (int i = 0; i < 5; i++) {
                context.waitTicks(40);
                report("pool" + i);
            }
            run("kill @e[type=!player]");

            camera(-3300, 100, 900, 0, 60);
            context.waitTicks(100);
            run("fill -3330 68 870 -3270 68 930 sand");
            run("fillbiome -3308 60 892 -3292 80 908 minecraft:desert");
            context.waitTicks(400);
            report("wormhome");
            run("kill @e[type=!player]");

            // ---- pictures of the new shapes
            camera(0, 170, 45, 180, 8);
            context.waitTicks(100);
            run("summon retdaanav:ajgar_dragon 0 160 0 {NoAI:1b,Rotation:[0f,0f]}");
            context.waitTicks(60);
            context.takeScreenshot("dragon_front1");
            context.waitTicks(14);
            context.takeScreenshot("dragon_front2");
            camera(0, 222, -4, 0, 90);
            context.waitTicks(20);
            context.takeScreenshot("dragon_top1");
            context.waitTicks(14);
            context.takeScreenshot("dragon_top2");
            camera(35, 180, 35, 135, 25);
            context.waitTicks(20);
            context.takeScreenshot("dragon_quarter");
            run("kill @e[type=!player]");
            context.waitTicks(30);

            run("summon retdaanav:leviathan 0 160 0 {NoAI:1b,Rotation:[0f,0f]}");
            camera(55, 164, -25, 90, 6);
            context.waitTicks(60);
            context.takeScreenshot("leviathan_side1");
            context.waitTicks(17);
            context.takeScreenshot("leviathan_side2");
            camera(0, 225, -28, 90, 90);
            context.waitTicks(20);
            context.takeScreenshot("leviathan_top1");
            context.waitTicks(17);
            context.takeScreenshot("leviathan_top2");
            camera(28, 176, 30, 145, 18);
            context.waitTicks(20);
            context.takeScreenshot("leviathan_quarter");
        }
    }
}
