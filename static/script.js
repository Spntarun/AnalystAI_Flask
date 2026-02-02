const dropZone = document.getElementById('drop-zone');
const fileInput = document.getElementById('file-input');
const fileInfo = document.getElementById('file-info');
const filenameSpan = document.getElementById('filename');
const chatMessages = document.getElementById('chat-messages');
const userInput = document.getElementById('user-input');
const sendBtn = document.getElementById('send-btn');
const clearChatBtn = document.getElementById('clear-chat');

// Enable/Disable inputs
function setInputState(enabled) {
    userInput.disabled = !enabled;
    sendBtn.disabled = !enabled;
}

// File Upload Logic
dropZone.addEventListener('click', () => fileInput.click());

dropZone.addEventListener('dragover', (e) => {
    e.preventDefault();
    dropZone.classList.add('dragover');
});

dropZone.addEventListener('dragleave', () => {
    dropZone.classList.remove('dragover');
});

dropZone.addEventListener('drop', (e) => {
    e.preventDefault();
    dropZone.classList.remove('dragover');
    if (e.dataTransfer.files.length) {
        handleFile(e.dataTransfer.files[0]);
    }
});

fileInput.addEventListener('change', (e) => {
    if (fileInput.files.length) {
        handleFile(fileInput.files[0]);
    }
});

async function handleFile(file) {
    if (!file.name.toLowerCase().endsWith('.csv')) {
        alert('Please upload a valid CSV file.');
        return;
    }

    const formData = new FormData();
    formData.append('file', file);

    // Show loading state in upload zone
    filenameSpan.textContent = "Uploading...";
    fileInfo.style.display = 'block';

    try {
        const res = await fetch('/upload', {
            method: 'POST',
            body: formData
        });
        const data = await res.json();

        if (data.success) {
            filenameSpan.textContent = data.filename;
            dropZone.style.borderColor = "#00ff88";
            let msg = `File <b>${data.filename}</b> uploaded & cleaned! <br><span style="font-size:0.85em; color:#ccc;">${data.summary}</span><br>Columns: <i>${data.columns.join(', ')}</i>.`;
            addMessage('bot', msg, true);
            setInputState(true);
        } else {
            filenameSpan.textContent = "Error";
            fileInfo.style.color = "red";
            let errMsg = data.error || "Unknown error from server";
            filenameSpan.textContent = "Upload Failed: " + errMsg;
            addMessage('bot', `❌ Upload Failed: ${errMsg}`);
            console.error("Server Error:", data);
        }
    } catch (err) {
        console.error("Fetch Error:", err);
        filenameSpan.textContent = "Network Error";
        fileInfo.style.color = "red";
        addMessage('bot', `❌ Network Error: ${err.message}. Ensure the server is running.`);
    }
}

// Chat Logic
sendBtn.addEventListener('click', sendMessage);
userInput.addEventListener('keypress', (e) => {
    if (e.key === 'Enter') sendMessage();
});

clearChatBtn.addEventListener('click', () => {
    chatMessages.innerHTML = '';
    addMessage('bot', 'Chat cleared. Ask a new question!');
});

async function sendMessage() {
    const text = userInput.value.trim();
    if (!text) return;

    addMessage('user', text);
    userInput.value = '';

    // Show loading/thinking bubble
    const loadingId = addLoadingMessage();

    try {
        const res = await fetch('/chat', {
            method: 'POST',
            headers: { 'Content-Type': 'application/json' },
            body: JSON.stringify({ message: text })
        });
        const data = await res.json();

        removeMessage(loadingId);

        let content = data.response;

        // Format the output with steps if available
        if (data.steps) {
            let stepsHtml = '<div class="agent-steps">';
            data.steps.forEach(step => {
                stepsHtml += `<div class="agent-step"><div class="step-status done"></div> <span>${step}</span></div>`;
            });
            stepsHtml += '</div>';

            // Add SQL info if strictly needed or maybe hidden in detail
            if (data.sql && data.sql !== 'N/A') {
                content += `\n\n<details><summary>View Generated SQL</summary><pre style="background:rgba(0,0,0,0.3); padding:10px; border-radius:8px; overflow-x:auto;"><code>${data.sql}</code></pre></details>`;
            }

            // Add Image if available
            if (data.image_url) {
                // Remove existing ./static prefix as simple relative path or absolute works
                content += `\n\n<div style="margin-top:10px;"><img src="${data.image_url}" style="max-width:100%; border-radius:8px; border:1px solid #444;" alt="Data Visualization"></div>`;
            }

            content = stepsHtml + marked.parse(content);
        } else {
            content = marked.parse(content);
        }

        addMessage('bot', content, true);

    } catch (err) {
        removeMessage(loadingId);
        addMessage('bot', 'Error connecting to server.');
        console.error(err);
    }
}

function addMessage(type, html, isHtml = false) {
    const div = document.createElement('div');
    div.classList.add('message', type);
    if (isHtml) {
        div.innerHTML = html;
    } else {
        div.textContent = html;
    }
    chatMessages.appendChild(div);
    chatMessages.scrollTop = chatMessages.scrollHeight;
}

function addLoadingMessage() {
    const id = 'msg-' + Date.now();
    const div = document.createElement('div');
    div.id = id;
    div.classList.add('message', 'bot');
    div.innerHTML = `
        <div style="display:flex; gap:5px; align-items:center;">
            <div class="step-status active"></div> Thinking...
        </div>
    `;
    chatMessages.appendChild(div);
    chatMessages.scrollTop = chatMessages.scrollHeight;
    return id;
}

function removeMessage(id) {
    const el = document.getElementById(id);
    if (el) el.remove();
}

// Marked is loaded globally via CDN script tag in HTML
