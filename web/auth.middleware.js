// auth.middleware.js
const jwt = require('jsonwebtoken');

const authenticateJWT = (req, res, next) => {
    const authHeader = req.headers.authorization;
    if (authHeader) {
        const token = authHeader.split(' ')[1]; // "Bearer TOKEN"
        jwt.verify(token, process.env.JWT_SECRET || "yedek_gizli_anahtar_001", (err, user) => {
            if (err) return res.status(403).json({ error: "Yetkisiz erişim (Geçersiz Token)" });
            req.user = user;
            next();
        });
    } else {
        res.status(401).json({ error: "Kimlik doğrulama belirteci eksik" });
    }
};

module.exports = authenticateJWT;