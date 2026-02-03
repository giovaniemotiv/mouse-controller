const cursor = document.getElementById('cursor');
const statusDiv = document.getElementById('status');
const wsUrl = 'ws://localhost:8765';

let ws;

function connect() {
    ws = new WebSocket(wsUrl);

    ws.onopen = () => {
        console.log('Connected to WebSocket server');
        statusDiv.textContent = 'Connected';
        statusDiv.style.color = 'green';
    };

    ws.onmessage = (event) => {
        try {
            const data = JSON.parse(event.data);
            const x = data.x;
            const y = data.y;

            // Update cursor position
            // Note: This relies on the browser window coordinate system matching the screen 
            // coordinate system, or at least being relative. 
            // For a true screen mirror, we'd need to scale based on screen resolution vs window size.
            // For now, we use direct pixel values.
            cursor.style.left = `${x}px`;
            cursor.style.top = `${y}px`;

        } catch (e) {
            console.error('Error parsing message:', e);
        }
    };

    ws.onclose = () => {
        console.log('Disconnected. Retrying in 3 seconds...');
        statusDiv.textContent = 'Disconnected. Retrying...';
        statusDiv.style.color = 'red';
        setTimeout(connect, 3000);
    };

    ws.onerror = (error) => {
        console.error('WebSocket error:', error);
        ws.close();
    };
}

connect();
