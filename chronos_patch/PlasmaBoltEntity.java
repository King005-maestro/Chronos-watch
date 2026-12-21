package com.chronos.watch.robot;

import com.chronos.watch.ChronosSounds;
import net.minecraft.block.BlockState;
import net.minecraft.block.Blocks;
import net.minecraft.entity.Entity;
import net.minecraft.entity.EntityType;
import net.minecraft.entity.LivingEntity;
import net.minecraft.entity.damage.DamageSource;
import net.minecraft.entity.projectile.ProjectileEntity;
import net.minecraft.entity.projectile.ProjectileUtil;
import net.minecraft.particle.ParticleTypes;
import net.minecraft.registry.tag.BlockTags;
import net.minecraft.server.world.ServerWorld;
import net.minecraft.sound.SoundCategory;
import net.minecraft.sound.SoundEvents;
import net.minecraft.util.hit.EntityHitResult;
import net.minecraft.util.hit.HitResult;
import net.minecraft.util.math.BlockPos;
import net.minecraft.util.math.Box;
import net.minecraft.util.math.Vec3d;
import net.minecraft.world.GameRules;
import net.minecraft.world.World;

/** Server-authoritative Chronos energy projectile with bounded voxel impact effects. */
public class PlasmaBoltEntity extends ProjectileEntity {
    public float damage = 4.0f;
    /** Zero for the blaster; 3.5 for the heavy pulsator. */
    public float aoe = 0.0f;

    public PlasmaBoltEntity(EntityType<? extends PlasmaBoltEntity> type, World world) { super(type, world); }
    @Override protected void initDataTracker() { }

    @Override protected boolean canHit(Entity entity) {
        if (entity instanceof RobotEntity && getOwner() instanceof RobotEntity) return false;
        return super.canHit(entity);
    }

    @Override public void tick() {
        super.tick();
        Vec3d velocity = getVelocity();
        HitResult hit = ProjectileUtil.getCollision(this, this::canHit);
        if (hit.getType() != HitResult.Type.MISS) onCollision(hit);
        if (isRemoved()) return;
        Vec3d from = getPos(), to = from.add(velocity);
        setPosition(to);
        if (getWorld().isClient) {
            for (int i=0; i<=4; i++) {
                Vec3d point = from.lerp(to, i / 4.0);
                getWorld().addParticle(ParticleTypes.SOUL_FIRE_FLAME, point.x, point.y, point.z, 0, 0, 0);
                if ((i & 1)==0) getWorld().addParticle(ParticleTypes.ELECTRIC_SPARK, point.x, point.y, point.z, 0, 0.008, 0);
            }
            getWorld().addParticle(ParticleTypes.END_ROD, to.x, to.y, to.z, 0, 0, 0);
        } else if (age > 100) discard();
    }

    private DamageSource source() {
        Entity owner = getOwner();
        if (owner instanceof RobotEntity robot) return getDamageSources().mobProjectile(this, robot);
        if (aoe > 0) return getDamageSources().indirectMagic(this, owner);
        return getDamageSources().thrown(this, owner);
    }

    private boolean protectedBlock(BlockState s) {
        return s.isOf(Blocks.BEDROCK) || s.isOf(Blocks.OBSIDIAN) || s.isOf(Blocks.CRYING_OBSIDIAN)
            || s.isOf(Blocks.REINFORCED_DEEPSLATE) || s.isOf(Blocks.END_PORTAL_FRAME)
            || s.isOf(Blocks.END_PORTAL) || s.isOf(Blocks.NETHER_PORTAL) || s.isOf(Blocks.BARRIER)
            || s.isOf(Blocks.COMMAND_BLOCK) || s.isOf(Blocks.CHAIN_COMMAND_BLOCK)
            || s.isOf(Blocks.REPEATING_COMMAND_BLOCK);
    }

    private boolean softBlock(BlockState s, ServerWorld w, BlockPos p) {
        if (s.isAir() || s.hasBlockEntity() || s.getHardness(w,p)<0) return false;
        return s.isIn(BlockTags.LEAVES) || s.isIn(BlockTags.LOGS) || s.isIn(BlockTags.DIRT)
            || s.isIn(BlockTags.SAND) || s.isOf(Blocks.GRAVEL) || s.isOf(Blocks.CLAY)
            || s.isOf(Blocks.GLASS) || s.isOf(Blocks.GLASS_PANE) || s.isOf(Blocks.TINTED_GLASS)
            || s.isOf(Blocks.SNOW_BLOCK) || s.isOf(Blocks.ICE) || s.isOf(Blocks.PACKED_ICE);
    }

    /** Blaster burns soft blocks in 1.5 blocks; pulsator excavates a 3.5-block crater. */
    private void carveImpact(ServerWorld w, Vec3d hit, boolean heavy) {
        if (!w.getGameRules().getBoolean(GameRules.DO_MOB_GRIEFING)) return;
        double radius = heavy ? 3.5 : 1.5;
        int r = (int)Math.ceil(radius), removed = 0;
        BlockPos center = BlockPos.ofFloored(hit);
        for (int x=-r; x<=r; x++) for (int y=-2; y<=2; y++) for (int z=-r; z<=r; z++) {
            double dist = x*x + z*z + y*y*(heavy ? 0.85 : 1.15);
            if (dist > radius*radius || (!heavy && Math.abs(y)>1)) continue;
            BlockPos pos = center.add(x,y,z);
            BlockState state = w.getBlockState(pos);
            if (state.isAir() || state.hasBlockEntity() || protectedBlock(state) || state.getHardness(w,pos)<0) continue;
            if (!heavy && !softBlock(state,w,pos)) continue;
            if (w.breakBlock(pos,true,getOwner())) removed++;
        }
        if (!heavy && removed>0) for (int i=0; i<6; i++) {
            double a = Math.PI*2*i/6.0;
            BlockPos fire = center.add((int)Math.round(Math.cos(a)),0,(int)Math.round(Math.sin(a)));
            if (w.getBlockState(fire).isAir() && w.getBlockState(fire.up()).isAir()
                && Blocks.FIRE.getDefaultState().canPlaceAt(w,fire)) w.setBlockState(fire,Blocks.FIRE.getDefaultState());
        }
    }

    private void ring(ServerWorld w, Vec3d p, double radius, int count) {
        for (int i=0;i<count;i++) {
            double a=Math.PI*2*i/count, x=p.x+Math.cos(a)*radius, z=p.z+Math.sin(a)*radius;
            w.spawnParticles(ParticleTypes.ELECTRIC_SPARK,x,p.y+0.06,z,1,0.01,0.025,0.01,0.01);
            if (i%3==0) w.spawnParticles(ParticleTypes.END_ROD,x,p.y+0.12,z,1,0.01,0.025,0.01,0.005);
        }
    }

    private void impactEffects(ServerWorld w, Vec3d p, boolean heavy) {
        BlockPos pos=BlockPos.ofFloored(p);
        if (heavy) {
            w.spawnParticles(ParticleTypes.EXPLOSION,p.x,p.y,p.z,3,0.25,0.2,0.25,0);
            w.spawnParticles(ParticleTypes.CLOUD,p.x,p.y,p.z,48,1.0,0.55,1.0,0.07);
            w.spawnParticles(ParticleTypes.SMOKE,p.x,p.y,p.z,30,0.9,0.5,0.9,0.045);
            w.spawnParticles(ParticleTypes.SOUL_FIRE_FLAME,p.x,p.y,p.z,34,1.0,0.45,1.0,0.035);
            w.spawnParticles(ParticleTypes.ELECTRIC_SPARK,p.x,p.y,p.z,42,1.1,0.5,1.1,0.14);
            w.spawnParticles(ParticleTypes.END_ROD,p.x,p.y,p.z,20,0.75,0.45,0.75,0.06);
            ring(w,p,3.1,36); ring(w,p,1.7,24);
            w.playSound(null,pos,SoundEvents.ENTITY_WARDEN_SONIC_BOOM,SoundCategory.NEUTRAL,0.85f,0.78f);
            w.playSound(null,pos,SoundEvents.ENTITY_FIREWORK_ROCKET_BLAST,SoundCategory.NEUTRAL,0.55f,0.62f);
            w.playSound(null,pos,ChronosSounds.SHOCK,SoundCategory.NEUTRAL,0.8f,0.82f);
        } else {
            w.spawnParticles(ParticleTypes.FLAME,p.x,p.y,p.z,18,0.42,0.3,0.42,0.025);
            w.spawnParticles(ParticleTypes.SMOKE,p.x,p.y,p.z,16,0.4,0.3,0.4,0.025);
            w.spawnParticles(ParticleTypes.ELECTRIC_SPARK,p.x,p.y,p.z,24,0.42,0.35,0.42,0.12);
            w.spawnParticles(ParticleTypes.SOUL_FIRE_FLAME,p.x,p.y,p.z,14,0.35,0.3,0.35,0.025);
            ring(w,p,1.2,20);
            w.playSound(null,pos,SoundEvents.ENTITY_BLAZE_SHOOT,SoundCategory.NEUTRAL,0.8f,1.35f);
            w.playSound(null,pos,SoundEvents.BLOCK_BEACON_ACTIVATE,SoundCategory.NEUTRAL,0.25f,1.8f);
            w.playSound(null,pos,ChronosSounds.FLAME,SoundCategory.NEUTRAL,0.5f,1.3f);
        }
    }

    @Override protected void onCollision(HitResult hit) {
        if (getWorld().isClient) return;
        ServerWorld w=(ServerWorld)getWorld();
        Vec3d p=hit.getPos();
        boolean heavy=aoe>0;
        if (heavy) {
            Box area=new Box(p.x-aoe,p.y-aoe,p.z-aoe,p.x+aoe,p.y+aoe,p.z+aoe);
            for (LivingEntity target:w.getEntitiesByClass(LivingEntity.class,area,
                    e->e!=getOwner() && e.squaredDistanceTo(p)<=aoe*aoe)) {
                if (target instanceof RobotEntity && getOwner() instanceof RobotEntity) continue;
                double d=Math.sqrt(target.squaredDistanceTo(p));
                float scale=(float)Math.max(0.25,1.0-d/aoe);
                target.damage(source(),damage*scale);
                target.takeKnockback(1.15*scale,p.x-target.getX(),p.z-target.getZ());
            }
        } else if (hit instanceof EntityHitResult ehr && ehr.getEntity() instanceof LivingEntity target) {
            target.damage(source(),damage);
        }
        carveImpact(w,p,heavy);
        impactEffects(w,p,heavy);
        discard();
    }
}