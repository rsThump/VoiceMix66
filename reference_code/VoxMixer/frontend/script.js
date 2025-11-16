const socket = io(); // Connect to the server

// --- DOM Elements ---
const playButton = document.getElementById('play');
const pauseButton = document.getElementById('pause');
const stopButton = document.getElementById('stop');
const loopButton = document.getElementById('loop');
const timeProgress = document.getElementById('time-progress');
const elapsedTime = document.getElementById('elapsed-time');
const pttButton = document.getElementById('ptt-button');
const chatInput = document.getElementById('chat-input');
const sendButton = document.getElementById('send-button');
const chatLog = document.getElementById('chat-log');

// --- Event Listeners (Placeholder for now) ---

playButton.addEventListener('click', () => {
    console.log('Play button clicked');
    // Add functionality later
});

pauseButton.addEventListener('click', () => {
    console.log('Pause button clicked');
    // Add functionality later
});

stopButton.addEventListener('click', () => {
    console.log('Stop button clicked');
    // Add functionality later
});

loopButton.addEventListener('click', () => {
    console.log('Loop button clicked');
    // Add functionality later
});

// --- PTT (Placeholder - will integrate pynput later via backend) ---
pttButton.addEventListener('mousedown', () => {
    console.log('PTT button pressed (mouse)');
});

pttButton.addEventListener('mouseup', () => {
    console.log('PTT button released (mouse)');
});

// --- Chat ---
sendButton.addEventListener('click', () => {
    const message = chatInput.value;
    if (message.trim() !== '') {
        //addMessageToChatLog('You', message); // Don't add locally anymore
        chatInput.value = '';
        // Send the message to the backend
        socket.emit('chat_message', { message: message });
    }
});

function addMessageToChatLog(sender, message) {
    const messageElement = document.createElement('p');
    messageElement.textContent = `${sender}: ${message}`;
    chatLog.appendChild(messageElement);
    chatLog.scrollTop = chatLog.scrollHeight; // Scroll to bottom
}
// --- Socket.IO event handlers ---
socket.on('connect', () => {
    console.log('Connected to server');
   // addMessageToChatLog("System", "Connected to server") //Now handled by backend
});

// --- PTT Socket.IO Event Handlers ---
socket.on('ptt_activated', () => {
    console.log('PTT Activated (from server)');
    pttButton.classList.add('ptt-active');
    chatInput.disabled = true;
    sendButton.disabled = true;
});

socket.on('ptt_deactivated', () => {
    console.log('PTT Deactivated (from server)');
    pttButton.classList.remove('ptt-active');
    chatInput.disabled = false;
    sendButton.disabled = false;
});

// --- Chat Response Handler ---
let botMessageElement = null; // Keep track of the current bot message element

socket.on('chat_response', (data) => {
    console.log('Chat response received', data)
    if (botMessageElement === null) {
        // Create a new message element for the bot
        botMessageElement = document.createElement('p');
        botMessageElement.textContent = `AI: ${data.message}`;
        chatLog.appendChild(botMessageElement);
    } else {
        // Append to the existing bot message element
        botMessageElement.textContent += data.message;
    }
     chatLog.scrollTop = chatLog.scrollHeight; // Scroll to bottom
    //null it when done, next message.
    if (data.message.endsWith('.') || data.message.endsWith('?') || data.message.endsWith('!'))
      botMessageElement = null;
});