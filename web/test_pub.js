const ROSLIB = require('roslib');
const ros = new ROSLIB.Ros({ url: 'ws://localhost:9090' });
ros.on('connection', () => {
    console.log("Connected");
    const fodTopic = new ROSLIB.Topic({
        ros: ros,
        name: '/web/fod_marker',
        messageType: 'geometry_msgs/msg/Point'
    });
    fodTopic.publish(new ROSLIB.Message({x: 10, y: 20, z: 1.0}));
    console.log("Published");
    setTimeout(()=>process.exit(0), 1000);
});
