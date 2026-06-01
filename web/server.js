require('dotenv').config();
const express = require('express');
const http = require('http');
const { Server } = require('socket.io');
const cors = require('cors');
const jwt = require('jsonwebtoken');

const db = require('./db');
const authenticateJWT = require('./auth.middleware');
const { startSimulation } = require('./telemetry.service');

const app = express();
const server = http.createServer(app);

// CORS ve Gelen istek verisi (Body) İşleyiciler
app.use(cors());
app.use(express.json());

// GİZLİ KAHRAMAN: Frontend dosyamızı ("public/index.html") doğrudan ekrana veren kod:
app.use(express.static('public'));

// Socket.io Kurulumu ve İzinler
const io = new Server(server, {
    cors: { origin: "*", methods: ["GET", "POST", "PUT"] }
});

// ─────────────────────────────────────────────
// REST API - UÇ NOKTALAR (ROUTES)
// ─────────────────────────────────────────────

// 1. LOGIN KONTROLÜ (Kimlik Doğrulama)
app.post('/api/auth/login', (req, res) => {
    const { username, password } = req.body;
    
    const user = db.users.find(u => u.username === username && u.pass === password);
    
    if (user) {
        // Güvenlik amacıyla giriş yapana gizli JWT anahtarı (token) veririz. 
        const token = jwt.sign(
            { username: user.username, role: user.role }, 
            process.env.JWT_SECRET || "yedek_gizli_anahtar_001", 
            { expiresIn: '8h' }
        );
        
        // Parolayı (pass) çıkartıp öyle cliente cevap döneriz
        const { pass, ...userData } = user;
        res.json({ token, user: userData });
    } else {
        res.status(401).json({ error: "Hatalı kullanıcı adı veya şifre" });
    }
});

// ===============================================
// ! BUNDAN SONRAKİ API İSTEKLERİ TOKEN İSTER !
app.use('/api', authenticateJWT);
// ===============================================

// 2. DASHBOARD İSTATİSTİKLERİ
app.get('/api/dashboard/stats', (req, res) => {
    const pending = db.alerts.filter(a => a.status !== 'resolved');
    res.json({
        total_detected: 47 + db.alerts.length + db.archive.length, // sahte offset (47) 
        active_fods: pending.filter(a => a.type === 'fod').length,
        active_cracks: pending.filter(a => a.type === 'crack').length,
        resolved_24h: 43 + db.archive.length // sahte offset (43)
    });
});

// 3. AKTİF TESPİTLERİ (UYARILAR) GETİR
app.get('/api/alerts', (req, res) => {
    res.json(db.alerts);
});

// 4. PERSONELE GÖREV ATAMA
app.put('/api/alerts/:id/assign', (req, res) => {
    const { id } = req.params;
    const { assignee, note } = req.body;

    let alert = db.alerts.find(a => a.id === id);
    if (!alert) return res.status(404).json({ error: "Sistemde böyle bir tespit kaydı bulunamadı." });

    alert.assignee = assignee;
    alert.note = note || '';
    alert.status = 'handling'; // Statü "işlemde" oldu

    // Sahanın ekranlarına (socket ile canlı güncellemeler) veriyi at:
    io.emit('alert_updated', alert);
    io.emit('system_log', { msg: `Görev Güncellemesi: ${assignee}, ${id} nolu kayda atandı.`, level: 'info' });

    res.json({ success: true, alert });
});

// 5. MÜDAHALEYİ TAMAMLA VE ARŞİVE KALDIR
app.put('/api/alerts/:id/resolve', (req, res) => {
    const { id } = req.params;
    const alertIndex = db.alerts.findIndex(a => a.id === id);
    
    if (alertIndex === -1) return res.status(404).json({ error: "Sistemde böyle bir tespit kaydı bulunamadı." });

    // Cisim kaldırıldı/Müdahale edildi, dizinden çıkart:
    let resolvedAlert = db.alerts.splice(alertIndex, 1)[0];
    resolvedAlert.status = 'resolved';
    
    // Geçmiş arşivler kısmına yönlendir
    db.archive.unshift({
        id: resolvedAlert.id,
        type: resolvedAlert.type,
        location: resolvedAlert.location,
        distance: resolvedAlert.distance,
        date: resolvedAlert.date,
        time: resolvedAlert.time,
        confidence: resolvedAlert.confidence,
        assignee: resolvedAlert.assignee || req.user.username,
        duration: resolvedAlert.timestamp ? Math.max(1, Math.floor((Date.now() - resolvedAlert.timestamp) / 60000)) + ' dk' : '1 dk'
    });

    // Anlık olarak UI güncellemesini Socket üstünden emret:
    io.emit('alert_resolved', id);

    res.json({ success: true, message: `${id} kodlu olay arşive aktarıldı.` });
});

// 6. ARŞİV BİLGİSİNİ ALMA
app.get('/api/archive', (req, res) => {
    res.json(db.archive);
});


// ─────────────────────────────────────────────
// CANLI HABERLEŞME & WEBSOCKETLER
// ─────────────────────────────────────────────

io.on('connection', (socket) => {
    console.log(`[📡 SOCKET BİLDİRİMİ] Terminal Bağlandı -> ID: ${socket.id}`);
    
    socket.on('disconnect', () => {
        console.log(`[⚠️ SOCKET BİLDİRİMİ] Terminal Ayrıldı -> ID: ${socket.id}`);
    });
});

// Sisteme sahte (ama son derece inandırıcı) radar & kamera yansıtıcısını devret
startSimulation(io);


// ─────────────────────────────────────────────
// SİSTEMİ AYAĞA KALDIRAN YAPI
// ─────────────────────────────────────────────
const PORT = process.env.PORT || 3000;
server.listen(PORT, () => {
    console.log(`
  ===========================================
        ✈️   AeroGuard Sistemine Giriş      
  ===========================================
  [+] Uygulama Basariyla Baslatildi
  [+] Local URL: http://localhost:${PORT}
  ===========================================
  Kapatmak Icin "CTRL + C" Tuslarina Basiniz.
    `);
});