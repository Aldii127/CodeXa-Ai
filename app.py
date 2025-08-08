# app.py
from flask import Flask, request, jsonify, render_template
from openai import OpenAI
from datetime import datetime
import logging
from functools import lru_cache
import os

# Initialize Flask application
app = Flask(__name__)

# Configuration
app.config.from_mapping(
    SECRET_KEY=os.environ.get('SECRET_KEY') or 'dev-key-change-in-production',
    MAX_HISTORY_LENGTH=20,
    RATE_LIMIT=10  # Max messages per minute
)

# Configure logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)

# Initialize OpenAI client with OpenRouter
@lru_cache(maxsize=1)
def get_openai_client():
    return OpenAI(
        base_url="https://openrouter.ai/api/v1",
       api_key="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"

    )

# Conversation history management
class ConversationManager:
    def __init__(self, max_history_length):
        self.max_history_length = max_history_length
        self.system_prompt = (
            "You are a professional AI assistant. Provide clear, concise, "
            "and accurate responses. Maintain a professional tone and format "
            "your answers for readability."
        )
        self.reset_conversation()
    
    def reset_conversation(self):
        self.history = [
            {"role": "system", "content": self.system_prompt},
            {"role": "assistant", "content": "Hello! How can I assist you today?"}
        ]
    
    def add_message(self, role, content):
        if len(self.history) >= self.max_history_length * 2:  # Counting both user and assistant messages
            # Keep system prompt and remove oldest non-system messages
            self.history = [self.history[0]] + self.history[-(self.max_history_length*2 - 1):]
        self.history.append({"role": role, "content": content})
    
    def get_history(self):
        return self.history.copy()

conversation = ConversationManager(app.config['MAX_HISTORY_LENGTH'])

# Rate limiting decorator
def rate_limit(f):
    from flask import abort
    from time import time
    from collections import defaultdict
    
    last_calls = defaultdict(list)
    
    def wrapper(*args, **kwargs):
        ip = request.remote_addr
        now = time()
        
        # Remove calls older than 1 minute
        last_calls[ip] = [t for t in last_calls[ip] if now - t < 60]
        
        if len(last_calls[ip]) >= app.config['RATE_LIMIT']:
            logger.warning(f"Rate limit exceeded for IP: {ip}")
            abort(429, "Too many requests. Please wait a moment before sending more messages.")
        
        last_calls[ip].append(now)
        return f(*args, **kwargs)
    
    wrapper.__name__ = f.__name__
    return wrapper

# Routes
@app.route("/")
def index():
    return render_template("index.html")

@app.route("/chat", methods=["POST"])
@rate_limit
def chat():
    try:
        data = request.get_json()
        if not data or 'message' not in data:
            return jsonify({"error": "Invalid request"}), 400
            
        user_message = data['message'].strip()
        if not user_message:
            return jsonify({"error": "Message cannot be empty"}), 400
        
        logger.info(f"Received message: {user_message}")
        
        # Add user message to conversation history
        conversation.add_message("user", user_message)
        
        try:
            # Get AI response
            client = get_openai_client()
            completion = client.chat.completions.create(
                model="cognitivecomputations/dolphin-mistral-24b-venice-edition:free",
                messages=conversation.get_history(),
                temperature=0.7,
                max_tokens=500
            )
            
            reply = completion.choices[0].message.content
            conversation.add_message("assistant", reply)
            
            logger.info(f"Sent reply: {reply[:100]}...")  # Log first 100 chars
            
            return jsonify({
                "reply": reply,
                "timestamp": datetime.now().isoformat()
            })
            
        except Exception as e:
            logger.error(f"AI API error: {str(e)}")
            return jsonify({"error": "Sorry, I'm having trouble processing your request. Please try again later."}), 500
            
    except Exception as e:
        logger.error(f"Unexpected error: {str(e)}")
        return jsonify({"error": "An unexpected error occurred"}), 500

@app.route("/reset", methods=["POST"])
def reset_conversation():
    conversation.reset_conversation()
    return jsonify({"status": "Conversation reset"})

if __name__ == "__main__":
    port = int(os.environ.get("PORT", 5000))
    app.run(host="0.0.0.0", port=port)