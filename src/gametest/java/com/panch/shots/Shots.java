package com.panch.shots;

import net.fabricmc.fabric.api.client.gametest.v1.FabricClientGameTest;
import net.fabricmc.fabric.api.client.gametest.v1.context.ClientGameTestContext;

import java.io.IOException;
import java.io.UncheckedIOException;
import java.nio.file.Files;
import java.nio.file.Path;
import java.util.stream.Stream;

/**
 * Opens the generated world itself and photographs it. (The test API's own world creation
 * times out on slow runners, so the save is opened the way the world list would do it.)
 */
@SuppressWarnings("UnstableApiUsage")
public class Shots implements FabricClientGameTest {
    @Override
    public void runTest(ClientGameTestContext context) {
        Path out = Path.of("/tmp/w2");
        context.runOnClient(client -> {
            Path save = client.gameDirectory.toPath().resolve("saves/PanchII");
            copy(out.resolve("world"), save);
            client.options.renderDistance().set(24);
            client.createWorldOpenFlows().openWorld("PanchII", () -> System.out.println("PROBE open failed"));
        });
        for (int i = 0; i < 600; i++) {
            context.waitTicks(20);
            if (context.computeOnClient(c -> c.level != null && c.player != null && c.screen == null)) {
                break;
            }
            // world list warnings, if any
            context.tryClickScreenButton("gui.proceed");
            context.tryClickScreenButton("selectWorld.backupJoinSkipButton");
            if (i % 20 == 0) {
                System.out.println("PROBE waiting " + context.computeOnClient(c -> String.valueOf(c.screen)));
            }
            sleep(500);
        }
        System.out.println("PROBE in world");
        context.runOnClient(client -> client.options.hideGui = true);
        command(context, "gamemode spectator");
        command(context, "time set 3000");
        command(context, "weather clear");
        command(context, "gamerule advance_time false");
        try {
            for (String line : Files.readAllLines(out.resolve("views.txt"))) {
                String[] v = line.split(" ");
                command(context, "tp @s " + v[1] + " " + v[2] + " " + v[3] + " " + v[4] + " " + v[5]);
                // give the chunks real time to arrive and be drawn
                for (int i = 0; i < 90; i++) {
                    context.waitTicks(2);
                    sleep(500);
                }
                System.out.println("PROBE view " + v[0]);
                context.takeScreenshot(v[0]);
            }
        } catch (IOException e) {
            throw new UncheckedIOException(e);
        }
    }

    private static void command(ClientGameTestContext context, String command) {
        context.runOnClient(c -> c.player.connection.sendCommand(command));
        context.waitTicks(5);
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
                } else {
                    Files.copy(file, target);
                }
            }
        } catch (IOException e) {
            throw new UncheckedIOException(e);
        }
    }
}
