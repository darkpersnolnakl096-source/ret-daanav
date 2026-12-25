package com.panch.shots;

import net.fabricmc.fabric.api.client.gametest.v1.FabricClientGameTest;
import net.fabricmc.fabric.api.client.gametest.v1.context.ClientGameTestContext;
import net.fabricmc.fabric.api.client.gametest.v1.context.TestSingleplayerContext;
import net.fabricmc.fabric.api.client.gametest.v1.world.TestWorldSave;

import java.io.IOException;
import java.nio.file.DirectoryStream;
import java.nio.file.Files;
import java.nio.file.Path;
import java.nio.file.StandardCopyOption;

/** Puts the generated region files into a fresh world and photographs it. */
@SuppressWarnings("UnstableApiUsage")
public class Shots implements FabricClientGameTest {
    @Override
    public void runTest(ClientGameTestContext context) {
        Path out = Path.of("/tmp/w2");
        TestWorldSave save;
        try (TestSingleplayerContext sp = context.worldBuilder().create()) {
            save = sp.getWorldSave();
        }
        try (DirectoryStream<Path> files = Files.newDirectoryStream(out.resolve("world/region"))) {
            Path region = save.getSaveDirectory().resolve("region");
            Files.createDirectories(region);
            for (Path file : files) {
                Files.copy(file, region.resolve(file.getFileName()), StandardCopyOption.REPLACE_EXISTING);
            }
        } catch (IOException e) {
            throw new RuntimeException(e);
        }
        try (TestSingleplayerContext sp = save.open()) {
            context.runOnClient(client -> {
                client.options.hideGui = true;
                client.options.renderDistance().set(24);
            });
            sp.getServer().runCommand("gamemode spectator @p");
            sp.getServer().runCommand("time set 3000");
            sp.getServer().runCommand("weather clear");
            sp.getServer().runCommand("gamerule advance_time false");
            for (String line : Files.readAllLines(out.resolve("views.txt"))) {
                String[] v = line.split(" ");
                sp.getServer().runCommand("tp @p " + v[1] + " " + v[2] + " " + v[3] + " " + v[4] + " " + v[5]);
                context.waitTicks(100);
                sp.getClientWorld().waitForChunksRender();
                context.waitTicks(100);
                System.out.println("PROBE view " + v[0]);
                context.takeScreenshot(v[0]);
            }
        } catch (IOException e) {
            throw new RuntimeException(e);
        }
    }
}
