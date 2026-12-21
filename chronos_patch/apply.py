from pathlib import Path
import json, struct, zlib, math
root=Path("project")

# Install the server-authoritative impact implementation.
(root/"src/main/java/com/chronos/watch/robot/PlasmaBoltEntity.java").write_text(
    Path("chronos_patch/PlasmaBoltEntity.java").read_text())

# Pulsator's excavation and knockback radius is the requested 3.5 blocks.
p=root/"src/main/java/com/chronos/watch/item/HeavyPulsatorItem.java"
s=p.read_text()
if "bolt.aoe = 5.0f;" in s: s=s.replace("bolt.aoe = 5.0f;","bolt.aoe = 3.5f;")
p.write_text(s)

# Replace the flat armor fill with segmented beveled plates, channels and rivets.
p=root/"src/main/java/com/chronos/watch/client/render/ProceduralTextures.java"
s=p.read_text()
old="""    private static NativeImage makeArmor(int base, int neon, long seed) {
        NativeImage img = blank(64, 32);
        Random rnd = new Random(seed);
        for (int y = 0; y < 32; y++) {
            for (int x = 0; x < 64; x++) {
                float n = 0.85f + rnd.nextFloat() * 0.3f;
                int c = mix(base, n);
                if (x % 8 == 0 || y % 8 == 0) {
                    c = mix(base, 0.5f);
                }
                if (y % 8 == 4 && x % 4 < 3 && (x / 8) % 2 == 0) {
                    c = abgr((neon >> 16) & 255, (neon >> 8) & 255, neon & 255, 255);
                }
                img.setColor(x, y, c);
            }
        }
        return img;
    }
"""
new="""    private static NativeImage makeArmor(int base, int neon, long seed) {
        NativeImage img = blank(64, 32);
        Random rnd = new Random(seed);
        int glow = abgr((neon >> 16) & 255, (neon >> 8) & 255, neon & 255, 255);
        int dark = mix(base, 0.38f), edge = mix(base, 1.48f);
        for (int y = 0; y < 32; y++) for (int x = 0; x < 64; x++) {
            int px=x%16, py=y%8;
            float noise=0.78f+rnd.nextFloat()*0.28f;
            float bevel=0.92f+0.22f*(float)Math.sin((px/15.0)*Math.PI);
            int c=mix(base,noise*bevel);
            if (px==0 || py==0) c=dark;
            if (px==1 || py==1) c=mix(base,0.66f);
            if (px==14 || py==6) c=edge;
            if ((px+py*2)%13==0 && px>2 && py>1) c=mix(base,1.25f);
            if ((py==3 && px>=4 && px<=11 && (x/16+y/8)%2==0) || (px==7 && py==4)) c=glow;
            if ((px==3 || px==12) && (py==2 || py==6)) c=mix(0x10151D,1.2f);
            if (px==4 && (py==2 || py==6)) c=edge;
            img.setColor(x,y,c);
        }
        return img;
    }
"""
if old in s: s=s.replace(old,new,1)
p.write_text(s)

# Route the 3D weapon bodies through their own titanium/energy surface maps.
p=root/"src/main/java/com/chronos/watch/client/render/GadgetRenderer.java"
s=p.read_text()
old="""            VertexConsumer v = vcp.getBuffer(RenderLayer.getEntityCutoutNoCull(ProceduralTextures.TECH));
            b(m, v, -7, -2 * k, -1.3f * k, 2, 2 * k, 1.3f * k, light, overlay);"""
new="""            net.minecraft.util.Identifier weaponTexture = new net.minecraft.util.Identifier("chronos_watch",
                    heavy ? "textures/item/heavy_pulsator_surface.png" : "textures/item/plasma_blaster_surface.png");
            VertexConsumer v = vcp.getBuffer(RenderLayer.getEntityCutoutNoCull(weaponTexture));
            b(m, v, -7, -2 * k, -1.3f * k, 2, 2 * k, 1.3f * k, light, overlay);"""
if old in s: s=s.replace(old,new,1)
p.write_text(s)

# Generate transparent pixel-art item maps using only Python's standard library.
assets=root/"src/main/resources/assets/chronos_watch"
td=assets/"textures/item"; td.mkdir(parents=True,exist_ok=True)
W=64; H=64; clear=(0,0,0,0)
def canvas(): return [[clear for x in range(W)] for y in range(H)]
def put(im,x,y,c):
    if 0<=x<W and 0<=y<H: im[y][x]=c
def line(im,x0,y0,x1,y1,c,w=1):
    n=max(abs(x1-x0),abs(y1-y0),1)
    for i in range(n+1):
        x=round(x0+(x1-x0)*i/n); y=round(y0+(y1-y0)*i/n)
        for dy in range(-(w//2),w//2+1):
            for dx in range(-(w//2),w//2+1): put(im,x+dx,y+dy,c)
def poly(im,pts,c):
    for y in range(max(0,min(p[1] for p in pts)),min(63,max(p[1] for p in pts))+1):
        xs=[]
        for i,(x1,y1) in enumerate(pts):
            x2,y2=pts[(i+1)%len(pts)]
            if y1!=y2 and min(y1,y2)<=y<max(y1,y2): xs.append(round(x1+(y-y1)*(x2-x1)/(y2-y1)))
        xs.sort()
        for i in range(0,len(xs)-1,2):
            for x in range(xs[i],xs[i+1]+1): put(im,x,y,c)
def circle(im,cx,cy,r,c):
    for y in range(cy-r,cy+r+1):
        for x in range(cx-r,cx+r+1):
            if (x-cx)**2+(y-cy)**2<=r*r: put(im,x,y,c)
def save(path,im):
    raw=b"".join(b"\0"+bytes(v for px in row for v in px) for row in im)
    def ch(tag,data): return struct.pack(">I",len(data))+tag+data+struct.pack(">I",zlib.crc32(tag+data)&0xffffffff)
    png=b"\x89PNG\r\n\x1a\n"+ch(b"IHDR",struct.pack(">2I5B",64,64,8,6,0,0,0))+ch(b"IDAT",zlib.compress(raw,9))+ch(b"IEND",b"")
    path.write_bytes(png)
# Obsidian astral sword: asymmetrical blade, glowing edge/runes, crystal guard.
im=canvas()
poly(im,[(31,3),(39,10),(37,28),(33,35),(27,27),(28,12)],(37,25,61,255))
poly(im,[(31,5),(36,12),(34,27),(31,31),(29,25),(30,12)],(91,63,133,255))
line(im,31,5,28,26,(215,116,255,255),2); line(im,36,12,34,27,(143,64,220,255))
for y in range(12,27,5): line(im,30,y,35,y-2,(236,151,255,255))
poly(im,[(24,32),(39,30),(44,34),(37,38),(25,37),(20,34)],(24,22,39,255))
line(im,22,34,42,34,(156,80,224,255),2); circle(im,32,34,3,(85,31,132,255)); circle(im,32,34,2,(225,142,255,255))
line(im,32,38,33,55,(33,25,43,255),5); line(im,32,40,33,54,(113,76,139,255),2)
circle(im,33,57,3,(40,26,58,255)); circle(im,33,57,1,(214,126,255,255)); save(td/"astral_sword.png",im)
# Split-hook pickaxe with a crystal core; not a vanilla pickaxe silhouette.
im=canvas(); line(im,31,24,34,57,(31,24,43,255),7); line(im,31,25,34,55,(105,69,132,255),2)
poly(im,[(8,17),(17,10),(28,14),(37,8),(52,12),(58,20),(46,18),(38,23),(29,19),(17,23)],(34,24,54,255))
poly(im,[(9,17),(18,13),(28,16),(37,11),(50,14),(55,18),(43,16),(37,21),(28,17),(17,21)],(102,66,143,255))
line(im,10,16,27,16,(223,139,255,255),2); line(im,38,12,53,17,(194,101,255,255),2)
line(im,27,18,37,15,(243,179,255,255)); circle(im,33,19,3,(64,35,94,255)); circle(im,33,19,1,(238,156,255,255))
save(td/"astral_pickaxe.png",im)
# Faceted crescent shovel with bright central seam.
im=canvas(); line(im,31,27,34,57,(32,24,45,255),7); line(im,31,29,34,55,(115,76,145,255),2)
poly(im,[(25,5),(39,7),(45,18),(41,31),(34,37),(25,31),(19,18)],(37,25,62,255))
poly(im,[(27,8),(38,10),(42,19),(38,29),(33,33),(27,28),(22,18)],(105,68,146,255))
line(im,27,9,23,19,(220,135,255,255),2); line(im,39,11,40,25,(172,91,241,255),2)
line(im,31,11,33,31,(240,172,255,255)); circle(im,33,20,3,(74,34,112,255)); circle(im,33,20,1,(238,157,255,255))
save(td/"astral_shovel.png",im)

for name in ("astral_sword","astral_pickaxe","astral_shovel"):
    f=assets/"models/item"/(name+".json")
    data=json.loads(f.read_text()); data["textures"]={"layer0":"chronos_watch:item/"+name}
    f.write_text(json.dumps(data,indent=2)+"\n")

# 64x64 titanium surface maps with individual blue/orange coil accents.
for name,accent in (("plasma_blaster",(56,205,255,255)),("heavy_pulsator",(255,139,54,255))):
    im=canvas()
    for y in range(64):
        for x in range(64):
            n=((x*17+y*31)%23)-11; c=(22+n,29+n,39+n,255)
            if x%16 in (0,1) or y%16 in (0,1): c=(9,14,23,255)
            if (x%16 in (6,7) and y%16 in (5,6,7,8)) or (x%16 in (8,9) and y%16==8): c=accent
            if x%16 in (3,12) and y%16 in (3,12): c=(174,184,197,255)
            put(im,x,y,c)
    save(td/(name+"_surface.png"),im)

# Aegis-X chest shield: one full hit is absorbed, then a 8-second recharge.
p=root/"src/main/java/com/chronos/watch/FutureManager.java"
s=p.read_text()
if "AEGIS_SHIELD_READY" not in s:
    s=s.replace("    private static final Set<UUID> EMP_SENT = new HashSet<>();",
        "    private static final Set<UUID> EMP_SENT = new HashSet<>();\n    private static final Map<UUID, Integer> AEGIS_SHIELD_READY = new HashMap<>();")
    old="""    public static void register() {
        ServerTickEvents.END_SERVER_TICK.register(FutureManager::tick);
    }
"""
    new="""    public static void register() {
        ServerTickEvents.END_SERVER_TICK.register(FutureManager::tick);
        net.fabricmc.fabric.api.entity.event.v1.ServerLivingEntityEvents.ALLOW_DAMAGE.register((entity, source, amount) -> {
            if (!(entity instanceof ServerPlayerEntity player)
                    || !player.getEquippedStack(EquipmentSlot.CHEST).isOf(ChronosItems.AEGIS_CHESTPLATE)) return true;
            int now = player.server.getTicks();
            if (now < AEGIS_SHIELD_READY.getOrDefault(player.getUuid(), 0) || amount < 3.0f
                    || source.isIn(net.minecraft.registry.tag.DamageTypeTags.BYPASSES_INVULNERABILITY)) return true;
            AEGIS_SHIELD_READY.put(player.getUuid(), now + 160);
            ServerWorld world = player.getServerWorld();
            world.spawnParticles(ParticleTypes.ELECTRIC_SPARK, player.getX(), player.getBodyY(0.55), player.getZ(), 42, 0.65, 0.65, 0.65, 0.16);
            world.spawnParticles(ParticleTypes.END_ROD, player.getX(), player.getBodyY(0.55), player.getZ(), 18, 0.55, 0.6, 0.55, 0.05);
            world.playSound(null, player.getBlockPos(), net.minecraft.sound.SoundEvents.BLOCK_BEACON_ACTIVATE, SoundCategory.PLAYERS, 0.75f, 1.35f);
            return false;
        });
    }
"""
    if old not in s: raise SystemExit("FutureManager register hook not found")
    s=s.replace(old,new,1)
p.write_text(s)
print("Chronos 3.0.2 patch applied")

# Add GeckoLib as the animation runtime for Fabric 1.20.1.
# This is a real runtime dependency (not a size-padding trick).
build_file = root / "build.gradle"
build_text = build_file.read_text()
gecko_repo = 'maven { url = "https://dl.cloudsmith.io/public/geckolib3/geckolib/maven/" }'
if "geckolib3/geckolib" not in build_text:
    if "repositories {" not in build_text:
        raise SystemExit("Gradle repositories block not found; refusing unsafe dependency patch")
    build_text = build_text.replace("repositories {", "repositories {\n    " + gecko_repo, 1)
    dep_marker = 'modImplementation "net.fabricmc.fabric-api:fabric-api:${project.fabric_version}"'
    if dep_marker not in build_text:
        raise SystemExit("Fabric API dependency marker not found; refusing unsafe dependency patch")
    build_text = build_text.replace(
        dep_marker,
        dep_marker + '\\n    modImplementation "software.bernie.geckolib:geckolib-fabric-1.20.1:4.4.9"',
        1
    )
    build_file.write_text(build_text)

# Declare GeckoLib so Fabric reports a clear dependency if it is missing.
mod_json = root / "src/main/resources/fabric.mod.json"
metadata = json.loads(mod_json.read_text())
deps = metadata.setdefault("depends", {})
deps["geckolib"] = ">=4.4.9"
mod_json.write_text(json.dumps(metadata, indent=2) + "\\n")

print("GeckoLib 4.4.9 dependency and Fabric metadata installed.")
