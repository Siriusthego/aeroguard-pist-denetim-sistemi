// db.js - Mock Database (Gerçek hayatta Prisma, Sequelize veya Mongoose kullanılır)
const users = [
  { username: 'admin', pass: '1234', name: 'Admin Kullanıcı', role: 'Güvenlik Sorumlusu', avatar: 'AK' },
  { username: 'guvenlik01', pass: '1234', name: 'Ahmet Yıldız', role: 'Güvenlik Görevlisi', avatar: 'AY' },
  { username: 'muhendisCelik', pass: '1234', name: 'Mühendis Çelik', role: 'Saha Mühendisi', avatar: 'MÇ' }
];

let alerts = [];

let archive = [];

module.exports = { users, alerts, archive };