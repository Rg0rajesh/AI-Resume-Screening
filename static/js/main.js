// ResumeIQ - Main Application Logic

// --- Toast Notifications ---
function showToast(message, type = 'success') {
    const container = document.getElementById('toast-container');
    if (!container) return;

    const toast = document.createElement('div');
    toast.className = `toast ${type}`;
    toast.innerHTML = `
        <div class="toast-content">${message}</div>
    `;
    
    container.appendChild(toast);

    // Auto remove
    setTimeout(() => {
        toast.style.opacity = '0';
        toast.style.transform = 'translateY(-20px)';
        setTimeout(() => toast.remove(), 500);
    }, 4000);
}

// --- Chatbot Logic ---
function toggleChatbot() {
    const window = document.getElementById('chatbotWindow');
    window.classList.toggle('open');
    if (window.classList.contains('open')) {
        document.getElementById('chatInput').focus();
    }
}

function sendSuggestion(text) {
    const input = document.getElementById('chatInput');
    input.value = text;
    sendChatMessage();
}

async function sendChatMessage() {
    const input = document.getElementById('chatInput');
    const query = input.value.trim();
    if (!query) return;

    appendMessage(query, 'user');
    input.value = '';

    const messagesContainer = document.getElementById('chatMessages');
    const typingIndicator = document.createElement('div');
    typingIndicator.className = 'msg bot typing';
    typingIndicator.textContent = 'Thinking...';
    messagesContainer.appendChild(typingIndicator);
    messagesContainer.scrollTop = messagesContainer.scrollHeight;

    try {
        const response = await fetch('/api/chatbot', {
            method: 'POST',
            headers: { 'Content-Type': 'application/json' },
            body: JSON.stringify({ query: query })
        });
        const data = await response.json();
        
        typingIndicator.remove();
        
        if (data.error) {
            appendMessage("Sorry, I encountered an error: " + data.error, 'bot');
        } else {
            handleChatbotResponse(data);
        }
    } catch (e) {
        typingIndicator.remove();
        appendMessage("Connection error. Is the server running?", 'bot');
    }
}

function appendMessage(text, side) {
    const container = document.getElementById('chatMessages');
    const msg = document.createElement('div');
    msg.className = `msg ${side}`;
    
    // Handle list if response is HTML
    if (text.includes('<') || text.includes('\n')) {
        msg.innerHTML = text.replace(/\n/g, '<br>');
    } else {
        msg.textContent = text;
    }
    
    container.appendChild(msg);
    container.scrollTop = container.scrollHeight;
}

// --- Sidebar ---
document.addEventListener('DOMContentLoaded', () => {
    const sidebarToggle = document.getElementById('sidebarToggle');
    if (sidebarToggle && window.innerWidth < 1024) {
        sidebarToggle.style.display = 'flex';
    }
});

// --- Animations on Load ---
document.addEventListener('DOMContentLoaded', () => {
    // Reveal animated elements
    const observer = new IntersectionObserver((entries) => {
        entries.forEach(entry => {
            if (entry.isIntersecting) {
                entry.target.classList.add('reveal');
            }
        });
    }, { threshold: 0.1 });

    document.querySelectorAll('.animate-fade-up').forEach(el => observer.observe(el));
});

// --- Chatbot Response Handler ---
function handleChatbotResponse(data) {
    const type = data.type;
    const content = data.content;
    const title = data.title || "";

    switch(type) {
        case 'text':
        case 'help':
        case 'guidance':
        case 'action_required':
            appendMessage(content, 'bot');
            break;

        case 'email_action':
            let emailHtml = `<strong>${content}</strong><br>
                <div class="flex gap-2 mt-3">
                    <button class="btn btn-primary btn-sm" onclick="triggerChatbotEmail('${data.action_type}')">Proceed</button>
                    <button class="btn btn-outline btn-sm" onclick="this.parentElement.parentElement.parentElement.remove()">Cancel</button>
                </div>`;
            appendMessage(emailHtml, 'bot');
            break;
            
        case 'candidates_table':

            let html = `<strong>${title}</strong><br><div style="overflow-x:auto; margin-top:10px;"><table style="font-size:0.75rem; width:100%; border-collapse: collapse;">`;
            html += `<tr style="border-bottom:1px solid #eee;">
                        <th style="text-align:left; padding:4px;">Name</th>
                        <th style="text-align:right; padding:4px;">Score</th>
                        <th style="text-align:center; padding:4px;">View</th>
                    </tr>`;
            content.forEach(c => {
                html += `<tr style="border-bottom:1px solid #f9f9f9;">
                            <td style="padding:4px;">${c.name}</td>
                            <td style="text-align:right; padding:4px; font-weight:600; color:var(--primary);">${c.score.toFixed(1)}%</td>
                            <td style="text-align:center; padding:4px;"><a href="/candidates/${c.id}" style="text-decoration:none;">↗</a></td>
                        </tr>`;
            });
            html += `</table></div>`;
            appendMessage(html, 'bot');
            break;

        case 'stats':
            let statsHtml = `<strong>Hiring Insights:</strong><br>
                • Total Applied: ${content.total}<br>
                • Shortlisted: ${content.shortlisted}<br>
                • Average Score: ${content.avg_score}%`;
            appendMessage(statsHtml, 'bot');
            break;

        case 'action':
            let actionHtml = `<strong>${content}</strong><br><div class="flex flex-col gap-2 mt-3">`;
            data.actions.forEach(act => {
                actionHtml += `<a href="${act.url}" class="btn btn-outline btn-sm" style="justify-content:center;">${act.label}</a>`;
            });
            actionHtml += `</div>`;
            appendMessage(actionHtml, 'bot');
            break;

        case 'questions':
            let qHtml = `<strong>${title}</strong><ul style="margin-top:10px; padding-left:20px; font-size:0.8rem;">`;
            content.forEach(q => { qHtml += `<li style="margin-bottom:6px;">${q}</li>`; });
            qHtml += `</ul>`;
            appendMessage(qHtml, 'bot');
            break;

        case 'skills_list':
            let sHtml = `<strong>${title}</strong><div class="flex flex-wrap gap-2 mt-3">`;
            content.forEach(s => { sHtml += `<span class="badge badge-primary">${s}</span>`; });
            sHtml += `</div>`;
            appendMessage(sHtml, 'bot');
            break;

        case 'comparison_table':
            let cHtml = `<strong>${title}</strong><div style="overflow-x:auto; margin-top:10px;"><table style="font-size:0.7rem; width:100%; border-collapse: collapse;">`;
            cHtml += `<tr style="border-bottom:1px solid #eee;">
                        <th style="text-align:left; padding:4px;">Candidate</th>
                        <th style="text-align:right; padding:4px;">Score</th>
                        <th style="text-align:right; padding:4px;">Exp</th>
                    </tr>`;
            content.forEach(c => {
                cHtml += `<tr style="border-bottom:1px solid #f9f9f9;">
                            <td style="padding:4px;">${c.name}<br><small style="color:var(--text-secondary);">${c.role}</small></td>
                            <td style="text-align:right; padding:4px; font-weight:600;">${c.score.toFixed(1)}%</td>
                            <td style="text-align:right; padding:4px;">${c.experience}y</td>
                        </tr>`;
            });
            cHtml += `</table></div>`;
            appendMessage(cHtml, 'bot');
            break;

        default:
            appendMessage(typeof content === 'string' ? content : JSON.stringify(content), 'bot');
    }
}

async function triggerChatbotEmail(type) {
    const btn = event.target;
    const originalText = btn.textContent;
    btn.textContent = 'Sending...';
    btn.disabled = true;

    try {
        const response = await fetch('/api/bulk-email', {
            method: 'POST',
            headers: { 'Content-Type': 'application/json' },
            body: JSON.stringify({ type: type })
        });
        const data = await response.json();
        
        if (data.success) {
            appendMessage(`✅ Success! Sent: ${data.sent}, Failed: ${data.failed}`, 'bot');
            btn.parentElement.parentElement.remove();
            showToast(`Broadcast complete! Sent: ${data.sent}`, 'success');
        } else {
            appendMessage(`❌ Error: ${data.message}`, 'bot');
            btn.textContent = originalText;
            btn.disabled = false;
        }
    } catch (e) {
        appendMessage("Connection error while sending emails.", 'bot');
        btn.textContent = originalText;
        btn.disabled = false;
    }
}



