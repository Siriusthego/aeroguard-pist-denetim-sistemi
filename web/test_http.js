const http = require('http');
http.get('http://localhost:8081/snapshot?topic=/camera', (res) => {
    console.log("Success");
}).on('error', (err) => {
    console.log("Caught error:", err.message);
});
setTimeout(() => console.log("Alive!"), 1000);
