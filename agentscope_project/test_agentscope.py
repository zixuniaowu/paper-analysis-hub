#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
AgentScope 1.0 Demo - Testing key features
This demo shows the core capabilities of AgentScope:
1. Agent creation with different roles
2. Tool usage (ReAct paradigm)
3. Message passing and multi-agent collaboration
"""

import os
import asyncio
from agentscope.agent import ReActAgent, UserAgent
from agentscope.formatter import OpenAIChatFormatter
from agentscope.memory import InMemoryMemory
from agentscope.model import OpenAIChatModel
from agentscope.tool import Toolkit
from agentscope.message import Msg

# Define some simple tools for demonstration
def calculate_sum(a: int, b: int) -> int:
    """Calculate the sum of two numbers."""
    return a + b

def get_current_time() -> str:
    """Get the current time."""
    from datetime import datetime
    return datetime.now().strftime("%Y-%m-%d %H:%M:%S")

def search_knowledge(query: str) -> str:
    """Simulate searching for knowledge about a topic."""
    knowledge_base = {
        "agentscope": "AgentScope is a developer-centric framework for building agentic applications using the ReAct paradigm.",
        "react": "ReAct is a paradigm that combines reasoning and acting in AI agents.",
        "llm": "Large Language Models are foundation models trained on vast amounts of text data.",
    }
    
    query_lower = query.lower()
    for key, value in knowledge_base.items():
        if key in query_lower:
            return value
    return f"No specific information found about '{query}'"

async def demo_basic_agent():
    """Demonstrate basic agent functionality with tools."""
    print("=" * 60)
    print("AgentScope 1.0 Demo - Basic Agent with Tools")
    print("=" * 60)
    
    # Create a toolkit and register tools
    toolkit = Toolkit()
    toolkit.register_tool_function(calculate_sum)
    toolkit.register_tool_function(get_current_time)
    toolkit.register_tool_function(search_knowledge)
    
    # Create an agent with tools (using OpenAI model)
    # Note: You'll need to set OPENAI_API_KEY environment variable
    api_key = os.environ.get("OPENAI_API_KEY", "demo_key_for_testing")
    
    if api_key == "demo_key_for_testing":
        print("\n⚠️  No OPENAI_API_KEY found. Running in demo mode.")
        print("To run with actual API, set your OPENAI_API_KEY environment variable.")
        
        # Simulate agent responses for demo
        print("\n🤖 Assistant Agent (Friday) created with tools:")
        print("   - calculate_sum: Add two numbers")
        print("   - get_current_time: Get current timestamp")
        print("   - search_knowledge: Search internal knowledge base")
        
        print("\n📝 Example interaction (simulated):")
        print("User: What is AgentScope?")
        print("Friday: Let me search for information about AgentScope...")
        print("       [Tool Call: search_knowledge('agentscope')]")
        print(f"       Result: {search_knowledge('agentscope')}")
        
        print("\nUser: What's 42 + 58?")
        print("Friday: Let me calculate that for you...")
        print("       [Tool Call: calculate_sum(42, 58)]")
        print(f"       Result: {calculate_sum(42, 58)}")
        
        print("\nUser: What time is it?")
        print("Friday: Let me check the current time...")
        print("       [Tool Call: get_current_time()]")
        print(f"       Result: {get_current_time()}")
    else:
        # Create actual agent with OpenAI model
        agent = ReActAgent(
            name="Friday",
            sys_prompt="You are a helpful assistant named Friday. Use tools when appropriate to answer questions.",
            model=OpenAIChatModel(
                api_key=api_key,
                model_name="gpt-3.5-turbo",
                stream=False,
            ),
            formatter=OpenAIChatFormatter(),
            toolkit=toolkit,
            memory=InMemoryMemory(),
        )
        
        print(f"\n✅ Agent '{agent.name}' created successfully with {len(toolkit.tools)} tools")
        
        # Demonstrate a simple interaction
        test_queries = [
            "What is AgentScope?",
            "Calculate 42 + 58 for me",
            "What's the current time?"
        ]
        
        for query in test_queries:
            print(f"\n👤 User: {query}")
            msg = Msg(name="User", content=query, role="user")
            response = await agent(msg)
            print(f"🤖 {agent.name}: {response.content}")

def demo_multi_agent_concepts():
    """Demonstrate multi-agent collaboration concepts."""
    print("\n" + "=" * 60)
    print("AgentScope 1.0 - Multi-Agent Collaboration Concepts")
    print("=" * 60)
    
    print("\n📚 Key Features Demonstrated:")
    print("1. **Agent Roles**: Different agents with specialized capabilities")
    print("2. **Message Hub**: Central communication channel for agents")
    print("3. **Pipeline**: Sequential or concurrent agent execution")
    print("4. **Memory**: Agents maintain conversation history")
    
    print("\n🔄 Example Multi-Agent Workflow:")
    print("   Research Agent → Analysis Agent → Summary Agent")
    print("   ↓")
    print("   Each agent processes information and passes it forward")
    print("   ↓")
    print("   Final output combines all agent contributions")
    
    print("\n💡 AgentScope Advantages:")
    print("   • ReAct paradigm for reasoning + acting")
    print("   • Asynchronous execution for efficiency")
    print("   • Runtime sandbox for safe execution")
    print("   • Visual studio for debugging long trajectories")
    print("   • MCP (Model-Context Protocol) support")

async def main():
    """Main demo function."""
    print("\n🚀 Welcome to AgentScope 1.0 Demo!")
    print("This demo showcases the key features from the paper:\n")
    print("📄 'AgentScope 1.0: A Developer-Centric Framework")
    print("    for Building Agentic Applications'")
    print("    (arXiv:2508.16279)")
    
    # Run basic agent demo
    await demo_basic_agent()
    
    # Show multi-agent concepts
    demo_multi_agent_concepts()
    
    print("\n" + "=" * 60)
    print("✅ Demo Complete!")
    print("\n📖 Key Takeaways from AgentScope 1.0:")
    print("1. ReAct paradigm grounds agent behaviors")
    print("2. Tool-based interactions enhance capabilities")
    print("3. Asynchronous design improves efficiency")
    print("4. Runtime sandbox ensures safe execution")
    print("5. Visual studio aids in development")
    print("\n🔗 Learn more: https://github.com/agentscope-ai/agentscope")
    print("=" * 60)

if __name__ == "__main__":
    asyncio.run(main())