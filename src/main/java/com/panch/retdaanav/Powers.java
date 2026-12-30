package com.panch.retdaanav;

import com.mojang.serialization.Codec;
import io.netty.buffer.ByteBuf;
import net.fabricmc.fabric.api.attachment.v1.AttachmentRegistry;
import net.fabricmc.fabric.api.attachment.v1.AttachmentType;
import net.fabricmc.fabric.api.entity.event.v1.ServerLivingEntityEvents;
import net.fabricmc.fabric.api.event.lifecycle.v1.ServerTickEvents;
import net.fabricmc.fabric.api.networking.v1.PayloadTypeRegistry;
import net.fabricmc.fabric.api.networking.v1.PlayerLookup;
import net.fabricmc.fabric.api.networking.v1.ServerPlayNetworking;
import net.minecraft.ChatFormatting;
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
import net.minecraft.world.entity.EntitySpawnReason;
import net.minecraft.world.level.ClipContext;
import net.minecraft.world.phys.Vec3;

import java.util.HashMap;
import java.util.Map;
import java.util.UUID;

/** Powers won from the great beasts. The first: the Dragon's wings, and with them Featherstorm (G). */
public final class Powers {
    public static final int CAST_TICKS = 120, COOLDOWN = 240;
    public static final int TOGGLE = 0, STORM = 1;
    private static final int NONE = 0, OWNED = 1, WORN = 2;

    private static final AttachmentType<Integer> WINGS = AttachmentRegistry.create(
            Identifier.fromNamespaceAndPath(RetDaanavMod.MODID, "dragon_wings"),
            builder -> builder.persistent(Codec.INT).copyOnDeath());
    /** ticks since a cast began, per caster */
    private static final Map<UUID, Integer> CASTING = new HashMap<>();
    private static final Map<UUID, Long> READY_AT = new HashMap<>();
    /** players who can fly only because of the wings */
    private static final Map<UUID, Boolean> LENT_FLIGHT = new HashMap<>();

    /** client to server: a key was pressed */
    public record Press(int what) implements CustomPacketPayload {
        public static final Type<Press> TYPE = new Type<>(Identifier.fromNamespaceAndPath(RetDaanavMod.MODID, "press"));
        public static final StreamCodec<ByteBuf, Press> CODEC =
                StreamCodec.composite(ByteBufCodecs.VAR_INT, Press::what, Press::new);

        @Override
        public Type<Press> type() {
            return TYPE;
        }
    }

    /** server to client: how one player's wings are */
    public record Sync(int entity, boolean wings, boolean flying, int cast) implements CustomPacketPayload {
        public static final Type<Sync> TYPE = new Type<>(Identifier.fromNamespaceAndPath(RetDaanavMod.MODID, "wings"));
        public static final StreamCodec<ByteBuf, Sync> CODEC = StreamCodec.composite(
                ByteBufCodecs.VAR_INT, Sync::entity, ByteBufCodecs.BOOL, Sync::wings,
                ByteBufCodecs.BOOL, Sync::flying, ByteBufCodecs.VAR_INT, Sync::cast, Sync::new);

        @Override
        public Type<Sync> type() {
            return TYPE;
        }
    }

    public static void register() {
        PayloadTypeRegistry.playC2S().register(Press.TYPE, Press.CODEC);
        PayloadTypeRegistry.playS2C().register(Sync.TYPE, Sync.CODEC);
        ServerPlayNetworking.registerGlobalReceiver(Press.TYPE, (payload, context) -> {
            if (payload.what() == TOGGLE) {
                toggle(context.player());
            } else if (payload.what() == STORM) {
                storm(context.player());
            }
        });
        ServerTickEvents.END_SERVER_TICK.register(Powers::tick);
        ServerLivingEntityEvents.AFTER_DEATH.register((entity, source) -> {
            if (entity instanceof Dragon && entity.level() instanceof ServerLevel level) {
                // everyone who stood in the fight earns them
                for (ServerPlayer player : level.players()) {
                    if (player.distanceTo(entity) < 100 && player.getAttachedOrElse(WINGS, NONE) == NONE) {
                        grant(player);
                    }
                }
            }
        });
    }

    public static void grant(ServerPlayer player) {
        player.setAttached(WINGS, WORN);
        player.displayClientMessage(Component.literal(
                "Dragon Wings unlocked!  [V] wear / stow   [G] Featherstorm   double jump: fly")
                .withStyle(ChatFormatting.GOLD), false);
        ((ServerLevel) player.level()).playSound(null, player.getX(), player.getY(), player.getZ(),
                SoundEvents.ENDER_DRAGON_GROWL, SoundSource.PLAYERS, 0.8F, 1.3F);
    }

    public static void toggle(ServerPlayer player) {
        int state = player.getAttachedOrElse(WINGS, NONE);
        if (state == NONE) {
            say(player, "Defeat the Dragon to earn its wings");
            return;
        }
        player.setAttached(WINGS, state == WORN ? OWNED : WORN);
        CASTING.remove(player.getUUID());
        ((ServerLevel) player.level()).playSound(null, player.getX(), player.getY(), player.getZ(),
                SoundEvents.ENDER_DRAGON_FLAP, SoundSource.PLAYERS, 0.7F, state == WORN ? 1.6F : 1.2F);
        say(player, state == WORN ? "Dragon Wings stowed" : "Dragon Wings");
        send(player);
    }

    public static void storm(ServerPlayer player) {
        if (player.getAttachedOrElse(WINGS, NONE) != WORN || player.isSpectator() || !player.isAlive()) {
            say(player, "Featherstorm needs the Dragon Wings  [V]");
            return;
        }
        long now = player.level().getGameTime();
        long ready = READY_AT.getOrDefault(player.getUUID(), 0L);
        if (CASTING.containsKey(player.getUUID())) {
            return;
        }
        // (ready can lie far ahead after moving to another world; then it is stale)
        if (now < ready && ready - now <= CAST_TICKS + COOLDOWN) {
            say(player, "Featherstorm: " + ((ready - now + 19) / 20) + "s");
            return;
        }
        CASTING.put(player.getUUID(), 0);
        READY_AT.put(player.getUUID(), now + CAST_TICKS + COOLDOWN);
        say(player, "FEATHERSTORM");
        send(player);
    }

    private static void say(ServerPlayer player, String text) {
        player.displayClientMessage(Component.literal(text).withStyle(ChatFormatting.GOLD), true);
    }

    private static void send(ServerPlayer player) {
        Sync sync = new Sync(player.getId(), player.getAttachedOrElse(WINGS, NONE) == WORN,
                player.getAbilities().flying, CASTING.getOrDefault(player.getUUID(), -1));
        ServerPlayNetworking.send(player, sync);
        for (ServerPlayer other : PlayerLookup.tracking(player)) {
            if (other != player) {
                ServerPlayNetworking.send(other, sync);
            }
        }
    }

    private static void tick(MinecraftServer server) {
        for (ServerPlayer player : server.getPlayerList().getPlayers()) {
            UUID id = player.getUUID();
            boolean worn = player.getAttachedOrElse(WINGS, NONE) == WORN;
            boolean own = player.isCreative() || player.isSpectator();
            var abilities = player.getAbilities();
            if (worn && !own && !abilities.mayfly) {
                abilities.mayfly = true;
                LENT_FLIGHT.put(id, true);
                player.onUpdateAbilities();
            } else if (!worn && LENT_FLIGHT.remove(id) != null && !own) {
                abilities.mayfly = false;
                abilities.flying = false;
                player.onUpdateAbilities();
            }
            Integer cast = CASTING.get(id);
            if (cast != null) {
                if (!worn || !player.isAlive() || cast >= CAST_TICKS) {
                    CASTING.remove(id);
                    send(player);
                    continue;
                }
                volley(player, cast);
                CASTING.put(id, cast + 1);
            }
            if (server.getTickCount() % 5 == 0) {
                send(player);
            }
        }
    }

    /** What leaves the hands and wings on this tick of the cast. */
    private static void volley(ServerPlayer player, int t) {
        if (t >= 10 && t < 70 && t % 3 == 0) {
            shoot(player, (t / 3) % 2 == 0 ? 1 : -1, 0, 0, false);
        } else if (t >= 70 && t < 100 && t % 4 == 0) {
            int hand = (t / 4) % 2 == 0 ? 1 : -1;
            for (int spread = -1; spread <= 1; spread++) {
                shoot(player, hand, spread * 0.09, 0, false);
            }
            // the wingtips join in
            shoot(player, -hand * 4, 0, 0.9, false);
        } else if (t == 108) {
            shoot(player, 1, 0, 0, true);
            shoot(player, -1, 0, 0, true);
            Vec3 back = player.getLookAngle().scale(-0.45);
            player.push(back.x, 0.12, back.z);
            player.hurtMarked = true;
        }
    }

    /** side: +1 right, -1 left; larger numbers start further out */
    private static void shoot(ServerPlayer player, int side, double spread, double up, boolean great) {
        ServerLevel level = (ServerLevel) player.level();
        Vec3 eye = player.getEyePosition();
        Vec3 look = player.getLookAngle();
        double yaw = Math.toRadians(player.getYRot());
        Vec3 right = new Vec3(-Math.cos(yaw), 0, -Math.sin(yaw));
        Vec3 from = eye.add(look.scale(0.7)).add(right.scale(0.38 * side)).add(0, -0.42 + up, 0);
        // aim at what the crosshair rests on
        Vec3 target = eye.add(look.scale(48));
        target = level.clip(new ClipContext(eye, target, ClipContext.Block.COLLIDER, ClipContext.Fluid.NONE, player)).getLocation();
        if (target.distanceTo(from) < 3) {
            target = eye.add(look.scale(3));
        }
        Vec3 dir = target.subtract(from).normalize();
        Vec3 across = dir.cross(new Vec3(0, 1, 0)).normalize();
        double jitter = great ? 0 : 0.018;
        dir = dir.add(across.scale(spread + player.getRandom().nextGaussian() * jitter))
                .add(0, player.getRandom().nextGaussian() * jitter, 0).normalize();
        Feather feather = RetDaanavMod.FEATHER.create(level, EntitySpawnReason.TRIGGERED);
        if (feather == null) {
            return;
        }
        feather.launch(player, from, dir.scale(great ? 1.5 : 2.1), great);
        level.addFreshEntity(feather);
        level.playSound(null, from.x, from.y, from.z, great ? SoundEvents.BLAZE_SHOOT : SoundEvents.TRIDENT_THROW.value(),
                SoundSource.PLAYERS, great ? 1.4F : 0.35F, great ? 0.7F : 1.5F + player.getRandom().nextFloat() * 0.3F);
    }
}
