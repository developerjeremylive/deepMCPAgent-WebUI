# DeepMCPAgent WebUI

A Streamlit-based web interface for interacting with DeepMCPAgent, allowing you to easily configure and chat with your MCP-powered agents.

## 🚀 Features

- **User-friendly interface** for interacting with DeepMCPAgent
- **Multiple MCP server** configuration
- **Model selection** (supports various OpenAI models)
- **Chat history** that persists during the session
- **Responsive design** that works on different screen sizes

## 🛠️ Installation

1. Make sure you have Python 3.10+ installed
2. Install the required dependencies:

```bash
pip install -r requirements.txt
```

3. Create a `.env` file in the webui directory with your OpenAI API key:

```env
OPENAI_API_KEY=your_openai_api_key_here
```

## 🚀 Usage

1. Start the Streamlit app:

```bash
streamlit run app.py
```

2. In the sidebar, configure your MCP servers:
   - Enter a name for the server
   - Enter the server URL
   - Add any required API keys
   - Click "Add Server"

3. Select your preferred model and temperature settings

4. Click "Initialize Agent" to start a new agent instance

5. Start chatting with your agent in the main chat interface

## 📝 Notes

- The chat history is stored in the session state and will be cleared when you refresh the page
- You can add multiple MCP servers to your agent
- Make sure your MCP servers are running and accessible from the machine running the WebUI

## 📄 License

This project is licensed under the Apache 2.0 License - see the [LICENSE](../LICENSE) file for details.
