from pathlib import Path
import json

root = Path("project")
base = root / "src/main/java/com/chronos/watch"

# Convert both weapons into hold-to-aim / release-to-fire weapons.
# Vanilla BOW use animation supplies the proper square Steve arm pose.
plasma = """package com.chronos.watch.item;

import com.chronos.watch.ChronosEntities;
import com.chronos.watch.ChronosSounds;
import com.chronos.watch.robot.PlasmaBoltEntity;
import net.minecraft.entity.LivingEntity;
import net.minecraft.entity.player.PlayerEntity;
import net.minecraft.item.Item;
import net.minecraft.item.ItemStack;
import net.minecraft.sound.SoundCategory;
import net.minecraft.util.Hand;
import net.minecraft.util.TypedActionResult;
import net.minecraft.util.UseAction;
import net.minecraft.util.math.Vec3d;
import net.minecraft.world.World;

/** Chargeable plasma sidearm. Hold to steady aim; release to fire. */
public class PlasmaBlasterItem extends Item {
    private static final int MAX_CHARGE = 24;

    public PlasmaBlasterItem(Settings settings) { super(settings); }

    @Override public int getMaxUseTime(ItemStack stack) { return 72000; }
    @Override public UseAction getUseAction(ItemStack stack) { return UseAction.NONE; }

    @Override
    public TypedActionResult<ItemStack> use(World world, PlayerEntity player, Hand hand) {
        ItemStack stack = player.getStackInHand(hand);
        if (player.getItemCooldownManager().isCoolingDown(this)) return TypedActionResult.fail(stack);
        player.setCurrentHand(hand);
        return TypedActionResult.consume(stack);
    }

    @Override
    public void onStoppedUsing(ItemStack stack, World world, LivingEntity user, int remainingUseTicks) {
        if (world.isClient || !(user instanceof PlayerEntity player)
                || player.getItemCooldownManager().isCoolingDown(this)) return;
        int charge = Math.max(0, Math.min(MAX_CHARGE, getMaxUseTime(stack) - remainingUseTicks));
        float power = 0.72f + 0.28f * charge / MAX_CHARGE;
        PlasmaBoltEntity bolt = new PlasmaBoltEntity(ChronosEntities.PLASMA_BOLT, world);
        bolt.setOwner(player);
        Vec3d look = player.getRotationVec(1.0f);
        Vec3d muzzle = player.getEyePos().add(look.multiply(0.48));
        bolt.setPosition(muzzle.x, muzzle.y, muzzle.z);
        bolt.setVelocity(player, player.getPitch(), player.getYaw(), 0.0f, 3.0f + 0.45f * power, 0.35f);
        bolt.damage = 5.0f * power;
        world.spawnEntity(bolt);
        world.playSound(null, player.getX(), player.getY(), player.getZ(), ChronosSounds.PLASMA,
                SoundCategory.PLAYERS, 0.72f, 1.42f + 0.16f * power);
        world.playSound(null, player.getX(), player.getY(), player.getZ(),
                net.minecraft.sound.SoundEvents.BLOCK_BEACON_ACTIVATE,
                SoundCategory.PLAYERS, 0.22f, 1.65f);
        ((net.minecraft.server.world.ServerWorld) world).spawnParticles(net.minecraft.particle.ParticleTypes.ELECTRIC_SPARK,
                muzzle.x, muzzle.y, muzzle.z, 10, 0.08, 0.08, 0.08, 0.08);
        stack.damage(1, player, p -> p.sendToolBreakStatus(player.getActiveHand()));
        player.getItemCooldownManager().set(this, 7);
    }
}
"""
(base / "item/PlasmaBlasterItem.java").write_text(plasma)

heavy = """package com.chronos.watch.item;

import com.chronos.watch.ChronosEntities;
import com.chronos.watch.ChronosSounds;
import com.chronos.watch.robot.PlasmaBoltEntity;
import net.minecraft.entity.LivingEntity;
import net.minecraft.entity.player.PlayerEntity;
import net.minecraft.item.Item;
import net.minecraft.item.ItemStack;
import net.minecraft.sound.SoundCategory;
import net.minecraft.util.Hand;
import net.minecraft.util.TypedActionResult;
import net.minecraft.util.UseAction;
import net.minecraft.util.math.Vec3d;
import net.minecraft.world.World;

/** Heavy impulse cannon. A longer hold stabilizes the shot before release. */
public class HeavyPulsatorItem extends Item {
    private static final int MAX_CHARGE = 36;

    public HeavyPulsatorItem(Settings settings) { super(settings); }

    @Override public int getMaxUseTime(ItemStack stack) { return 72000; }
    @Override public UseAction getUseAction(ItemStack stack) { return UseAction.NONE; }

    @Override
    public TypedActionResult<ItemStack> use(World world, PlayerEntity player, Hand hand) {
        ItemStack stack = player.getStackInHand(hand);
        if (player.getItemCooldownManager().isCoolingDown(this)) return TypedActionResult.fail(stack);
        player.setCurrentHand(hand);
        return TypedActionResult.consume(stack);
    }

    @Override
    public void onStoppedUsing(ItemStack stack, World world, LivingEntity user, int remainingUseTicks) {
        if (world.isClient || !(user instanceof PlayerEntity player)
                || player.getItemCooldownManager().isCoolingDown(this)) return;
        int charge = Math.max(0, Math.min(MAX_CHARGE, getMaxUseTime(stack) - remainingUseTicks));
        float power = 0.78f + 0.22f * charge / MAX_CHARGE;
        PlasmaBoltEntity bolt = new PlasmaBoltEntity(ChronosEntities.PLASMA_BOLT, world);
        bolt.setOwner(player);
        Vec3d look = player.getRotationVec(1.0f);
        Vec3d muzzle = player.getEyePos().add(look.multiply(0.62));
        bolt.setPosition(muzzle.x, muzzle.y, muzzle.z);
        bolt.setVelocity(player, player.getPitch(), player.getYaw(), 0.0f, 2.15f + 0.25f * power, 0.12f);
        bolt.damage = 14.0f * power;
        bolt.aoe = 3.5f;
        world.spawnEntity(bolt);
        world.playSound(null, player.getX(), player.getY(), player.getZ(), ChronosSounds.SHOCK,
                SoundCategory.PLAYERS, 0.72f, 0.72f + 0.12f * power);
        world.playSound(null, player.getX(), player.getY(), player.getZ(),
                net.minecraft.sound.SoundEvents.ENTITY_WARDEN_SONIC_BOOM,
                SoundCategory.PLAYERS, 0.42f, 0.62f);
        ((net.minecraft.server.world.ServerWorld) world).spawnParticles(net.minecraft.particle.ParticleTypes.ELECTRIC_SPARK,
                muzzle.x, muzzle.y, muzzle.z, 18, 0.12, 0.12, 0.12, 0.1);
        stack.damage(1, player, p -> p.sendToolBreakStatus(player.getActiveHand()));
        player.getItemCooldownManager().set(this, 42);
    }
}
"""
(base / "item/HeavyPulsatorItem.java").write_text(heavy)

# Zoom only while the matching item is actively being drawn, not merely while RMB is held.
mixin = base / "mixin/client/GameRendererMixin.java"
mixin.write_text("""package com.chronos.watch.mixin.client;

import com.chronos.watch.ChronosItems;
import net.minecraft.client.MinecraftClient;
import net.minecraft.client.render.Camera;
import net.minecraft.client.render.GameRenderer;
import net.minecraft.item.ItemStack;
import org.spongepowered.asm.mixin.Mixin;
import org.spongepowered.asm.mixin.injection.At;
import org.spongepowered.asm.mixin.injection.Inject;
import org.spongepowered.asm.mixin.injection.callback.CallbackInfoReturnable;

@Mixin(GameRenderer.class)
public abstract class GameRendererMixin {
    @Inject(method="getFov", at=@At("RETURN"), cancellable=true, require=0)
    private void chronos$aimZoom(Camera camera, float tickDelta, boolean changingFov,
                                 CallbackInfoReturnable<Double> cir) {
        MinecraftClient client = MinecraftClient.getInstance();
        if (client.player == null || !client.player.isUsingItem()) return;
        ItemStack active = client.player.getActiveItem();
        if (active.isOf(ChronosItems.PLASMA_BLASTER) || active.isOf(ChronosItems.HEAVY_PULSATOR)) {
            cir.setReturnValue(cir.getReturnValue() * 0.85);
        }
    }
}
""")

# Remove the previous matrix push/pop hack. UseAction.NONE gives vanilla's supported
# square-arm aiming pose and avoids leaving the matrix stack unbalanced.
held = base / "mixin/client/HeldItemRendererMixin.java"
s = held.read_text()
start = s.find("    private boolean chronos$isWeapon")
end = s.find("    @Inject(method = \"renderItem(", start)
if start >= 0 and end > start:
    s = s[:start] + s[end:]
for imp in [
    "import com.chronos.watch.ChronosItems;\n",
    "import net.minecraft.client.MinecraftClient;\n",
    "import net.minecraft.client.network.AbstractClientPlayerEntity;\n",
    "import net.minecraft.item.ItemStack;\n",
    "import net.minecraft.util.Hand;\n",
    "import net.minecraft.util.math.RotationAxis;\n",
]:
    s = s.replace(imp, "")
held.write_text(s)


# Visible in-game charge indicator for both energy weapons.
gauge = base / "mixin/client/ChargeGaugeMixin.java"
gauge.write_text("""package com.chronos.watch.mixin.client;

import com.chronos.watch.ChronosItems;
import net.minecraft.client.MinecraftClient;
import net.minecraft.client.gui.DrawContext;
import net.minecraft.client.gui.hud.InGameHud;
import net.minecraft.item.ItemStack;
import org.spongepowered.asm.mixin.Mixin;
import org.spongepowered.asm.mixin.injection.At;
import org.spongepowered.asm.mixin.injection.Inject;
import org.spongepowered.asm.mixin.injection.callback.CallbackInfo;

@Mixin(InGameHud.class)
public abstract class ChargeGaugeMixin {
    @Inject(method = "render", at = @At("TAIL"), require = 0)
    private void chronos$drawChargeGauge(DrawContext context, float tickDelta, CallbackInfo ci) {
        MinecraftClient client = MinecraftClient.getInstance();
        if (client.player == null || !client.player.isUsingItem()) return;
        ItemStack active = client.player.getActiveItem();
        boolean heavy = active.isOf(ChronosItems.HEAVY_PULSATOR);
        if (!heavy && !active.isOf(ChronosItems.PLASMA_BLASTER)) return;

        int max = heavy ? 36 : 24;
        int ticks = Math.min(max, client.player.getItemUseTime());
        float progress = ticks / (float) max;
        int width = 94, x = context.getScaledWindowWidth() / 2 - width / 2;
        int y = context.getScaledWindowHeight() / 2 + 25;
        int fill = Math.round((width - 2) * progress);
        int color = heavy ? 0xFFFF963D : 0xFF42DFFF;

        context.fill(x, y, x + width, y + 13, 0xCC080D18);
        context.fill(x + 1, y + 1, x + width - 1, y + 12, 0xFF202B3A);
        if (fill > 0) {
            context.fill(x + 2, y + 3, x + 2 + fill, y + 10, color);
            if (fill > 5) context.fill(x + 2, y + 3, x + 2 + fill, y + 5, 0x99FFFFFF);
        }
        String label = (heavy ? "PULSATOR CORE " : "PLASMA CELL ") + Math.round(progress * 100) + "%";
        context.drawCenteredTextWithShadow(client.textRenderer, label, x + width / 2, y - 10, color);
        if (progress >= 1.0f) {
            context.drawCenteredTextWithShadow(client.textRenderer, "CHARGE READY", x + width / 2, y + 16, 0xFF9DFFCE);
        }
    }
}
""")

# Register the charge HUD mixin in the existing client mixin list.
mixins = root / "src/main/resources/chronos_watch.mixins.json"
config = json.loads(mixins.read_text())
client_mixins = config.setdefault("client", [])
if "client.ChargeGaugeMixin" not in client_mixins:
    client_mixins.append("client.ChargeGaugeMixin")
mixins.write_text(json.dumps(config, indent=2) + "\\n")

print("Charge weapons and visible HUD energy gauge installed.")
