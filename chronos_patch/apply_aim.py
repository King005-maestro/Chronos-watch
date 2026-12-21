from pathlib import Path
import json
root=Path("project")
# Add the aim camera mixin.
p=root/"src/main/java/com/chronos/watch/mixin/client/GameRendererMixin.java"
p.write_text("""package com.chronos.watch.mixin.client;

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
        MinecraftClient client=MinecraftClient.getInstance();
        if (client.player==null || !client.options.useKey.isPressed()) return;
        ItemStack held=client.player.getMainHandStack();
        if (held.isOf(ChronosItems.PLASMA_BLASTER) || held.isOf(ChronosItems.HEAVY_PULSATOR))
            cir.setReturnValue(cir.getReturnValue()*0.85);
    }
}
""")

# Animate the normal square Steve right arm with a restrained shoulder-forward aim pose.
p=root/"src/main/java/com/chronos/watch/mixin/client/HeldItemRendererMixin.java"
s=p.read_text()
if "chronos$aimArm" not in s:
    s=s.replace("import com.chronos.watch.client.WatchViewState;","""import com.chronos.watch.ChronosItems;
import com.chronos.watch.client.WatchViewState;
import net.minecraft.client.MinecraftClient;
import net.minecraft.client.network.AbstractClientPlayerEntity;
import net.minecraft.item.ItemStack;
import net.minecraft.util.Hand;
import net.minecraft.util.math.RotationAxis;""")
    marker="    @Inject(method = \"renderItem(FLnet/minecraft/client/util/math/MatrixStack;Lnet/minecraft/client/render/VertexConsumerProvider$Immediate;Lnet/minecraft/client/network/ClientPlayerEntity;I)V\","
    extra="""    private boolean chronos$isWeapon(ItemStack stack) {
        return stack.isOf(ChronosItems.PLASMA_BLASTER) || stack.isOf(ChronosItems.HEAVY_PULSATOR);
    }

    @Inject(method="renderFirstPersonItem", at=@At("HEAD"), require=0)
    private void chronos$aimArm(AbstractClientPlayerEntity player, float tickDelta, float pitch, Hand hand,
            float swingProgress, ItemStack stack, float equipProgress, MatrixStack matrices,
            VertexConsumerProvider vertexConsumers, int light, CallbackInfo ci) {
        if (hand==Hand.MAIN_HAND && chronos$isWeapon(stack) && MinecraftClient.getInstance().options.useKey.isPressed()) {
            matrices.push();
            matrices.translate(0.0f,-0.018f,0.035f);
            matrices.multiply(RotationAxis.POSITIVE_X.rotationDegrees(-3.5f));
        }
    }

    @Inject(method="renderFirstPersonItem", at=@At("RETURN"), require=0)
    private void chronos$restoreAimArm(AbstractClientPlayerEntity player, float tickDelta, float pitch, Hand hand,
            float swingProgress, ItemStack stack, float equipProgress, MatrixStack matrices,
            VertexConsumerProvider vertexConsumers, int light, CallbackInfo ci) {
        if (hand==Hand.MAIN_HAND && chronos$isWeapon(stack) && MinecraftClient.getInstance().options.useKey.isPressed())
            matrices.pop();
    }

"""
    if marker not in s: raise SystemExit("HeldItemRenderer injection marker missing")
    s=s.replace(marker,extra+marker,1)
p.write_text(s)

# Register the new client mixin.
p=root/"src/main/resources/chronos_watch.mixins.json"
data=json.loads(p.read_text())
if "client.GameRendererMixin" not in data["client"]:
    data["client"].append("client.GameRendererMixin")
p.write_text(json.dumps(data,indent=2)+"\n")
print("Weapon aim FOV and arm pose patch applied")
