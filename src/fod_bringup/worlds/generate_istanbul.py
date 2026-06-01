#!/usr/bin/env python3
import random
import math
import os

from ament_index_python.packages import get_package_share_directory

# UPDATED PATH FOR V9
FILENAME = os.path.join(
    os.path.dirname(os.path.abspath(__file__)),
    "istanbul_mega.sdf"
)

def get_world():
    # BURADA SADECE DUNYA AYARLARI VE ZEMIN VARDIR
    return """<?xml version="1.0" ?>
<sdf version="1.9">
  <world name="istanbul_ultra_world">
    <physics name="1ms" type="ignored">
      <max_step_size>0.004</max_step_size>
      <real_time_factor>1.0</real_time_factor>
    </physics>

    <plugin filename="libignition-gazebo-physics-system.so" name="ignition::gazebo::systems::Physics"></plugin>
    <plugin filename="libignition-gazebo-user-commands-system.so" name="ignition::gazebo::systems::UserCommands"></plugin>
    <plugin filename="libignition-gazebo-scene-broadcaster-system.so" name="ignition::gazebo::systems::SceneBroadcaster"></plugin>
    <plugin filename="libignition-gazebo-sensors-system.so" name="ignition::gazebo::systems::Sensors">
        <render_engine>ogre2</render_engine>
    </plugin>
    <plugin filename="libignition-gazebo-navsat-system.so" name="ignition::gazebo::systems::NavSat"></plugin>

    <spherical_coordinates>
      <surface_model>EARTH_WGS84</surface_model>
      <latitude_deg>40.0</latitude_deg>
      <longitude_deg>32.0</longitude_deg>
      <elevation>0.0</elevation>
      <heading_deg>0</heading_deg>
    </spherical_coordinates>

    <scene><ambient>0.4 0.4 0.4 1.0</ambient><background>0.7 0.8 0.9 1.0</background><shadows>false</shadows></scene>
    <light type="directional" name="sun"><pose>0 0 100 0 -1 0</pose><diffuse>0.6 0.6 0.6 1</diffuse></light>

    <model name="grass_terrain">
      <static>true</static>
      <link name="link">
        <visual name="vis">
          <geometry><plane><normal>0 0 1</normal><size>10000 5000</size></plane></geometry>
          <material><ambient>0.1 0.3 0.1 1</ambient><diffuse>0.1 0.3 0.1 1</diffuse></material>
        </visual>
        <collision name="col">
          <geometry><plane><normal>0 0 1</normal><size>10000 5000</size></plane></geometry>
        </collision>
      </link>
    </model>
    """

def create_obj(name, x, y, z, sx, sy, sz, r, g, b, yaw=0):
    return f"""
    <model name='{name}'>
      <static>true</static>
      <pose>{x} {y} {z} 0 0 {yaw}</pose>
      <link name='link'>
        <visual name='v'>
          <geometry><box><size>{sx} {sy} {sz}</size></box></geometry>
          <material><ambient>{r} {g} {b} 1</ambient><diffuse>{r} {g} {b} 1</diffuse></material>
        </visual>
        <collision name='c'>
          <geometry><box><size>{sx} {sy} {sz}</size></box></geometry>
        </collision>
      </link>
    </model>"""

# ============================================================
# CRACK GENERATION (V8.3 RESTORED)
# ============================================================

crack_visuals = []
crack_id = [0]

def add_crack_visual(x, y, yaw, length, width):
    """Add a crack as a visual element"""
    crack_id[0] += 1
    crack_visuals.append((crack_id[0], x, y, yaw, length, width))

def make_linear_crack(base_x, base_y, angle, total_length, n_segments=6):
    x, y = base_x, base_y
    seg_len = total_length / n_segments
    for i in range(n_segments):
        jitter_angle = angle + random.uniform(-0.3, 0.3)
        width = random.uniform(0.05, 0.14)
        cx = x + math.cos(jitter_angle) * seg_len / 2
        cy = y + math.sin(jitter_angle) * seg_len / 2
        add_crack_visual(cx, cy, jitter_angle, seg_len * random.uniform(0.8, 1.1), width)
        x += math.cos(jitter_angle) * seg_len
        y += math.sin(jitter_angle) * seg_len

def make_branching_crack(base_x, base_y, angle, length, depth=0):
    if depth > 2 or length < 0.5:
        return
    make_linear_crack(base_x, base_y, angle, length, n_segments=max(3, int(length * 1.2)))
    ex = base_x + math.cos(angle) * length
    ey = base_y + math.sin(angle) * length
    n_branches = random.randint(1, 2) if depth == 0 else random.randint(0, 1)
    for _ in range(n_branches):
        branch_angle = angle + random.uniform(-1.1, 1.1)
        branch_len = length * random.uniform(0.3, 0.55)
        t = random.uniform(0.3, 0.85)
        bx = base_x + math.cos(angle) * length * t
        by = base_y + math.sin(angle) * length * t
        make_branching_crack(bx, by, branch_angle, branch_len, depth + 1)

def make_alligator_crack(cx, cy, radius, n_main=5):
    for i in range(n_main):
        angle = random.uniform(0, math.pi)
        ox = cx + random.uniform(-radius * 0.5, radius * 0.5)
        oy = cy + random.uniform(-radius * 0.5, radius * 0.5)
        length = random.uniform(radius * 0.5, radius * 1.1)
        make_linear_crack(ox, oy, angle, length, n_segments=4)

def make_pothole_crack(cx, cy):
    n_rays = random.randint(5, 8)
    for i in range(n_rays):
        angle = (2 * math.pi / n_rays) * i + random.uniform(-0.3, 0.3)
        ray_len = random.uniform(0.8, 2.2)
        make_linear_crack(cx, cy, angle, ray_len, n_segments=3)

def make_map_crack(cx, cy):
    n_cells = random.randint(5, 10)
    for _ in range(n_cells):
        ox = cx + random.uniform(-3.5, 3.5)
        oy = cy + random.uniform(-3.5, 3.5)
        angle = random.uniform(0, math.pi)
        length = random.uniform(0.5, 2.2)
        make_linear_crack(ox, oy, angle, length, n_segments=random.randint(2, 4))

def make_transverse_crack(cx, cy, road_width=12):
    angle = math.pi / 2 + random.uniform(-0.15, 0.15)
    length = road_width * random.uniform(0.4, 0.95)
    ox = cx + random.uniform(-2, 2)
    oy = cy - length / 2 + random.uniform(-3, 3)
    make_branching_crack(ox, oy, angle, length, depth=1)

def generate_road_cracks():
    random.seed(42)
    # Robot x=50'de. Arkasından (x=40) başlayıp geriye doğru diziyoruz.
    for i in range(20):
        x = 40 - (i * 15.0) # 15 metre arayla geriye doğru 20 tane
        yc = 150 + random.uniform(-6, 6)
        crack_type = random.choice(['transverse', 'branching', 'alligator', 'map', 'pothole'])

        if crack_type == 'transverse':
            make_transverse_crack(x, yc, road_width=12)
        elif crack_type == 'branching':
            make_branching_crack(x, yc, random.uniform(-0.5, 0.5), random.uniform(2, 6))
        elif crack_type == 'alligator':
            make_alligator_crack(x, yc, radius=random.uniform(1, 2))
        elif crack_type == 'map':
            make_map_crack(x, yc)
        elif crack_type == 'pothole':
            make_pothole_crack(x, yc)

def build_crack_model():
    """Build INDIVIDUAL models for each crack visual"""
    generate_road_cracks()
    lines = []
    color = "0.02 0.02 0.02 1" # REALISTIC DARK CRACK
    for (cid, x, y, yaw, length, width) in crack_visuals:
        lines.append(f"""
    <model name='crack_{cid}'>
      <static>true</static>
      <pose>{x:.3f} {y:.3f} 0.021 0 0 {yaw:.4f}</pose>
      <link name='link'>
        <visual name='c{cid}'>
          <geometry><box><size>{length:.3f} {width*2:.3f} 0.006</size></box></geometry>
          <material><ambient>{color}</ambient><diffuse>{color}</diffuse></material>
        </visual>
      </link>
    </model>""")
    return "\n".join(lines)

def generate():
    world_content = get_world()
    
    # 1. PİSTLER VE TERMİNAL
    world_content += create_obj("runway", 0, 0, 0.01, 3200, 60, 0.02, 0.2, 0.2, 0.2)
    world_content += create_obj("taxiway", 0, 150, 0.01, 3000, 30, 0.02, 0.15, 0.15, 0.15)
    world_content += create_obj("terminal", 0, 500, 15, 800, 150, 30, 0.7, 0.7, 0.8)
    
    # 2. UÇAKLAR
    for i in range(4):
        world_content += create_obj(f"plane_{i}", -300 + i*250, 400, 3, 40, 6, 6, 1, 1, 1, 1.57)
    
    # --- ÇATLAK SİSTEMİ (V8.3 RESTORED) ---
    print("🔧 Çatlaklar oluşturuluyor (V8.3 algoritmaları)...")
    world_content += build_crack_model()
    print(f"✅ Çatlaklar eklendi! Toplam {len(crack_visuals)} visual")
    
    # 3. GOLF ARABASI
    world_content += """
    <include>
      <uri>model://fod_car</uri>
      <name>fod_car</name>
      <pose>50 150 0.5 0 0 0</pose>
    </include>
    """

    # =====================================================
    # 🔥 DENSE FOD CORRIDOR GENERATION (35 objects)
    # =====================================================
    print("🚀 Generating dense FOD corridor...")
    
    mesh_types = [
        "a_simple_rock_mini.stl", "block_rock_mini.stl", "nail_mini.stl",
        "nails_mini.stl", "rock_mini.stl", "square_nail_mini.stl", "wood_screw_mini.stl"
    ]

    total_count = 0
    random.seed(42)
    for mesh_name in mesh_types:
        if "rock" in mesh_name.lower(): color = "0.4 0.3 0.2 1"
        else: color = "0.6 0.2 0.05 1"

        for i in range(5):
            x_f = 60 + (total_count * 0.4) + random.uniform(-0.05, 0.05)
            y_f = 150 + random.uniform(-5.0, 5.0)
            z_f = 0.03
            yaw_f = random.uniform(0, 6.28)
            name_f = f"fod_{mesh_name.split('.')[0]}_{i}"
            
            world_content += f'''
    <model name='{name_f}'>
      <static>true</static>
      <pose>{x_f:.3f} {y_f:.3f} {z_f} 0 0 {yaw_f:.4f}</pose>
      <link name='link'>
        <visual name='v'>
          <geometry><mesh><uri>model://fod_objects/meshes/{mesh_name}</uri></mesh></geometry>
          <material><ambient>{color}</ambient><diffuse>{color}</diffuse><specular>0.1 0.1 0.1 1</specular></material>
        </visual>
        <collision name='c'><geometry><box><size>0.1 0.1 0.1</size></box></geometry></collision>
      </link>
    </model>'''
            total_count += 1

    print(f"✅ Injected {total_count} FOD models into the world corridor.")

    # WORLD KAPATMA
    world_content += "</world></sdf>"

    with open(FILENAME, "w") as f:
        f.write(world_content)
    print(f"✅ DOSYA HATASIZ OLUŞTURULDU: {FILENAME}")

if __name__ == "__main__": 
    generate()
