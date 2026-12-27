
document.addEventListener("DOMContentLoaded", () => {
    // Prevent duplicate chatbot creation
    if (document.getElementById("chatbotToggle")) return;

    // Add chatbot styling
    const chatbotStyle = document.createElement("style");

    chatbotStyle.textContent = `
        #chatbotToggle {
            position: fixed;
            bottom: 25px;
            right: 25px;
            width: 60px;
            height: 60px;
            border: none;
            border-radius: 50%;
            background: #2563eb;
            color: white;
            font-size: 28px;
            cursor: pointer;
            box-shadow: 0 5px 20px rgba(0,0,0,0.25);
            z-index: 99998;
            display: flex;
            align-items: center;
            justify-content: center;
            transition: transform 0.2s, background 0.2s;
        }

        #chatbotToggle:hover {
            background: #1d4ed8;
            transform: scale(1.08);
        }

        #chatbotWindow {
            position: fixed;
            bottom: 100px;
            right: 25px;
            width: 360px;
            max-width: calc(100vw - 30px);
            height: 480px;
            max-height: calc(100vh - 130px);
            background: white;
            border-radius: 16px;
            box-shadow: 0 8px 35px rgba(0,0,0,0.2);
            z-index: 99999;
            display: none;
            flex-direction: column;
            overflow: hidden;
            font-family: Arial, sans-serif;
            border: 1px solid #e5e7eb;
        }

        #chatbotWindow.chatbot-open {
            display: flex;
        }

        .chatbot-header {
            background: #2563eb;
            color: white;
            padding: 17px;
            display: flex;
            justify-content: space-between;
            align-items: center;
            flex-shrink: 0;
        }

        .chatbot-header strong {
            display: block;
            font-size: 16px;
            margin-bottom: 5px;
        }

        .chatbot-header small {
            display: block;
            font-size: 12px;
            opacity: 0.85;
        }

        #chatbotClose {
            background: transparent;
            color: white;
            border: none;
            font-size: 28px;
            cursor: pointer;
            padding: 0 5px;
        }

        #chatbotMessages {
            flex: 1;
            padding: 15px;
            overflow-y: auto;
            display: flex;
            flex-direction: column;
            gap: 12px;
            background: #f8fafc;
        }

        .chat-message {
            max-width: 85%;
            padding: 11px 14px;
            border-radius: 12px;
            font-size: 14px;
            line-height: 1.5;
            overflow-wrap: anywhere;
            white-space: pre-wrap;
        }

        .chat-message.bot {
            align-self: flex-start;
            background: #e5e7eb;
            color: #1f2937;
            border-bottom-left-radius: 3px;
        }

        .chat-message.user {
            align-self: flex-end;
            background: #2563eb;
            color: white;
            border-bottom-right-radius: 3px;
        }

        #chatbotForm {
            display: flex;
            gap: 8px;
            padding: 12px;
            background: white;
            border-top: 1px solid #e5e7eb;
            flex-shrink: 0;
        }

        #chatbotInput {
            flex: 1;
            min-width: 0;
            padding: 12px;
            border: 1px solid #d1d5db;
            border-radius: 22px;
            outline: none;
            font-size: 14px;
        }

        #chatbotInput:focus {
            border-color: #2563eb;
        }

        #chatbotSend {
            width: 42px;
            height: 42px;
            flex-shrink: 0;
            border: none;
            border-radius: 50%;
            background: #2563eb;
            color: white;
            font-size: 20px;
            cursor: pointer;
        }

        #chatbotSend:hover {
            background: #1d4ed8;
        }

        #chatbotSend:disabled {
            opacity: 0.5;
            cursor: not-allowed;
        }

        @media (max-width: 480px) {
            #chatbotWindow {
                right: 15px;
                bottom: 90px;
                width: calc(100vw - 30px);
                height: min(480px, calc(100vh - 115px));
            }

            #chatbotToggle {
                right: 15px;
                bottom: 15px;
            }
        }
    `;

    document.head.appendChild(chatbotStyle);

    // Create floating chatbot button
    const chatButton = document.createElement("button");
    chatButton.id = "chatbotToggle";
    chatButton.type = "button";
    chatButton.textContent = "💬";
    chatButton.setAttribute("aria-label", "Open AI chatbot");

    // Create chatbot window
    const chatWindow = document.createElement("section");
    chatWindow.id = "chatbotWindow";

    chatWindow.innerHTML = `
        <div class="chatbot-header">
            <div>
                <strong>JobConnectAI Assistant</strong>
                <small>Your AI career helper</small>
            </div>
            <button type="button" id="chatbotClose" aria-label="Close chat">×</button>
        </div>

        <div id="chatbotMessages" aria-live="polite">
            <div class="chat-message bot">
                Hello! 👋 I'm your JobConnectAI assistant.
                Ask me about jobs, resumes, interviews, or careers.
            </div>
        </div>

        <form id="chatbotForm">
            <input
                type="text"
                id="chatbotInput"
                placeholder="Ask me something..."
                autocomplete="off"
                required
            >
            <button type="submit" id="chatbotSend" aria-label="Send message">➤</button>
        </form>
    `;

    document.body.append(chatButton, chatWindow);

    const messages = document.getElementById("chatbotMessages");
    const form = document.getElementById("chatbotForm");
    const input = document.getElementById("chatbotInput");
    const sendButton = document.getElementById("chatbotSend");

    // Open chatbot
    chatButton.addEventListener("click", () => {
        chatWindow.classList.toggle("chatbot-open");

        if (chatWindow.classList.contains("chatbot-open")) {
            input.focus();
        }
    });

    // Close chatbot
    document.getElementById("chatbotClose").addEventListener("click", () => {
        chatWindow.classList.remove("chatbot-open");
    });

    // Display messages
    function addMessage(message, sender) {
        const bubble = document.createElement("div");

        bubble.className = `chat-message ${sender}`;
        bubble.textContent = message;

        messages.appendChild(bubble);
        messages.scrollTop = messages.scrollHeight;

        return bubble;
    }

    // Send message to backend AI
    form.addEventListener("submit", async (event) => {
        event.preventDefault();

        const message = input.value.trim();

        if (!message) return;

        if (!window.api || !window.api.getToken()) {
            addMessage(
                "Please log in to use the AI assistant.",
                "bot"
            );
            return;
        }

        addMessage(message, "user");

        input.value = "";
        input.disabled = true;
        sendButton.disabled = true;

        const loadingMessage = addMessage("Thinking...", "bot");

        try {
            const response = await window.api.post(
                "/api/v1/ai/chat",
                { message }
            );

            loadingMessage.textContent =
                response.reply ||
                response.response ||
                response.message ||
                response.result?.reply ||
                response.result?.response ||
                "No response text was returned.";

        } catch (error) {
            loadingMessage.textContent =
                error.message || "Something went wrong. Please try again.";
        } finally {
            input.disabled = false;
            sendButton.disabled = false;
            input.focus();
            messages.scrollTop = messages.scrollHeight;
        }
    });
});
