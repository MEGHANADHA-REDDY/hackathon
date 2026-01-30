// Basic configuration – adjust BACKEND_BASE if you deploy elsewhere.
const BACKEND_BASE = "http://127.0.0.1:8000";

// Utility: Show loading state on button
function setButtonLoading(button, isLoading) {
  if (!button) return;
  button.disabled = isLoading;
  if (isLoading) {
    button.dataset.originalText = button.textContent;
    button.innerHTML = '<span class="loading"></span> Processing...';
  } else {
    button.textContent = button.dataset.originalText || button.textContent;
  }
}

// Utility: Copy to clipboard
async function copyToClipboard(text) {
  try {
    await navigator.clipboard.writeText(text);
    return true;
  } catch (err) {
    // Fallback for older browsers
    const textarea = document.createElement("textarea");
    textarea.value = text;
    textarea.style.position = "fixed";
    textarea.style.opacity = "0";
    document.body.appendChild(textarea);
    textarea.select();
    try {
      document.execCommand("copy");
      document.body.removeChild(textarea);
      return true;
    } catch (e) {
      document.body.removeChild(textarea);
      return false;
    }
  }
}

// Utility: Create copy button
function createCopyButton(container, textToCopy) {
  const copyBtn = document.createElement("button");
  copyBtn.className = "copy-btn";
  copyBtn.textContent = "📋 Copy";
  copyBtn.onclick = async () => {
    const success = await copyToClipboard(textToCopy);
    if (success) {
      copyBtn.textContent = "✓ Copied!";
      copyBtn.classList.add("copied");
      setTimeout(() => {
        copyBtn.textContent = "📋 Copy";
        copyBtn.classList.remove("copied");
      }, 2000);
    } else {
      copyBtn.textContent = "❌ Failed";
      setTimeout(() => {
        copyBtn.textContent = "📋 Copy";
      }, 2000);
    }
  };
  container.style.position = "relative";
  container.appendChild(copyBtn);
}

// Utility: Show message (removes existing messages first)
function showMessage(container, message, type = "success") {
  // Remove any existing messages first
  const existingMessages = container.querySelectorAll(".message");
  existingMessages.forEach(msg => msg.remove());
  
  const msgDiv = document.createElement("div");
  msgDiv.className = `message ${type}`;
  msgDiv.textContent = message;
  container.insertBefore(msgDiv, container.firstChild);
  setTimeout(() => {
    msgDiv.remove();
  }, 5000);
}

// Theme toggle
const themeToggle = document.getElementById("theme-toggle");
if (themeToggle) {
  themeToggle.addEventListener("click", () => {
    document.body.classList.toggle("theme-light");
    document.body.classList.toggle("theme-dark");
    const isLight = document.body.classList.contains("theme-light");
    themeToggle.textContent = isLight ? "☀" : "☾";
    localStorage.setItem("theme", isLight ? "light" : "dark");
  });

  // Load saved theme
  const savedTheme = localStorage.getItem("theme");
  if (savedTheme === "light") {
    document.body.classList.add("theme-light");
    document.body.classList.remove("theme-dark");
    themeToggle.textContent = "☀";
  }
}

// Tabs on branding page
const tabLinks = document.querySelectorAll(".tab-link");
const tabContents = document.querySelectorAll(".tab-content");

tabLinks.forEach((btn) => {
  btn.addEventListener("click", () => {
    const target = btn.dataset.tab;
    tabLinks.forEach((b) => b.classList.remove("active"));
    tabContents.forEach((c) => c.classList.remove("active"));
    btn.classList.add("active");
    const section = document.getElementById(target);
    if (section) {
      section.classList.add("active");
      // Scroll to top of container
      section.scrollIntoView({ behavior: "smooth", block: "start" });
    }
  });
});

// Helper – standard JSON POST with error handling
async function postJSON(path, payload) {
  const res = await fetch(`${BACKEND_BASE}${path}`, {
    method: "POST",
    headers: {
      "Content-Type": "application/json",
    },
    body: JSON.stringify(payload),
  });
  
  if (!res.ok) {
    let errorMsg = res.statusText;
    try {
      const errorData = await res.json();
      errorMsg = errorData.detail || errorData.message || errorMsg;
    } catch {
      const text = await res.text();
      if (text) errorMsg = text;
    }
    throw new Error(errorMsg);
  }
  
  return res.json();
}

// BRAND NAMES
const btnGenerateNames = document.getElementById("btn-generate-names");
if (btnGenerateNames) {
  btnGenerateNames.addEventListener("click", async () => {
    const keywords = document.getElementById("brand-keywords").value.trim();
    const industry = document.getElementById("brand-industry").value.trim();
    const tone = document.getElementById("brand-tone").value;
    const count = parseInt(document.getElementById("brand-count").value || "10", 10);
    const output = document.getElementById("brand-results");

    if (!keywords || !industry) {
      showMessage(output.parentElement, "Please fill in keywords and industry", "error");
      return;
    }

    output.textContent = "";
    setButtonLoading(btnGenerateNames, true);
    
    try {
      const data = await postJSON("/brand/names", {
        keywords,
        industry,
        tone,
        count,
      });
      
      const formattedNames = data.ideas.map((n, i) => `${i + 1}. ${n}`).join("\n");
      output.textContent = formattedNames;
      createCopyButton(output, formattedNames);
      showMessage(output.parentElement, `Generated ${data.ideas.length} brand names!`, "success");
    } catch (err) {
      output.textContent = `Error: ${err.message || err}`;
      showMessage(output.parentElement, `Failed to generate names: ${err.message}`, "error");
    } finally {
      setButtonLoading(btnGenerateNames, false);
    }
  });
}

// LOGO PROMPT
const btnGenerateLogo = document.getElementById("btn-generate-logo");
if (btnGenerateLogo) {
  btnGenerateLogo.addEventListener("click", async () => {
    const brand_name = document.getElementById("logo-brand-name").value.trim();
    const industry = document.getElementById("logo-industry").value.trim();
    const keywords = document.getElementById("logo-keywords").value.trim();
    const style = document.getElementById("logo-style").value.trim() || "modern, minimal, vector, flat";
    const output = document.getElementById("logo-results");

    if (!brand_name || !industry) {
      showMessage(output.parentElement, "Please fill in brand name and industry", "error");
      return;
    }

    output.textContent = "";
    setButtonLoading(btnGenerateLogo, true);
    
    try {
      const data = await postJSON("/logo/concept", {
        brand_name,
        industry,
        keywords,
        style,
      });
      
      let html = '';
      
      // Show image FIRST if available (most important)
      if (data.image_base64) {
        html += `<div class="logo-image-container" style="margin-bottom: 1.5rem; text-align: center;">
          <h3 style="margin-bottom: 1rem; color: #e5e7eb; font-size: 1.1rem;">🎨 Generated Logo</h3>
          <img alt="Generated logo" src="data:image/png;base64,${data.image_base64}" style="max-width: 100%; max-height: 500px; border-radius: 12px; border: 3px solid rgba(99, 102, 241, 0.3); box-shadow: 0 8px 30px rgba(0, 0, 0, 0.4);"/>
          <div style="margin-top: 0.75rem; font-size: 0.85rem; color: #9ca3af;">Right-click to save image</div>
        </div>`;
      }
      
      // Then show prompt
      html += `<div style="margin-bottom: 1rem;"><strong>Prompt:</strong><br/><div style="margin-top: 0.5rem; padding: 1rem; background: rgba(99, 102, 241, 0.1); border-radius: 8px; border-left: 3px solid #6366f1; word-wrap: break-word;">${data.prompt}</div></div>`;
      
      // Finally show note
      html += `<div style="margin-top: 1rem; padding: 0.75rem; background: rgba(148, 163, 184, 0.1); border-radius: 8px; font-size: 0.9rem;"><strong>Note:</strong> ${data.note}</div>`;
      
      output.innerHTML = html;
      createCopyButton(output, data.prompt);
      showMessage(output.parentElement, data.image_base64 ? "✅ Logo image generated successfully!" : "Prompt generated! Use it with external tools.", "success");
    } catch (err) {
      output.textContent = `Error: ${err.message || err}`;
      showMessage(output.parentElement, `Failed to generate logo: ${err.message}`, "error");
    } finally {
      setButtonLoading(btnGenerateLogo, false);
    }
  });
}

// MARKETING CONTENT
const btnGenerateContent = document.getElementById("btn-generate-content");
if (btnGenerateContent) {
  btnGenerateContent.addEventListener("click", async () => {
    const brand_description = document.getElementById("content-description").value.trim();
    const content_type = document.getElementById("content-type").value;
    const tone = document.getElementById("content-tone").value;
    const length = document.getElementById("content-length").value;
    const output = document.getElementById("content-results");

    if (!brand_description) {
      showMessage(output.parentElement, "Please enter a brand description", "error");
      return;
    }

    output.textContent = "";
    setButtonLoading(btnGenerateContent, true);
    
    try {
      const data = await postJSON("/content/generate", {
        brand_description,
        content_type,
        tone,
        length,
      });
      
      output.textContent = data.content;
      createCopyButton(output, data.content);
      showMessage(output.parentElement, "Content generated successfully!", "success");
    } catch (err) {
      output.textContent = `Error: ${err.message || err}`;
      showMessage(output.parentElement, `Failed to generate content: ${err.message}`, "error");
    } finally {
      setButtonLoading(btnGenerateContent, false);
    }
  });
}

// DESIGN SYSTEM
const btnDesignSystem = document.getElementById("btn-design-system");
if (btnDesignSystem) {
  btnDesignSystem.addEventListener("click", async () => {
    const tone = document.getElementById("design-tone").value.trim();
    const industry = document.getElementById("design-industry").value.trim();
    const container = document.getElementById("design-results");

    if (!tone || !industry) {
      showMessage(container.parentElement, "Please fill in tone and industry", "error");
      return;
    }

    container.textContent = "";
    setButtonLoading(btnDesignSystem, true);
    
    try {
      const data = await postJSON("/design/system", { tone, industry });
      
      const paletteText = data.palette.join(", ");
      const fullText = `Palette: ${paletteText}\nPrimary Font: ${data.primary_font}\nSecondary Font: ${data.secondary_font}\n\n${data.description}`;
      
      container.innerHTML = `
        <div style="margin-bottom: 1rem;"><strong>Color Palette</strong></div>
        <div class="palette-row">
          ${data.palette
            .map(
              (hex) =>
                `<div class="swatch" style="background:${hex}" title="${hex}" onclick="copyToClipboard('${hex}').then(() => alert('Copied ${hex}!'))">${hex}</div>`
            )
            .join("")}
        </div>
        <div style="margin-top: 1.5rem; margin-bottom: 1rem;">
          <strong>Typography</strong><br/>
          <div style="margin-top: 0.5rem;">
            <strong>Primary:</strong> ${data.primary_font}<br/>
            <strong>Secondary:</strong> ${data.secondary_font}
          </div>
        </div>
        <div style="margin-top: 1rem; padding: 1rem; background: rgba(99, 102, 241, 0.1); border-radius: 8px;">
          <strong>Description:</strong><br/>
          <div style="margin-top: 0.5rem;">${data.description}</div>
        </div>
      `;
      
      createCopyButton(container, fullText);
      showMessage(container.parentElement, "Design system generated!", "success");
    } catch (err) {
      container.textContent = `Error: ${err.message || err}`;
      showMessage(container.parentElement, `Failed to generate design system: ${err.message}`, "error");
    } finally {
      setButtonLoading(btnDesignSystem, false);
    }
  });
}

// REVIEW ANALYZER
const btnAnalyzeReview = document.getElementById("btn-analyze-review");
if (btnAnalyzeReview) {
  btnAnalyzeReview.addEventListener("click", async () => {
    const text = document.getElementById("sentiment-text").value.trim();
    const output = document.getElementById("sentiment-results");

    if (!text) {
      showMessage(output.parentElement, "Please enter review text", "error");
      return;
    }

    output.textContent = "";
    setButtonLoading(btnAnalyzeReview, true);
    
    try {
      const data = await postJSON("/sentiment/analyze", { text });
      output.textContent = data.analysis;
      createCopyButton(output, data.analysis);
      showMessage(output.parentElement, "Review analyzed successfully!", "success");
    } catch (err) {
      output.textContent = `Error: ${err.message || err}`;
      showMessage(output.parentElement, `Failed to analyze review: ${err.message}`, "error");
    } finally {
      setButtonLoading(btnAnalyzeReview, false);
    }
  });
}

// BRANDING CHAT
const chatWindow = document.getElementById("chat-window");
const chatInput = document.getElementById("chat-input");
const btnChatSend = document.getElementById("btn-chat-send");
const chatHistory = [];

function appendChatMessage(role, text, isLoading = false) {
  if (!chatWindow) return;
  const wrapper = document.createElement("div");
  wrapper.className = `chat-message ${role}`;
  const bubble = document.createElement("div");
  bubble.className = "chat-bubble";
  
  if (isLoading) {
    bubble.innerHTML = '<span class="loading"></span> Thinking...';
  } else {
    bubble.textContent = text;
  }
  
  wrapper.appendChild(bubble);
  chatWindow.appendChild(wrapper);
  chatWindow.scrollTop = chatWindow.scrollHeight;
  return wrapper;
}

function removeLastAssistantMessage() {
  if (!chatWindow) return;
  const messages = chatWindow.querySelectorAll(".chat-message.assistant");
  if (messages.length > 0) {
    messages[messages.length - 1].remove();
  }
}

async function sendChat() {
  const message = chatInput.value.trim();
  if (!message) return;
  
  appendChatMessage("user", message);
  chatHistory.push({ role: "user", content: message });
  chatInput.value = "";
  
  const loadingMsg = appendChatMessage("assistant", "", true);
  setButtonLoading(btnChatSend, true);
  
  try {
    const data = await postJSON("/chat/branding", {
      message,
      history: chatHistory,
    });
    
    removeLastAssistantMessage();
    appendChatMessage("assistant", data.reply);
    chatHistory.push({ role: "assistant", content: data.reply });
  } catch (err) {
    removeLastAssistantMessage();
    let errorMsg = "Sorry, I encountered an error.";
    if (err.message.includes("Failed to fetch") || err.message.includes("NetworkError")) {
      errorMsg = "⚠️ Cannot connect to backend server. Please make sure the backend is running at http://127.0.0.1:8000";
    } else {
      errorMsg = `Sorry, I encountered an error: ${err.message || err}`;
    }
    appendChatMessage("assistant", errorMsg);
  } finally {
    setButtonLoading(btnChatSend, false);
  }
}

if (btnChatSend && chatInput) {
  btnChatSend.addEventListener("click", sendChat);
  chatInput.addEventListener("keydown", (e) => {
    if (e.key === "Enter" && !e.shiftKey) {
      e.preventDefault();
      sendChat();
    }
  });
  
  // Welcome message
  if (chatWindow && chatWindow.children.length === 0) {
    appendChatMessage("assistant", "Hello! I'm BizForge, your AI branding assistant. Ask me anything about branding, positioning, messaging, or brand strategy!");
  }
}

// Enter key support for all forms (only triggers on Enter key press in input fields)
document.addEventListener("keydown", (e) => {
  // Only handle Enter key
  if (e.key !== "Enter") return;
  
  // Don't trigger if it's a textarea (allow line breaks)
  if (e.target.tagName === "TEXTAREA") return;
  
  // Don't trigger if it's the chat input (handled separately)
  if (e.target.closest(".chat-input-row")) return;
  
  // Only trigger for input fields when Enter is pressed
  if (e.target.tagName === "INPUT" && e.target.type === "text") {
    e.preventDefault();
    const activeTab = document.querySelector(".tab-content.active");
    if (activeTab) {
      const generateBtn = activeTab.querySelector(".btn-primary");
      if (generateBtn && !generateBtn.disabled) {
        generateBtn.click();
      }
    }
  }
});
