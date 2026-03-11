document.addEventListener('DOMContentLoaded', () => {
    const chatForm = document.getElementById('chat-form');
    const userInput = document.getElementById('user-input');
    const chatContainer = document.getElementById('chat-container');
    const loadingIndicator = document.getElementById('loading-indicator');
    const sendButton = document.getElementById('send-button');
    const chatList = document.getElementById('chat-list');
    const newChatBtn = document.getElementById('new-chat-btn');

    let currentController = null;
    let isGenerating = false;

    // Chat State Management
    let chats = [];
    let currentChatId = null;

    // Load or initialize default chat
    function initChats() {
        createNewChat();
    }

    // Creates a new chat session
    function createNewChat() {
        const newChat = {
            id: Date.now().toString(),
            title: `Chat ${chats.length + 1}`,
            messages: []
        };
        chats.push(newChat);
        switchChat(newChat.id);
        renderChatList();
    }

    // Switches the active chat session
    function switchChat(chatId) {
        if (isGenerating) return; // Prevent switching while generating
        currentChatId = chatId;
        renderChatList();
        renderChatHistory();
        userInput.focus();
    }

    // Renders the sidebar list of chats
    function renderChatList() {
        chatList.innerHTML = '';
        chats.forEach(chat => {
            const li = document.createElement('li');
            li.textContent = chat.title;
            li.className = chat.id === currentChatId ? 'active' : '';
            li.onclick = () => switchChat(chat.id);
            chatList.appendChild(li);
        });
    }

    // Renders the messages for the currently active chat
    function renderChatHistory() {
        chatContainer.innerHTML = '';

        const currentChat = chats.find(c => c.id === currentChatId);
        if (!currentChat || currentChat.messages.length === 0) {
            // Default welcome message
            addMessageToDOM("Hello! I am connected to your SAP system via the Middleman API. How can I help you today?", false, false);
            return;
        }

        currentChat.messages.forEach(msg => {
            addMessageToDOM(msg.content, msg.role === 'user', false);
        });

        chatContainer.scrollTop = chatContainer.scrollHeight;
    }

    // Event listener for New Chat button
    newChatBtn.addEventListener('click', createNewChat);

    // Icons
    const sendIcon = `<svg xmlns="http://www.w3.org/2000/svg" width="20" height="20" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round">
        <line x1="22" y1="2" x2="11" y2="13"></line>
        <polygon points="22 2 15 22 11 13 2 9 22 2"></polygon>
    </svg>`;

    const stopIcon = `<svg xmlns="http://www.w3.org/2000/svg" width="20" height="20" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round">
        <rect x="6" y="6" width="12" height="12"></rect>
    </svg>`;

    // Toggle button state
    function setGeneratingState(generating) {
        isGenerating = generating;
        if (generating) {
            sendButton.innerHTML = stopIcon;
            sendButton.classList.add('stop-state');
        } else {
            sendButton.innerHTML = sendIcon;
            sendButton.classList.remove('stop-state');
        }
    }

    // Creates a new message element and appends it to the chat DOM ONLY
    function addMessageToDOM(text, isUser, allowEdit = true) {
        const groupDiv = document.createElement('div');
        groupDiv.className = `message-group ${isUser ? 'user-message-group' : 'ai-message-group'}`;

        const avatarDiv = document.createElement('div');
        avatarDiv.className = `avatar ${isUser ? 'user-avatar' : 'ai-avatar'}`;
        avatarDiv.textContent = isUser ? '👤' : '🤖';

        const messageDiv = document.createElement('div');
        messageDiv.className = `message ${isUser ? 'user-message' : 'ai-message'}`;
        messageDiv.textContent = text;

        groupDiv.appendChild(avatarDiv);
        groupDiv.appendChild(messageDiv);

        // Add Edit Button for user messages
        if (isUser && allowEdit) {
            const editBtn = document.createElement('button');
            editBtn.className = 'edit-btn';
            editBtn.title = 'Edit this query';
            editBtn.innerHTML = `<svg xmlns="http://www.w3.org/2000/svg" width="14" height="14" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><path d="M11 4H4a2 2 0 0 0-2 2v14a2 2 0 0 0 2 2h14a2 2 0 0 0 2-2v-7"></path><path d="M18.5 2.5a2.121 2.121 0 0 1 3 3L12 15l-4 1 1-4 9.5-9.5z"></path></svg>`;
            editBtn.onclick = () => {
                if (isGenerating && currentController) {
                    currentController.abort();
                }
                userInput.value = text;
                userInput.focus();
            };
            groupDiv.appendChild(editBtn);
        }

        chatContainer.appendChild(groupDiv);

        // Scroll to the bottom
        chatContainer.scrollTop = chatContainer.scrollHeight;
    }

    // Helper to add message to both State and DOM
    function addMessageAndStore(text, isUser) {
        addMessageToDOM(text, isUser);

        const currentChat = chats.find(c => c.id === currentChatId);
        if (currentChat) {
            currentChat.messages.push({
                role: isUser ? "user" : "assistant",
                content: text
            });

            // Auto-title the chat based on the first user message
            if (currentChat.messages.length === 1 && isUser) {
                currentChat.title = text.length > 20 ? text.substring(0, 20) + "..." : text;
                renderChatList();
            }
        }
    }

    // Handle form submission
    chatForm.addEventListener('submit', async (e) => {
        e.preventDefault();

        if (isGenerating) {
            if (currentController) {
                currentController.abort();
            }
            return;
        }

        const message = userInput.value.trim();
        if (!message) return;

        // 1. Show user message
        addMessageAndStore(message, true);
        userInput.value = '';

        // 2. Show loading indicator
        loadingIndicator.style.display = 'flex';

        // Get the history to send to API (exclude the brand new message)
        const currentChat = chats.find(c => c.id === currentChatId);
        const historyToSend = currentChat ? currentChat.messages.slice(0, -1) : [];

        try {
            // 3. Send the POST request to the Middleman API
            currentController = new AbortController();
            setGeneratingState(true);

            const response = await fetch('/api/v1/chat', {
                method: 'POST',
                headers: {
                    'Content-Type': 'application/json'
                },
                body: JSON.stringify({
                    user_input: message,
                    history: historyToSend
                }),
                signal: currentController.signal
            });

            if (!response.ok) {
                throw new Error(`API Error: ${response.status}`);
            }

            const data = await response.json();

            // 4. Hide loading indicator and show AI response
            loadingIndicator.style.display = 'none';
            addMessageAndStore(data.llm_response, false);

        } catch (error) {
            loadingIndicator.style.display = 'none';
            if (error.name === 'AbortError') {
                addMessageToDOM(' Generation stopped by user.', false, false);
            } else {
                addMessageToDOM(`Sorry, there was an error connecting to the API: ${error.message}`, false, false);
            }
        } finally {
            setGeneratingState(false);
            currentController = null;
        }
    });

    // Initialize very first chat on load
    initChats();

    // Auto-focus input on load
    userInput.focus();
});
