package com.panch.retdaanav;

import net.minecraft.world.entity.EntityType;
import net.minecraft.world.entity.MobCategory;
import net.neoforged.bus.api.IEventBus;
import net.neoforged.fml.common.Mod;
import net.neoforged.neoforge.event.entity.EntityAttributeCreationEvent;
import net.neoforged.neoforge.registries.DeferredHolder;
import net.neoforged.neoforge.registries.DeferredRegister;

@Mod(RetDaanavMod.MODID)
public class RetDaanavMod {
    public static final String MODID = "retdaanav";
    public static final DeferredRegister.Entities ENTITIES = DeferredRegister.createEntities(MODID);
    public static final DeferredHolder<EntityType<?>, EntityType<SandWorm>> SAND_WORM =
            ENTITIES.registerEntityType("ret_daanav", SandWorm::new, MobCategory.MONSTER,
                    b -> b.sized(6.0F, 7.0F).clientTrackingRange(12).updateInterval(1).fireImmune());

    public RetDaanavMod(IEventBus bus) {
        ENTITIES.register(bus);
        bus.addListener(EntityAttributeCreationEvent.class,
                e -> e.put(SAND_WORM.get(), SandWorm.createAttributes().build()));
    }
}
