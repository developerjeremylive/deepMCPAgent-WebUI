import asyncio
from deepmcpagent import MCPClient
from dotenv import load_dotenv

# Load environment variables
load_dotenv()

# Get Hugging Face token from environment variables
HF_TOKEN = os.getenv("HF_TOKEN")

async def list_tools():
    # Configure MCP client
    client = MCPClient(
        base_url="https://huggingface.co/mcp",
        headers={
            "Authorization": f"Bearer {HF_TOKEN}",
            "Content-Type": "application/json"
        }
    )
    
    try:
        # List available tools
        tools = await client.list_tools()
        print("\nAvailable MCP Tools:")
        print("==================")
        for i, tool in enumerate(tools, 1):
            print(f"{i}. {tool}")
        return tools
    except Exception as e:
        print(f"Error: {str(e)}")
        return []

if __name__ == "__main__":
    asyncio.run(list_tools())
