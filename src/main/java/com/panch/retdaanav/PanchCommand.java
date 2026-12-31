package com.panch.retdaanav;

import com.mojang.brigadier.context.CommandContext;
import net.fabricmc.fabric.api.command.v2.CommandRegistrationCallback;
import net.minecraft.ChatFormatting;
import net.minecraft.commands.CommandSourceStack;
import net.minecraft.commands.Commands;
import net.minecraft.network.chat.ClickEvent;
import net.minecraft.network.chat.Component;
import net.minecraft.world.phys.Vec3;

import java.util.Arrays;
import java.util.Comparator;

/** /panch locate <place>: vanilla /locate cannot read a hand-built world, this can. */
public final class PanchCommand {
    public static void register() {
        CommandRegistrationCallback.EVENT.register((dispatcher, registry, environment) -> {
            var locate = Commands.literal("locate").executes(PanchCommand::list);
            for (String name : Places.PLACES.keySet()) {
                locate.then(Commands.literal(name).executes(context -> locate(context, name)));
            }
            var check = Commands.literal("check");
            var bulao = Commands.literal("bulao").requires(Commands.hasPermission(Commands.LEVEL_GAMEMASTERS));
            for (String name : new String[]{"dragon", "leviathan", "worm"}) {
                check.then(Commands.literal(name).executes(context -> say(context,
                        BossHomes.status(context.getSource().getServer().overworld(), name))));
                bulao.then(Commands.literal(name).executes(context -> say(context,
                        BossHomes.summon(context.getSource().getServer().overworld(), name))));
            }
            // to try the powers without the fight (needs cheats)
            var wings = Commands.literal("wings").requires(Commands.hasPermission(Commands.LEVEL_GAMEMASTERS))
                    .executes(context -> {
                        Powers.grant(context.getSource().getPlayerOrException());
                        return 1;
                    })
                    .then(Commands.literal("storm").executes(context -> {
                        Powers.storm(context.getSource().getPlayerOrException());
                        return 1;
                    }));
            var quest = Commands.literal("quest").requires(Commands.hasPermission(Commands.LEVEL_GAMEMASTERS))
                    .executes(context -> {
                        var player = context.getSource().getPlayerOrException();
                        Hero.summonMaster(context.getSource().getLevel(), player.blockPosition().relative(player.getDirection(), 2));
                        return 1;
                    })
                    .then(Commands.literal("talk").executes(context -> {
                        Hero.talk(context.getSource().getPlayerOrException());
                        return 1;
                    }));
            var points = Commands.literal("points").requires(Commands.hasPermission(Commands.LEVEL_GAMEMASTERS))
                    .executes(context -> {
                        Hero.give(context.getSource().getPlayerOrException(), 50);
                        return 1;
                    });
            dispatcher.register(Commands.literal("panch").executes(PanchCommand::list)
                    .then(locate).then(check).then(bulao).then(wings).then(quest).then(points));
        });
    }

    private static int say(CommandContext<CommandSourceStack> context, String text) {
        context.getSource().sendSuccess(() -> Component.literal(text).withStyle(ChatFormatting.GOLD), false);
        return 1;
    }

    private static int list(CommandContext<CommandSourceStack> context) {
        context.getSource().sendSuccess(() -> Component.literal("/panch locate "
                + String.join(" | ", Places.PLACES.keySet())), false);
        return 1;
    }

    private static int locate(CommandContext<CommandSourceStack> context, String name) {
        Vec3 from = context.getSource().getPosition();
        int[][] spots = Places.PLACES.get(name).clone();
        Arrays.sort(spots, Comparator.comparingDouble(p -> Math.hypot(p[0] - from.x, p[2] - from.z)));
        context.getSource().sendSuccess(() -> Component.literal("Sabse paas: " + name).withStyle(ChatFormatting.GOLD), false);
        for (int i = 0; i < Math.min(3, spots.length); i++) {
            int[] p = spots[i];
            int away = (int) Math.hypot(p[0] - from.x, p[2] - from.z);
            String tp = "/tp @s " + p[0] + " " + p[1] + " " + p[2];
            context.getSource().sendSuccess(() -> Component.literal("  [" + p[0] + " " + p[1] + " " + p[2] + "]  "
                    + away + " block door (click = teleport)").withStyle(style -> style
                    .withColor(ChatFormatting.GREEN).withClickEvent(new ClickEvent.RunCommand(tp))), false);
        }
        return spots.length;
    }
}
