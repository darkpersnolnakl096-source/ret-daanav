package com.panch.retdaanav.client;

import net.fabricmc.fabric.api.client.event.lifecycle.v1.ClientTickEvents;

import java.io.IOException;
import java.nio.file.Files;
import java.nio.file.Path;
import java.util.ArrayList;
import java.util.List;

/** Only on the test branch: flies the camera through views.txt and says when each picture is ready. */
final class PhotoTour {
    private static long mark;
    private static int step = -1;
    private static boolean announced;

    static void register() {
        String file = System.getenv("PANCH_VIEWS");
        if (file == null) {
            return;
        }
        List<String> lines;
        try {
            lines = new ArrayList<>(Files.readAllLines(Path.of(file)));
        } catch (IOException e) {
            throw new RuntimeException(e);
        }
        ClientTickEvents.END_CLIENT_TICK.register(c -> {
            if (c.player == null || c.level == null) {
                if (System.currentTimeMillis() - mark > 30000) {
                    mark = System.currentTimeMillis();
                    System.out.println("PHOTO waiting screen=" + c.screen);
                }
                return;
            }
            long now = System.currentTimeMillis();
            if (step < 0) {
                step = 0;
                mark = 0;
                c.options.hideGui = true;
                c.options.cloudStatus().set(net.minecraft.client.CloudStatus.OFF);
                c.setScreen(null);
                for (String cmd : new String[]{"gamemode spectator", "time set 3000", "weather clear", "gamerule advance_time false"}) {
                    c.player.connection.sendCommand(cmd);
                }
                System.out.println("PHOTO joined");
            }
            if (step >= lines.size()) {
                return;
            }
            String[] v = lines.get(step).split(" ");
            if (mark == 0) {
                c.player.connection.sendCommand("tp @s " + v[1] + " " + v[2] + " " + v[3] + " " + v[4] + " " + v[5]);
                c.player.connection.sendCommand(v[0].startsWith("jal") ? "effect give @s minecraft:night_vision infinite 0 true" : "effect clear @s");
                mark = now;
                announced = false;
            } else if (!announced && now - mark > 60000) {
                announced = true;
                net.minecraft.client.Screenshot.grab(c.gameDirectory, c.getMainRenderTarget(), message -> { });
                System.out.println("PHOTO ready " + v[0]);
            } else if (now - mark > 68000) {
                step++;
                mark = 0;
                if (step >= lines.size()) {
                    System.out.println("PHOTO done");
                }
            }
        });
    }
}
