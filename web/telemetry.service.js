const ROSLIB = require('roslib');
const db = require('./db');
const http = require('http');
const fs = require('fs');
const path = require('path');

const LOCATIONS = ['Pist 28R / 0.4km', 'Pist 28R / 1.2km', 'Pist 28R / 2.1km', 'Pist 10L / 0.8km', 'Taksiyol Alpha', 'Apron B-3'];

function startSimulation(io) {
    console.log('[ROS] Sunucu üzerinden ROS bağlantısı kuruluyor...');
    
    // Node.js ortamı için roslib'in ws bağlantısı otomatik yapılandırılır
    const ros = new ROSLIB.Ros({
        url: 'ws://localhost:9090'
    });

    ros.on('connection', function() {
        console.log('[ROS] Bağlantı başarılı!');
        io.emit('system_log', { msg: 'Backend ROS ağına bağlandı.', level: 'info' });
    });

    ros.on('error', function(error) {
        console.error('[ROS] Bağlantı hatası: ', error);
    });

    ros.on('close', function() {
        console.log('[ROS] Bağlantı kapandı.');
    });

    // Araç Pozisyonu
    const odomTopic = new ROSLIB.Topic({
        ros: ros,
        name: '/model/fod_car/ground_truth',
        messageType: 'nav_msgs/msg/Odometry'
    });

    let currentVx = 200;
    let currentVy = 200;

    let robotYaw = 0;

    odomTopic.subscribe(function(msg) {
        let robotX = msg.pose.pose.position.x;
        let robotY = msg.pose.pose.position.y;
        currentVx = robotX;
        currentVy = robotY;
        
        let q = msg.pose.pose.orientation;
        let siny_cosp = 2 * (q.w * q.z + q.x * q.y);
        let cosy_cosp = 1 - 2 * (q.y * q.y + q.z * q.z);
        robotYaw = Math.atan2(siny_cosp, cosy_cosp);

        let lat = 40.1281 + (robotY * 0.000005);
        let lon = 32.9951 + (robotX * 0.000005);
        let speed = Math.round(Math.abs(msg.twist.twist.linear.x) * 3.6);

        let vehicleData = {
            vx: robotX,
            vy: robotY,
            lat: lat,
            lon: lon,
            speed: speed,
            yaw: robotYaw
        };

        io.emit('telemetry_update', vehicleData);
    });

    // Tespit (FOD/Çatlak) Konusu
    const fodTopic = new ROSLIB.Topic({
        ros: ros,
        name: '/web/fod_marker',
        messageType: 'geometry_msgs/msg/Point'
    });

    let detectedPoints = [];

    fodTopic.subscribe(function(message) {
        // Çift tespiti engelleme
        let isDuplicate = false;
        let type = message.z === 1.0 ? 'crack' : 'fod';
        for (let i = 0; i < detectedPoints.length; i++) {
            let dx = detectedPoints[i].x - message.x;
            let dy = detectedPoints[i].y - message.y;
            if (Math.sqrt(dx * dx + dy * dy) < 0.5 && detectedPoints[i].type === type) { isDuplicate = true; break; }
        }

        if (!isDuplicate) {
            detectedPoints.push({ x: message.x, y: message.y, type: type });
            
            // web_marker_bridge.py already converts to ABSOLUTE Gazebo coordinates and publishes to /web/fod_marker!
            // So message.x and message.y are already absolute coordinates!
            let absX = message.x;
            let absY = message.y;
            
            let conf = 90.0; // Assume 90% confidence if not provided by ROS message
            let loc = 'Pist / ' + (absX / 1000).toFixed(2) + 'km';
            let now = new Date();
            
            // Calculate distance from robot to the absolute point
            let dxRobot = absX - currentVx;
            let dyRobot = absY - currentVy;
            let distanceToRobot = Math.sqrt(dxRobot*dxRobot + dyRobot*dyRobot);
            
            const alertId = 'A' + String(100 + db.alerts.length + db.archive.length).padStart(3, '0');
            const photoPath = `/snapshots/${alertId}.jpg`;
            const fullPath = path.join(__dirname, 'public', 'snapshots', `${alertId}.jpg`);
            
            // Create directory if not exists
            if (!fs.existsSync(path.join(__dirname, 'public', 'snapshots'))) {
                fs.mkdirSync(path.join(__dirname, 'public', 'snapshots'), { recursive: true });
            }
            
            // Download snapshot from web_video_server
            http.get('http://localhost:8081/snapshot?topic=/camera', (res) => {
                if (res.statusCode === 200) {
                    const file = fs.createWriteStream(fullPath);
                    res.pipe(file);
                } else {
                    console.error('Kamera snapshot alınamadı. HTTP Code:', res.statusCode);
                }
            }).on('error', (err) => {
                console.error('Snapshot indirme hatası:', err.message);
            });

            const newAlert = {
                id: alertId,
                type: type,
                title: type === 'fod' ? 'Yabancı Cisim Tespit' : 'Pist Çatlağı Tespit',
                location: loc,
                distance: distanceToRobot.toFixed(1) + ' m',
                time: now.toLocaleTimeString('tr-TR'),
                date: now.toLocaleDateString('tr-TR'),
                confidence: parseFloat(conf),
                status: 'pending',
                assignee: null,
                note: '',
                img: photoPath,
                coords: { x: absX, y: absY },
                timestamp: Date.now()
            };
            
            // Veritabanına Ekle
            db.alerts.unshift(newAlert);
            
            // Kullanıcılara Uyarı Yolla
            io.emit('new_alert', newAlert);
            io.emit('system_log', { msg: `Yeni Tehdit: ${newAlert.type.toUpperCase()} tespit edildi!`, level: 'warning' });
        }
    });
}

module.exports = { startSimulation };