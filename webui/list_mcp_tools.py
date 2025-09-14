import asyncio
import os
from deepmcpagent import build_deep_agent
from dotenv import load_dotenv

# Load environment variables
load_dotenv()

# Get Hugging Face token from environment variables
HF_TOKEN = os.getenv("HF_TOKEN")

async def list_mcp_tools():
    # Configure MCP server
    hf_mcp_server = {
        "name": "huggingface",
        "url": "https://huggingface.co/mcp",
        "headers": {
            "Authorization": f"Bearer {HF_TOKEN}",
            "Content-Type": "application/json"
        },
        "timeout": 30.0,
        "verify_ssl": True,
        "tools": [
            "mcp2_gr1_flux1_schnell_infer",
            "mcp2_gr2_0_abidlabs_easyghiblis_ndition_generate_image",
            "mcp2_gr3_ltx_video_distilled_generate",
            "mcp2_gr4_wan_2_2_5b_generate_video",
            "mcp2_dataset_search",
            "mcp2_model_search",
            "mcp2_paper_search",
            "mcp2_space_search"
        ]
    }
    
    # Model configuration
    model_config = {
        "model_name": "gpt-3.5-turbo",
        "temperature": 0.7
    }
    
    try:
        # Initialize the agent
        agent, _ = await build_deep_agent(
            servers=[hf_mcp_server],
            model=model_config,
            instructions="You are a helpful AI assistant that can list and use MCP tools."
        )
        
        # Get available tools
        tools = await agent.client.list_tools()
        print("\nAvailable MCP Tools:")
        print("==================")
        for i, tool in enumerate(tools, 1):
            print(f"{i}. {tool}")
            
        return tools
        
    except Exception as e:
        print(f"Error: {str(e)}")
        if hasattr(e, 'response') and hasattr(e.response, 'text'):
            print(f"Response: {e.response.text}")
        return []

if __name__ == "__main__":
    asyncio.run(list_mcp_tools())
