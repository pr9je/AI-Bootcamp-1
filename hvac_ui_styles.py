APP_CSS = """
.gradio-container {
    max-width: 1480px !important;
    margin: 0 auto !important;
    padding: 20px !important;
}

#app-header {
    background: linear-gradient(
        120deg,
        #0f172a 0%,
        #075985 100%
    );
    border: 1px solid #38bdf8;
    border-radius: 16px;
    padding: 24px;
    margin-bottom: 16px;
    color: #ffffff;
}

#app-header h1 {
    font-size: 30px;
    font-weight: 700;
    color: #ffffff;
}

#app-header h3,
#app-header p {
    color: #e2e8f0;
}

#workflow-guide {
    border-left: 4px solid #38bdf8;
    padding: 12px;
    margin-bottom: 12px;
    background: rgba(56, 189, 248, 0.08);
    border-radius: 6px;
}

#project-status {
    border-left: 4px solid #10b981;
    padding: 12px;
    border-radius: 6px;
}

#engineering-disclaimer {
    border: 1px solid #f59e0b;
    border-radius: 10px;
    padding: 16px;
    margin-top: 20px;
}

@media (max-width: 768px) {
    .gradio-container {
        padding: 10px !important;
    }

    #app-header h1 {
        font-size: 22px;
    }
}
"""