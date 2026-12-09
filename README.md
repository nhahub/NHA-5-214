# 🍽️ Voice Waiter AI

### AI-Powered Restaurant Customer Service Assistant

Voice Waiter AI is an AI-powered restaurant assistant designed to understand customer requests, provide menu information, and support the food ordering process through natural-language conversations.

The project is developed for **Bremer Restaurant** and combines a locally hosted Large Language Model (LLM), a database-backed backend, and a web-based user interface.

---

## 📌 About The Project

**Voice Waiter AI** aims to simulate a virtual restaurant waiter that can communicate with customers, understand their requests, and assist them throughout the ordering process.

The system uses **Qwen3:8b**, running locally through Ollama, to understand customer messages and generate appropriate responses.

It also integrates with a MySQL database to retrieve restaurant menu information, including categories, meals, prices, variants, and add-ons.

The backend is built with FastAPI and provides API endpoints for menu access, cart management, and customer conversations.

---

## ✨ Features

- 🧠 **AI-Powered Understanding:** Uses Qwen3:8b through Ollama to understand customer requests.
- 💬 **Natural-Language Conversations:** Supports customer interaction in Arabic and natural-language ordering.
- 📋 **Database-Backed Menu:** Retrieves menu categories, meals, prices, variants, and add-ons from MySQL.
- 🛒 **Order Management:** Supports adding meals, updating quantities, removing items, and calculating cart totals.
- 🔄 **Conversation Management:** Maintains customer conversation sessions and ordering flow.
- 🚚 **Delivery Information:** Includes customer and delivery address handling modules.
- 🌐 **REST API:** Provides backend endpoints using FastAPI.
- 🖥️ **Web Interface:** Includes an HTML, CSS, and JavaScript frontend.
- 🎙️ **Speech Recognition:** Includes audio recording and Arabic speech-to-text processing using Faster Whisper.
- 🔊 **Text-to-Speech:** Includes speech generation functionality for assistant responses.

---

## 🛠️ Technologies & Tools

| Technology | Purpose |
|---|---|
| Python | Main programming language |
| FastAPI | Backend API framework |
| Uvicorn | ASGI server |
| Ollama | Local LLM runtime |
| Qwen3:8b | Natural-language understanding |
| MySQL | Relational database |
| SQLAlchemy | Database interaction |
| PyMySQL | MySQL database driver |
| Pydantic | Data validation |
| python-dotenv | Environment variable management |
| Faster Whisper | Speech-to-text |
| SoundDevice | Audio recording |
| SciPy | Audio processing |
| Edge TTS | Text-to-speech |
| Pygame | Audio playback |
| HTML | Frontend structure |
| CSS | Frontend styling |
| JavaScript | Frontend interaction |

---

## 🏗️ System Architecture

The project is organized into four main layers:

### 1. Frontend Layer
The web interface allows customers to interact with the restaurant assistant.

Technologies:
- HTML
- CSS
- JavaScript

### 2. Backend Layer
The FastAPI backend handles incoming requests, manages conversation sessions, processes orders, and communicates with the database and AI services.

### 3. AI Layer
The AI layer uses Qwen3:8b through Ollama to understand customer messages and support natural-language interaction.

Voice-related modules provide speech recognition and text-to-speech functionality.

### 4. Database Layer
The MySQL database stores restaurant-related information such as menu categories, meals, prices, variants, add-ons, and customer/order information.

---

## 🔄 System Workflow

The general system workflow is:

1. The customer interacts with the restaurant assistant.
2. The customer sends a text message or uses the available voice-processing functionality.
3. Voice input can be converted into text using Faster Whisper.
4. The AI service analyzes the customer's request using Qwen3:8b.
5. The backend manages the conversation and determines the appropriate action.
6. Menu information is retrieved from the MySQL database when needed.
7. The order service manages selected meals and cart information.
8. The assistant generates a response for the customer.
9. The customer can review the order and proceed through the confirmation flow.

**Important:** Database information is the source of truth for menu items and prices. The AI model should not invent menu details.

---

## 📂 Project Structure

```text
Voice_Waiter_Prototype/
│
├── ai/
│   ├── __init__.py
│   ├── llm_service.py
│   ├── llm_service_backup.py
│   ├── message_understanding.py
│   ├── recorder.py
│   ├── speech_to_text.py
│   └── text_normalizer.py
│   └