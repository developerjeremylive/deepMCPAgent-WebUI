import streamlit as st
from streamlit_chat import message
from dotenv import load_dotenv
from typing import List, Dict, Any, Mapping
import logging
from deepmcpagent import build_deep_agent
from deepmcpagent.config import HTTPServerSpec, ServerSpec
from langchain_openai import ChatOpenAI
from huggingface_hub import login
import json
import requests
import os
import base64
from io import BytesIO
from PIL import Image

# Configure logging to suppress Streamlit component warnings
logging.getLogger('streamlit.runtime.scriptrunner').setLevel(logging.ERROR)

# Set page configuration
st.set_page_config(
    page_title="DeepMCPAgent con Hugging Face",
    page_icon="🤖",
    layout="wide",
    initial_sidebar_state="expanded"
)

# Load environment variables
load_dotenv()

# Initialize session state
if 'session_state_initialized' not in st.session_state:
    st.session_state.messages = []
    st.session_state.agent = None
    st.session_state.mcp_servers = []
    st.session_state.session_state_initialized = True

# Sidebar for configuration
with st.sidebar:
    st.header("Hugging Face Configuration")
    
    # Hugging Face API Token Section
    use_system_token = st.checkbox("Use system token from .env", value=os.getenv("HUGGINGFACEHUB_API_TOKEN") is not None)
    
    if use_system_token:
        hf_token = os.getenv("HF_API_TOKEN")
        if not hf_token:
            st.warning("HF_API_TOKEN not found in .env file")
            st.stop()
    else:
        hf_token = st.text_input("Hugging Face Token", type="password", 
                               help="Get your token from https://huggingface.co/settings/tokens")
    
    if hf_token:
        try:
            # Configurar el token de Hugging Face
            login(token=hf_token)
            st.success("✅ Conectado a Hugging Face Hub")
            
            # Configurar el servidor MCP de Hugging Face
            hf_mcp_server = {
                "name": "huggingface",
                "url": "https://huggingface.co/mcp",
                "headers": {
                    "Authorization": f"Bearer {hf_token}",
                    "Content-Type": "application/json"
                },
                "timeout": 30.0,
                "verify_ssl": True,
                "tools": []  # Las herramientas se obtendrán dinámicamente
            }
            
            # Verificar si ya existe el servidor en la lista
            if not any(s['name'] == 'huggingface' for s in st.session_state.mcp_servers):
                st.session_state.mcp_servers.append(hf_mcp_server)
                st.rerun()
                
        except Exception as e:
            st.error(f"Error al conectar con Hugging Face: {str(e)}")
    
    st.header("MCP Servers")
    st.title("🤖 DeepMCPAgent")
    st.markdown("Configure your MCP Agent")
    
    # Model selection
    model_name = st.selectbox(
        "Select Model",
        ["gpt-3.5-turbo"],
        index=0
    )
    
    # Temperature
    temperature = st.slider("Temperature", 0.0, 2.0, 0.7, 0.1)
    
    # MCP Server configuration
    st.subheader("MCP Servers")
    
    # Add MCP Server
    with st.form("add_server", clear_on_submit=True):
        st.subheader("Add New MCP Server")
        server_name = st.text_input("Server Name", key="server_name")
        server_url = st.text_input("Server URL", key="server_url")
        api_key = st.text_input("API Key (if required)", type="password", key="api_key")
        
        add_server = st.form_submit_button("➕ Add Server")
        
        if add_server:
            if not server_name or not server_url:
                st.error("Please provide both a server name and URL.")
            else:
                server_config = {
                    "name": server_name,
                    "url": server_url,
                    "headers": {"Authorization": f"Bearer {api_key}"} if api_key else {}
                }
                if 'mcp_servers' not in st.session_state:
                    st.session_state.mcp_servers = []
                st.session_state.mcp_servers.append(server_config)
                st.success(f"Added server: {server_name}")
                st.rerun()
    
    # Display configured servers
    if st.session_state.mcp_servers:
        st.subheader("Configured Servers")
        for i, server in enumerate(st.session_state.mcp_servers):
            col1, col2 = st.columns([3, 1])
            with col1:
                st.text(f"{server['name']} ({server['url']})")
            with col2:
                if st.button("❌", key=f"remove_{i}"):
                    st.session_state.mcp_servers.pop(i)
                    st.rerun()
    
    # Initialize agent
    with st.form("init_agent"):
        st.subheader("Initialize Agent")
        init_button = st.form_submit_button("🚀 Initialize Agent")
        
        if init_button:
            if st.session_state.mcp_servers:
                with st.spinner("Initializing agent..."):
                    # Convert server configs to HTTPServerSpec objects
                    server_specs = {}
                    for server in st.session_state.mcp_servers:
                        server_specs[server['name']] = HTTPServerSpec(
                            url=server['url'],
                            transport="http",  # Required parameter
                            headers=server.get('headers', {})
                        )
                    
                    # Add debug information
                    st.write("Configuración de servidores MCP:", server_specs)
                    
                    # Create LLM instance
                    from langchain_openai import ChatOpenAI
                    llm = ChatOpenAI(
                        model=model_name,
                        temperature=temperature,
                        openai_api_key=os.getenv("OPENAI_API_KEY")
                    )
                        
                    # Configuración y funciones auxiliares
                    import asyncio
                    
                    def create_mcp_config():
                        # Configuración personalizada para el servidor MCP
                        return {
                            "max_retries": 3,
                            "request_timeout": 30.0,
                            "server_ready_timeout": 60.0
                        }
                    
                    async def initialize_agent_async(servers, model):
                        """Función asíncrona para inicializar el agente."""
                        # Configuración detallada para diagnóstico
                        debug_info = []
                        
                        # Configuraciones a intentar
                        configs_to_try = [
                            {
                                "name": "Configuración con instrucciones detalladas",
                                "instructions": "You are a helpful AI assistant that can use tools to help answer questions."
                            },
                            {
                                "name": "Configuración básica",
                                "instructions": "You are a helpful AI assistant."
                            }
                        ]
                        
                        last_exception = None
                        
                        for config in configs_to_try:
                            try:
                                debug_info.append(f"\n\n--- Intentando con {config['name']} ---")
                                
                                agent, _ = await build_deep_agent(
                                    servers=servers,
                                    model=model,
                                    instructions=config['instructions']
                                )
                                
                                debug_info.append("✅ Inicialización exitosa")
                                if config['name'] != configs_to_try[0]['name']:
                                    st.warning(f"Se usó {config['name']} después de fallar con configuraciones anteriores")
                                return agent
                                
                            except Exception as e:
                                last_exception = e
                                error_detail = f"❌ Error en {config['name']}: {str(e)}"
                                if hasattr(e, 'response') and hasattr(e.response, 'text'):
                                    error_detail += f"\nRespuesta del servidor: {e.response.text}"
                                debug_info.append(error_detail)
                                continue
                        
                        # Si llegamos aquí, todos los intentos fallaron
                        error_msg = "No se pudo inicializar el agente. Detalles del error:"
                        error_msg += "\n".join(debug_info)
                        st.error("Error al inicializar el agente. Por favor revisa la consola para más detalles.")
                        print(error_msg)  # Imprimir detalles completos en la consola
                        raise Exception(error_msg) from last_exception
                    
                    async def check_server_connection_async(agent):
                        try:
                            if hasattr(agent, 'list_servers'):
                                return await agent.list_servers()
                            return {}
                        except Exception as e:
                            st.warning(f"No se pudo verificar la conexión con los servidores: {str(e)}")
                            return {}
                    
# Función para inicializar el agente de manera síncrona
                    def initialize_agent_sync():
                        loop = None
                        try:
                            # Crear un nuevo bucle de eventos
                            loop = asyncio.new_event_loop()
                            asyncio.set_event_loop(loop)
                            
                            # Inicializar el agente
                            agent = loop.run_until_complete(initialize_agent_async(server_specs, llm))
                            
                            # Verificar conexión con los servidores
                            available_servers = loop.run_until_complete(check_server_connection_async(agent))
                            
                            return agent, available_servers
                            
                        except Exception as e:
                            st.error(f"Error en initialize_agent_sync: {str(e)}")
                            raise
                            
                        finally:
                            # Asegurarse de que el bucle se cierre correctamente
                            if loop is not None:
                                if loop.is_running():
                                    loop.stop()
                                if not loop.is_closed():
                                    loop.close()
                    
                    # Bloque principal de inicialización
                    with st.spinner("Inicializando agente (esto puede tomar un minuto)..."):
                            try:
                                # Inicializar el agente de manera síncrona
                                agent, available_servers = initialize_agent_sync()
                                
                                # Actualizar el estado de la sesión
                                st.session_state.agent = agent
                                
                                # Mostrar estado de la conexión
                                if available_servers:
                                    st.success(f"✅ ¡Agente inicializado correctamente! Conectado a {len(available_servers)} servidores MCP.")
                                    with st.expander("Servidores MCP Conectados"):
                                        for server_name, server_info in available_servers.items():
                                            st.write(f"**{server_name}**: {server_info.get('status', 'Conectado')}")
                                else:
                                    st.success("✅ ¡Agente inicializado correctamente!")
                                
                            except Exception as e:
                                st.error(f"Error al inicializar el agente: {str(e)}")
                                st.info("Por favor, verifica tu conexión a Internet y las credenciales de los servidores MCP.")
            else:
                st.warning("Please add at least one MCP server first.")

# Main chat interface
st.title("DeepMCPAgent Chat")
st.markdown("---")

# Display chat messages
for i, msg in enumerate(st.session_state.messages):
    if msg["role"] == "user":
        message(msg["content"], is_user=True, key=f"user_{i}")
    else:
        message(msg["content"], is_user=False, key=f"assistant_{i}")

# Chat input
if st.session_state.agent is None:
    st.info("Please configure and initialize the agent in the sidebar.")
else:
    user_input = st.chat_input("Type your message here...")
    
    if user_input:
        # Add user message to chat
        st.session_state.messages.append({"role": "user", "content": user_input})
        
        # Get agent response
        with st.spinner("Thinking..."):
            try:
                # Import LangChain message types
                from langchain.schema import HumanMessage, SystemMessage
                
                # Invoke the agent with the user's input
                import asyncio
                
                async def get_agent_response():
                    # Dejar que el agente maneje la lógica de procesamiento
                    message = HumanMessage(content=user_input)
                    response = await st.session_state.agent.ainvoke({
                        "messages": [message]
                    })
                    return response
                
                # Run the async function
                response = asyncio.run(get_agent_response())
                
                # Extract the response from the agent's output
                try:
                    if hasattr(response, 'messages'):
                        # Handle case where response has a messages attribute
                        messages = response.messages
                    elif isinstance(response, dict) and 'messages' in response:
                        # Handle case where response is a dict with messages key
                        messages = response['messages']
                    else:
                        # Handle other response types
                        messages = [response]
                    
                    # Extract content from messages
                    response_texts = []
                    for msg in messages:
                        if hasattr(msg, 'content'):
                            response_texts.append(str(msg.content))
                        elif isinstance(msg, (str, int, float, bool)):
                            response_texts.append(str(msg))
                        elif hasattr(msg, 'get') and callable(msg.get):
                            if 'content' in msg:
                                response_texts.append(str(msg['content']))
                    
                    if response_texts:
                        response_text = "\n".join(response_texts)
                    else:
                        response_text = "I don't have a response for that."
                except Exception as e:
                    response_text = f"I received a response but couldn't process it: {str(e)}"
                
                st.session_state.messages.append({
                    "role": "assistant", 
                    "content": response_text
                })
                st.rerun()
            except Exception as e:
                st.error(f"Error getting response from agent: {str(e)}")
                st.session_state.messages.append({
                    "role": "assistant", 
                    "content": f"Sorry, I encountered an error: {str(e)}"
                })
                st.rerun()

# Add some styling
st.markdown("""
<style>
    .stTextInput input {
        font-size: 16px;
    }
    .stButton>button {
        width: 100%;
    }
</style>
""", unsafe_allow_html=True)
