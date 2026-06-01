const io = require("socket.io-client");
const socket = io("http://localhost:3000");
socket.on("connect", () => console.log("Connected"));
socket.on("disconnect", () => console.log("Disconnected"));
setTimeout(() => process.exit(0), 2000);
