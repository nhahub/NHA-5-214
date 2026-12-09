
"use strict";

// =====================================================
// CONFIGURATION
// =====================================================

const API_BASE_URL = "http://127.0.0.1:8003";

// =====================================================
// DOM ELEMENTS
// =====================================================

const orderDetails = document.querySelector("#order-details");
const totalPrice = document.querySelector("#total-price");

const micButton = document.querySelector(".mic-button");

const visualizer = document.querySelector("#sound-visualizer");
const visualizerStatus = document.querySelector("#visualizer-status");
const soundBars = document.querySelectorAll(".sound-bars span");

const chatMessages = document.querySelector("#chat-messages");

const messageInput = document.querySelector("#message-input");
const sendButton = document.querySelector("#send-button");
const locationButton = document.querySelector("#location-button");

const voiceModeButton = document.querySelector("#voice-mode-button");
const textModeButton = document.querySelector("#text-mode-button");

const voicePanel = document.querySelector("#voice-panel");
const textPanel = document.querySelector("#text-panel");

// =====================================================
// APPLICATION STATE
// =====================================================

let mediaRecorder = null;
let audioChunks = [];

let mediaStream = null;
let audioContext = null;
let analyser = null;
let animationId = null;

let isRecording = false;
let isProcessing = false;

let currentMode = "voice";

// =====================================================
// CUSTOMER SESSION
// A new session is created every time the page loads.
// The same session is used for all messages on this page.
// =====================================================

function createSessionId() {

    if (
        window.crypto &&
        typeof window.crypto.randomUUID === "function"
    ) {
        return window.crypto.randomUUID();
    }

    return (
        "session-" +
        Date.now().toString(36) +
        "-" +
        Math.random().toString(36).substring(2, 12)
    );
}

const sessionId = createSessionId();

console.log("Customer Session ID:", sessionId);

// =====================================================
// VALIDATE REQUIRED ELEMENTS
// =====================================================

function validateElements() {

    const requiredElements = {
        orderDetails,
        totalPrice,
        micButton,
        visualizer,
        visualizerStatus,
        chatMessages,
        messageInput,
        sendButton,
        locationButton,
        voiceModeButton,
        textModeButton,
        voicePanel,
        textPanel
    };

    const missingElements = Object.entries(requiredElements)
        .filter(([, element]) => !element)
        .map(([name]) => name);

    if (missingElements.length > 0) {

        console.error(
            "Missing HTML elements:",
            missingElements
        );

        return false;
    }

    return true;
}

if (!validateElements()) {
    throw new Error("Required frontend elements are missing.");
}

// =====================================================
// CHAT MESSAGES
// Supports clickable HTTP/HTTPS links safely.
// =====================================================

function addMessage(text, type) {

    const message = document.createElement("div");

    message.classList.add("message", type);

    const content = String(text || "");

    const urlPattern = /(https?:\/\/[^\s<>"']+)/g;

    let lastIndex = 0;
    let match;

    while ((match = urlPattern.exec(content)) !== null) {

        const beforeLink = content.slice(
            lastIndex,
            match.index
        );

        message.appendChild(
            document.createTextNode(beforeLink)
        );

        let url = match[0];

        // Remove common punctuation from the end of URLs.
        const trailingPunctuation = /[.,،؛!?؟)\]]+$/;

        const punctuationMatch = url.match(
            trailingPunctuation
        );

        let punctuation = "";

        if (punctuationMatch) {

            punctuation = punctuationMatch[0];

            url = url.slice(
                0,
                -punctuation.length
            );
        }

        const link = document.createElement("a");

        link.href = url;
        link.textContent = url;
        link.target = "_blank";
        link.rel = "noopener noreferrer";

        message.appendChild(link);

        if (punctuation) {

            message.appendChild(
                document.createTextNode(punctuation)
            );
        }

        lastIndex = urlPattern.lastIndex;
    }

    message.appendChild(
        document.createTextNode(
            content.slice(lastIndex)
        )
    );

    chatMessages.appendChild(message);

    chatMessages.scrollTop = chatMessages.scrollHeight;
}

function addSystemMessage(text) {
    addMessage(text, "waiter-message");
}

// =====================================================
// LOADING STATE
// =====================================================

function setProcessingState(processing) {

    isProcessing = processing;

    sendButton.disabled = processing;
    locationButton.disabled = processing;
    micButton.disabled = processing || isRecording;

    if (processing) {

        visualizerStatus.textContent = "AI is processing...";

    } else if (!isRecording) {

        visualizerStatus.textContent = "Ready to listen";
    }
}

// =====================================================
// MODE SWITCHING
// =====================================================

function setMode(mode) {

    if (isRecording || isProcessing) {
        return;
    }

    currentMode = mode;

    if (mode === "voice") {

        visualizer.style.display = "flex";
        voicePanel.style.display = "flex";
        textPanel.style.display = "none";

        voiceModeButton.classList.add("active");
        textModeButton.classList.remove("active");

        visualizerStatus.textContent = "Ready to listen";

    } else if (mode === "text") {

        visualizer.style.display = "none";
        voicePanel.style.display = "none";
        textPanel.style.display = "flex";

        textModeButton.classList.add("active");
        voiceModeButton.classList.remove("active");

        messageInput.focus();
    }
}

voiceModeButton.addEventListener("click", () => {
    setMode("voice");
});

textModeButton.addEventListener("click", () => {
    setMode("text");
});

// =====================================================
// SPEAK RESPONSE
// Voice mode only
// =====================================================

function speakReply(text) {

    if (currentMode !== "voice" || !text) {
        return;
    }

    if (!("speechSynthesis" in window)) {
        console.warn("Speech synthesis is not supported.");
        return;
    }

    window.speechSynthesis.cancel();

    const utterance = new SpeechSynthesisUtterance(text);

    utterance.lang = /[\u0600-\u06FF]/.test(text)
        ? "ar-EG"
        : "en-US";

    utterance.rate = 0.95;
    utterance.pitch = 1;

    window.speechSynthesis.speak(utterance);
}

// =====================================================
// UPDATE ORDER DISPLAY
// =====================================================

function updateOrder(data) {

    const meals = Array.isArray(data.meals)
        ? data.meals
        : data.meal
            ? [data.meal]
            : [];

    orderDetails.replaceChildren();

    if (meals.length === 0) {

        const emptyMessage = document.createElement("p");

        emptyMessage.textContent = "No items added yet.";

        orderDetails.appendChild(emptyMessage);

        totalPrice.textContent = "0.00";

        return;
    }

    meals.forEach(meal => {

        const mealElement = document.createElement("div");

        const name = document.createElement("p");
        const quantity = document.createElement("p");
        const price = document.createElement("p");
        const separator = document.createElement("hr");

        const mealQuantity = Number(meal.quantity) || 0;
        const mealPrice = Number(meal.price) || 0;

        const mealTotal = mealPrice * mealQuantity;

        name.textContent = `Meal: ${meal.name}`;
        quantity.textContent = `Quantity: ${mealQuantity}`;
        price.textContent = `Price: ${mealTotal.toFixed(2)} EGP`;

        mealElement.append(
            name,
            quantity,
            price,
            separator
        );

        orderDetails.appendChild(mealElement);
    });

    const total = Number(data.total) || 0;

    totalPrice.textContent = total.toFixed(2);
}

// =====================================================
// HANDLE API RESPONSE
// =====================================================

function handleAssistantResponse(data, mode) {

    console.log("API Response:", data);

    if (data.customer_text) {
        addMessage(data.customer_text, "customer-message");
    }

    if (data.reply) {

        addMessage(data.reply, "waiter-message");

        if (mode === "voice") {
            speakReply(data.reply);
        }
    }

    if (data.success === true) {
        updateOrder(data);
    }
}

// =====================================================
// API ERROR HANDLING
// =====================================================

async function getApiResponse(response) {

    let data;

    try {

        data = await response.json();

    } catch {

        throw new Error(
            "The server returned an invalid response."
        );
    }

    if (!response.ok) {

        throw new Error(
            data.detail ||
            data.message ||
            `Server error: ${response.status}`
        );
    }

    return data;
}

// =====================================================
// SEND TEXT MESSAGE
// =====================================================

async function sendTextMessage(messageOverride = null) {

    const text = (
        typeof messageOverride === "string"
            ? messageOverride
            : messageInput.value
    ).trim();

    if (!text || isProcessing) {
        return;
    }

    addMessage(text, "customer-message");

    if (messageOverride === null) {
        messageInput.value = "";
    }

    setProcessingState(true);

    try {

        const response = await fetch(
            `${API_BASE_URL}/text-order`,
            {
                method: "POST",

                headers: {
                    "Content-Type": "application/json"
                },

                body: JSON.stringify({
                    customer_text: text,
                    session_id: sessionId
                })
            }
        );

        const data = await getApiResponse(response);

        // Text mode must never play speech.
        if (data.reply) {
            addSystemMessage(data.reply);
        }

        if (data.success === true) {
            updateOrder(data);
        }

        console.log("Text API Response:", data);

    } catch (error) {

        console.error("Text Error:", error);

        addSystemMessage(
            "معلش يا فندم، حصلت مشكلة في الاتصال بالمطعم. حاول مرة تانية."
        );

    } finally {

        setProcessingState(false);

        messageInput.focus();
    }
}

sendButton.addEventListener("click", () => {
    sendTextMessage();
});

// =====================================================
// SHARE CUSTOMER LOCATION
// Uses the browser's permission-based geolocation API.
// The location is sent through the existing text-order endpoint.
// =====================================================

function getCurrentPosition() {

    return new Promise((resolve, reject) => {

        if (!("geolocation" in navigator)) {

            reject(
                new Error("المتصفح لا يدعم تحديد الموقع.")
            );

            return;
        }

        navigator.geolocation.getCurrentPosition(
            resolve,
            reject,
            {
                enableHighAccuracy: true,
                timeout: 15000,
                maximumAge: 0
            }
        );
    });
}

locationButton.addEventListener("click", async () => {

    if (isProcessing || locationButton.disabled) {
        return;
    }

    if (!window.isSecureContext) {

        addSystemMessage(
            "مشاركة الموقع تحتاج تشغيل الصفحة على localhost أو HTTPS."
        );

        return;
    }

    if (!navigator.geolocation) {

        addSystemMessage(
            "المتصفح لا يدعم مشاركة الموقع."
        );

        return;
    }

    locationButton.disabled = true;

    const originalButtonText = locationButton.textContent;

    locationButton.textContent = "Getting location...";

    try {

        const position = await getCurrentPosition();

        const latitude = position.coords.latitude;
        const longitude = position.coords.longitude;

        const mapsLink =
            `https://www.google.com/maps?q=${latitude},${longitude}`;

        const locationMessage =
            `موقعي الحالي:
${mapsLink}`;

        locationButton.textContent = "Sending location...";

        await sendTextMessage(locationMessage);

    } catch (error) {

        console.error("Location Error:", error);

        let message =
            "تعذر الحصول على موقعك. حاول مرة تانية أو اكتب العنوان يدويًا.";

        if (error.code === 1) {

            message =
                "لم تسمح للمتصفح بالوصول إلى الموقع. اسمح بإذن الموقع ثم حاول مرة أخرى.";

        } else if (error.code === 2) {

            message =
                "تعذر تحديد موقعك حاليًا. تأكد من تشغيل خدمة الموقع وحاول مرة أخرى.";

        } else if (error.code === 3) {

            message =
                "استغرق تحديد الموقع وقتًا طويلًا. حاول مرة أخرى.";

        } else if (error.message) {

            message = error.message;
        }

        addSystemMessage(message);

    } finally {

        locationButton.disabled = false;

        locationButton.textContent = originalButtonText;
    }
});

// =====================================================
// MESSAGE INPUT
// =====================================================

messageInput.addEventListener("keydown", event => {

    if (event.key === "Enter" && !event.shiftKey) {

        event.preventDefault();

        sendTextMessage();
    }
});

// =====================================================
// AUDIO VISUALIZER
// =====================================================

async function startVisualizer(stream) {

    const AudioContextClass =
        window.AudioContext || window.webkitAudioContext;

    if (!AudioContextClass) {

        throw new Error(
            "Audio visualizer is not supported."
        );
    }

    audioContext = new AudioContextClass();

    if (audioContext.state === "suspended") {
        await audioContext.resume();
    }

    analyser = audioContext.createAnalyser();

    analyser.fftSize = 256;

    const microphone =
        audioContext.createMediaStreamSource(stream);

    microphone.connect(analyser);

    const dataArray = new Uint8Array(
        analyser.frequencyBinCount
    );

    visualizer.classList.add("listening");
    visualizer.classList.remove("processing");

    visualizerStatus.textContent = "Listening to you...";

    function animate() {

        if (!analyser) {
            return;
        }

        analyser.getByteFrequencyData(dataArray);

        soundBars.forEach((bar, index) => {

            const value = dataArray[index * 3] || 0;

            const height = Math.max(
                8,
                (value / 255) * 60
            );

            bar.style.height = `${height}px`;
        });

        animationId = requestAnimationFrame(animate);
    }

    animate();
}

// =====================================================
// STOP AUDIO VISUALIZER
// =====================================================

function stopVisualizer() {

    if (animationId !== null) {

        cancelAnimationFrame(animationId);

        animationId = null;
    }

    visualizer.classList.remove("listening");
    visualizer.classList.remove("processing");

    soundBars.forEach(bar => {
        bar.style.height = "8px";
    });

    visualizerStatus.textContent = "Ready to listen";
}

// =====================================================
// RELEASE MICROPHONE
// =====================================================

function releaseMicrophone() {

    if (mediaStream) {

        mediaStream.getTracks().forEach(track => {
            track.stop();
        });

        mediaStream = null;
    }
}

// =====================================================
// CLEAN UP AUDIO
// =====================================================

async function cleanupAudio() {

    stopVisualizer();

    releaseMicrophone();

    if (audioContext) {

        try {

            await audioContext.close();

        } catch (error) {

            console.warn(
                "Audio cleanup warning:",
                error
            );
        }

        audioContext = null;
        analyser = null;
    }

    mediaRecorder = null;
    audioChunks = [];

    isRecording = false;

    micButton.disabled = false;

    micButton.textContent = "🎤 Tap to Speak";
}

// =====================================================
// SEND VOICE MESSAGE TO API
// =====================================================

async function sendVoiceMessage(audioBlob) {

    const formData = new FormData();

    formData.append(
        "audio",
        audioBlob,
        "customer_audio.webm"
    );

    formData.append("session_id", sessionId);

    const response = await fetch(
        `${API_BASE_URL}/voice-order`,
        {
            method: "POST",
            body: formData
        }
    );

    const data = await getApiResponse(response);

    handleAssistantResponse(data, "voice");
}

// =====================================================
// PROCESS RECORDED AUDIO
// =====================================================

async function processRecordedAudio() {

    if (!audioChunks.length) {

        addSystemMessage(
            "لم يتم تسجيل صوت واضح. حاول مرة تانية."
        );

        await cleanupAudio();

        return;
    }

    setProcessingState(true);

    visualizer.classList.remove("listening");
    visualizer.classList.add("processing");

    visualizerStatus.textContent = "AI is processing...";

    micButton.textContent = "Processing...";
    micButton.disabled = true;

    try {

        const audioBlob = new Blob(
            audioChunks,
            {
                type: mediaRecorder?.mimeType || "audio/webm"
            }
        );

        await sendVoiceMessage(audioBlob);

    } catch (error) {

        console.error("Voice Error:", error);

        addSystemMessage(
            "معلش يا فندم، حصلت مشكلة في معالجة الصوت. حاول مرة تانية."
        );

    } finally {

        await cleanupAudio();

        setProcessingState(false);
    }
}

// =====================================================
// MICROPHONE CONTROL
// =====================================================

micButton.addEventListener("click", async () => {

    if (isProcessing) {
        return;
    }

    // START RECORDING
    if (!isRecording) {

        if (!navigator.mediaDevices?.getUserMedia) {

            addSystemMessage(
                "المتصفح لا يدعم استخدام الميكروفون."
            );

            return;
        }

        if (typeof MediaRecorder === "undefined") {

            addSystemMessage(
                "المتصفح لا يدعم تسجيل الصوت."
            );

            return;
        }

        try {

            mediaStream =
                await navigator.mediaDevices.getUserMedia({
                    audio: true
                });

            await startVisualizer(mediaStream);

            let mimeType = "";

            if (
                MediaRecorder.isTypeSupported(
                    "audio/webm;codecs=opus"
                )
            ) {

                mimeType = "audio/webm;codecs=opus";

            } else if (
                MediaRecorder.isTypeSupported("audio/webm")
            ) {

                mimeType = "audio/webm";
            }

            mediaRecorder = mimeType
                ? new MediaRecorder(mediaStream, { mimeType })
                : new MediaRecorder(mediaStream);

            audioChunks = [];

            mediaRecorder.ondataavailable = event => {

                if (event.data && event.data.size > 0) {
                    audioChunks.push(event.data);
                }
            };

            mediaRecorder.onerror = event => {

                console.error(
                    "MediaRecorder Error:",
                    event.error
                );

                addSystemMessage(
                    "حصلت مشكلة أثناء تسجيل الصوت."
                );
            };

            mediaRecorder.onstop = processRecordedAudio;

            mediaRecorder.start();

            isRecording = true;

            micButton.textContent = "⏹ Stop Recording";
            micButton.disabled = false;

        } catch (error) {

            console.error(
                "Microphone Error:",
                error
            );

            await cleanupAudio();

            let message =
                "تعذر تشغيل الميكروفون. تأكد من السماح باستخدامه.";

            if (error.name === "NotAllowedError") {

                message =
                    "يرجى السماح للمتصفح باستخدام الميكروفون.";

            }

            if (error.name === "NotFoundError") {

                message =
                    "لم يتم العثور على ميكروفون متصل بالجهاز.";
            }

            addSystemMessage(message);
        }

        return;
    }

    // STOP RECORDING
    if (isRecording && mediaRecorder) {

        if (mediaRecorder.state !== "inactive") {
            mediaRecorder.stop();
        }
    }
});

// =====================================================
// INITIAL APPLICATION SETUP
// =====================================================

// Start every page load with an empty displayed cart.
updateOrder({
    meals: [],
    total: 0
});

setMode("voice");

console.log("=================================");
console.log("RESTAURANT AI FRONTEND STARTED");
console.log("API:", API_BASE_URL);
console.log("SESSION:", sessionId);
console.log("=================================");
