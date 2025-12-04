document.addEventListener('DOMContentLoaded', () => {
    const statusLine = document.getElementById('status-line');
    const chatHistory = document.getElementById('chat-history');
    const messageInput = document.getElementById('message-input');
    const sendBtn = document.getElementById('send-btn');
    const tenantInput = document.getElementById('tenant-id');
    const errorBanner = document.getElementById('error-banner');

    // 1. Fetch Status
    fetch('/status')
        .then(res => res.json())
        .then(data => {
            const mode = data.mode === 'mock' ? 'MOCK' : 'REAL (Gemini)';
            statusLine.textContent = `Mode: ${mode} | Default Model: ${data.default_model}`;
        })
        .catch(err => {
            statusLine.textContent = 'Error connecting to Gateway';
            statusLine.style.color = 'var(--error-color)';
        });

    // 2. Send Message Logic
    async function sendMessage() {
        const message = messageInput.value.trim();
        const tenantId = tenantInput.value.trim();

        if (!message) return;
        if (!tenantId) {
            alert('Please enter a Tenant ID');
            return;
        }

        // UI Updates
        appendMessage('user', message);
        messageInput.value = '';
        sendBtn.disabled = true;
        sendBtn.textContent = 'Thinking...';
        errorBanner.classList.add('hidden');

        try {
            const response = await fetch('/chat', {
                method: 'POST',
                headers: { 'Content-Type': 'application/json' },
                body: JSON.stringify({ message, tenant_id: tenantId })
            });

            const data = await response.json();

            if (response.ok) {
                appendMessage('sentinel', data.reply, data.model);
            } else {
                if (response.status === 403) {
                    showError('This tenant is suspended by Sentinel policy.');
                    appendMessage('system', 'Message blocked: Tenant Suspended');
                } else {
                    const errorMsg = data.detail || data.error || 'Unknown error';
                    showError(`Error: ${errorMsg}`);
                }
            }
        } catch (error) {
            showError('Network error. Please try again.');
            console.error(error);
        } finally {
            sendBtn.disabled = false;
            sendBtn.textContent = 'Send';
            chatHistory.scrollTop = chatHistory.scrollHeight;
        }
    }

    // 3. Helpers
    function appendMessage(type, text, model = null) {
        const div = document.createElement('div');
        div.className = `message ${type}`;
        div.textContent = text;

        if (model && type === 'sentinel') {
            const tag = document.createElement('span');
            tag.className = 'model-tag';
            tag.textContent = `model: ${model}`;
            div.appendChild(tag);
        }

        chatHistory.appendChild(div);
        chatHistory.scrollTop = chatHistory.scrollHeight;
    }

    function showError(msg) {
        errorBanner.textContent = msg;
        errorBanner.classList.remove('hidden');
    }

    // 4. Event Listeners
    sendBtn.addEventListener('click', sendMessage);
    messageInput.addEventListener('keypress', (e) => {
        if (e.key === 'Enter' && !e.shiftKey) {
            e.preventDefault();
            sendMessage();
        }
    });
});
