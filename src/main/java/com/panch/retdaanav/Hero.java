package com.panch.retdaanav;

import com.mojang.serialization.Codec;
import io.netty.buffer.ByteBuf;
import net.fabricmc.fabric.api.attachment.v1.AttachmentRegistry;
import net.fabricmc.fabric.api.attachment.v1.AttachmentType;
import net.fabricmc.fabric.api.entity.event.v1.ServerLivingEntityEvents;
import net.fabricmc.fabric.api.event.lifecycle.v1.ServerTickEvents;
import net.fabricmc.fabric.api.event.player.PlayerBlockBreakEvents;
import net.fabricmc.fabric.api.event.player.UseEntityCallback;
import net.fabricmc.fabric.api.networking.v1.PayloadTypeRegistry;
import net.fabricmc.fabric.api.networking.v1.ServerPlayNetworking;
import net.minecraft.ChatFormatting;
import net.minecraft.core.BlockPos;
import net.minecraft.network.chat.Component;
import net.minecraft.network.codec.ByteBufCodecs;
import net.minecraft.network.codec.StreamCodec;
import net.minecraft.network.protocol.common.custom.CustomPacketPayload;
import net.minecraft.resources.Identifier;
import net.minecraft.server.MinecraftServer;
import net.minecraft.server.level.ServerLevel;
import net.minecraft.server.level.ServerPlayer;
import net.minecraft.sounds.SoundEvents;
import net.minecraft.sounds.SoundSource;
import net.minecraft.tags.BlockTags;
import net.minecraft.world.InteractionHand;
import net.minecraft.world.InteractionResult;
import net.minecraft.world.entity.EntitySpawnReason;
import net.minecraft.world.entity.EntityType;
import net.minecraft.world.entity.LivingEntity;
import net.minecraft.world.entity.ai.attributes.AttributeInstance;
import net.minecraft.world.entity.ai.attributes.AttributeModifier;
import net.minecraft.world.entity.ai.attributes.Attributes;
import net.minecraft.world.entity.npc.villager.Villager;
import net.minecraft.world.entity.player.Player;
import net.minecraft.world.level.block.Blocks;
import net.minecraft.world.level.block.state.BlockState;
import net.minecraft.world.level.levelgen.Heightmap;
import net.minecraft.world.phys.AABB;

import java.util.ArrayList;
import java.util.List;
import java.util.function.Predicate;

/**
 * The player's growth: stat points earned from the Quest Master of each village and from the great beasts,
 * spent on Health, Melee, Ability and Cooldown.
 */
public final class Hero {
    public static final int HEALTH = 0, MELEE = 1, ABILITY = 2, COOLDOWN = 3;
    public static final String[] STATS = {"Health", "Melee", "Ability", "Cooldown"};
    public static final int[] CAP = {100, 100, 100, 40};

    public record Quest(String text, int need, int reward, EntityType<?> prey, Predicate<BlockState> ore) {
    }

    public static final List<Quest> QUESTS = List.of(
            new Quest("Slay zombies", 6, 3, EntityType.ZOMBIE, null),
            new Quest("Slay skeletons", 6, 3, EntityType.SKELETON, null),
            new Quest("Slay spiders", 5, 3, EntityType.SPIDER, null),
            new Quest("Slay creepers", 4, 4, EntityType.CREEPER, null),
            new Quest("Mine iron ore", 12, 3, null, s -> s.is(BlockTags.IRON_ORES)),
            new Quest("Slay endermen", 3, 5, EntityType.ENDERMAN, null),
            new Quest("Mine diamond ore", 3, 5, null, s -> s.is(BlockTags.DIAMOND_ORES)),
            new Quest("Mine coal ore", 20, 2, null, s -> s.is(BlockTags.COAL_ORES)));

    /** where the villages stand */
    private static final int[][] VILLAGES = {{314, 1356}, {120, -900}, {-750, -3390}, {-3278, 400}, {3396, -82},
            {-112, 2568}, {-300, 2720}};
    private static final String MASTER = "panch_quest";

    /** points, health, melee, ability, cooldown, quest (0 = none, else index + 1), progress */
    private static final AttachmentType<List<Integer>> DATA = AttachmentRegistry.create(
            Identifier.fromNamespaceAndPath(RetDaanavMod.MODID, "hero"),
            builder -> builder.persistent(Codec.INT.listOf()).copyOnDeath());
    private static final int POINTS = 0, FIRST_STAT = 1, QUEST = 5, PROGRESS = 6, SIZE = 7;

    /** server to client */
    public record Sheet(List<Integer> values) implements CustomPacketPayload {
        public static final Type<Sheet> TYPE = new Type<>(Identifier.fromNamespaceAndPath(RetDaanavMod.MODID, "sheet"));
        public static final StreamCodec<ByteBuf, Sheet> CODEC = StreamCodec.composite(
                ByteBufCodecs.VAR_INT.apply(ByteBufCodecs.list()), Sheet::values, Sheet::new);

        @Override
        public Type<Sheet> type() {
            return TYPE;
        }
    }

    /** client to server */
    public record Spend(int stat, int amount) implements CustomPacketPayload {
        public static final Type<Spend> TYPE = new Type<>(Identifier.fromNamespaceAndPath(RetDaanavMod.MODID, "spend"));
        public static final StreamCodec<ByteBuf, Spend> CODEC = StreamCodec.composite(
                ByteBufCodecs.VAR_INT, Spend::stat, ByteBufCodecs.VAR_INT, Spend::amount, Spend::new);

        @Override
        public Type<Spend> type() {
            return TYPE;
        }
    }

    private static final int[] waited = new int[VILLAGES.length];

    public static void register() {
        PayloadTypeRegistry.playS2C().register(Sheet.TYPE, Sheet.CODEC);
        PayloadTypeRegistry.playC2S().register(Spend.TYPE, Spend.CODEC);
        ServerPlayNetworking.registerGlobalReceiver(Spend.TYPE,
                (payload, context) -> spend(context.player(), payload.stat(), payload.amount()));
        ServerTickEvents.END_SERVER_TICK.register(Hero::tick);
        UseEntityCallback.EVENT.register((player, level, hand, entity, hit) -> {
            if (player instanceof ServerPlayer server && entity.getTags().contains(MASTER)) {
                if (hand == InteractionHand.MAIN_HAND) {
                    talk(server);
                }
                return InteractionResult.SUCCESS;
            }
            return InteractionResult.PASS;
        });
        ServerLivingEntityEvents.AFTER_DEATH.register((entity, source) -> {
            if (source.getEntity() instanceof ServerPlayer player) {
                count(player, q -> q.prey() == entity.getType());
            }
            reward(entity);
        });
        PlayerBlockBreakEvents.AFTER.register((level, player, pos, state, blockEntity) -> {
            if (player instanceof ServerPlayer server) {
                count(server, q -> q.ore() != null && q.ore().test(state));
            }
        });
    }

    private static List<Integer> data(Player player) {
        List<Integer> out = new ArrayList<>(player.getAttachedOrElse(DATA, List.of()));
        while (out.size() < SIZE) {
            out.add(0);
        }
        return out;
    }

    private static void save(ServerPlayer player, List<Integer> values) {
        player.setAttached(DATA, List.copyOf(values));
        ServerPlayNetworking.send(player, new Sheet(List.copyOf(values)));
    }

    public static float abilityPower(Player player) {
        return 1 + 0.03F * data(player).get(FIRST_STAT + ABILITY);
    }

    public static float cooldownFactor(Player player) {
        return 1 - 0.015F * data(player).get(FIRST_STAT + COOLDOWN);
    }

    public static void give(ServerPlayer player, int points) {
        List<Integer> d = data(player);
        d.set(POINTS, d.get(POINTS) + points);
        save(player, d);
        player.displayClientMessage(Component.literal("+" + points + " stat points  -  press [K] to spend them")
                .withStyle(ChatFormatting.GOLD), false);
        ((ServerLevel) player.level()).playSound(null, player.getX(), player.getY(), player.getZ(),
                SoundEvents.PLAYER_LEVELUP, SoundSource.PLAYERS, 0.8F, 1.1F);
    }

    public static void spend(ServerPlayer player, int stat, int amount) {
        if (stat < 0 || stat > COOLDOWN) {
            return;
        }
        List<Integer> d = data(player);
        int n = Math.min(Math.min(amount, d.get(POINTS)), CAP[stat] - d.get(FIRST_STAT + stat));
        if (n <= 0) {
            return;
        }
        d.set(POINTS, d.get(POINTS) - n);
        d.set(FIRST_STAT + stat, d.get(FIRST_STAT + stat) + n);
        save(player, d);
        apply(player);
        if (stat == HEALTH) {
            player.heal(n * 4);
        }
    }

    /** put the health and melee points onto the body */
    private static void apply(ServerPlayer player) {
        List<Integer> d = data(player);
        set(player.getAttribute(Attributes.MAX_HEALTH), "health", d.get(FIRST_STAT + HEALTH) * 4,
                AttributeModifier.Operation.ADD_VALUE);
        set(player.getAttribute(Attributes.ATTACK_DAMAGE), "melee", d.get(FIRST_STAT + MELEE) * 0.04,
                AttributeModifier.Operation.ADD_MULTIPLIED_TOTAL);
    }

    private static void set(AttributeInstance attribute, String name, double amount, AttributeModifier.Operation how) {
        if (attribute == null) {
            return;
        }
        Identifier id = Identifier.fromNamespaceAndPath(RetDaanavMod.MODID, "stat_" + name);
        AttributeModifier old = attribute.getModifier(id);
        if (amount == 0) {
            attribute.removeModifier(id);
        } else if (old == null || old.amount() != amount) {
            attribute.addOrReplacePermanentModifier(new AttributeModifier(id, amount, how));
        }
    }

    private static void reward(LivingEntity beast) {
        int points = beast instanceof Dragon || beast instanceof Leviathan ? 10 : beast instanceof SandWorm ? 8 : 0;
        if (points > 0 && beast.level() instanceof ServerLevel level) {
            for (ServerPlayer player : level.players()) {
                if (player.distanceTo(beast) < 100) {
                    give(player, points);
                }
            }
        }
    }

    private static void count(ServerPlayer player, Predicate<Quest> matches) {
        List<Integer> d = data(player);
        int q = d.get(QUEST) - 1;
        if (q < 0 || q >= QUESTS.size() || !matches.test(QUESTS.get(q)) || d.get(PROGRESS) >= QUESTS.get(q).need()) {
            return;
        }
        d.set(PROGRESS, d.get(PROGRESS) + 1);
        save(player, d);
        if (d.get(PROGRESS) >= QUESTS.get(q).need()) {
            player.displayClientMessage(Component.literal("Quest complete! Return to a Quest Master")
                    .withStyle(ChatFormatting.GOLD), false);
        }
    }

    public static void talk(ServerPlayer player) {
        List<Integer> d = data(player);
        int q = d.get(QUEST) - 1;
        if (q >= 0 && q < QUESTS.size() && d.get(PROGRESS) >= QUESTS.get(q).need()) {
            d.set(QUEST, 0);
            d.set(PROGRESS, 0);
            save(player, d);
            give(player, QUESTS.get(q).reward());
            return;
        }
        if (q < 0 || q >= QUESTS.size()) {
            q = player.getRandom().nextInt(QUESTS.size());
            d.set(QUEST, q + 1);
            d.set(PROGRESS, 0);
            save(player, d);
        }
        Quest quest = QUESTS.get(q);
        player.displayClientMessage(Component.literal("Quest Master: " + quest.text() + " (" + d.get(PROGRESS) + "/"
                + quest.need() + "). Reward: " + quest.reward() + " stat points.").withStyle(ChatFormatting.YELLOW), false);
    }

    public static boolean summonMaster(ServerLevel level, BlockPos at) {
        Villager villager = EntityType.VILLAGER.create(level, EntitySpawnReason.EVENT);
        if (villager == null) {
            return false;
        }
        villager.setPos(at.getX() + 0.5, at.getY(), at.getZ() + 0.5);
        villager.setCustomName(Component.literal("Quest Master").withStyle(ChatFormatting.GOLD));
        villager.setCustomNameVisible(true);
        villager.addTag(MASTER);
        villager.setNoAi(true);
        villager.setInvulnerable(true);
        villager.setPersistenceRequired();
        return level.addFreshEntity(villager);
    }

    private static void tick(MinecraftServer server) {
        if (server.getTickCount() % 40 != 0) {
            return;
        }
        for (ServerPlayer player : server.getPlayerList().getPlayers()) {
            apply(player);
            ServerPlayNetworking.send(player, new Sheet(data(player)));
        }
        ServerLevel level = server.overworld();
        for (int i = 0; i < VILLAGES.length; i++) {
            int x = VILLAGES[i][0], z = VILLAGES[i][1];
            boolean near = level.players().stream().anyMatch(p -> Math.hypot(p.getX() - x, p.getZ() - z) < 72);
            if (!near || !level.isPositionEntityTicking(new BlockPos(x, 64, z))
                    || !level.getEntitiesOfClass(Villager.class, new AABB(x - 48, -64, z - 48, x + 48, 320, z + 48),
                    v -> v.getTags().contains(MASTER)).isEmpty()) {
                waited[i] = 0;
                continue;
            }
            // wait a few checks so that a saved one has time to load
            if (++waited[i] >= 4) {
                waited[i] = 0;
                BlockPos spot = street(level, x, z);
                if (spot != null) {
                    summonMaster(level, spot);
                }
            }
        }
    }

    /** open ground near the village's middle, not a roof */
    private static BlockPos street(ServerLevel level, int x, int z) {
        for (int r = 0; r <= 24; r++) {
            for (int dx = -r; dx <= r; dx++) {
                for (int dz = -r; dz <= r; dz++) {
                    if (Math.max(Math.abs(dx), Math.abs(dz)) != r || !level.hasChunk((x + dx) >> 4, (z + dz) >> 4)) {
                        continue;
                    }
                    int y = level.getHeight(Heightmap.Types.MOTION_BLOCKING_NO_LEAVES, x + dx, z + dz);
                    BlockState below = level.getBlockState(new BlockPos(x + dx, y - 1, z + dz));
                    if (below.is(Blocks.GRASS_BLOCK) || below.is(Blocks.DIRT_PATH) || below.is(Blocks.SAND)
                            || below.is(Blocks.GRAVEL) || below.is(Blocks.COBBLESTONE) || below.is(Blocks.SNOW_BLOCK)) {
                        return new BlockPos(x + dx, y, z + dz);
                    }
                }
            }
        }
        return null;
    }
}
