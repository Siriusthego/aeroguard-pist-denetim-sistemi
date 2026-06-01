let threeScene, threeCamera, threeRenderer, threeControls;
let threeVehicle;
let threeRunway;
let threeThreatsGroup;
let threeAnimationId;

function initThreeMap() {
    const container = document.getElementById('three-container');
    
    threeScene = new THREE.Scene();
    threeScene.background = new THREE.Color(0x0a1020); // match map bg
    
    // Camera
    threeCamera = new THREE.PerspectiveCamera(60, container.clientWidth / container.clientHeight, 0.1, 10000);
    // Initial camera position (will be updated if following vehicle)
    threeCamera.position.set(0, 50, 100);
    
    // Renderer
    threeRenderer = new THREE.WebGLRenderer({ antialias: true });
    threeRenderer.setSize(container.clientWidth, container.clientHeight);
    container.appendChild(threeRenderer.domElement);
    
    // Controls
    threeControls = new THREE.OrbitControls(threeCamera, threeRenderer.domElement);
    threeControls.enableDamping = true;
    threeControls.dampingFactor = 0.05;
    threeControls.maxPolarAngle = Math.PI / 2 - 0.01; // Prevent looking from below ground
    
    // Lights
    const ambientLight = new THREE.AmbientLight(0xffffff, 0.6);
    threeScene.add(ambientLight);
    
    const dirLight = new THREE.DirectionalLight(0xffffff, 0.8);
    dirLight.position.set(100, 200, 50);
    threeScene.add(dirLight);

    // Group for runway and all gazebo objects
    const gazeboGroup = new THREE.Group();
    threeScene.add(gazeboGroup);

    // Load Runway
    const loader = new THREE.GLTFLoader();
    loader.load('models/runway/runway.gltf', function (gltf) {
        threeRunway = gltf.scene;
        // Gazebo spawns the runway at Z = -33.1942 to align its surface to Z=0
        // In Three.js, Gazebo Z is Y. So we shift it down by 33.1942.
        threeRunway.position.y = -33.1942;
        gazeboGroup.add(threeRunway);
    }, undefined, function (error) {
        console.error('Error loading runway:', error);
    });

    // Vehicle Marker (Simple Box)
    const vGeometry = new THREE.BoxGeometry(2.2, 1.2, 1.2); // Length(X), Height(Y), Width(Z)
    const vMaterial = new THREE.MeshStandardMaterial({ color: 0x38bdf8 });
    threeVehicle = new THREE.Mesh(vGeometry, vMaterial);
    threeVehicle.position.y = 0.6; // Half height so it sits on ground
    gazeboGroup.add(threeVehicle);

    // Threats Group
    threeThreatsGroup = new THREE.Group();
    gazeboGroup.add(threeThreatsGroup);

    // Handle Resize
    window.addEventListener('resize', () => {
        if(!document.getElementById('three-container')) return;
        threeCamera.aspect = container.clientWidth / container.clientHeight;
        threeCamera.updateProjectionMatrix();
        threeRenderer.setSize(container.clientWidth, container.clientHeight);
    });

    animateThree();
}

function animateThree() {
    threeAnimationId = requestAnimationFrame(animateThree);
    threeControls.update();
    threeRenderer.render(threeScene, threeCamera);
}

let isInitialThreeZoomDone = false;

function updateThreeVehicle(vx, vy, vyaw) {
    if(!threeVehicle) return;
    
    // Gazebo X -> Three X
    // Gazebo Y -> Three -Z
    // Gazebo Z -> Three Y
    threeVehicle.position.x = vx;
    threeVehicle.position.z = -vy;
    // Rotation: yaw around Y axis in Three.js
    threeVehicle.rotation.y = vyaw;

    // Follow vehicle with camera if in 3D mode
    if(window.is3DMode) {
        const targetPos = new THREE.Vector3();
        targetPos.copy(threeVehicle.position);
        threeControls.target.copy(targetPos);
        
        // İlk geçerli veri geldiğinde kamerayı tam olarak aracın arkasına (rotasyonuna göre) yerleştir
        if (!isInitialThreeZoomDone && (vx !== 0 || vy !== 0)) {
            const offset = new THREE.Vector3(-30, 15, 0); // X ekseninde -30 (arka), Y ekseninde 15 (yukarı)
            offset.applyAxisAngle(new THREE.Vector3(0, 1, 0), vyaw);
            
            threeCamera.position.copy(targetPos).add(offset);
            threeControls.update(); // OrbitControls'u yeni konuma zorla
            isInitialThreeZoomDone = true;
        }
    }
}

function updateThreeThreats(alertsList) {
    if(!threeThreatsGroup) return;
    
    // Clear old threats
    while(threeThreatsGroup.children.length > 0){ 
        threeThreatsGroup.remove(threeThreatsGroup.children[0]); 
    }

    alertsList.forEach(a => {
        if (a.status === 'resolved') return; // Don't show resolved threats

        const isFOD = a.type === 'fod';
        const color = isFOD ? 0xef4444 : 0xeab308; // Red for FOD, Yellow for Crack as requested
        
        const geometry = new THREE.SphereGeometry(0.7, 16, 16);
        const material = new THREE.MeshStandardMaterial({ 
            color: color, 
            emissive: color,
            emissiveIntensity: 0.5 
        });
        
        const gz_x = a.coords ? a.coords.x : 0;
        const gz_y = a.coords ? (a.coords.y !== undefined ? a.coords.y : a.coords.cy) : 0;

        const mesh = new THREE.Mesh(geometry, material);
        mesh.position.set(gz_x, 0.5, -gz_y); // Slightly above ground, Gazebo Y -> Three -Z
        
        threeThreatsGroup.add(mesh);
    });
}

function toggleThreeMap(active) {
    const leafletMap = document.getElementById('leaflet-map');
    const threeContainer = document.getElementById('three-container');
    
    if (active) {
        leafletMap.style.display = 'none';
        threeContainer.style.display = 'block';
        if (!threeScene) {
            initThreeMap();
        } else {
            // Re-calc size just in case
            threeCamera.aspect = threeContainer.clientWidth / threeContainer.clientHeight;
            threeCamera.updateProjectionMatrix();
            threeRenderer.setSize(threeContainer.clientWidth, threeContainer.clientHeight);
        }
        isInitialThreeZoomDone = false; // 3D modu her açıldığında kamerayı robota odakla
    } else {
        leafletMap.style.display = 'block';
        threeContainer.style.display = 'none';
        if (window.fixLeafletMapSize) {
            window.fixLeafletMapSize();
        }
    }
}
