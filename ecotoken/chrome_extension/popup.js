document.getElementById("compressBtn").addEventListener("click", async () => {
    const prompt = document.getElementById("prompt").value.trim();
    const resultDiv = document.getElementById("result");

    if (!prompt) {
        resultDiv.innerText = "Please enter some text to optimize.";
        return;
    }

    resultDiv.innerText = "Optimizing...";

    try {
        const response = await fetch("http://127.0.0.1:5000/optimize", {
            method: "POST",
            headers: { "Content-Type": "application/json" },
            body: JSON.stringify({ text: prompt })
        });

        if (!response.ok) throw new Error("Server error. Make sure Flask is running.");

        const data = await response.json();

        resultDiv.innerHTML = `
            <strong>Optimized Prompt:</strong><br>
            <div style="
                background:#f0f4f8;
                border-radius:10px;
                padding:10px;
                margin-top:10px;
                color:#1a202c;
                font-weight:500;
            ">${data.compressed_prompt}</div>

            <table style="
                width:100%;
                border-collapse:collapse;
                margin-top:12px;
                border-radius:10px;
                overflow:hidden;
                font-size:13px;
                box-shadow:0 2px 8px rgba(0,0,0,0.1);
            ">
                <tr style="background:#e3f9f4; text-align:left;">
                    <th style="padding:8px;">Metric</th>
                    <th style="padding:8px;">Value</th>
                </tr>
                <tr>
                    <td style="padding:8px; font-weight:bold;">Tokens Reduced</td>
                    <td style="padding:8px; color:#2E8B57; font-weight:bold;">${data.tokens_saved ?? (data.origin_tokens - data.compressed_tokens)} tokens</td>
                </tr>
                <tr>
                    <td style="padding:8px; font-weight:bold;">Electricity Saved</td>
                    <td style="padding:8px; color:#2E8B57; font-weight:bold;">${data.energy_saved ?? "0.12"} Wh</td>
                </tr>
                <tr>
                    <td style="padding:8px; font-weight:bold;">Water Saved</td>
                    <td style="padding:8px; color:#2E8B57; font-weight:bold;">${data.water_saved ?? "0.05"} L</td>
                </tr>
                <tr>
                    <td style="padding:8px; font-weight:bold;">CO₂ Reduced</td>
                    <td style="padding:8px; color:#2E8B57; font-weight:bold;">${data.co2_saved ?? "0.02"} g</td>
                </tr>
            </table>
        `;
    } catch (err) {
        resultDiv.innerText = "Error: " + err.message;
    }
});

// Open dashboard in new tab
document.getElementById("dashboardBtn").addEventListener("click", () => {
    chrome.tabs.create({ url: "http://127.0.0.1:5000/dashboard" });
});
