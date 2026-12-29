
# --------------------------------------------------
# Syntra UI Theme
# --------------------------------------------------

GOLD = "#0F766E"
BLUE = "#1E3A5F"
PURPLE = "#753991"

USER_BG = "#E8EEF7"
USER_TEXT = "#1E293B"


# --------------------------------------------------
# Example Prompts
# --------------------------------------------------

EXAMPLES = [
    "Build a Python application using FastAPI and PostgreSQL.",
    "Create a Java Spring Boot REST API with CRUD operations.",
    "Build a .NET 8 Web API using C# and Entity Framework Core.",
    "Create an AI chatbot using an LLM API with Python and Gradio.",
]


# --------------------------------------------------
# CSS
# --------------------------------------------------

CSS = """

/* --------------------------------------------------
   Global layout
-------------------------------------------------- */

html,
body {
    margin: 0 !important;
    padding: 0 !important;
    width: 100% !important;
    overflow-x: hidden !important;
}

.gradio-container {
    width: 80vw !important;
    max-width: 80vw !important;
    margin: 0 auto !important;
    padding: 20px 24px !important;
    box-sizing: border-box !important;
}


/* --------------------------------------------------
   Headings
-------------------------------------------------- */

h1 {
    color: #0F766E !important;
    font-weight: 750 !important;
    letter-spacing: -0.7px !important;
}

h2,
h3 {
    color: #1E3A5F !important;
}


/* --------------------------------------------------
   Chatbot
-------------------------------------------------- */

.chatbot {
    width: 100% !important;
    min-height: 460px !important;
    border-radius: 16px !important;
    border: 1px solid var(--border-color-primary) !important;
    overflow: hidden !important;
}

/* Compact message spacing */

.message {
    border-radius: 14px !important;
    padding: 8px 12px !important;
    line-height: 1.4 !important;
    margin-top: 3px !important;
    margin-bottom: 3px !important;
}

/* Reduce space between consecutive messages */

.chatbot .message-wrap {
    margin-top: 2px !important;
    margin-bottom: 2px !important;
}


/* User messages */

.message.user {
    background: #E8EEF7 !important;
    color: #1E293B !important;
    border-radius: 14px 14px 3px 14px !important;
}


/* Assistant messages */

.message.bot {
    border-left: 3px solid #753991 !important;
    border-radius: 3px 14px 14px 14px !important;
}


/* --------------------------------------------------
   ChatGPT-style composer
-------------------------------------------------- */

.composer-row {
    align-items: center !important;
    gap: 10px !important;
    margin-top: 12px !important;
    width: 100% !important;
}

.composer-row textarea {
    min-height: 48px !important;
    max-height: 120px !important;
    border-radius: 24px !important;
    padding: 13px 18px !important;
    font-size: 15px !important;
    resize: none !important;
}

.composer-row input {
    border-radius: 24px !important;
}


/* --------------------------------------------------
   Circular Send Button
-------------------------------------------------- */

.composer-row .send-button,
.composer-row .send-button button {
    width: 46px !important;
    min-width: 46px !important;
    max-width: 46px !important;
    height: 46px !important;
    min-height: 46px !important;
    max-height: 46px !important;
    border-radius: 50% !important;
    background: #0F766E !important;
    border: none !important;
    color: white !important;
    font-size: 25px !important;
    font-weight: bold !important;
    padding: 0 !important;
    transition: all 0.2s ease !important;
}

.composer-row .send-button button:hover {
    background: #115E59 !important;
    transform: scale(1.04);
}


/* --------------------------------------------------
   Example prompts
-------------------------------------------------- */

.examples,
.examples-group {
    margin-top: 12px !important;
}

.examples button {
    border-radius: 18px !important;
    font-size: 13px !important;
    padding: 8px 12px !important;
    transition: all 0.2s ease !important;
}

.examples button:hover {
    border-color: #0F766E !important;
    color: #0F766E !important;
}


/* --------------------------------------------------
   Progress messages
-------------------------------------------------- */

.progress-message {
    font-size: 14px !important;
    font-weight: 600 !important;
    color: #0F766E !important;
    margin-top: 4px !important;
    margin-bottom: 4px !important;
    min-height: 20px !important;
}


/* --------------------------------------------------
   Compact download component
-------------------------------------------------- */

.compact-download {
    max-width: 320px !important;
    min-height: 55px !important;
    margin-top: 8px !important;
}

.compact-download > div {
    min-height: 45px !important;
    padding: 5px 10px !important;
}

.compact-download label {
    font-size: 13px !important;
    margin-bottom: 4px !important;
}

.compact-download button {
    font-size: 13px !important;
}


/* --------------------------------------------------
   Scrollbars
-------------------------------------------------- */

* {
    scrollbar-width: thin;
    scrollbar-color: #64748B transparent;
}


/* --------------------------------------------------
   Tablet layout
-------------------------------------------------- */

@media screen and (min-width: 769px) and (max-width: 1199px) {

    .gradio-container {
        width: 92vw !important;
        max-width: 92vw !important;
        padding: 18px !important;
    }

    .chatbot {
        min-height: 420px !important;
    }
}


/* --------------------------------------------------
   Mobile layout
-------------------------------------------------- */

@media screen and (max-width: 768px) {

    html,
    body {
        overflow-x: hidden !important;
    }

    .gradio-container {
        width: 100% !important;
        max-width: 100% !important;
        padding: 12px !important;
        margin: 0 !important;
    }

    h1 {
        font-size: 25px !important;
    }

    h2 {
        font-size: 18px !important;
    }

    .chatbot {
        width: 100% !important;
        min-height: 400px !important;
    }

    .message {
        padding: 7px 10px !important;
        font-size: 14px !important;
    }

    .chatbot .message-wrap {
        margin-top: 2px !important;
        margin-bottom: 2px !important;
    }

    .composer-row {
        gap: 6px !important;
    }

    .composer-row textarea {
        min-height: 44px !important;
        padding: 11px 14px !important;
        font-size: 14px !important;
    }

    .composer-row .send-button,
    .composer-row .send-button button {
        width: 44px !important;
        min-width: 44px !important;
        max-width: 44px !important;
        height: 44px !important;
        min-height: 44px !important;
        max-height: 44px !important;
        font-size: 22px !important;
    }

    .compact-download {
        max-width: 100% !important;
    }

    .examples button {
        font-size: 12px !important;
    }
}
"""


# --------------------------------------------------
# JavaScript
# --------------------------------------------------

JS = """
() => {
    const focusInput = () => {
        const input = document.querySelector(
            '.composer-row textarea'
        );

        if (input) {
            input.focus();
        }
    };

    setTimeout(focusInput, 500);
}
"""
