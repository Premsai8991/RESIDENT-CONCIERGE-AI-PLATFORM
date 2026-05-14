async function sendMessage() {
    const inputField = document.getElementById("userInput");
    const chatBox = document.getElementById("chatBox");

    const message = inputField.value.trim();

    if (message === "") return;

    const userDiv = document.createElement("div");
    userDiv.className = "user-message";
    userDiv.innerHTML = `<strong>You:</strong><br>${message}`;
    chatBox.appendChild(userDiv);

    const response = await fetch("/api/assistant", {
        method: "POST",
        headers: {
            "Content-Type": "application/json"
        },
        body: JSON.stringify({ message: message })
    });

    const data = await response.json();

    const botDiv = document.createElement("div");
    botDiv.className = "bot-message";

    botDiv.innerHTML = `
        <strong>Resident Concierge AI</strong><br><br>
        <strong>Intent:</strong> ${data.intent}<br>
        <strong>Priority:</strong> ${data.priority}<br>
        <strong>Recommended Action:</strong><br>
        ${data.recommended_action}<br><br>
        <strong>AI Response:</strong><br>
        ${data.reply}
    `;

    chatBox.appendChild(botDiv);

    inputField.value = "";
    chatBox.scrollTop = chatBox.scrollHeight;
}